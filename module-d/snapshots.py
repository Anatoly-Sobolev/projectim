"""Проверяемые локальные копии SQLite со всеми вложениями в БД."""
import argparse
import hashlib
import os
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import tempfile
import time


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def validate(db):
    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Нарушена целостность базы")
    for size, checksum, payload, backend in db.execute("SELECT size, sha, payload, backend FROM material"):
        if backend != "database" or payload is None:
            raise ValueError("Для S3 требуется резервная копия внешнего хранилища")
        if len(payload) != size or hashlib.sha256(payload).hexdigest() != checksum:
            raise ValueError("Контрольная сумма вложения не совпадает")


def copy_checked(source, dest):
    with closing(sqlite3.connect(source.resolve().as_uri()+"?mode=ro", uri=True)) as live:
        with closing(sqlite3.connect(dest)) as replica:
            live.backup(replica, pages=128)
            replica.execute("PRAGMA journal_mode=DELETE")
            validate(replica)


def snapshot(home, force=False):
    data = home/"projectim.sqlite"
    folder = home/"snapshots"
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    copies = sorted(f for f in folder.glob("epc-????????T??????-??????.sqlite") if f.with_suffix(".sha256").exists())
    if not force and copies and 0 <= time.time()-copies[-1].stat().st_mtime < 20*3600:
        return copies[-1]
    result = folder/datetime.now(timezone.utc).strftime("epc-%Y%m%dT%H%M%S-%f.sqlite")
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        dest=Path(temp)/"copy.sqlite"
        copy_checked(data,dest)
        checksum = digest(dest)
        dest.replace(result)
        result.with_suffix(".sha256").write_text(checksum,encoding="ascii")
    for old in copies[:-1]:
        old.unlink(missing_ok=True)
        old.with_suffix(".sha256").unlink(missing_ok=True)
    return result


def restore(source, folder):
    if digest(source) != source.with_suffix(".sha256").read_text("ascii").strip():
        raise ValueError("Контрольная сумма копии не совпадает")
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    copy_checked(source,folder/"projectim.sqlite")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--restore",nargs=2,type=Path,metavar=("SNAPSHOT","NEW_FOLDER"))
    args=parser.parse_args()
    if args.restore:
        restore(*args.restore)
        print("Проверено и восстановлено",args.restore[1])
    else:
        if os.getenv("DATABASE_URL") or os.getenv("S3_BUCKET"):
            parser.error("Локальная копия применима только к SQLite с файлами в БД")
        print(snapshot(Path(os.getenv("APP_DATA",Path(__file__).parent/"data")),force=True))
