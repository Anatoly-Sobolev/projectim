"""Единый проектный центр. Изолированные учебные пространства, серверная проверка ролей."""
import asyncio
import csv
import hashlib
import hmac
import json
import os
import re
import secrets
import storage
import snapshots
import logging
import participation
import flow
import time
from contextlib import asynccontextmanager, contextmanager, closing
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Request, HTTPException, UploadFile, Form
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware

from demo import seed, add_plan_examples
import center
import records
import roster
from events import validate, parse_events, identity
from registry import ROOT, DEFAULT_SOURCE, DEFAULT_WEIGHTS, Source, parse_registry, ranking, today, OMSK

DATA = Path(os.getenv("APP_DATA", ROOT / "data"))
DATA.mkdir(exist_ok=True, parents=True)
registry = Source(os.getenv("REGISTRY_CSV", DEFAULT_SOURCE), DATA)
ROLES = ("partner","moderator","admin",*roster.ROLES)
DEMO = {"partner":"Partner21!", "moderator":"Moderator21!", "admin":"Admin21!",**center.DEMO_NAMES}
COOKIE = "projectim_session"
TTL = 7 * 86400
VERSION = "2.5.1"


def connect():
    return storage.connect(DATA)


def init_db():
    with closing(connect()) as db:
        storage.initialize(db)


async def backup_loop():
    while True:
        try:
            await asyncio.to_thread(snapshots.snapshot,DATA)
        except Exception:
            logging.exception("Ошибка резервного копирования")
        await asyncio.sleep(3600)


async def refresh_loop():
    while True:
        await asyncio.sleep(60)
        await asyncio.to_thread(registry.refresh)
        with closing(connect()) as db:
            db.execute("DELETE FROM sessions WHERE expires<?",(time.time(),))
            db.execute("DELETE FROM spaces WHERE updated<? AND NOT EXISTS (SELECT 1 FROM sessions WHERE space=spaces.id)",(time.time()-TTL,))
            db.commit()


@asynccontextmanager
async def lifespan(app):
    init_db()
    tasks=[asyncio.create_task(refresh_loop())]
    if not os.getenv("DATABASE_URL") and not os.getenv("S3_BUCKET"):
        tasks.append(asyncio.create_task(backup_loop()))
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(GZipMiddleware,minimum_size=1200)
app.mount("/web",StaticFiles(directory=ROOT/"web"),name="web")


def require(ok, message, code=400):
    if not ok:
        raise HTTPException(code, message)


@app.middleware("http")
async def safety(request: Request, call_next):
    if request.method in ("POST","PATCH"):
        if request.headers.get("x-projectim")!="1":
            return JSONResponse({"detail":"Откройте форму в приложении"},403)
        if int(request.headers.get("content-length","0"))>34*1024*1024:
            return JSONResponse({"detail":"Файл слишком большой"},413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["Content-Security-Policy"]="default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    response.headers["Cache-Control"]="no-store" if request.url.path.startswith("/api") else "no-cache"
    return response


@app.get("/")
def index():
    index_file=ROOT/"web/index.html"
    return FileResponse(index_file if index_file.exists() else ROOT/"web/preview.html")


@app.get("/health")
def health():
    return {"status":"ok","version":VERSION,"active":len(registry.snapshot["companies"])}


@app.get("/plan.csv")
def plan_template():
    return FileResponse(ROOT/"examples/plan.csv",filename="plan.csv",media_type="text/csv")


@app.get("/template.csv")
def template():
    return FileResponse(ROOT/"examples/events.csv",filename="events.csv",media_type="text/csv")


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def password_hash(password,salt):
    return hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),250000).hex()


@contextmanager
def session(request, write=False):
    room=request.headers.get("x-projectim-room","")
    require(not room or re.fullmatch(r"[A-Za-z0-9_-]{24}",room),"Проверьте ссылку на общий календарь",404)
    key = digest(request.cookies.get(COOKIE+room,"")+room)
    db = connect()
    try:
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        row=db.execute("""SELECT space,login,content,failures,blocked
            FROM sessions JOIN spaces ON space=spaces.id WHERE token=? AND expires>?""",(key,time.time())).fetchone()
        shared=None
        if room:
            shared=db.execute("SELECT id,content FROM rooms JOIN spaces ON id=space WHERE code=?",(room,)).fetchone()
            require(shared and (not row or row[0]==shared[0]),"Ссылка на общий календарь отключена или устарела",404)
        if row:
            space,login,content,failures,blocked=row
            state=json.loads(content)
        else:
            require(not write,"Сессия истекла. Обновите страницу.",401)
            state=json.loads(shared[1]) if shared else seed(registry.snapshot["companies"])
            space,login,failures,blocked=shared[0] if shared else None,"",0,0
        state.setdefault("centerOnly", True)
        add_plan_examples(state)
        role=login if login in DEMO else state["users"].get(login,{}).get("role","guest")
        if login in ("other","restricted"):
            role="coord"
        if login not in DEMO and login:
            user=state["users"].get(login,{})
            if user.get("revoked") or user.get("until","9999-12-31")<today().isoformat():
                login,role="","guest"
        ctx={"db":db,"key":key,"id":space,"login":login,"role":role,"state":state,
             "room":room,"hasSession":bool(row),
             "fails":failures,"blocked":blocked,"registry":state.get("registry",registry.snapshot)}
        if write and state.get("centerOnly") and role in ("student","chair","customer","university"):
            require(request.url.path=="/api/login","В режиме центра изменения вносит координатор",403)
        yield ctx
        db.commit()
    except HTTPException as exc:
        db.rollback()
        if exc.status_code==403 and "ctx" in locals() and ctx["id"]:
            op=request.url.path.split("/")[2][:32]
            db.execute("INSERT INTO access_log(space,at,actor,operation) VALUES(?,?,?,?)",
                       (ctx["id"],roster.stamp(),ctx["login"] or "Гость",op))
            db.commit()
        raise
    finally:
        db.close()


def issue(db, space, login, room=""):
    token=secrets.token_urlsafe(32)
    db.execute("INSERT INTO sessions(token,space,login,expires) VALUES (?,?,?,?)",
        (digest(token+room),space,login,int(time.time()+TTL)))
    return token


def with_cookie(request, data, token):
    result=JSONResponse(data)
    result.set_cookie(COOKIE+request.headers.get("x-projectim-room",""),token,max_age=TTL,httponly=True,samesite="lax",
                      secure=request.url.scheme=="https" or request.headers.get("x-forwarded-proto")=="https")
    return result


def view(ctx):
    state,source,role=ctx["state"],ctx["registry"],ctx["role"]
    published=[e for e in state["events"] if e["status"]=="published"]
    events=[e for e in state["events"] if e["status"]=="published" or
            role=="moderator" or (role=="partner" and e["author"]==ctx["login"])]
    day=today()
    companies,maxima,since=ranking(source["companies"],published,state["weights"],day)
    participation.add_points(companies,state)
    flow.bonus(state,companies)
    if role!="moderator":
        events=[{**e,"author":"","reason":""} if role!="partner" or e["author"]!=ctx["login"] else e for e in events]
    data={"centerOnly":bool(state.get("centerOnly")),"today":day.isoformat(),"since":since,"role":role,"login":ctx["login"],"shared":bool(ctx["room"]),
          "version":state["version"],"release":VERSION,"events":events,"companies":companies,"caseValue":participation.bonuses(state)["case"],"bonuses":participation.bonuses(state),
          "weights":state["weights"],"maxima":maxima,"source":{k:v for k,v in source.items() if k!="companies"}}
    if role=="admin":
        code=ctx["db"].execute("SELECT code FROM rooms WHERE space=?",(ctx["id"],)).fetchone()
        data["shareCode"]=code[0] if code else ""
        data["users"]=[{"login":k,"role":v["role"],**{a:v.get(a) for a in ("scope","until","basis","revoked")}} for k,v in state["users"].items()]
        data["audit"]=state["audit"]
        data["denials"]=[dict(at=t,who=u,what=op) for t,u,op in ctx["db"].execute(
            "SELECT at,actor,operation FROM access_log WHERE space=? ORDER BY at DESC LIMIT 10",(ctx["id"],))]
        p=center.ensure(state)
        departments=sorted({g["dept"] for g in p["groups"].values()})
        data["scopes"]={"university":sorted({g["uni"] for g in p["groups"].values()}),"coord":["all",*departments],"chair":departments,
            "student":sorted({m["uni"]+":"+m["code"] for m in p["members"].values()}),
            "customer":[k for k,v in p["projects"].items() if v["order"]]+["inn:"+k for k in source["companies"]]}
    if role in roster.ROLES:
        data["center"]=flow.present(ctx)
    return data


@app.get("/api/state")
def get_state(request:Request):
    with session(request) as ctx:
        if ctx["hasSession"]:
            return view(ctx)
        db=ctx["db"]
        db.rollback()
        db.execute("BEGIN IMMEDIATE")
        if ctx["room"]:
            require(db.execute("SELECT 1 FROM rooms WHERE code=? AND space=?",(ctx["room"],ctx["id"])).fetchone(),
                    "Ссылка отключена",404)
            return with_cookie(request,view(ctx),issue(db,ctx["id"],"",ctx["room"]))
        space=secrets.token_urlsafe(24)
        db.execute("INSERT INTO spaces VALUES(?,?,?)",(space,int(time.time()),json.dumps(ctx["state"],ensure_ascii=False)))
        return with_cookie(request,view(ctx),issue(db,space,""))


@app.post("/api/login")
def login(request:Request, body:dict):
    name=str(body.get("login","")).strip().casefold()
    password=str(body.get("password",""))
    require(len(password)<=128,"Слишком длинный пароль")
    with session(request, True) as ctx:
        db=ctx["db"]
        require(ctx["blocked"]<=time.time(),"Слишком много попыток. Повторите через минуту.",429)
        valid=not name and not password
        if name in DEMO and not ctx["room"]:
            valid=hmac.compare_digest(password.encode(),DEMO[name].encode())
        elif name in ctx["state"]["users"]:
            user=ctx["state"]["users"][name]
            valid=hmac.compare_digest(password_hash(password,user["salt"]),user["hash"]) and not user.get("revoked") and user.get("until","9999-12-31")>=today().isoformat()
        if not valid:
            fails=ctx["fails"]+1
            db.execute("UPDATE sessions SET failures=?,blocked=? WHERE token=?",
                       (fails%8,int(time.time()+60) if fails>=8 else 0,ctx["key"]))
            return JSONResponse({"detail":"Неверный логин или пароль"},401)
        db.execute("DELETE FROM sessions WHERE token=?",(ctx["key"],))
        return with_cookie(request,{"ok":True},issue(db,ctx["id"],name,ctx["room"]))


def authorized(ctx,role,version):
    require(ctx["role"]==role,"Эта операция недоступна вашей роли",403)
    require(ctx["state"]["version"]==version,"Данные уже изменились. Обновите страницу и повторите действие.",409)


def save(ctx,action):
    s=ctx["state"]
    s["version"]+=1
    s["audit"]=[{"at":datetime.now(OMSK).strftime("%d.%m %H:%M"),"who":ctx["login"],"what":action}]+s["audit"][:39]
    ctx["db"].execute("UPDATE spaces SET content=?,updated=? WHERE id=?",
                      (json.dumps(s,ensure_ascii=False),int(time.time()),ctx["id"]))
    return {"ok":True,"message":action}


def append_event(s,obj,login,status):
    require(len(s["events"])<700,"Достигнут лимит мероприятий демонстрационного пространства")
    s["events"].append({**obj,"author":login,"id":len(s["events"])+1,"status":status,"version":1,"reason":""})


@app.post("/api/event")
def edit(request:Request,body:dict):
    with session(request,True) as ctx:
        authorized(ctx,"moderator",body.get("version"))
        s=ctx["state"]
        event=next((e for e in s["events"] if e["id"]==body.get("id")),None)
        require(event or body.get("id") is None,"Мероприятие не найдено",404)
        decision=body.get("action","save")
        require(decision in ("save","approve","reject"),"Неизвестная операция")
        if decision!="save":
            require(event and event["status"]=="pending","Заявка уже рассмотрена",409)
        if decision=="reject":
            reason=str(body.get("reason","")).strip()
            require(1<=len(reason)<=500,"Укажите причину возврата до 500 символов")
            event.update(status="rejected",reason=reason,version=event["version"]+1)
            return save(ctx,f"Заявка № {event['id']} возвращена с комментарием")
        try:
            obj=validate(body.get("event",event),ctx["registry"]["companies"])
        except ValueError as exc:
            raise HTTPException(422,str(exc))
        require(not any(identity(e)==identity(obj) for e in s["events"] if e is not event and e["status"]!="rejected"),
                "Такое мероприятие уже есть",409)
        if event:
            require(event["status"]!="rejected","Эта заявка уже возвращена")
            if event.get("project"):
                require(all(event[k]==obj[k] for k in ("start","end","time")),
                        "Перенос защиты выполняет координатор из паспорта проекта",409)
            for field in ("planNo","planMonth","planPeriod"):
                if field in event and field not in body.get("event",{}):
                    obj[field]=event[field]
            if (obj["start"],obj["end"])!=(event["start"],event["end"]):
                obj["planPeriod"]=obj["planMonth"]=""
            event.update(**obj,version=event["version"]+1)
            if decision=="approve":
                event["status"]="published"
            verb="опубликовано" if decision=="approve" else "обновлено"
            return save(ctx,f"Мероприятие № {event['id']} {verb}")
        append_event(s,obj,ctx["login"],"published")
        return save(ctx,f"Мероприятие № {len(s['events'])} опубликовано")


@app.post("/api/import/{kind}")
def upload(kind:str, request:Request,file:UploadFile|None=None,version:int=Form(...),confirm:bool=Form(False), example:bool=Form(False), plan:bool=Form(False)):
    require(kind in ("events","registry"),"Неизвестный тип импорта")
    limit=32*1024*1024 if kind=="registry" else 1024*1024
    if plan and kind=="events":
        raw=(ROOT/"examples/plan.csv").read_bytes()
    elif example and kind=="events":
        raw=(ROOT/"examples/events.csv").read_bytes()
    else:
        require(file is not None,"Выберите CSV для проверки")
        raw=file.file.read(limit+1)
    require(0<len(raw)<=limit,"Файл пуст или превышает ограничение размера")
    with session(request,True) as ctx:
        authorized(ctx,"admin" if kind=="registry" else "partner",version)
        s=ctx["state"]
        try:
            if kind=="registry":
                data=parse_registry(raw)
                if not confirm:
                    return {**data["stats"],"preview":list(data["companies"].values())[:3],"sha":data["sha"]}
                data["source"]="Локальный CSV · "+Path(file.filename or "registry.csv").name[:120]
                s["registry"]=data
                return save(ctx,f"Реестр обновлён. Компаний в выборке — {len(data['companies'])}")
            events,errors,repeats=parse_events(raw,ctx["registry"]["companies"],s["events"])
        except (ValueError,csv.Error) as exc:
            raise HTTPException(422,f"Проверьте CSV. {exc}")
        if not confirm:
            return {"valid":len(events),"errors":errors,"duplicates":repeats,"preview":events[:5]}
        require(events,"Нет новых корректных строк")
        for obj in events:
            append_event(s,obj,ctx["login"],"pending")
        return save(ctx,f"На модерацию передано {len(events)}. Повторов — {repeats}, ошибок — {len(errors)}")


@app.post("/api/admin/{action}")
def manage(action:str, request:Request, body:dict):
    with session(request,True) as ctx:
        authorized(ctx,"admin",body.get("version"))
        s=ctx["state"]
        if action=="mode":
            require(type(body.get("centerOnly")) is bool,"Выберите режим работы")
            s["centerOnly"]=body["centerOnly"]
            return save(ctx,"Включён режим центра" if s["centerOnly"] else "Включена совместная работа")
        if action=="weights":
            weights=body.get("weights")
            require(isinstance(weights,dict) and set(weights)==set(DEFAULT_WEIGHTS)
                    and all(type(v) in (float,int) and 0<=v<=100 for v in weights.values())
                    and sum(weights.values())>0,"Задайте веса от 0 до 100. Хотя бы один должен быть положительным")
            rates=body.get("bonuses",participation.bonuses(s))
            require(isinstance(rates,dict) and set(rates)==set(participation.DEFAULT_BONUSES)
                    and all(type(v) is int and 0<=v<=100 for v in rates.values()),
                    "Задайте целые баллы от 0 до 100 для каждого вида участия")
            s["bonuses"]=rates
            s["weights"]=weights
            return save(ctx,"Веса сохранены. Рейтинг и рекомендации пересчитаны")
        if action=="user":
            name=str(body.get("login","")).strip().casefold()
            role=body.get("role")
            pwd=body.get("password","")
            require(re.fullmatch(r"[a-z0-9._-]{3,32}",name) and name not in DEMO and name not in s["users"],
                    "Логин занят или неверен. Используйте 3–32 латинские буквы, цифры или . _ -")
            require(role in ROLES and isinstance(pwd,str) and 8<=len(pwd)<=128,"Выберите роль и пароль от 8 до 128 символов")
            require(len(s["users"])<50,"Лимит учебных пользователей исчерпан")
            salt=secrets.token_hex(16)
            scope=body.get("scope","")
            until=body.get("until") or "9999-12-31"
            basis=body.get("basis","Учебный доступ")
            require(isinstance(scope,str) and (center.validate_scope(center.ensure(s),role,scope) or
                (role=="customer" and scope.startswith("inn:") and scope[4:] in ctx["registry"]["companies"])),"Выберите область доступа")
            require(isinstance(until,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}",until) and until>=today().isoformat(),"Проверьте срок назначения")
            records.when(until+"T00:00")
            require(isinstance(basis,str) and 0<len(basis.strip())<=200,"Укажите основание назначения")
            s["users"][name]={"role":role,"salt":salt,"hash":password_hash(pwd,salt),"scope":scope,"until":until,"basis":basis}
            return save(ctx,"Создан пользователь "+name)
        if action=="revoke":
            name=body.get("login")
            require(isinstance(name,str) and name in s["users"] and name!=ctx["login"],"Выберите другого пользователя")
            s["users"][name]["revoked"]=True
            ctx["db"].execute("UPDATE sessions SET login='' WHERE space=? AND login=?",(ctx["id"],name))
            return save(ctx,"Доступ отозван · "+name)
        if action=="refresh":
            source=registry.refresh()
            require(not source["error"],source["error"])
            s.pop("registry",None)
            return save(ctx,"Подключён автоматически обновляемый реестр")
        if action=="share":
            require(not ctx["room"],"Изменить ссылку можно только из исходного пространства",403)
            ctx["db"].execute("DELETE FROM rooms WHERE space=?",(ctx["id"],))
            if body.get("enable") is True:
                ctx["db"].execute("INSERT INTO rooms VALUES(?,?)",(secrets.token_urlsafe(18),ctx["id"]))
                return save(ctx,"Общий календарь доступен по ссылке")
            return save(ctx,"Ссылка на общий календарь отключена")
        if action=="reset":
            require(not ctx["room"],"Сброс доступен только в исходном пространстве",403)
            require(body.get("confirm")=="reset","Подтвердите сброс")
            ctx["db"].execute("DELETE FROM rooms WHERE space=?",(ctx["id"],))
            old=s["version"]
            ctx["db"].execute("DELETE FROM material WHERE space=?",(ctx["id"],))
            ctx["db"].execute("DELETE FROM access_log WHERE space=?",(ctx["id"],))
            s.clear()
            s.update(seed(registry.snapshot["companies"]))
            if body.get("blank") is True:
                s["center"]=center.initial(blank=True)
            s["version"]=old
            if ctx["login"] not in DEMO:
                ctx["db"].execute("UPDATE sessions SET login='' WHERE token=?",(ctx["key"],))
            return save(ctx,"Демонстрационные данные восстановлены")
        raise HTTPException(404,"Неизвестная операция")


@app.patch("/api/projects/{project_id}/events/{event_id}")
def move_defense(project_id:int,event_id:int,request:Request,body:dict):
    """Контракт для переноса защиты из модуля В. Версия проверяется по событию."""
    with session(request,True) as ctx:
        require(ctx["role"]=="coord","Нужны полномочия координатора",403)
        require(event_id==1 and project_id>0,"Защита не найдена",404)
        try:
            dt=datetime.fromisoformat(body.get("startsAt",""))
            if dt.tzinfo is None or dt.second or dt.microsecond:
                raise ValueError
        except (ValueError,TypeError):
            raise HTTPException(422,"Укажите время с точностью до минуты и часовым поясом")
        code=f"П{project_id:02}"
        payload=dict(project=code,at=dt.astimezone(OMSK).strftime("%Y-%m-%dT%H:%M"),
                     revision=body.get("expectedRevision"),reason=body.get("reason"))
        msg=center.execute(ctx,"move",payload)
        save(ctx,msg)
        entry=ctx["state"]["center"]["projects"][code]["schedule"][-1]
        return {"revision":entry["v"],"queued":len(entry["queue"])}


@app.post("/api/center/{action}")
def center_action(action:str,request:Request,body:dict):
    with session(request,True) as ctx:
        authorized(ctx,"coord",body.get("version"))
        message=center.execute(ctx,action,body)
        if action=="issue":
            doc=ctx["state"]["center"]["docs"][-1]
            doc["file"]=storage.store(ctx,records.sheet_file(doc),f"sheet-{doc['id']}.xlsx",True)
        return save(ctx,message)


@app.post("/api/participation/{action}")
def participate(action:str,request:Request,body:dict):
    with session(request,True) as ctx:
        require(ctx["role"] in roster.ROLES,"Войдите в кабинет",403)
        authorized(ctx,ctx["role"],body.get("version"))
        return save(ctx,flow.operate(ctx,action,body))


@app.post("/api/material/{kind}")
def attach(kind:str,request:Request,payload:str=Form(...),file:UploadFile|None=None,extra:list[UploadFile]|None=None):
    require(kind in ("work","delivery","submission","exchange","certificate"),"Неверный тип материала")
    try:
        body=json.loads(payload)
    except ValueError:
        raise HTTPException(422,"Проверьте описание материала")
    require(isinstance(body,dict) and (file is not None or kind=="submission"),"Заполните карточку и выберите материал")
    with session(request,True) as ctx:
        if kind in ("submission","exchange","certificate"):
            require(ctx["role"] in roster.ROLES,"Войдите в кабинет",403)
            authorized(ctx,ctx["role"],body.get("version"))
            return save(ctx,flow.upload(ctx,kind,body,([file] if file else [])+(extra or [])))
        authorized(ctx,"coord",body.get("version"))
        message=center.execute(ctx,kind,body)
        p=ctx["state"]["center"]
        target=p["members"][body["uid"]]["work"] if kind=="work" else p["projects"][body["project"]]["deliveries"]
        target[-1]["file"]=storage.store(ctx,file.file.read(5*1024*1024+1),file.filename or "")
        return save(ctx,message)


@app.get("/api/material/{key}")
def download_material(key:str,request:Request):
    with session(request) as ctx:
        require(ctx["role"] in roster.ROLES,"Нет доступа к материалу",403)
        data=flow.present(ctx)
        versions=[w for m in data.get("members",[]) for w in m["work"]]
        versions.extend(data.get("exchange",[]))
        versions.extend(r["work"] for r in data.get("reviews",{}).values() if r.get("work"))
        versions.extend(data.get("portfolio",{}).get("certificates",[]))
        versions.extend(d for p in data.get("orders",data.get("projects",[])) for d in p["deliveries"])
        meta=next((v["file"] for v in versions if v.get("file",{}).get("id")==key),None)
        require(meta,"Нет доступа к этой версии",403)
        return Response(storage.read(ctx,meta),media_type="application/octet-stream",
                        headers={"Content-Disposition":"attachment; filename*=UTF-8''"+quote(meta["name"])})


@app.get("/api/bundle/{group}")
def get_bundle(group:str,request:Request):
    with session(request) as ctx:
        return Response(flow.bundle(ctx,group),media_type="application/zip",headers={"Content-Disposition":"attachment; filename=documents.zip"})


@app.get("/api/templates/{kind}")
def document_template(kind:str,request:Request):
    with session(request) as ctx:
        require(ctx["role"] in ("chair","coord","student"),"Нет доступа",403)
        forms={"report":["Студент","Группа","Проект","Компания","Период","Результат","Куратор"],
            "diary":["Дата","Студент","Проект","Что сделано","Часы","Комментарий наставника"],
            "assignment":["Вуз","Группа","Студент","Место практики","Начало","Окончание","Задание","Куратор"]}
        require(kind in forms,"Нет формы",404)
        return workbook(kind,roster.xlsx("Практика",forms[kind],[]))


@app.post("/api/roster")
def roster_import(request:Request,version:int=Form(...),confirm:bool=Form(False),
                  example:str=Form(""),file:UploadFile|None=None):
    with session(request,True) as ctx:
        authorized(ctx,"coord",version)
        if example=="csv":
            raw=roster.SAMPLE.read_bytes()
        elif example=="xlsx":
            raw=roster.xlsx("Участия",roster.FIELDS,roster.sample_rows())
        else:
            require(file is not None,"Выберите файл реестра")
            raw=file.file.read(2_000_001)
        p=center.ensure(ctx["state"])
        result=roster.ingest(p,raw,center.subject(ctx),confirm)
        if not confirm:
            return result
        return save(ctx,f"Добавлено {result['added']}, повторов {result['duplicates']}. Всего участий {len(p['members'])}")


def workbook(name,content):
    return Response(content,media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition":f'attachment; filename="{name}.xlsx"'})


@app.get("/examples/roster.xlsx")
def roster_file():
    return workbook("roster",roster.xlsx("Участия",roster.FIELDS,roster.sample_rows()))


@app.get("/examples/roster.csv")
def roster_csv():
    return FileResponse(roster.SAMPLE,filename="roster.csv",media_type="text/csv")


@app.get("/api/document/{number}")
def get_document(request:Request,number:int):
    with session(request) as ctx:
        require(ctx["role"] in ("coord","chair"),"Нет доступа к ведомости",403)
        p=center.ensure(ctx["state"])
        groups=roster.allowed_groups(p,center.subject(ctx))
        doc=next((x for x in p["docs"] if x["id"]==number and x["group"] in groups),None)
        require(doc,"Ведомость не найдена в доступных группах",404)
        return workbook(f"sheet-{number}",storage.read(ctx,doc["file"]) if "file" in doc else records.sheet_file(doc))


if __name__=="__main__":
    import uvicorn
    uvicorn.run(app,host="127.0.0.1",port=8080)
