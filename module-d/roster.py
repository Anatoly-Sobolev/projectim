"""Учебный реестр центра. Форматы совпадают для предварительной проверки и записи."""
import csv
import io
import re
import zipfile
from datetime import datetime
from pathlib import Path
from fastapi import HTTPException
from registry import OMSK, ROOT, table, column, normalize

FIELDS = ["Вуз","Студент","Группа","Семестр","Проект","Роль","Наставник","Основание допуска"]
MATRIX = [(4,1,2,0),(5,0,1,0),(4,1,0,0),(0,2,1,1),(3,0,0,0),(2,1,0,0),
          (2,0,1,0),(2,0,1,0),(2,0,0,0),(2,0,0,0),(1,0,0,0)]
GROUPS="АБВГ"
ROLES=("coord","student","chair","customer","university")
SAMPLE=ROOT/"examples/roster.csv"


def must(condition, msg, code=422):
    if not condition:
        raise HTTPException(code,msg)


def stamp():
    return datetime.now(OMSK).isoformat(timespec="seconds")


def field(data,key,title,limit=240,required=True):
    val=data.get(key,"")
    must(isinstance(val,str) and len(val)<=limit and (not required or val.strip()),f"Проверьте поле «{title}»")
    return val.strip()


def xlsx(title,columns,lines):
    from openpyxl import Workbook
    from openpyxl.styles import PatternFill, Font, Alignment
    from openpyxl.utils import get_column_letter
    book=Workbook()
    ws=book.active
    ws.title=title
    widths=[12]*len(columns)
    for i,values in enumerate([columns,*lines],1):
        for j,value in enumerate(values,1):
            c=ws.cell(i,j,value)
            if isinstance(value,str):
                c.data_type="s"
            if i==1:
                c.fill=PatternFill("solid",fgColor="102E46")
                c.font=Font(color="FFFFFF",bold=True)
            elif i%2==0:
                c.fill=PatternFill("solid",fgColor="E0F5F0")
            c.alignment=Alignment(vertical="center",wrap_text=True)
            widths[j-1]=max(widths[j-1],min(44,len(str(value))+4))
        ws.row_dimensions[i].height=30
    for j,w in enumerate(widths,1):
        ws.column_dimensions[get_column_letter(j)].width=w
    ws.freeze_panes="A2"
    ws.auto_filter.ref=ws.dimensions
    out=io.BytesIO()
    book.save(out)
    return out.getvalue()


def sample_rows():
    seq=0
    for p,sizes in enumerate(MATRIX,1):
        for g,n in zip(GROUPS,sizes):
            for _ in range(n):
                seq+=1
                yield ["2",f"С{seq:02}",g,"2027-1",f"П{p:02}","Разработчик","Наставник","Отбор"]


def read_table(raw):
    must(0<len(raw)<=2_000_000,"Нужен непустой CSV или XLSX до 2 МБ")
    try:
        if raw.startswith(b"PK"):
            from openpyxl import load_workbook
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                must(sum(i.file_size for i in z.infolist())<12_000_000 and len(z.infolist())<80,"Слишком большая книга")
                must(not any(b"<!DOCTYPE" in z.read(i).upper() for i in z.infolist() if i.filename.endswith(".xml")),"Недопустимая структура книги")
            book=load_workbook(io.BytesIO(raw),read_only=True,data_only=True,keep_links=False)
            try:
                ws=book.active
                must((ws.max_row or 0)<=1001 and (ws.max_column or 0)<=30,"В книге более 1000 строк или 30 столбцов")
                line_iter=ws.iter_rows(max_col=30,max_row=min(ws.max_row or 1001,1001),values_only=True)
                header=[normalize(str(x or "")) for x in next(line_iter)]
                lines=[(i,["" if x is None else str(x).strip() for x in line]) for i,line in enumerate(line_iter,2) if any(line)]
            finally:
                book.close()
        else:
            header,reader,skip=table(raw)
            lines=[]
            for row in reader:
                if any(row):
                    lines.append((reader.line_num+skip,[v.strip() for v in row]))
                must(len(lines)<=1000,"Загрузите до 1000 строк за раз")
        aliases=[["кодвуза","университет"],["кодстудента"],["кодгруппы"],[],["кодпроекта"],[],[],["основание"]]
        cols=[column(header,normalize(h),*alias,optional=i>=6) for i,(h,alias) in enumerate(zip(FIELDS,aliases))]
        must(lines,"В реестре нет данных")
        return [(n,[row[j] if j is not None and j<len(row) else "" for j in cols]) for n,row in lines]
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(422,"Проверьте формат CSV или XLSX и названия столбцов по шаблону") from exc


def add_member(values):
    uni,code,group,term,project,role,mentor,basis=values
    uid=f"{uni}:{code}:{project}"
    return dict(uid=uid,uni=uni,code=code,group=group,term=term,project=project,role=role,
                mentor=mentor,basis=basis,work=[],requests=[],practice=None)


def allowed_groups(pilot,scope):
    return [k for k,g in pilot["groups"].items() if scope=="all" or scope==g["dept"]]


def ingest(pilot,raw,scope,commit=False):
    groups=allowed_groups(pilot,scope)
    members=pilot["members"]
    conflicts,new,repeats=[],{},0
    assigned={(m["uni"],m["code"],m["term"]):m["group"] for m in members.values()}
    for n,vals in read_table(raw):
        uni,code,group,term,project,role,mentor,basis=vals
        try:
            must(all(len(s)<=120 for s in vals),"Слишком длинное значение")
            must(re.fullmatch(r"[А-Яа-яЁёA-Za-z0-9._-]{1,24}",uni),"Укажите код вуза")
            must(re.fullmatch(r"[А-Яа-яЁёA-Za-z0-9._-]{1,24}",code),"Нужен код студента")
            must(group in groups,"Группа вне области доступа")
            g=pilot["groups"][group]
            must(g["open"] and g["rules"],"Сначала согласуйте правила группы")
            must(uni==g["uni"] and term==g["term"],"Вуз или семестр не совпадает с группой")
            must(project in pilot["projects"] and term==pilot["projects"][project]["term"],"Нет проекта в этом семестре")
            must(role,"Укажите роль")
            if pilot["projects"][project]["order"]:
                must(mentor and basis,"Для заказа нужны наставник и основание допуска")
            must(assigned.get((uni,code,term),group)==group,"У студента другая группа в этом семестре")
            item=add_member(vals)
            uid=item["uid"]
            old=members.get(uid) or new.get(uid)
            if old:
                must(all(item[k]==old[k] for k in ("group","term","role","mentor","basis")),"Назначение отличается от сохранённого")
                repeats+=1
            else:
                must(len(members)+len(new)<1000,"Достигнут предел учебного реестра")
                must(len(pilot["projects"][project]["schedule"])==1,"Нельзя менять команду после рассылки без сверки")
                new[uid]=item
                assigned[(uni,code,term)]=group
        except HTTPException as exc:
            conflicts.append(f"Строка {n} · {exc.detail}")
    result=dict(added=len(new),duplicates=repeats,errors=conflicts,preview=list(new)[:5])
    if commit:
        must(not conflicts,"Исправьте спорные строки перед загрузкой")
        members.update(new)
        pilot["imports"]= [dict(at=stamp(),added=len(new),duplicates=repeats,total=len(members))]+pilot["imports"][:9]
    return result
