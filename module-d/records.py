"""Версии вклада и поставки, проверка и неизменяемые снимки ведомостей."""
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from roster import must, field, stamp, xlsx, allowed_groups

def revision(items,who,**data):
    must(len(items)<80,"Предел версий учебного объекта")
    entry=dict(v=len(items)+1,at=stamp(),by=who,**data)
    items.append(entry)
    return entry


def when(text):
    try:
        dt=datetime.strptime(text,"%Y-%m-%dT%H:%M")
        return dt.isoformat(timespec="minutes")
    except (ValueError,TypeError):
        must(False,"Укажите день и время по Омску")


def source(body):
    return {"author":field(body,"author","Автор решения",90),"source":field(body,"source","Основание",240)}


def new_work(m,actor,title,proof):
    return revision(m["work"],actor,title=title,proof=proof,reviews=[],grades=[])


def judge(m,actor,points,comment,author,basis):
    must(type(points)==int and 0<=points<=100,"Баллы должны быть целыми от 0 до 100")
    must(m["work"],"Добавьте версию работы")
    w=m["work"][-1]
    revision(w["reviews"],actor,score=points,comment=comment,author=author,source=basis)
    for req in m["requests"]:
        if req["work"]==w["v"]:
            req["done"]=True


def grade(m,actor,decision,author,basis):
    must(decision in ("Зачёт","Незачёт"),"Выберите решение преподавателя")
    must(m["work"] and m["work"][-1]["reviews"],"Сначала внесите отзыв эксперта")
    w=m["work"][-1]
    revision(w["grades"],actor,review=w["reviews"][-1]["v"],decision=decision,author=author,source=basis)


def supply(project,actor,title,criterion,result,author,basis):
    must(result in ("Принято","Возвращено","На проверке"),"Выберите ответ заказчика")
    revision(project["deliveries"],actor,title=title,criterion=criterion,result=result,author=author,source=basis)


def ready_row(p,m):
    project=p["projects"][m["project"]]
    rule=p["groups"][m["group"]]
    w=m["work"][-1] if m["work"] else {}
    review=w["reviews"][-1] if w.get("reviews") else {}
    decision=w["grades"][-1] if w.get("grades") else {}
    delivery=project["deliveries"][-1] if project["deliveries"] else {}
    reason=""
    if not rule["open"] or not rule["rules"]:
        reason="Нет согласованных правил"
    elif not w:
        reason="Нет работы"
    elif review.get("score") is None:
        reason="Нужен отзыв эксперта"
    elif not decision or decision["review"]!=review["v"]:
        reason="Нужно решение преподавателя"
    elif rule["rules"][-1]["accept"] and delivery.get("result")!="Принято":
        reason="Нужна приёмка заказчика"
    return dict(uid=m["uid"],uni=m["uni"],code=m["code"],project=m["project"],group=m["group"],term=m["term"],
                work=w.get("v"),review=review.get("v"),grade=decision.get("v"),delivery=delivery.get("v"),
                score=review.get("score"),decision=decision.get("decision",""),reason=reason)


def rows(p,group):
    return sorted([ready_row(p,m) for m in p["members"].values() if m["group"]==group],key=lambda x:(x["code"],x["project"]))


def checksum(p,group):
    material=[p["groups"][group]["rules"],rows(p,group)]
    return hashlib.sha256(json.dumps(material,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def sheet(p,group):
    entries=rows(p,group)
    draft=p["drafts"].get(group)
    return dict(total=len(entries),ready=sum(not r["reason"] for r in entries),rows=entries,
                verified=bool(draft and checksum(p,group)==draft["hash"]),draft=draft)


def sheet_file(doc):
    head=["Вуз","Студент","Группа","Семестр","Проект","Работа","Отзыв","Балл","Решение","Редакция оценки","Поставка","Редакция правил","Комплект"]
    values=[[x[k] for k in ("uni","code","group","term","project","work","review","score","decision","grade","delivery")]+[doc["rule"]["v"],doc["id"]] for x in doc["rows"]]
    return xlsx("Лист "+doc["group"],head,values)


def complete_sample(p,group,actor):
    # Отдельная команда имитирует уже имеющиеся протоколы. Ручные решения сохраняются.
    count=0
    for m in p["members"].values():
        if m["group"]!=group or not ready_row(p,m)["reason"]:
            continue
        if not m["work"]:
            new_work(m,actor,"Учебный результат","Контрольный пример")
        w=m["work"][-1]
        if not w["reviews"]:
            judge(m,actor,75+count%25,"Выполнено по критерию","Эксперт","Учебный протокол № 21")
        if not w["grades"] or w["grades"][-1]["review"]!=w["reviews"][-1]["v"]:
            grade(m,actor,"Зачёт" if w["reviews"][-1]["score"]>=60 else "Незачёт","Преподаватель","Учебная ведомость")
        project=p["projects"][m["project"]]
        if not project["deliveries"]:
            supply(project,actor,"Контрольная поставка","Выполнен тест","Принято","Компания","Учебный акт")
        count+=1
    return count


def analytics(p,groups):
    logs=[l for l in p["time"] if l["group"] in groups]
    entries=sum(t["n"] for t in logs)
    active=sum(t["active"] for t in logs)
    waiting=sum(t["wait"] for t in logs)
    docs=[d for d in p["docs"] if d["group"] in groups]
    timely=sum(bool(d["received"] and d["received"]<=d["rule"]["due"]) for d in docs)
    return dict(entries=entries,active=active,waiting=waiting,per100=round(100*active/entries,1) if entries else None,
                issued=len(docs),timely=timely,onTime=round(100*timely/len(docs),1) if docs else None)


def operate(p,actor,scope,action,b):
    groups=allowed_groups(p,scope)
    if action in ("work","review","grade","request","practice"):
        m=p["members"].get(field(b,"uid","Участие"))
        must(m and m["group"] in groups,"Нет доступа к участию",403)
        if action=="work":
            new_work(m,actor,field(b,"title","Вклад"),field(b,"proof","Контрольный пример",500))
            msg="Новая версия работы"
        elif action=="practice":
            start,end=field(b,"start","Начало"),field(b,"end","Окончание")
            when(start+"T00:00"); when(end+"T00:00")
            must(start<=end,"Проверьте сроки практики")
            m["practice"]=dict(start=start,end=end,mentor=field(b,"mentor","Руководитель"),basis=field(b,"basis","Основание"),by=actor)
            msg="Практика сохранена"
        elif action=="review":
            src=source(b)
            judge(m,actor,b.get("score"),field(b,"comment","Отзыв",500),src["author"],src["source"])
            msg="Отзыв сохранён"
        elif action=="grade":
            src=source(b)
            grade(m,actor,b.get("decision"),src["author"],src["source"])
            msg="Решение преподавателя сохранено"
        else:
            must(m["work"],"Нет работы для отзыва")
            v=m["work"][-1]["v"]
            must(not any(r["work"]==v and not r["done"] for r in m["requests"]),"Запрос уже зарегистрирован",409)
            revision(m["requests"],actor,work=v,done=False,expert=field(b,"expert","Эксперт"),due=when(b.get("due")))
            msg="Запрос зарегистрирован в журнале центра"
        return f"{m['code']} · {msg}"
    group=field(b,"group","Группа")
    must(group in groups,"Группа вне области доступа",403)
    g=p["groups"][group]
    if action=="rules":
        revision(g["rules"],actor,form=field(b,"form","Форма"),due=when(b.get("due")),contact=field(b,"contact","Контакт"),
                 basis=field(b,"basis","Основание"),accept=b.get("accept") is True)
        g["open"]=True
        return f"Группа {group} открыта · правила v{len(g['rules'])}"
    if action=="time":
        vals=[b.get(k) for k in ["n","active","wait"]]
        must(all(type(v)==int and 0<=v<=100000 for v in vals) and vals[0]>0,"Проверьте число строк и минуты")
        must(len(p["time"])<200,"Достигнут предел учебных замеров")
        p["time"].append(dict(group=group,n=vals[0],active=vals[1],wait=vals[2],by=actor,at=stamp()))
        return "Замер сохранён"
    must(g["open"] and g["rules"],"Уточните форму, срок, контакт и основание для запуска потока")
    if action=="complete":
        must(scope=="all","Образец доступен координатору всего центра",403)
        n=complete_sample(p,group,actor)
        return f"Добавлены учебные решения для {n} участий"
    if action=="receive":
        doc=next((d for d in p["docs"] if d["id"]==b.get("id") and d["group"]==group),None)
        must(doc and not doc["received"],"Нет ожидающей передачи",409)
        t=when(b.get("received"))
        must(t>=doc["sent"],"Получение раньше передачи")
        doc.update(received=t,receivedBy=actor,receipt=field(b,"receipt","Квитанция"))
        return f"Получение комплекта № {doc['id']} зафиксировано"
    summary=sheet(p,group)
    if action=="verify":
        must(summary["total"]>0,"В группе нет участников")
        p["drafts"][group]={"hash":checksum(p,group),"at":stamp(),"by":actor}
        return f"Сверка группы {group} · готово {summary['ready']} из {summary['total']}"
    if action=="issue":
        must(summary["total"] and summary["ready"]==summary["total"],"Нужны решения по всем строкам",409)
        must(summary["verified"],"Состав или версии изменились. Повторите сверку",409)
        must(len(p["docs"])<40,"Достигнут предел учебных ведомостей")
        digest=checksum(p,group)
        must(not any(d["hash"]==digest for d in p["docs"]),"Комплект этой редакции уже передан",409)
        doc=dict(id=len(p["docs"])+1,group=group,rule=deepcopy(g["rules"][-1]),rows=summary["rows"],hash=digest,
                 sent=when(b.get("sent")),by=actor,source=field(b,"source","Основание передачи"),received="",receipt="")
        p["docs"].append(doc)
        p["drafts"].pop(group,None)
        return f"Ведомость № {doc['id']} готова. Передача зарегистрирована"
    must(False,"Неизвестная операция",404)
