"""Одна схема для локальной поставки и PostgreSQL. Закрытое хранение вложений по версии."""
from pathlib import Path
import hashlib
import os
import re
import secrets
import sqlite3

from fastapi import HTTPException


class Postgres:
    def __init__(self,url):
        import psycopg
        self.db=psycopg.connect(url,connect_timeout=6,options="-c search_path=epc -c lock_timeout=10000")
        self.lock=False

    def execute(self,sql,params=()):
        if sql.startswith("BEGIN"):
            self.lock=sql=="BEGIN IMMEDIATE"
            return None
        if self.lock and "FROM sessions JOIN spaces" in sql:
            sql+=" FOR UPDATE OF spaces, sessions"
        return self.db.execute(sql.replace("?","%s"),params)

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()

    def close(self):
        self.db.close()

    def migrate(self,schema):
        self.db.execute("CREATE SCHEMA IF NOT EXISTS epc")
        self.db.execute(schema)
        self.db.commit()


def connect(home):
    url=os.getenv("DATABASE_URL")
    if url:
        return Postgres(url)
    db=sqlite3.connect(home/"projectim.sqlite",timeout=10)
    db.execute("PRAGMA foreign_keys=ON")
    return db


def initialize(db):
    ddl=Path(__file__).with_name("schema.sql").read_text("utf-8")
    if isinstance(db,Postgres):
        db.migrate(ddl)
    else:
        db.executescript("PRAGMA journal_mode=WAL;\n"+ddl)


def bucket():
    import boto3
    return boto3.client("s3",endpoint_url=os.getenv("S3_ENDPOINT") or None),os.environ["S3_BUCKET"]


def store(ctx,data,name,internal=False):
    if not data or len(data)>5*1024*1024:
        raise HTTPException(422,"Пустой файл или превышен лимит 5 МБ")
    name=re.sub(r'[^а-яА-ЯёЁa-zA-Z0-9 _.-]',"_",name.replace("\\","/").split("/")[-1])[-100:]
    suffix=Path(name).suffix.lower()
    if suffix not in (".pdf",".txt",".csv",".xlsx"):
        raise HTTPException(422,"Поддерживаются PDF, TXT, CSV, XLSX")
    if (suffix==".pdf" and not data.startswith(b"%PDF-")) or (suffix==".xlsx" and not data.startswith(b"PK")):
        raise HTTPException(422,"Содержимое не совпадает с форматом файла")
    if suffix in (".txt",".csv") and b"\x00" in data:
        raise HTTPException(422,"Для текстового файла нужна кодировка UTF-8 или Windows-1251")
    stored=ctx["db"].execute("SELECT coalesce(sum(size),0) FROM material WHERE space=?",(ctx["id"],)).fetchone()[0]
    if stored+len(data)>(25 if internal else 20)*1024*1024:
        raise HTTPException(422,"Место для учебных материалов исчерпано")
    key=secrets.token_urlsafe(18)
    sha=hashlib.sha256(data).hexdigest()
    backend="database"
    payload=data
    if os.getenv("S3_BUCKET"):
        try:
            client,target=bucket()
            client.put_object(Bucket=target,Key=f"epc/{ctx['id']}/{key}",Body=data,ContentType="application/octet-stream")
        except Exception as exc:
            raise HTTPException(503,"Хранилище недоступно. Данные не сохранены") from exc
        payload=None
        backend="s3"
    ctx["db"].execute("INSERT INTO material(space,id,size,sha,payload,backend) VALUES(?,?,?,?,?,?)",
                      (ctx["id"],key,len(data),sha,payload,backend))
    return dict(id=key,name=name,size=len(data),sha=sha)


def read(ctx,meta):
    key=meta["id"]
    row=ctx["db"].execute("SELECT payload,backend,sha FROM material WHERE space=? AND id=?",(ctx["id"],key)).fetchone()
    if not row:
        raise HTTPException(404,"Файл не найден")
    data,backend,sha=row
    if backend=="s3":
        try:
            client,target=bucket()
            data=client.get_object(Bucket=target,Key=f"epc/{ctx['id']}/{key}")["Body"].read()
        except Exception as exc:
            raise HTTPException(503,"Хранилище временно недоступно") from exc
    if hashlib.sha256(data).hexdigest()!=sha or sha!=meta["sha"]:
        raise HTTPException(503,"Контрольная сумма файла не совпала")
    return data
