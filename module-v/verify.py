"""Проверки связей с модулем Б, матрицы теста SQL и отчёта. Python 3.10+."""
from pathlib import Path
import re
import runpy
import sys
import datetime

HERE=Path(__file__).resolve().parent
B=runpy.run_path(str(HERE.parent/"module-b/checks.py"))
score=runpy.run_path(str(HERE/"score.py"))
assert B["check_routes"]()==(39,7,32,[4,1,2,0])
assert B["selection_audit"]()[0]==(7,38,31)
assert B["check_decisions"]()==8
assert datetime.date(2027,5,18).weekday()==1
sql=(HERE/"check.sql").read_text("utf8")
rows=tuple(tuple(map(int,r)) for r in re.findall(r"\((\d+),(\d+),(\d+),(\d+),(\d+)\)",sql.split("WITH matrix")[1].split("SELECT row_number")[0]))
assert rows==tuple((i,*row) for i,row in enumerate(B["MATRIX"],1))
assert "ROLLBACK;" in sql
assert all(t in (HERE/"database.md").read_text("utf8") for t in
           re.findall(r"CREATE TABLE (\w+)",(HERE/"schema.sql").read_text("utf8")))
assert list(score["verify"]()[0].values())==[90,62.5,60,52.5,52.5]
print("OK · Данные Б и SQL совпадают. 11 проектов, 39 участий, 20 связей. Оценка 5 аналогов, 256 вариантов весов.")

def verify_review():
    guide=(HERE/"review.md").read_text("utf8")
    for link in re.findall(r"\]\(([^)]+)\)",guide):
        if link.startswith("https://"):
            continue
        if link.startswith("#"):
            assert "\n## "+link[1:].upper()+"\n" in guide,link
        else:
            assert (HERE/link).exists(),link
    table=guide.split("| Вес центра, %")[1].split("\n\n")[0].splitlines()
    assert tuple(map(int,table[0].split("|")[1:9]))==score["weights"]
    for row,values,total in zip(table[1:],score["scores"].values(),score["evaluate"]().values(),strict=True):
        cells=[c.strip() for c in row.split("|")[1:-1]]
        assert tuple(map(int,cells[1:9]))==values
        assert float(cells[9].replace(",","."))==total
    print("OK · Памятка В1–В5, локальные ссылки и расчёт баллов.")

verify_review()

def verify_pdf():
    from pypdf import PdfReader
    import pypdfium2 as pdfium
    pdf=HERE.parent/"output/pdf/21.03.pdf"
    doc=PdfReader(pdf)
    assert len(doc.pages)==len(doc.outline)==27
    ids={p.indirect_reference.idnum:i for i,p in enumerate(doc.pages,1)}
    routes=set()
    pages=[p.extract_text() for p in doc.pages]
    for i,words in {
        2:["П01","32"],3:["К8"],4:["МИЭМ","90","Moodle"],5:["Битрикс24"],
        6:["З6"],7:["Режим центра"],8:["прецедентов","include"],9:["деятельности"],
        10:["последовательности","loop"],11:["классов","Кратность","0..*","1..*"],12:["состояний"],
        13:["participation","notice","event_version","current_rev","история","текущая",
            "0..1","0..*","1..*","воронья лапка"],
        14:["С04","delivery","work_sample","review","grade","document_line"],15:["PostgreSQL","FastAPI"],
        16:["409"],17:["С04"],20:["39 записей","38 записей","4 + 1 + 2 = 7"],
        23:["С07"],24:["У00","П01"],25:["З6"],26:["UML"],
        27:["Студент","Команда","Кафедра 1","Заказчик","Моя практика","Поставка принята"]
    }.items():
        for w in words:assert w in pages[i-1],(i,w)
    assert all(f"{i:02}" in pages[17+(i-1)//2] for i in range(1,11))
    links=set()
    panels=set()
    count=0
    for i,p in enumerate(doc.pages):
        assert len(pages[i])>300
        assert not any(v in pages[i] for v in ("�","C:/Users","C:\\Users","@gmail", "github.com/"))
        for ref in p["/Resources"]["/Font"].values():
            font=ref.get_object()
            if "TrueType" in str(font["/Subtype"]):
                assert "/FontFile2" in font["/FontDescriptor"]
        for a in p.get("/Annots",[]):
            data=a.get_object()
            if "/Dest" in data:
                assert data["/Dest"][0].idnum in ids
                target=ids[data["/Dest"][0].idnum]
                routes.add((i+1,target))
                if data["/Dest"][1]=="/FitR":
                    x1,y1,x2,y2=map(float,data["/Dest"][2:])
                    assert 0<x1<x2<842 and 0<y1<y2<596
                    assert float(data["/Rect"][2])<420 and float(data["/Rect"][1])>120
                    assert x1>420 if target in (19,20) else x2<425
                    panels.add((i+1,target))
                count+=1
            else:
                uri=data["/A"]["/URI"]
                assert uri.startswith("https://")
                links.add(uri)
        assert "/Annots" in p
    assert len(links)>=20 and count>=85
    assert panels=={(19,19),(20,20),(21,27)}
    for route in [(1,17,19,20,23,24,21,22,25),(17,23),(17,24),(17,18,24),
                  (1,27,17,27,7,27,21,27,24),(27,26),(11,13,11),(14,13)]:
        for pair in zip(route,route[1:]):
            assert pair in routes,pair
    with pdfium.PdfDocument(pdf) as pd:
        for i in range(len(doc.pages)):
            page=pd[i]
            im=page.render(scale=1.6).to_pil()
            assert im.width>1300 and im.height>900
            page.close()
    print(f"OK · {len(pages)} страниц, {count} переходов, {len(links)} адресов, {len(doc.outline)} закладок.")

if "--pdf" in sys.argv: verify_pdf()
