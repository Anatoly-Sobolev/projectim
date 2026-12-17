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
# Impress создаёт закладки «Страница N». Оставляем один набор с именами докладчиков.
deck.root_object.pop('/Outlines', None)
deck.add_metadata({'/Title':'Единый проектный центр. Проекты с компаниями на весь семестр',
                   '/Author':'Команда № 21 «ПИН-код»', '/Subject':'iТИгры 2026. Цифровая трансформация'})
gh = 'https://github.com/Anatoly-Sobolev/projectim/'
raw = 'https://raw.githubusercontent.com/Anatoly-Sobolev/projectim/main/'
links = [
 (0,60,546,598,605,raw+'materials/omsk-digital.pdf#page=8'),
 (1,60,610,1218,644,gh+'blob/main/module-a/calculations.md'),
 (2,60,105,1218,150,gh+'blob/main/materials/case.docx'),
 (2,60,534,1218,571,'https://base.garant.ru/411226069/53f89421bbdaf741eb2d1ecc4ddb4c33/'),
 (2,60,611,1218,644,raw+'materials/omsk-economy.pdf#page=106'),
 (3,60,611,784,644,gh+'tree/main/module-d'),
 (4,60,611,1218,644,gh+'blob/main/module-e/02-product.md'),
 (5,60,611,1218,644,gh+'blob/main/module-e/02-product.md'),
 (6,60,611,1218,644,raw+'materials/omsk-digital.pdf#page=43'),
 (7,60,141,710,577,gh+'blob/main/module-e/03-rollout.md'),
 (7,728,148,1218,536,gh+'blob/main/module-e/05-finance.md'),
 (8,628,143,1218,529,gh+'blob/main/module-e/model.py'),
 (8,60,552,1218,644,raw+'materials/omsk-digital.pdf#page=7'),
 (9,60,146,735,252,gh+'blob/main/output/pdf/21-PROJECT.pdf')]
for ix,left,top,right,end,url in links:
    b=deck.pages[ix].mediabox
    a=float(b.width)/1280
    k=float(b.height)/720
    box=(left*a,(720-end)*k,right*a,(720-top)*k)
    deck.add_annotation(ix,Link(rect=box,url=url))
speech=(here/'speech.md').read_text(encoding='utf-8')
turns=re.findall(r'## (\d+)\. (.*?) +· +(\d+:\d+)–(\d+:\d+)\n([^\n]+)',speech)
assert len(turns)==len(deck.pages)==10
for i, (n,person,_,_,_) in enumerate(turns,1):
    assert int(n)==i
    page=deck.pages[i-1]
    content=' '.join(page.extract_text().split())
    footer=f'Единый проектный центр Команда № 21 «ПИН-код» {person} {i:02} / {len(turns)}'
    assert content.count(footer)==1, (i,content[-105:])
    deck.add_outline_item(f'{i:02}. {person}',i-1)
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
    assert 'СибАДИ' in compact and 'цифровойтрансформации' in compact.lower()
    if name=='PRESENTATION':
        assert len(f.outline)==n
        assert [f.get_destination_page_number(item) for item in f.outline]==list(range(n))
        assert 'окуп' not in compact.lower() and 'СибАДИ' in text[8]
        assert 'Цифровая трансформация' in text[2] and '283' in text[2]
    print(name,len(f.pages),sum(len(p.get('/Annots',[])) for p in f.pages),'links')

speakers=Counter()
secs=0
for n,person,t0,t1,line in turns:
    def sec(t):
        m,s=t.split(':')
        return int(m)*60+int(s)
    assert secs==sec(t0)
    secs=sec(t1)
    speakers[person]+=secs-sec(t0)
    print(n,person,len(line.split()),'words',secs-sec(t0),'s')
assert len(speakers)==5 and set(speakers.values())=={55} and secs==275
print('Speech:',secs,'s, transition buffer:',300-secs,'s')
