"""Импорт реестра, плановый пересмотр локального источника и рейтинг."""
import csv
import hashlib
import io
import re
import threading
from tempfile import NamedTemporaryFile
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

OMSK = timezone(timedelta(hours=6))
ROOT = Path(__file__).resolve().parent
DEFAULT_SOURCE = ROOT / "examples/registry.csv"
DEFAULT_WEIGHTS = dict(events=15, recent=25, days=10, recentDays=20, groups=15, formats=10, months=5)


def today():
    return datetime.now(OMSK).date()


def normalize(value):
    return re.sub(r"[^a-zа-я0-9]+", "", value.lower().replace("ё", "е"))


def table(raw):
    """Первые служебные строки и разделители в полях не меняют нумерацию."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1251")
    if "\0" in text:
        raise ValueError("Нужен текстовый CSV в UTF-8 или Windows-1251")
    for n, line in enumerate(text.splitlines()[:20]):
        delim = max(";\t,|", key=line.count)
        if line.count(delim) >= 2:
            stream = io.StringIO(text, newline="")
            for _ in range(n):
                stream.readline()
            reader = csv.reader(stream, delimiter=delim, strict=True)
            return [normalize(s) for s in next(reader)], reader, n
    raise ValueError("Проверьте разделитель и заголовки CSV")


def column(headers, *names, optional=False, prefix=False):
    for name in names:
        if name in headers:
            return headers.index(name)
    if prefix:
        for name in names:
            for i, header in enumerate(headers):
                if header.startswith(name):
                    return i
    if not optional:
        raise ValueError(f"В таблице нет поля «{names[0]}»")


def short_name(label):
    label = re.sub(r"^общество с ограниченной ответственностью\s*|^ООО\s*|^акционерное общество\s*|^АО\s+", "", label, flags=re.I)
    label = label.strip()
    if len(label)>1 and (label[0],label[-1]) in (('«','»'),('“','”'),('"','"')):
        label = label[1:-1].strip()
    return label.capitalize() if label.isupper() and len(label) > 5 else label


def parse_registry(raw):
    headers, rows, offset = table(raw)
    inn = column(headers, "инн", "inn", "идентификационныйномерналогоплательщика")
    title = column(headers, "наименованиеорганизации", "полноенаименованиеорганизации", "полноенаименованиеюридическоголица", "наименованиеюридическоголица", "полноенаименование", "наименование", "название", "name", "организация", "сокращенноенаименование", "полноеназвание", "краткоенаименование", "orgname", "fullname", "nameorganization")
    status = column(headers, "статусаккредитации", "статусгосударственнойаккредитации", "статусзаписи", "статус", "status", "состояние", "accreditationstatus", "аккредитация")
    ogrn = column(headers, "огрн", "ogrn", optional=True)
    name_inn = column(headers, "nameinn", optional=True)
    stats = dict(total=0, invalid=0, outside=0, inactive=0, duplicates=0)
    companies = {}
    for row in rows:
        if not any(row):
            continue
        stats["total"] += 1
        if len(row) != len(headers):
            raise ValueError(f"Строка {offset + rows.line_num}: ожидалось полей {len(headers)}, получено {len(row)}")
        code = re.sub(r"\s+", "", row[inn]).strip('="\'')
        # В приложении 2 табличный редактор удалил ведущие нули.
        # Восполняем их только при точном совпадении с полем Name_INN.
        if name_inn is not None and re.fullmatch(r"[0-9]{8,9}",code):
            tail = re.search(r"(?<![0-9])([0-9]{10})$", row[name_inn].strip())
            if tail and tail[1] == code.zfill(10):
                code = tail[1]
        name = " ".join(row[title].split())
        if not re.fullmatch(r"[0-9]{10}", code) or not name or len(name) > 500 or not row[status].strip():
            stats["invalid"] += 1
        elif not code.startswith("55"):
            stats["outside"] += 1
        elif row[status].strip().casefold() != "действует":
            stats["inactive"] += 1
        elif code in companies:
            stats["duplicates"] += 1
        else:
            companies[code] = {"inn": code, "name": name, "short": short_name(name),
                               "ogrn": row[ogrn].strip() if ogrn is not None and re.fullmatch(r"[0-9]{13}",row[ogrn].strip()) else ""}
    if not companies:
        raise ValueError("Нет действующих организаций с десятизначным ИНН, начинающимся на 55. Сохранён предыдущий реестр.")
    if len(companies) > 2500:
        raise ValueError("Превышен лимит демонстрационного реестра")
    stats["active"] = len(companies)
    return dict(companies=companies, stats=stats, sha=hashlib.sha256(raw).hexdigest(),
                checked=datetime.now(OMSK).isoformat(timespec="seconds"))


class Source:
    """Чтение при старте и по расписанию. Ошибка не обнуляет рабочий снимок."""
    def __init__(self, path, cache_dir=None):
        self.path = Path(path)
        key = hashlib.sha256(str(self.path.resolve()).encode()).hexdigest()
        self.cache = Path(cache_dir) / f"registry-{key}.csv" if cache_dir else None
        self.lock = threading.RLock()
        self.version = None
        self.snapshot = None
        self.refresh()

    @staticmethod
    def _read(path):
        with path.open("rb") as stream:
            raw = stream.read(32 * 1024 * 1024 + 1)
        if len(raw) > 32 * 1024 * 1024:
            raise ValueError("Файл больше 32 МБ")
        data = parse_registry(raw)
        if data["stats"]["invalid"]:
            raise ValueError("Есть некорректные строки")
        return data, raw

    def _restore(self):
        if self.cache:
            try:
                data, _ = self._read(self.cache)
                return {**data, "source": "Резервная копия · " + self.path.name}
            except (OSError, ValueError, csv.Error):
                pass
        if self.path != DEFAULT_SOURCE:
            try:
                data, _ = self._read(DEFAULT_SOURCE)
                return {**data, "source": "Приложение 2 · резервный CSV Омской области"}
            except (OSError, ValueError, csv.Error):
                pass
        return dict(companies={}, stats=dict(total=0, invalid=0, outside=0, inactive=0, duplicates=0, active=0),
                    source="Реестр недоступен", sha="")

    def _save(self, raw):
        stream = NamedTemporaryFile(dir=self.cache.parent, delete=False)
        tmp = Path(stream.name)
        try:
            with stream:
                stream.write(raw)
            tmp.replace(self.cache)
        finally:
            tmp.unlink(missing_ok=True)

    def refresh(self):
        with self.lock:
            try:
                stat = self.path.stat()
                version = stat.st_mtime_ns, stat.st_size
                if version != self.version:
                    data, raw = self._read(self.path)
                    data["source"] = "Приложение 2 · Омская область · ИНН 55" if self.path == DEFAULT_SOURCE else self.path.name
                    if self.cache:
                        try:
                            self._save(raw)
                        except OSError:
                            self.snapshot = {**data, "error": "Не удалось сохранить резервную копию реестра."}
                            self.version = None
                            return self.snapshot
                    self.snapshot, self.version = data, version
                error = ""
            except (OSError, ValueError, csv.Error):
                if self.snapshot is None:
                    self.snapshot = self._restore()
                error = "Не удалось обновить реестр."
                if self.snapshot["companies"]:
                    error += " Показан последний корректный срез."
            self.snapshot = {**self.snapshot, "error": error, "checked": datetime.now(OMSK).isoformat(timespec="seconds")}
            return self.snapshot


def ranking(companies, events, weights, as_of):
    """Год — после той же даты прошлого года по сегодня. Дни считаем включительно."""
    try:
        anniversary = as_of.replace(year=as_of.year - 1)
    except ValueError:
        anniversary = date(as_of.year - 1, 2, 28)
    since = anniversary + timedelta(days=1)
    grouped = defaultdict(list)
    for event in events:
        if event["status"] == "published" and event["start"] <= as_of.isoformat():
            grouped[event["inn"]].append(event)
    result = []
    maxima = dict.fromkeys(DEFAULT_WEIGHTS, 0)
    for code, company in companies.items():
        history = grouped[code]
        audiences, formats, months = set(), set(), set()
        values = dict.fromkeys(DEFAULT_WEIGHTS, 0)
        for event in history:
            start = date.fromisoformat(event["start"])
            end = min(date.fromisoformat(event["end"]), as_of)
            values["events"] += 1
            values["days"] += (end - start).days + 1
            if end >= since:
                values["recent"] += 1
                values["recentDays"] += (end - max(since, start)).days + 1
                # Count distinct months only where the event overlaps the reporting window.
                first = max(since, start)
                months.update(range(first.year*12+first.month, end.year*12+end.month+1))
            formats.add(normalize(event["kind"]))
            audiences.update(normalize(x) for x in event["audience"] if normalize(x))
        values.update(groups=len(audiences), formats=len(formats), months=len(months))
        for k, v in values.items():
            maxima[k] = max(maxima[k], v)
        result.append({**company, "metrics": values})
    total = sum(weights.values())
    for item in result:
        item["score"] = round(100 * sum(weights[k] * value / (maxima[k] or 1)
            for k, value in item["metrics"].items()) / total, 2)
    result.sort(key=lambda i: (-i["score"], -i["metrics"]["recent"], i["inn"]))
    for pos, item in enumerate(result, 1):
        item["rank"] = pos
    return result, maxima, since.isoformat()
