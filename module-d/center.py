"""Предметные операции проектного центра и ограниченные представления для чтения."""
from datetime import datetime
import re
from copy import deepcopy
from registry import OMSK
import records as rec
from roster import allowed_groups, GROUPS, ingest, SAMPLE, field, must, stamp, ROLES

DEMO_SCOPES={"university":"2","coord":"all","student":"2:С04","chair":"1","customer":"П01","restricted":"2","other":"other"}
DEMO_NAMES={"university":"Uni21Demo!","coord":"Coord21!","student":"Student21!","chair":"Chair21!","customer":"Customer21!",
            "restricted":"Restricted21!","other":"Other21!"}
NAMES=["Сервис импорта","Карта практик","Расписание лабораторий","Библиотека данных","Онлайн-приёмная",
       "Гид по кампусу","Анализ вакансий","Запись на консультацию","ИТ-профориентация","Архив проектов","Трекер заявок"]


def project(code,title,term,at,order=True,customer="Компания",goal="Проверить прототип на примере"):
    return dict(code=code,title=title,term=term,order=order,customer=customer,goal=goal,
                schedule=[dict(v=1,at=at,reason="Первоначальная дата",who="coord",queue=[],actual="")],
                deadline="2027-05-17T09:00",deliveries=[],level=2 if order else 1)


def initial(blank=False):
    p=dict(groups={},members={},projects={},time=[],docs=[],drafts={},imports=[],archives=[])
    for g in GROUPS:
        group=dict(code=g,uni="2",term="2027-1",dept="1" if g=="А" else "2",open=not blank or g!="А",rules=[])
        if group["open"]:
            rec.revision(group["rules"],"coord",form="Лист "+g,due="2027-05-25T16:00" if g=="А" else "2027-05-27T12:00",
                         contact=f"Кафедра {group['dept']}",basis="Учебный протокол № 1",accept=g=="А")
        p["groups"][g]=group
    for i,name in enumerate(NAMES,1):
        code=f"П{i:02}"
        item=project(code,name,"2027-1","2027-05-17T10:00",i==1)
        if i==1:
            item["goal"]="Повторная загрузка 39 строк без дублей"
            item["customer"]="Севен битс"
        p["projects"][code]=item
    if not blank:
        ingest(p,SAMPLE.read_bytes(),"all",True)
        for m in p["members"].values():
            if m["code"]=="С04":
                m["practice"]=dict(start="2027-05-01",end="2027-05-28",mentor="Наставник",basis="Договор 1",by="coord")
                rec.new_work(m,"coord","Проверка повторного импорта","Дважды загружено по 39 строк. Новых при повторе — 0.")
                rec.judge(m,"coord",90,"Повтор не создаёт дубли. Добавить тест пустого кода.","Эксперт","Протокол № 4")
                rec.grade(m,"coord","Зачёт","Преподаватель","Решение № 4")
                p["archives"].append(dict(uni="2",code="С04",term="2026-2",group="Д",role="Тестировщик",
                                          project="У00",title="Тестирование учебного сервиса"))
            else:
                rec.new_work(m,"coord","Первая версия прототипа","Контрольный пример по заданию проекта")
        proj=p["projects"]["П01"]
        rec.supply(proj,"coord","Исходный импорт","Контроль повторов","Возвращено","Заказчик","Замечание № 1 · есть дубли")
        rec.supply(proj,"coord","Импорт с проверкой ключей","39 строк при повторе","Принято","Заказчик","Акт № 2")
    return p


def ensure(state):
    if "center" not in state:
        state["center"]=initial()
    principal=state["center"]["projects"].get("П01")
    if principal and principal["customer"]=="Компания":
        principal["customer"]="Севен битс"
    return state["center"]


def subject(ctx):
    login=ctx["login"]
    return DEMO_SCOPES.get(login,ctx["state"]["users"].get(login,{}).get("scope",""))


def team(p,code):
    return [m for m in p["members"].values() if m["project"]==code]


def public_project(item):
    return {k:item[k] for k in ("code","title","term","customer","level","goal","order","deadline")}


def project_for(p,code,groups):
    obj=p["projects"][code]
    members=team(p,code)
    permitted=all(m["group"] in groups for m in members)
    exposed=public_project(obj)
    exposed.update(writable=permitted,team=[m["uid"] for m in members if m["group"] in groups],
                   deliveries=obj["deliveries"] if permitted else [],schedule=obj["schedule"] if permitted else [
                       dict(v=obj["schedule"][-1]["v"],at=obj["schedule"][-1]["at"],queue=[],actual="",reason="Дата защиты",who="")])
    return exposed


def present(ctx):
    role=ctx["role"]
    must(role in ROLES,"Не назначена роль центра",403)
    p=ensure(ctx["state"])
    scope=subject(ctx)
    if role=="student":
        members=[m for m in p["members"].values() if m["uni"]+":"+m["code"]==scope]
        own=[]
        for m in members:
            obj=p["projects"][m["project"]]
            last=obj["schedule"][-1]
            own.append({**m,"projectInfo":{**public_project(obj),"date":last["at"],"version":last["v"],
                                          "size":len(team(p,m["project"]))}})
        return {"members":own,"archives":[a for a in p["archives"] if a["uni"]+":"+a["code"]==scope]}
    if role=="customer":
        item=p["projects"].get(scope)
        return {"orders":[{**public_project(item),"deliveries":item["deliveries"]}] if item and item["order"] else []}
    groups=allowed_groups(p,scope)
    docs=[{k:v for k,v in d.items() if k!="rows"} for d in reversed(p["docs"]) if d["group"] in groups]
    if role=="chair":
        return {"groups":{k:p["groups"][k] for k in groups},"sheets":{k:rec.sheet(p,k) for k in groups},"docs":docs}
    members=[m for m in p["members"].values() if m["group"] in groups]
    projects={m["project"] for m in members}
    items=[project_for(p,k,groups) for k in p["projects"] if scope=="all" or k in projects]
    return dict(groups={k:p["groups"][k] for k in groups},members=members,projects=items,docs=docs,full=scope=="all",
                archives=p["archives"] if scope=="all" else [],imports=p["imports"] if scope=="all" else [],
                sheets={k:rec.sheet(p,k) for k in groups},metrics=rec.analytics(p,groups),
                measurements=[t for t in p["time"] if t["group"] in groups][-8:])


def validate_scope(p,role,scope):
    if role=="university":
        return any(g["uni"]==scope for g in p["groups"].values())
    if role=="coord":
        return scope=="all" or scope in [g["dept"] for g in p["groups"].values()]
    if role=="student":
        return any(m["uni"]+":"+m["code"]==scope for m in p["members"].values())
    if role=="customer":
        return scope in p["projects"] and p["projects"][scope]["order"]
    if role=="chair":
        return scope in [g["dept"] for g in p["groups"].values()]
    return True


def schedule(state,p,item,actor,action,b):
    members=team(p,item["code"])
    log=item["schedule"]
    current=log[-1]
    must(b.get("revision")==current["v"],"Версия защиты изменилась. Обновите страницу",409)
    if action=="move":
        new=rec.when(b.get("at"))
        reason=field(b,"reason","Причина переноса")
        now=datetime.now(OMSK).strftime("%Y-%m-%dT%H:%M")
        must(not current["actual"] and current["at"]>now and new>now,"Защита уже началась или выбран прошлый слот",409)
        must(new!=current["at"],"Выберите новое время")
        must(members,"Сначала добавьте участников проекта")
        must(len(log)<40,"Достигнут лимит переносов")
        # A team member or the same room cannot host two defences within the same hour.
        student_ids={(m["uni"],m["code"]) for m in members}
        for other in p["projects"].values():
            if other==item: continue
            if any((m["uni"],m["code"]) in student_ids for m in team(p,other["code"])):
                diff=datetime.fromisoformat(other["schedule"][-1]["at"])-datetime.fromisoformat(new)
                must(abs(diff.total_seconds())>=3600,"У участника уже есть защита в этом интервале",409)
        for e in state["events"]:
            if e.get("project")==item["code"] or e["status"]!="published" or not e["time"]: continue
            if e["place"]=="Центр · аудитория 203" and e["start"]==new[:10]:
                diff=datetime.fromisoformat(e["start"]+"T"+e["time"])-datetime.fromisoformat(new)
                must(abs(diff.total_seconds())>=3600,"Аудитория занята. Выберите другой час",409)
        for row in current["queue"]:
            if not row["receipt"]:
                row["status"]="Снято"
        queue=[dict(uid=m["uid"],code=m["code"],group=m["group"],status="В очереди",attempts=0,receipt="",via="",actor="",basis="") for m in members]
        log.append(dict(v=current["v"]+1,at=new,reason=reason,who=actor,queue=queue,actual=""))
        for e in state["events"]:
            if e.get("project")==item["code"]:
                e.update(start=new[:10],end=new[:10],time=new[11:],version=e["version"]+1)
        return f"{item['code']} · защита v{len(log)}. В очереди {len(queue)}"
    if action=="actual":
        must(not current["actual"],"Фактическое начало уже указано",409)
        current["actual"]=rec.when(b.get("actual"))
        return "Фактическое начало сохранено"
    must(current["queue"],"Нет отправок для этой версии")
    if action=="dispatch":
        handled=0
        for row in current["queue"]:
            if row["receipt"] or row["attempts"]>=3: continue
            row["attempts"]+=1
            row["via"]="Учебный канал"
            row["actor"]=actor
            fail=row["code"]=="С07" and (row["attempts"]==1 or b.get("failure") is True)
            if fail:
                row["status"]="Нужен резерв" if row["attempts"]==3 else "Повтор"
            else:
                row.update(receipt=stamp(),status="Принято",basis="Квитанция имитатора")
                handled+=1
        return f"Учебный канал · новых квитанций {handled}"
    row=next((x for x in current["queue"] if x["uid"]==b.get("uid")),None)
    must(row and not row["receipt"] and row["attempts"]>=3,"Резерв доступен после трёх ошибок",409)
    row.update(status="Резерв",receipt=rec.when(b.get("at"))+":00+06:00",actor=actor,
               via=field(b,"via","Канал"),basis=field(b,"basis","Основание"))
    return "Основание резервной связи сохранено"


def execute(ctx,action,b):
    p=ensure(ctx["state"])
    scope,actor=subject(ctx),ctx["login"]
    groups=allowed_groups(p,scope)
    if action in ("group","project"):
        must(scope=="all","Нужны полномочия центра",403)
        code=field(b,"code","Код",18)
        must(re.fullmatch(r"[А-Яа-яЁёA-Za-z0-9._-]+",code),"Используйте буквы, цифры, дефис или точку")
        term=field(b,"term","Семестр",20)
        if action=="group":
            must(code not in p["groups"] and len(p["groups"])<30,"Проверьте код группы")
            dept,uni=field(b,"dept","Кафедра",20),field(b,"uni","Вуз",20)
            must(dept not in ["all","other"],"Укажите код кафедры")
            p["groups"][code]=dict(code=code,dept=dept,uni=uni,term=term,open=False,rules=[])
            return f"Профиль {code} сохранён в черновиках"
        must(code not in p["projects"] and len(p["projects"])<60,"Проверьте код проекта")
        obj=project(code,field(b,"title","Название"),term,rec.when(b.get("at")),b.get("order") is True,
                    field(b,"customer","Заказчик"),field(b,"goal","Задание"))
        obj["deadline"]=rec.when(b.get("deadline"))
        p["projects"][code]=obj
        return f"Паспорт {code} создан"
    if action in ("move","actual","dispatch","reserve","delivery"):
        code=field(b,"project","Проект")
        must(code in p["projects"],"Нет проекта",404)
        roster=team(p,code)
        must(scope=="all" or (roster and all(m["group"] in groups for m in roster)),"Доступ нужен ко всем кафедрам команды",403)
        item=p["projects"][code]
        if action=="delivery":
            src=rec.source(b)
            rec.supply(item,actor,field(b,"title","Поставка"),field(b,"criterion","Критерий"),
                       b.get("result"),src["author"],src["source"])
            return f"{code} · сохранена поставка v{len(item['deliveries'])}"
        return schedule(ctx["state"],p,item,actor,action,b)
    return rec.operate(p,actor,scope,action,b)
