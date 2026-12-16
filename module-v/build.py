"""Векторная вёрстка модуля В. Базовые примитивы из tools/build_module_b.py."""
import math
import argparse
import re
import runpy
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parents[1]
for folder, names in [
    ("C:/Windows/Fonts", ["segoeui.ttf","segoeuib.ttf","seguisb.ttf"]),
    ("/usr/share/fonts/truetype/dejavu", ["DejaVuSans.ttf","DejaVuSans-Bold.ttf","DejaVuSans-Bold.ttf"]),
    ("/System/Library/Fonts/Supplemental", ["Arial.ttf","Arial Bold.ttf","Arial Bold.ttf"]),
]:
    if all((Path(folder) / name).is_file() for name in names):
        for fn, name in zip(("R","B","S"),names):
            pdfmetrics.registerFont(TTFont(fn,str(Path(folder) / name)))
        break
else:
    raise RuntimeError("Нужны шрифты Segoe UI, DejaVu Sans или Arial.")
pdfmetrics.registerFontFamily("R",normal="R",bold="B",italic="R",boldItalic="B")
pdfmetrics.registerFontFamily("S",normal="S",bold="B",italic="S",boldItalic="B")
W,H=landscape(A4)
L=36
R=W-L
U=R-L
NAVY="#102E46"
BODY="#203D51"
TEAL="#006C64"
ACC="#008479"
ICE="#DDF2ED"
SOFT="#F1F6F8"
LINE="#CFDDE2"
MUTE="#466275"
WHITE="#FFFFFF"
GOLD="#97520C"
SAND="#FDF2DF"
BLUE="#235779"
def fill(v): c.setFillColor(HexColor(v))
def stroke(v): c.setStrokeColor(HexColor(v))
def rect(x,y,w,h,bg=WHITE,br=None,width=.75,r=0):
    c.saveState()
    if bg: fill(bg)
    if br: stroke(br)
    c.setLineWidth(width)
    if r: c.roundRect(x,H-y-h,w,h,r,fill=int(bool(bg)),stroke=int(bool(br)))
    else: c.rect(x,H-y-h,w,h,fill=int(bool(bg)),stroke=int(bool(br)))
    c.restoreState()
def line(x,y,x2,y2,col=LINE,width=.75,dash=None):
    c.saveState()
    stroke(col);c.setLineWidth(width)
    if dash: c.setDash(dash)
    c.line(x,H-y,x2,H-y2);c.restoreState()
def dot(x,y,r=3,col=TEAL,br=None,width=1):
    c.saveState()
    if col:fill(col)
    if br:stroke(br)
    c.setLineWidth(width)
    c.circle(x,H-y,r,stroke=int(bool(br)),fill=int(bool(col)))
    c.restoreState()
def path(pts,co=NAVY,width=1.1,head=5,dashed=False,openhead=False):
    for (x,y),(xx,yy) in zip(pts,pts[1:]):
        line(x,y,xx,yy,co,width,[4,3] if dashed else None)
    if not head: return
    (x,y),(xx,yy)=pts[-2:]
    a=math.atan2(yy-y,xx-x)
    tip=[(xx+head*math.cos(ang+a),yy+head*math.sin(ang+a)) for ang in (2.65,-2.65)]
    c.saveState();c.setLineWidth(width);stroke(co);fill(co)
    p=c.beginPath();p.moveTo(tip[0][0],H-tip[0][1]);p.lineTo(xx,H-yy);p.lineTo(tip[1][0],H-tip[1][1])
    if not openhead:p.close()
    c.drawPath(p,stroke=1,fill=0 if openhead else 1);c.restoreState()
def text(x,y,s,size=11,fn="R",co=BODY,align="l",maxw=None):
    s=str(s)
    width=pdfmetrics.stringWidth(s,fn,size)
    if maxw is not None and width>maxw+.2:issues.append((pg,"Ширина",s[:32],round(width-maxw,2)))
    if align=='c': x-=width/2
    if align=='r': x-=width
    if x<0 or x+width>W+.1:issues.append((pg,"Поле",s))
    fill(co);c.setFont(fn,size);c.drawString(x,H-y-size*.8,s)
def pblock(s,w,size=11.6,fn="R",co=BODY,lead=1.29,align="l"):
    fmt=ParagraphStyle("p",fontName=fn,fontSize=size,leading=size*lead,textColor=HexColor(co),
        spaceShrinkage=0,splitLongWords=False,allowWidows=1,allowOrphans=1,spaceBefore=0,spaceAfter=0,
        alignment={"l":TA_LEFT,"c":TA_CENTER,"r":TA_RIGHT}[align])
    s=escape(str(s)).replace("\n","<br/>")
    s=re.sub(r"\*\*(.+?)\*\*",r"<b>\1</b>",s)
    q=Paragraph(s,fmt)
    _,h=q.wrap(w,1000)
    if any((isinstance(z,tuple) and z[0]<-.5) for z in q.blPara.lines):
        issues.append((pg,"Слово",s[:56]))
    return q,h
def para(x,y,w,s,size=11.6,fn="R",co=BODY,lead=1.29,align="l",cap=None):
    q,h=pblock(s,w,size,fn,co,lead,align)
    q.drawOn(c,x,H-y-h)
    if cap and h>cap+.2:issues.append((pg,"Высота",str(s)[:42],round(h,1),cap))
    return y+h
def center(x,y,w,h,s,size=11.5,fn="S",co=NAVY,align="c",lead=1.21):
    q,nh=pblock(s,w,size,fn,co,lead,align)
    if nh>h+.2:issues.append((pg,"Ячейка",str(s)[:38],round(nh,1),round(h,1)))
    q.drawOn(c,x,H-y-(h+nh)/2+1.4)
def symbol(x,y):
    for q in (0,7,14):
        path([(x,y+q),(x+6,y+q),(x+13,y+7),(x+21,y+7)],ACC,1.35,0)
        dot(x,y+q,2,TEAL)
    dot(x+21,y+7,2.4,NAVY)
def heading(x,y,s,w=U):
    text(x,y,s,14.4,"B",NAVY,maxw=w)
def note(y,tag,s,h=56,x=L,w=U,labelwidth=135,sz=11.5):
    rect(x,y,w,h,ICE);rect(x,y,3,h,TEAL)
    center(x+14,y+3,labelwidth-19,h-6,tag,11.4,"B",TEAL,"l")
    center(x+labelwidth,y+4,w-labelwidth-13,h-8,s,sz,"R",NAVY,"l",1.25)
def table(y,cols,headers,data,heights,x=L,w=U,sz=11.5,first=TEAL,head=30,pad=10,accent=(),sf=None):
    assert len(heights)==len(data) and abs(sum(cols)-1)<.001
    ws=[v*w for v in cols]
    for i,(row,h) in enumerate(zip([headers]+data,[head]+heights)):
        xx=x
        assert len(row)==len(cols)
        rect(x,y,w,h,NAVY if not i else (WHITE if i%2 else SOFT))
        for j,(s,d) in enumerate(zip(row,ws)):
            fn="S" if not i else ("B" if not j else ("S" if j in accent else "R"))
            co=WHITE if not i else (first if not j else BODY)
            fs=10.6 if not i else (sf if not j and sf else sz)
            center(xx+pad,y+3,d-2*pad,h-6,s,fs,fn,co,"l",1.235)
            if j:line(xx,y+5,xx,y+h-5,LINE if i else "#466377",.5)
            xx+=d
        y+=h
        if i:line(x,y,x+w,y,LINE,.57)
    return y
def detail(x,y,w,h,head,body,sz=11.5,co=TEAL):
    text(x,y,head,12.9,"B",co,maxw=w)
    para(x,y+21,w,body,sz,"R",BODY,1.28,cap=h-21)

TOTAL = 30
SOURCES = 26
HERE = Path(__file__).resolve().parent
OUT = ROOT / "output" / "pdf" / "21.03.pdf"
PGS = {}
issues = []
pg = 0
MINT="#B3F0DA"
GRAPH="#385F78"
WARM="#FFF4E2"
ORANGE="#A74613"
TINT="#ECF4FA"
B = runpy.run_path(str(ROOT / "module-b/checks.py"))

def jump(x,y,w,h,n):
    if n in PGS:
        c.linkRect("", "p"+str(n), (x,H-y-h,x+w,H-y), thickness=0)
    elif not args.preview:
        raise ValueError(f"Нет страницы {n}")

def url(x,y,w,h,link):
    assert link.startswith("https://")
    c.linkURL(link,(x,H-y-h,x+w,H-y),relative=0,thickness=0)

def page(group,title,sub="",src=""):
    c.bookmarkPage("p"+str(pg))
    c.addOutlineEntry(f"{pg:02d}   {title}","p"+str(pg),level=0)
    symbol(L+3,20)
    text(L+35,20,"К началу" if pg>1 else "Модуль В",11,"B",NAVY)
    if pg>1:jump(L,12,100,29,1)
    text(L+116,20,group,11,"S",TEAL,maxw=380)
    text(R,20,"iТИгры 2026     /     Цифровая трансформация",10.6,"S",MUTE,"r")
    line(L,46,R,46)
    if pg>1:
        text(L,60,title,22.4,"B",NAVY,maxw=U)
        para(L,96,U,sub,12.05,"R",BODY,1.27,cap=32)
    line(L,555,R,555)
    if src:
        text(L,566,src,9.5,"S",MUTE,maxw=570)
        if pg!=SOURCES: jump(L,558,568,24,SOURCES)
    text(R-73,565,"ПИН-код   /   21",9.6,"S",MUTE,"r")
    text(R,564,f"{pg:02d}  /  {TOTAL}",10.4,"B",TEAL,"r")
    if pg>1:jump(R-64,558,30,26,pg-1)
    if pg<TOTAL:jump(R-33,558,33,26,pg+1)

def box(x,y,w,h,s,kind=0,sz=11.4,r=4):
    bg,br,ink=[(WHITE,"#8FAABA",NAVY),(ICE,"#78BDAF",TEAL),(NAVY,NAVY,WHITE),
               (WARM,"#D8AE74",GOLD),(TINT,"#AEC9DC",BLUE)][kind]
    rect(x,y,w,h,bg,br,.87,r)
    center(x+5,y+2,w-10,h-4,s,sz,"S",ink)

def label(x,y,s,co=MUTE,sz=10.4):
    w=pdfmetrics.stringWidth(s,"S",sz)
    rect(x-w/2-3,y-1,w+6,sz+3,WHITE)
    text(x,y,s,sz,"S",co,"c")

def diamond(x,y,r=10):
    path([(x-r,y),(x,y-r),(x+r,y),(x,y+r),(x-r,y)],TEAL,1.25,0)

def end(x,y):
    dot(x,y,8,WHITE,NAVY,1.3)
    dot(x,y,5,NAVY)

def begin(x,y):
    dot(x,y,5.6,NAVY)

def arrow(x,y,x2,y2,co=GRAPH):
    path([(x,y),(x2,y2)],co,1.15,5,False,True)

def er_mark(endpoint,adjacent,multiplicity,color=NAVY):
    """Crow's Foot. У таблицы показываем максимум, дальше от неё минимум."""
    x,y=endpoint
    dx,dy=adjacent[0]-x,adjacent[1]-y
    length=abs(dx)+abs(dy)
    assert (dx==0) != (dy==0) and length>=19
    dx,dy=dx/length,dy/length
    # Оставляем видимый зазор между знаками на коротких связях общей схемы.
    unit=.84 if length<41 else 1
    def pos(distance,offset=0):
        distance*=unit
        offset*=unit
        return (x+dx*distance-dy*offset,y+dy*distance+dx*offset)
    def tick(distance):
        line(*pos(distance,-5),*pos(distance,5),color,1.2)
    assert multiplicity in ("1","0..1","0..*","1..*")
    if multiplicity.endswith("*"):
        for side in (-5.6,5.6):
            line(*pos(0,side),*pos(10),color,1.2)
    else:
        tick(5)
    if multiplicity.startswith("0"):
        dot(*pos(14),3.7*unit,WHITE,color,1.1)
    else:
        tick(11)

def er_relation(points,start="1",end="0..*",color=NAVY):
    """Соединяет таблицы. Обозначение у каждого конца относится к этой таблице."""
    assert all((x==xx) != (y==yy) for (x,y),(xx,yy) in zip(points,points[1:]))
    path(points,color,1.13,0)
    er_mark(points[0],points[1],start,color)
    er_mark(points[-1],points[-2],end,color)

def build():
    global c, pg
    for f in HERE.glob("[0-9][0-9]_*.py"):
        n=int(f.name[:2])
        if n in args.pages or not args.pages:
            assert n not in PGS
            PGS[n]=f
    if args.preview:
        assert PGS and (not args.pages or set(args.pages)==set(PGS))
    else:
        assert set(PGS)==set(range(1,TOTAL+1)), "Неполный комплект страниц"
    from io import BytesIO
    buf=BytesIO()
    c=Canvas(buf,pagesize=(W,H),pageCompression=1,invariant=1)
    c.setTitle("Проектная деятельность и практика студентов. Модель информационной системы")
    c.setSubject("iТИгры 2026. Цифровая трансформация. Модуль В. Моделирование")
    c.setAuthor("Команда 21 «ПИН-код»")
    c.showOutline()
    for pg,f in sorted(PGS.items()):
        runpy.run_path(str(f),init_globals=globals())
        c.showPage()
    c.save()
    if args.preview:
        import pypdfium2 as pdfium
        dest=ROOT.parent/"tmp/pdfs"
        dest.mkdir(exist_ok=True,parents=True)
        doc=pdfium.PdfDocument(buf.getvalue())
        for i,n in enumerate(sorted(PGS)):
            doc[i].render(scale=args.preview).to_pil().save(dest/f"v{n}.png")
        doc.close()
    if issues:
        print(*issues,sep="\n")
        if not args.preview: raise ValueError("Проверьте вёрстку")
    elif not args.preview:
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_bytes(buf.getvalue())
        print(OUT, len(PGS), "страниц")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("pages",type=int,nargs="*")
    parser.add_argument("--preview",type=float,help="Масштаб PNG вместо сборки PDF")
    args=parser.parse_args()
    build()
