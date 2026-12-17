"""Добавляет ссылки в PDF, проверяет комплект и разбивку выступления."""
from pathlib import Path
import sys
import re
from collections import Counter
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link

here = Path(__file__).resolve().parent
pdf = here.parent/'output'/'pdf'
src = Path(sys.argv[1])/'21-PRESENTATION.pdf'
deck = PdfWriter(clone_from=src)
deck.add_metadata({'/Title':'Единый проектный центр. Проекты с компаниями на весь семестр',
                   '/Author':'Команда № 21 «ПИН-код»', '/Subject':'iТИгры 2026. Цифровая трансформация'})
gh = 'https://github.com/Anatoly-Sobolev/projectim/'
raw = 'https://raw.githubusercontent.com/Anatoly-Sobolev/projectim/main/'
links = [
 (1,650,697,gh+'blob/main/module-a/calculations.md'),
 (2,206,346,gh+'blob/main/materials/case.docx'),
 (2,580,654,'https://base.garant.ru/411226069/53f89421bbdaf741eb2d1ecc4ddb4c33/'),
 (2,655,700,raw+'materials/omsk-economy.pdf#page=106'),
 (6,654,704,raw+'materials/omsk-digital.pdf#page=43'),
 (7,654,704,gh+'blob/main/module-e/03-rollout.md'),
 (8,637,708,gh+'blob/main/module-e/model.py'),
 (9,650,710,gh+'tree/main/module-d')]
for ix,top,end,url in links:
    b=deck.pages[ix].mediabox
    a=float(b.width)/1280
    k=float(b.height)/720
    box=(55*a,(720-end)*k,(510 if ix==2 and top==206 else 1216)*a,(720-top)*k)
    deck.add_annotation(ix,Link(rect=box,url=url))
result=pdf/'21-PRESENTATION.pdf'
deck.write(result)
for name,n in [('PRESENTATION',10),('PROJECT',10),('TEXT',3)]:
    f=PdfReader(pdf/('21-'+name+'.pdf'))
    assert len(f.pages)==n and not f.is_encrypted
    text=[p.extract_text() for p in f.pages]
    assert all(len(t)>60 and '\ufffd' not in t for t in text)
    assert '283' in ''.join(text)
    compact=''.join(''.join(text).split())
    assert '17000' in compact and '41600' not in compact
    print(name,len(f.pages),sum(len(p.get('/Annots',[])) for p in f.pages),'links')

speakers=Counter()
speech=(here/'speech.md').read_text(encoding='utf-8')
secs=0
for n,person,t0,t1,line in re.findall(r'## (\d+)\. (.*?) +· +(\d+:\d+)–(\d+:\d+)\n([^\n]+)',speech):
    def sec(t):
        m,s=t.split(':')
        return int(m)*60+int(s)
    assert secs==sec(t0)
    secs=sec(t1)
    speakers[person]+=secs-sec(t0)
    print(n,person,len(line.split()),'words',secs-sec(t0),'s')
assert len(speakers)==5 and set(speakers.values())=={55} and secs==275
print('Speech:',secs,'s, transition buffer:',300-secs,'s')
