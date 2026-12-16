"""Кейсы омских компаний, личные подборки и обмен документами по группе."""
from datetime import date
import secrets

import center
import records
import storage
from registry import today, normalize
from roster import allowed_groups, field, must, stamp

DEFAULT_BONUSES = {"case": 5, "closed": 15, "intern": 20}


def bonuses(s):
    return s.get("bonuses", DEFAULT_BONUSES)
DEMO_INN = "5501246942"
SAMPLES = [
    (DEMO_INN, "Сервис импорта", "Найти повторы при загрузке списка участников и показать спорные строки.", "Python, SQL"),
    (DEMO_INN, "Карта доступных маршрутов", "Собрать прототип карты Омска с маршрутами без ступеней для маломобильных горожан.", "Карты, UX"),
    ("5505200064", "Афиша студенческих событий", "Собрать в одном календаре мастер-классы и встречи в вузах Омска.", "React, дизайн"),
    ("5505200064", "Умная остановка", "Сравнить время ожидания транспорта на остановках по открытым данным.", "Аналитика, Python"),
    ("5505200064", "Аудиогид по Любинскому проспекту", "Разработать маршрут с короткими аудиоисториями об архитектуре города.", "Мобильная разработка"),
    ("5503012410", "Электронная очередь", "Предложить прототип записи в учебную лабораторию.", "Веб-разработка"),
    ("5501093076", "Прогноз расхода воды", "Построить прогноз на синтетических показаниях приборов учёта.", "Аналитика"),
    ("5503204458", "Обмен учебниками", "Сделать каталог для поиска и обмена книгами между студентами.", "UX, разработка"),
    ("5507083860", "Поиск стажировок", "Сопоставить требования вакансий и навыки студентов.", "Анализ данных"),
]


def cases(s):
    if "cases" not in s:
        s["cases"] = [dict(id=i, inn=inn, title=title, goal=goal, skills=skills, status="approved",
                           reason="", replies=[], project="П01" if i == 1 else "")
                      for i,(inn,title,goal,skills) in enumerate(SAMPLES,1)]
    return s["cases"]


def add_points(companies, s):
    published = {}
    for c in cases(s):
        if c["status"] == "approved":
            published.setdefault(c["inn"], []).append(c["title"])
    for company in companies:
        titles = published.get(company["inn"], [])
        bonus = len(titles) * bonuses(s)["case"]
        company.update(caseTitles=titles, caseCount=len(titles), casePoints=bonus, activity=company["score"],
                       score=round(company["score"] + bonus, 2))
    companies.sort(key=lambda c:(-c["score"], -c["caseCount"], -c["metrics"]["recent"], c["inn"]))
    for pos,c in enumerate(companies,1):
        c["rank"] = pos


def company_id(ctx):
    scope = center.subject(ctx)
    if scope == "П01":
        return DEMO_INN
    if scope.startswith("inn:"):
        return scope[4:]
    project = center.ensure(ctx["state"])["projects"].get(scope, {})
    return project.get("inn", "")


def student_data(p, scope):
    profiles = p.setdefault("profiles", {})
    if scope not in profiles:
        certs = []
        if scope == "2:С04" and any(a["code"]=="С04" and a["uni"]=="2" for a in p["archives"]):
            certs = [dict(id="EPC-21-04",title="Тестирование учебного сервиса",issuer="Единый проектный центр",
                          date="2026-12-10", included=True, sample=True),
                     dict(id="EPC-21-02",title="Основы командной разработки",issuer="Школа проектной практики",
                          date="2026-10-28",included=True,sample=True)]
        profiles[scope] = dict(name="", about="", skills="", entries={}, certificates=certs)
    return profiles[scope]


def visible_files(ctx):
    p = center.ensure(ctx["state"])
    role, scope = ctx["role"], center.subject(ctx)
    if role == "student":
        groups = {m["group"] for m in p["members"].values() if m["uni"]+":"+m["code"] == scope}
    else:
        groups = set(allowed_groups(p,scope))
    for doc in reversed(p.get("exchange", [])):
        if doc["group"] not in groups:
            continue
        if role=="chair" or (role=="coord" and not doc["student"]) or (role=="student" and doc["student"]==scope):
            yield doc


def present(ctx):
    result = center.present(ctx)
    p = ctx["state"]["center"]
    role, scope = ctx["role"], center.subject(ctx)
    if role in ("student","chair","coord"):
        result["exchange"] = list(visible_files(ctx))
    if role=="student":
        result["portfolio"] = student_data(p,scope)
    if role=="customer":
        result["inn"] = company_id(ctx)
    if role in ("student","customer") or (role=="coord" and scope=="all"):
        items = []
        for c in reversed(cases(ctx["state"])):
            if role=="customer" and c["inn"]!=result["inn"]:
                continue
            if role=="student" and (c["status"]!="approved" or (c["project"] and not any(r["student"]==scope for r in c["replies"])) or c["inn"] not in ctx["registry"]["companies"]):
                continue
            replies = [r for r in c["replies"] if role!="student" or r["student"]==scope]
            items.append({**c,"replies":replies})
        result["cases"] = items
    return result


def update(ctx,action,b):
    s, role, scope = ctx["state"], ctx["role"], center.subject(ctx)
    p = center.ensure(s)
    if action=="portfolio":
        must(role=="student","Портфолио доступно студенту",403)
        profile = student_data(p,scope)
        for k,title,n in [("name","Имя",90),("about","О себе",600),("skills","Навыки",200)]:
            profile[k] = field(b,k,title,n,False)
        return "Портфолио сохранено"
    if action=="entry":
        must(role=="student","Портфолио доступно студенту",403)
        profile = student_data(p,scope)
        key = field(b,"key","Проект")
        included = b.get("included") is True
        if key.startswith("cert:"):
            cert = next((c for c in profile["certificates"] if c["id"]==key[5:]),None)
            must(cert,"Сертификат не найден",404)
            cert["included"] = included
        else:
            own = center.present(ctx)
            valid = {m["uid"] for m in own["members"]} | {"archive:"+a["term"]+":"+a["project"] for a in own["archives"]}
            must(key in valid,"Нет доступа к проекту",403)
            profile["entries"][key] = dict(included=included, text=field(b,"text","Личный вклад",600,False))
        return "Добавлено в портфолио" if included else "Убрано из портфолио"
    if action=="received":
        doc = next((d for d in visible_files(ctx) if d["id"]==b.get("id")),None)
        must(doc and doc["sender"]!=role,"Документ недоступен",403)
        must(not doc.get("received"),"Получение уже подтверждено",409)
        doc["received"] = stamp()
        return "Получение подтверждено"
    if action=="propose":
        must(role=="customer","Только компания предлагает кейсы",403)
        inn = company_id(ctx)
        must(inn in ctx["registry"]["companies"],"Нужна привязка к действующей компании")
        title = field(b,"title","Название",120)
        must(len(normalize(title))>=3,"Укажите понятное название")
        items = cases(s)
        must(len(items)<300,"Достигнут лимит кейсов")
        must(not any(c["inn"]==inn and c["status"]!="returned" and normalize(c["title"])==normalize(title) for c in items),
             "Такой кейс уже предложен",409)
        items.append(dict(id=len(items)+1,inn=inn,title=title,goal=field(b,"goal","Задача",700),
                          skills=field(b,"skills","Навыки",150),status="pending",reason="",replies=[],project=""))
        return "Кейс отправлен координатору"
    item = next((c for c in cases(s) if c["id"]==b.get("id")),None)
    must(item,"Кейс не найден",404)
    if action=="decide":
        must(role=="coord" and scope=="all","Нужны полномочия центра",403)
        must(item["status"]=="pending","Кейс уже рассмотрен",409)
        if b.get("approve") is True:
            must(item["inn"] in ctx["registry"]["companies"],"Компания отсутствует в реестре")
            item["status"]="approved"
            return f"Кейс опубликован. Компания получает +{bonuses(s)['case']}"
        item.update(status="returned",reason=field(b,"reason","Комментарий",400))
        return "Кейс возвращён компании"
    must(item["status"]=="approved" and (not item["project"] or action=="invite") and item["inn"] in ctx["registry"]["companies"],"Набор закрыт")
    if action=="apply":
        must(role=="student" and center.present(ctx)["members"],"Отклик доступен студенту",403)
        must(not any(r["student"]==scope for r in item["replies"]),"Отклик уже отправлен",409)
        item["replies"].append(dict(student=scope, note=field(b,"note","Отклик",400),status="pending"))
        return "Отклик получен компанией"
    if action=="invite":
        must(role=="customer" and item["inn"]==company_id(ctx),"Нет доступа к отклику",403)
        reply = next((r for r in item["replies"] if r["student"]==b.get("student")),None)
        must(reply and reply["status"]=="pending","Отклик уже обработан или отсутствует",409)
        reply["status"]="invited" if b.get("accept") is True else "declined"
        return "Решение доступно студенту"
    must(False,"Неизвестная операция",404)


def upload(ctx,kind,b,upload_file):
    p = center.ensure(ctx["state"])
    role, scope = ctx["role"], center.subject(ctx)
    title = field(b,"title","Название",140)
    def store():
        must(upload_file is not None,"Прикрепите файл")
        return storage.store(ctx,upload_file.file.read(5*1024*1024+1),upload_file.filename or "")
    if kind=="certificate":
        must(role=="student","Сертификат доступен студенту",403)
        profile = student_data(p,scope)
        issued = field(b,"date","Дата выдачи",10)
        try:
            d = date.fromisoformat(issued)
        except ValueError:
            must(False,"Проверьте дату выдачи")
        must(d<=today(),"Дата выдачи в будущем")
        issuer = field(b,"issuer","Организация",130)
        must(len(profile["certificates"])<60,"Достигнут лимит сертификатов")
        must(upload_file and (upload_file.filename or "").lower().endswith(".pdf"),"Выберите сертификат PDF")
        meta = store()
        must(not any(c.get("file",{}).get("sha")==meta["sha"] for c in profile["certificates"]),"Этот сертификат уже загружен",409)
        profile["certificates"].insert(0,dict(id=meta["id"],title=title,issuer=issuer,date=d.isoformat(),
                                             included=True,sample=False,file=meta))
        return "Сертификат добавлен в портфолио"
    if kind=="submission":
        must(role=="student","Версию отправляет студент",403)
        m = p["members"].get(field(b,"uid","Участие"))
        must(m and m["uni"]+":"+m["code"]==scope,"Нет доступа к работе",403)
        must(stamp()[:16]<=p["projects"][m["project"]]["deadline"],"Срок сдачи прошёл. Обратитесь к координатору")
        work = records.new_work(m,ctx["login"],title,field(b,"proof","Результат",500))
        if upload_file:
            work["file"]=store()
        return "Работа передана координатору на проверку"
    must(kind=="exchange" and role in ("chair","coord","student"),"Обмен недоступен",403)
    group = field(b,"group","Группа")
    student = scope if role=="student" else field(b,"student","Получатель",80,False)
    if role!="student":
        must(group in allowed_groups(p,scope),"Группа недоступна",403)
    if student:
        must(role!="coord" and any(m["group"]==group and m["uni"]+":"+m["code"]==student for m in p["members"].values()),
             "Получатель вне группы",403)
    docs = p.setdefault("exchange",[])
    must(len(docs)<160,"Достигнут лимит документов")
    meta = store()
    docs.append(dict(id=meta["id"],group=group,student=student,sender=role,at=stamp(),received="",title=title,file=meta))
    return "Документ отправлен"
