"""Сборка PDF из текстов модуля Е. Python 3.12, reportlab и Segoe UI."""
from pathlib import Path
import os
import re
from xml.sax.saxutils import escape
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle

HERE = Path(__file__).resolve().parent
OUT = HERE.parent/'output'/'pdf'
OUT.mkdir(exist_ok=True,parents=True)
W,H=A4
L=38
B=W-2*L
INK='#10304F'
ACCENT='#006D64'
SOFT='#405A6C'
C=HexColor
for name,filename in [('Body','segoeui.ttf'),('Bold','segoeuib.ttf')]:
    path=Path(os.environ.get("FONT_DIR","C:/Windows/Fonts"))/filename
    pdfmetrics.registerFont(TTFont(name,str(path)))


def para(text,size=11,weight='Body',color=INK,space=1.33):
    style=ParagraphStyle('normal',fontName=weight,fontSize=size,leading=size*space,
                         textColor=C(color),splitLongWords=False)
    return Paragraph(escape(text),style)


def grid(data,scale,n):
    raw=[[v.strip() for v in row.strip('|').split('|')] for row in data if not row.startswith('|---')]
    cols=len(raw[0])
    ratios={1:[.28,.72],2:[.34,.66],3:[.29,.71],4:[.21,.245,.545],
            5:[.31,.69],6:[.18,.47,.35],7:[.23,.42,.35],8:[.49,.31,.20],
            9:[.5,.20,.30],10:[.275,.725]}.get(n,[1/cols]*cols)
    assert all(len(row)==len(ratios) for row in raw)
    content=[]
    for j,row in enumerate(raw):
        line=[]
        for k,txt in enumerate(row):
            total=txt.startswith('Всего') or row[0].startswith('Всего')
            p=para(txt,10.4*scale,'Bold' if j==0 or k==0 or total else 'Body',
                   '#FFFFFF' if j==0 else ACCENT if total else INK,1.26)
            if (n==9 and k>0) or (n==8 and k==2):
                p.style.alignment=2
            line.append(p)
        content.append(line)
    table=Table(content,colWidths=[v*B for v in ratios],hAlign='LEFT')
    pad=6*scale
    table.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),C(INK)),('VALIGN',(0,0),(-1,-1),'TOP'),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[C('#E9F3F4'),C('#F4F7FA')]),
        ('LINEBELOW',(0,1),(-1,-1),.45,C('#D5E3E9')),
        ('TOPPADDING',(0,0),(-1,-1),pad),('BOTTOMPADDING',(0,0),(-1,-1),pad+1),
        ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7)]))
    return table


def compose(lines,scale,n):
    objects=[]
    i=0
    while i<len(lines):
        s=lines[i].strip()
        i+=1
        if not s: continue
        pre,post,url=0,8,None
        if s.startswith('|'):
            start=i-1
            while i<len(lines) and lines[i].startswith('|'):i+=1
            obj=grid(lines[start:i],scale,n)
            pre,post=3,7
        elif s.startswith('> '):
            obj=para(s[2:],13.1*scale,'Body',ACCENT)
            post=7
        elif s.startswith('## '):
            obj=para(s[3:],14.6*scale,'Bold',INK,1.18)
            pre,post=9,5
        elif s.startswith('! '):
            obj=para(s[2:],9.6*scale,'Body',SOFT)
            pre,post=7,0
        elif s.startswith('@'):
            txt,url=s[1:].split('|',1)
            obj=para(txt,10.5*scale,'Body',ACCENT,1.2)
            post=3
        else:
            obj=para(s,11.3*scale)
        _,h=obj.wrap(B,H)
        objects.append((pre*scale,obj,h,post*scale,url))
    return objects


def render(pages,kind,title):
    c=Canvas(str(OUT/f'21-{kind}.pdf'),pagesize=A4,invariant=1)
    c.setAuthor('Команда № 21 «ПИН-код»')
    c.setTitle(title)
    def label(x,y,t,col=INK,font='Body',size=10,right=False):
        c.setFont(font,size)
        c.setFillColor(C(col))
        (c.drawRightString if right else c.drawString)(x,y,t)
    for n,section in enumerate(pages,1):
        heading,*lines=section.strip().splitlines()
        c.bookmarkPage('page'+str(n))
        c.addOutlineEntry(heading,'page'+str(n))
        label(L,H-37,'ПИН-КОД     /     21',ACCENT,'Bold',10)
        label(W-L,H-37,'Паспорт проекта цифровой трансформации' if kind=='PROJECT' else 'Текст доклада к презентации',SOFT,'Body',10,True)
        c.setStrokeColor(C('#B5CDD1'))
        c.line(L,H-49,W-L,H-49)
        title_size=min(24.5,B/pdfmetrics.stringWidth(heading,'Bold',1))
        label(L,H-88,heading,INK,'Bold',title_size)
        y=H-104
        for pct in range(124 if kind=='TEXT' else 108,81,-1):
            scale=pct/100
            layout=compose(lines,scale,n)
            used=sum(a+h+b for a,_,h,b,_ in layout)
            if used<=y-65:break
        else: raise ValueError(f'Текст выходит за страницу {n}, требуется {used:.0f} пт')
        for pre,obj,h,post,url in layout:
            y-=pre+h
            obj.drawOn(c,L,y)
            if url:c.linkURL(url,(L,y,L+B,y+h),relative=0,thickness=0)
            y-=post
        print(kind,n,scale,round(y))
        c.line(L,49,W-L,49)
        label(L,30,'iТИгры 2026     /     Омск     /     17 декабря',SOFT,'Body',9.5)
        label(W-L,30,f'{n:02}   /   {len(pages):02}',ACCENT,'Bold',10,True)
        c.showPage()
    c.save()


def sections(paths):
    data='\n\n'.join(f.read_text('utf-8') for f in paths)
    return re.split('^# ',data,flags=re.M)[1:]


if __name__=='__main__':
    passport=sections(sorted(HERE.glob('0[1-6]-*.md')))
    assert len(passport)==10
    render(passport,'PROJECT','Единый проектный центр. Паспорт проекта цифровой трансформации')
    speech=HERE/'speech.md'
    if speech.exists():render(sections([speech]),'TEXT','Проекты с компаниями весь семестр. Текст доклада')
