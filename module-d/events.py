"""Единая проверка ручной формы и импорта партнёра."""
import csv
import re
from datetime import date, datetime
from registry import table, column, normalize

FIELDS = {
    "planNo": ("пп","номерплана","номер","planno"),
    "planMonth": ("месяцплана","planmonth"),
    "planPeriod": ("предполагаемыесрокиреализации","planperiod"),
    "title": ("наименованиемероприятия","наименование","название","title"),
    "start": ("начало","датаначала","сроки","предполагаемыесроки","start"),
    "end": ("окончание","датаокончания","конец","end"),
    "time": ("время","time"),
    "audience": ("участники","аудитория","целеваяаудитория","audience"),
    "description": ("краткоеописание","описание","description"),
    "organizer": ("ответственные","организатор","ответственный","организация","organizer"),
    "inn": ("инн","inn"), "kind": ("формат","тип","kind"), "place": ("место","площадка","place")
}


def date_value(value):
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError("Проверьте дату. Используйте ДД.ММ.ГГГГ или ГГГГ-ММ-ДД")


def validate(data, companies):
    if not isinstance(data, dict):
        raise ValueError("Ожидается карточка мероприятия")
    obj = {}
    for k in FIELDS:
        value = data.get(k, "")
        if k == "audience" and isinstance(value, list):
            value = ", ".join(map(str, value))
        if not isinstance(value, str) or len(value) > (1800 if k=="description" else 350):
            raise ValueError(f"Проверьте поле «{FIELDS[k][0]}»")
        obj[k] = " ".join(value.split())
    if obj["planNo"]:
        obj["planNo"] = obj["planNo"].removesuffix(".")
        if not re.fullmatch(r"[1-9][0-9]{0,8}", obj["planNo"]):
            raise ValueError("№ п/п должен быть положительным целым числом")
    obj["start"] = date_value(obj["start"])
    obj["end"] = date_value(obj["end"] or obj["start"])
    if obj["start"] > obj["end"]:
        raise ValueError("Окончание не может быть раньше начала")
    if obj["time"] and not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", obj["time"]):
        raise ValueError("Время укажите в формате ЧЧ:ММ")
    obj["kind"] = obj["kind"] or "Встреча"
    obj["audience"] = list(dict.fromkeys(x.strip() for x in re.split("[,;|]", obj["audience"]) if x.strip()))
    if obj["inn"]:
        if obj["inn"] not in companies:
            raise ValueError("ИНН отсутствует в действующем омском реестре")
        obj["organizer"] = companies[obj["inn"]]["short"]
    elif obj["organizer"]:
        variants = [c["inn"] for c in companies.values()
                    if normalize(obj["organizer"]) in (normalize(c["short"]), normalize(c["name"]))]
        if len(variants) == 1:
            obj["inn"] = variants[0]
    for key, name in {"title":"Название","audience":"Участники","description":"Описание","organizer":"Ответственные"}.items():
        if not obj[key]:
            raise ValueError(f"Заполните поле «{name}»")
    return obj


def identity(e):
    return (e["title"].casefold(),e["start"],e["time"],e["inn"] or e["organizer"].casefold())


def parse_events(raw, companies, existing):
    headers, rows, offset = table(raw)
    cols = {key: column(headers,*variants,prefix=True,optional=key in {"inn","end","time","kind","place","planNo","planMonth","planPeriod"})
            for key,variants in FIELDS.items()}
    keys = {identity(e) for e in existing if e["status"] != "rejected"}
    valid, errors, repeats = [], [], 0
    for row in rows:
        if not any(row):
            continue
        if len(valid)+len(errors)+repeats >= 300:
            raise ValueError("Разделите список на файлы до 300 строк")
        try:
            obj = {k: row[i].strip() for k,i in cols.items() if i is not None and i < len(row)}
            if not obj.get("end"):
                dates = re.split(r"\s+[–—-]\s+|\s*[–—]\s*",obj.get("start",""),maxsplit=1)
                if len(dates)==2:
                    obj["start"],obj["end"]=dates
            checked = validate(obj, companies)
            key = identity(checked)
            if key in keys:
                repeats += 1
            else:
                keys.add(key)
                valid.append(checked)
        except ValueError as exc:
            errors.append(f"Строка {rows.line_num+offset} · {exc}")
    if not valid and not errors and not repeats:
        raise ValueError("Нет строк для загрузки")
    return valid, errors, repeats
