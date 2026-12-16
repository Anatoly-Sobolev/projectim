"""Сквозные операции от приглашения до подтверждённого результата."""
from datetime import datetime
from io import BytesIO
import zipfile
import secrets
import center
import roster
import records
import participation as part
import storage
from roster import must, field, stamp


def organization(s, project):
    if project["code"]=="П01":
        return part.DEMO_INN
    return project.get("inn","")


def accepted(project):
    return bool(project["deliveries"] and project["deliveries"][-1]["result"]=="Принято")


def bonus(s, companies):
    p=center.ensure(s)
    rates=part.bonuses(s)
    for co in companies:
        codes={c["project"] for c in part.cases(s) if c["inn"]==co["inn"] and c["status"]=="approved" and c["project"]}
        closed=sum(accepted(p["projects"][k]) for k in codes if k in p["projects"])
        places=sum(i["inn"]==co["inn"] and i["status"]=="confirmed" for i in p.get("internships",[]))
        extra=closed*rates["closed"] + places*rates["intern"]
        co.update(closed=closed,interns=places,extra=extra,score=round(co["score"]+extra,2))
    companies.sort(key=lambda c:(-c["score"],-c["caseCount"],-c["metrics"]["recent"],c["inn"]))
    for i,c in enumerate(companies,1):
        c["rank"]=i


def person(m):
    return m["uni"]+":"+m["code"]


def details(p,m):
    o=p["projects"][m["project"]]
    code=o["code"]
    tutor=o.get("tutor") or ("Ирина Власова" if code=="П01" else "Куратор центра")
    email=o.get("contact") or ("practice-"+str(list(p["projects"]).index(code)+1)+"@example.org")
    task=o.get("brief") or ("Принять список участников в CSV и XLSX. Сопоставить вуз, код студента и проект. До сохранения показать повторы и строки с ошибками. Передать прототип и краткое описание проверки." if code=="П01" else o["goal"])
    team=[{"code":x["code"],"role":x["role"]} for x in center.team(p,code)]
    final=o["deliveries"][-1] if o["deliveries"] else {}
    return dict(tutor=tutor,contact=email,brief=task,peers=team,criterion=o["goal"],skills=o.get("skills","Python, SQL" if code=="П01" else "Проектная работа"),
        delivery=final.get("result",""),feedback=final.get("source",""),order=o["order"])


def status(p,m):
    item=p["projects"][m["project"]]
    row=records.ready_row(p,m)
    good=not row["reason"] and row["decision"]=="Зачёт" and (not item["order"] or accepted(item))
    if good:
        phase="Завершён"
    elif item["order"] and item["deliveries"] and item["deliveries"][-1]["result"]=="Возвращено":
        phase="На доработке"
    elif row["reason"]:
        phase=row["reason"]
    elif row["decision"]=="Незачёт":
        phase="Незачёт"
    else:
        phase="Нужна приёмка заказчика"
    return dict(complete=good,phase=phase,points=row["score"] if good else 0,
        progress=100 if good else 80 if row["grade"] else 65 if row["review"] else 45 if row["work"] else 10)


def scope_rows(p,scope):
    rows=[]
    for m in p["members"].values():
        g=p["groups"][m["group"]]
        if g["uni"]!=scope:continue
        obj=p["projects"][m["project"]]
        rows.append(dict(uid=m["uid"],student=m["code"],group=g["code"],dept=g["dept"],term=m["term"],
           project=m["project"],title=obj["title"],company=obj["customer"] if obj["order"] else "Учебный проект",
           role=m["role"],deadline=obj["deadline"],defense=obj["schedule"][-1]["at"],
           skills=obj.get("skills","Python, SQL" if obj["code"]=="П01" else "Проектная работа"),**status(p,m)))
    return rows


def university(ctx,p,scope):
    groups=[]
    for g in p["groups"].values():
        if g["uni"]!=scope:continue
        docs=[d for d in p["docs"] if d["group"]==g["code"]]
        latest=docs[-1] if docs else {}
        rule=g["rules"][-1] if g["rules"] else {}
        sheet=records.sheet(p,g["code"])
        groups.append(dict(group=g["code"],dept=g["dept"],term=g["term"],total=sheet["total"],ready=sheet["ready"],
            due=rule.get("due",""),issued=bool(docs),received=bool(latest.get("received")),
            pending=sum(d["group"]==g["code"] and d["sender"]!="chair" and not d.get("resolution") for d in p.get("exchange",[]))))
    return dict(university=dict(code=scope,rows=scope_rows(p,scope),groups=groups))


def outcomes(p,profile,own):
    certs=list(profile["certificates"])
    score=0
    count=0
    for m in own:
        info=details(p,m)
        state=status(p,m)
        m["projectInfo"].update(**info,**state)
        if not state["complete"]:continue
        count+=1
        score+=state["points"]
        grade=m["work"][-1]["grades"][-1]
        cid="case:"+m["uid"]
        certs.insert(0,dict(id=cid,title=m["projectInfo"]["title"],issuer="Единый проектный центр",
            date=grade["at"][:10],included=profile.get("awards",{}).get(cid,True),sample=True,auto=True))
    return {**profile,"certificates":certs,"rating":score,"completed":count,
            "companies":len({m["projectInfo"]["customer"] for m in own if m["projectInfo"]["order"]})}


def present(ctx):
    s=ctx["state"]
    p=center.ensure(s)
    role=ctx["role"]
    scope=center.subject(ctx)
    if role=="university":
        return university(ctx,p,scope)
    data=part.present(ctx)
    if role=="student":
        for c in data.get("cases",[]):
            c.pop("contact",None)
        data["portfolio"]=outcomes(p,data["portfolio"],data["members"])
        data["internships"]=[i for i in p.get("internships",[]) if i["student"]==scope]
    if role=="customer":
        inn=data["inn"]
        if inn:
            orders=[]
            for o in p["projects"].values():
                if organization(s,o)!=inn or not o["order"]:continue
                team=[dict(id=person(m),role=m["role"]) for m in center.team(p,o["code"])]
                orders.append(dict(**center.public_project(o),deliveries=o["deliveries"],roster=team))
            data["orders"]=orders
        data["internships"]=[i for i in p.get("internships",[]) if i["inn"]==inn]
    if role=="chair":
        data["reviews"]={}
        for uid,m in p["members"].items():
            if m["group"] not in data["groups"]:continue
            w=m["work"][-1] if m["work"] else None
            obj=p["projects"][m["project"]]
            data["reviews"][uid]=dict(title=obj["title"],company=obj["customer"] if obj["order"] else "Учебный проект",
                work=w,phase=status(p,m)["phase"],deadline=obj["deadline"],defense=obj["schedule"][-1]["at"])
    if role=="coord" and data["full"]:
        for case in data["cases"]:
            case["replies"]=[{**r,"groups":sorted({m["group"] for m in p["members"].values() if person(m)==r["student"]})} for r in case["replies"]]
        data["internships"]=p.get("internships",[])
    return data


def enrol(ctx,b,p):
    must(ctx["role"]=="coord" and center.subject(ctx)=="all","Требуется координатор центра",403)
    case=next((c for c in part.cases(ctx["state"]) if c["id"]==b.get("id")),None)
    must(case and case["status"]=="approved","Кейс недоступен")
    reply=next((r for r in case["replies"] if r["student"]==b.get("student")),None)
    must(reply and reply["status"]=="invited","Приглашение уже обработано или отсутствует",409)
    source=next((m for m in p["members"].values() if person(m)==reply["student"] and m["group"]==b.get("group")),None)
    must(source and p["groups"][source["group"]]["open"],"Выберите группу из назначений студента")
    co=ctx["registry"]["companies"].get(case["inn"])
    must(co,"Компания выбыла из реестра")
    code=case["project"] or ("К"+str(case["id"]).zfill(3))
    if not case["project"]:
        must(code not in p["projects"] and len(p["projects"])<60,"Проверьте код или число проектов")
        deadline=records.when(b.get("deadline"))
        defense=records.when(b.get("defense"))
        must(stamp()[:16]<deadline<defense,"Срок работы должен быть в будущем и раньше защиты")
        obj=center.project(code,case["title"],source["term"],defense,True,co["short"],case["goal"])
        obj.update(inn=case["inn"],tutor=field(b,"tutor","Куратор",100),contact=field(b,"contact","Контакт",150),
                   brief=field(b,"brief","Техническое задание",1200),deadline=deadline,skills=case["skills"])
        p["projects"][code]=obj
        case["project"]=code
    obj=p["projects"][code]
    must(len(obj["schedule"])==1 and not obj["deliveries"] and obj["term"]==source["term"],"Состав команды уже зафиксирован или семестры не совпадают")
    for x in p["members"].values():
        if person(x)==reply["student"]:
            at=p["projects"][x["project"]]["schedule"][-1]["at"]
            must(abs((datetime.fromisoformat(at)-datetime.fromisoformat(obj["schedule"][-1]["at"])).total_seconds())>=3600,"У студента уже есть защита в этот час")
    entry=roster.add_member([source["uni"],source["code"],source["group"],source["term"],code,
                      field(b,"role","Роль",80),obj["tutor"],"Приглашение по кейсу № "+str(case["id"])])
    must(entry["uid"] not in p["members"] and len(p["members"])<1000,"Зачисление невозможно")
    p["members"][entry["uid"]]=entry
    reply["status"]="enrolled"
    return f"Студент зачислен в {code}. Проект доступен в кабинете"


def operate(ctx,action,b):
    s,role,scope=ctx["state"],ctx["role"],center.subject(ctx)
    p=center.ensure(s)
    if action=="enrol":
        return enrol(ctx,b,p)
    if action=="acceptance":
        must(role=="customer","Только заказчик принимает результат",403)
        obj=p["projects"].get(field(b,"project","Проект"))
        must(obj and obj["order"] and (obj["code"]==scope or (part.company_id(ctx) and organization(s,obj)==part.company_id(ctx))),"Нет доступа к проекту",403)
        d=obj["deliveries"][-1] if obj["deliveries"] else None
        must(d and d["v"]==b.get("revision") and d["result"]=="На проверке","Эта версия уже рассмотрена",409)
        result="Принято" if b.get("approve") is True else "Возвращено"
        records.supply(obj,ctx["login"],d["title"],d["criterion"],result,obj["customer"],field(b,"reason","Комментарий",240))
        if "file" in d: obj["deliveries"][-1]["file"]=d["file"]
        return "Решение сохранено · "+result
    if action=="evaluate":
        must(role=="chair","Решение доступно кафедре",403)
        m=p["members"].get(field(b,"uid","Участник"))
        must(m and m["group"] in roster.allowed_groups(p,scope),"Группа недоступна",403)
        must(m["work"] and m["work"][-1]["v"]==b.get("revision"),"Проверьте версию работы",409)
        actor=ctx["login"]
        records.judge(m,actor,b.get("score"),field(b,"comment","Отзыв",500),"Кафедра "+scope,"Проверка работы")
        records.grade(m,actor,b.get("decision"),"Преподаватель "+actor,"Решение кафедры")
        return "Отзыв и решение сохранены"
    if action=="award":
        must(role=="student","Доступ только студенту",403)
        uid=field(b,"id","Номер")
        m=p["members"].get(uid[5:])
        must(uid.startswith("case:") and m and person(m)==scope and status(p,m)["complete"],"Нет этого достижения",403)
        part.student_data(p,scope).setdefault("awards",{})[uid]=b.get("included") is True
        return "Портфолио обновлено"
    if action=="offer":
        must(role=="customer","Только компания предлагает стажировку",403)
        inn=part.company_id(ctx)
        obj=p["projects"].get(field(b,"project","Проект"))
        student=field(b,"student","Студент")
        must(inn and obj and organization(s,obj)==inn and any(person(m)==student for m in center.team(p,obj["code"])),"Нет участника проекта",403)
        offers=p.setdefault("internships",[])
        must(not any(i["student"]==student and i["inn"]==inn for i in offers),"Предложение этому студенту уже существует",409)
        offers.append(dict(id=secrets.token_hex(8),inn=inn,company=obj["customer"],student=student,project=obj["code"],
                      terms=field(b,"terms","Условия и контакт",400),status="offered"))
        return "Предложение отправлено студенту"
    if action=="intern":
        offer=next((x for x in p.get("internships",[]) if x["id"]==b.get("id")),None)
        must(offer,"Нет предложения",404)
        if role=="student":
            must(offer["student"]==scope and offer["status"]=="offered","Предложение недоступно",403)
            offer["status"]="accepted" if b.get("yes") is True else "declined"
            return "Ответ сохранён"
        must(role=="coord" and scope=="all" and offer["status"]=="accepted","Подтвердить может координатор после согласия студента",403)
        offer.update(status="confirmed",basis=field(b,"basis","Основание",160))
        return f"Стажировка подтверждена · +{part.bonuses(s)['intern']}"
    if action=="resolve":
        doc=next((d for d in part.visible_files(ctx) if d["id"]==b.get("id")),None)
        must(role=="chair" and doc and doc["sender"]!="chair","Нет доступа",403)
        must(not doc.get("resolution"),"Решение уже сохранено",409)
        doc["received"]=doc.get("received") or stamp()
        doc["resolution"]="Принято" if b.get("approve") is True else "На доработку"
        doc["comment"]=field(b,"comment","Комментарий",300,doc["resolution"]=="На доработку")
        return "Решение передано отправителю"
    if action=="propose":
        msg=part.update(ctx,action,b)
        part.cases(s)[-1].update(contact=field(b,"contact","Контакт",150,False),tutor=field(b,"tutor","Куратор",100,False))
        return msg
    return part.update(ctx,action,b)


def upload(ctx,kind,b,files):
    if kind!="exchange":
        msg=part.upload(ctx,kind,b,files[0] if files else None)
        if kind=="submission" and b.get("share") is True:
            p=center.ensure(ctx["state"])
            m=p["members"][b["uid"]]
            w=m["work"][-1]
            obj=p["projects"][m["project"]]
            must(obj["order"],"Нет заказчика")
            records.supply(obj,ctx["login"],w["title"],w["proof"],"На проверке","Команда","Результат проекта")
            if "file" in w:obj["deliveries"][-1]["file"]=w["file"]
            msg="Работа направлена кафедре, результат передан компании"
        return msg
    must(0<len(files)<=10,"Выберите от одного до десяти документов")
    p=center.ensure(ctx["state"])
    old=None
    if b.get("previous"):
        old=next((d for d in part.visible_files(ctx) if d["id"]==b["previous"]),None)
        must(old and old["sender"]==ctx["role"] and len(files)==1 and not old.get("next"),"Нужна актуальная версия документа",409)
        b.update(group=old["group"],student=old["student"],title=old["title"])
    due=field(b,"due","Срок",10,False)
    if due:records.when(due+"T00:00")
    for f in files:
        part.upload(ctx,kind,b,f)
        d=p["exchange"][-1]
        d.update(due=due,v=1,thread=d["id"])
        if old:
            d.update(thread=old.get("thread",old["id"]),v=old.get("v",1)+1)
            old["next"]=d["id"]
    return "Документов отправлено · "+str(len(files))


def bundle(ctx,group):
    must(ctx["role"] in ("coord","chair","student"),"Нет доступа",403)
    files=[d for d in part.visible_files(ctx) if d["group"]==group and not d.get("next")]
    must(files,"Нет доступных файлов",404)
    out=BytesIO()
    with zipfile.ZipFile(out,"w",zipfile.ZIP_DEFLATED) as z:
        for i,d in enumerate(files,1):
            meta=d["file"]
            z.writestr(f"{i:03}_v{d.get('v',1)}_"+meta["name"],storage.read(ctx,meta))
    return out.getvalue()
