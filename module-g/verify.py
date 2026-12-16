"""Verify the submitted PDF locally. No network or running application required."""
import hashlib
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlparse

import pdfplumber
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output' / 'pdf' / '21-04.pdf'
CHAPTERS = [('01-spec', 5), ('03-tests', 10), ('05-install', 18),
            ('02-center', 22), ('04-cabinets', 26)]


def normal(s):
    return ''.join(unicodedata.normalize('NFC', s).split())


def check_chapters(text):
    # Compare every source paragraph with the text after font embedding and pagination.
    for name, first in CHAPTERS:
        md = (ROOT / 'module-g' / (name+'.md')).read_text(encoding='utf-8')
        for n, chapter in enumerate(re.split('(?m)^## ', md)[1:], first):
            flat = normal(text[n])
            for s in chapter.splitlines():
                if s.startswith(('<!--', chr(96)*3, '|---')):
                    continue
                s = re.sub(r'^(### |\- |> |\d+\. )', '', s).replace('**', '')
                for part in s.split('|'):
                    assert normal(part) in flat, (n, 'missing source text', part)
    assert 'ЛИСТ УТВЕРЖДЕНИЯ' in text[3] and 'Листов 6' in text[4]
    expected = ['Введение', 'Основания для разработки', 'Назначение разработки',
                'Требования к программе', 'Требования к программной документации',
                'Технико-экономические показатели', 'Стадии и этапы разработки',
                'Порядок контроля и приёмки']
    spec = ' '.join(text[n] for n in range(5, 10))
    for j, s in enumerate(expected, 1):
        assert normal(f'{j}. {s}') in normal(spec), s
    for j in range(1, 9):
        assert f'4.{j}.' in spec
    ids = []
    for n in range(12, 17):
        ids.extend(int(s) for s in re.findall(r'Т(\d\d) •', text[n]))
    assert ids == list(range(1, 26)), ids
    assert all(f'M0{i}' in text[13]+text[14] for i in range(1, 5))
    for code in ['Ф'+str(n) for n in range(1, 7)]+['Н'+str(n) for n in range(1, 5)]:
        assert code in spec and code in text[30], code
    for n in range(23, 28):
        assert 'ЭСКИЗ' in text[n], n
    for n, s in [(1, '7 из 39'), (11, 'С01–С07'), (17, 'PostgreSQL 18.1'),
                 (18, 'python module-g/check_db.py'), (23, '18 мая, 14:30'),
                 (24, '7 из 7'), (25, '27 из 27'), (26, '1–28 мая'),
                 (27, 'Поставка v2'), (28, 'Где сертификат'), (29, 'СП 2.2.4285-26')]:
        assert normal(s) in normal(text[n]), (n, s)
    for path in ('module-v/schema.sql', 'module-v/check.sql', 'module-g/boundaries.sql', 'module-g/maxim.sql'):
        data = (ROOT/path).read_bytes().replace(b'\r\n', b'\n')
        assert hashlib.sha256(data).hexdigest()[:12] in text[17], 'Stale protocol '+path


def check_links(pdf):
    ids = {p.indirect_reference.idnum: i for i, p in enumerate(pdf.pages, 1)}
    internal, external = 0, []
    targets = {}
    for n, p in enumerate(pdf.pages, 1):
        targets[n] = []
        w, h = float(p.mediabox.width), float(p.mediabox.height)
        assert abs(w-595.28) < .1 and abs(h-841.89) < .1
        rects = []
        for ref in p.get('/Annots', []):
            a = ref.get_object()
            assert a['/Subtype'] == '/Link'
            x, y, r, t = map(float, a['/Rect'])
            assert 0 <= x < r <= w and 0 <= y < t <= h
            for x1, y1, r1, t1 in rects:
                assert min(r, r1)-max(x, x1) <= .1 or min(t, t1)-max(y, y1) <= .1, (n, a)
            rects.append((x, y, r, t))
            if '/Dest' in a:
                dest = ids[a['/Dest'][0].idnum]
                assert dest != n, (n, 'self link')
                targets[n].append(dest)
                internal += 1
            else:
                uri = a['/A']['/URI']
                url = urlparse(uri)
                assert a['/A']['/S'] == '/URI' and url.scheme == 'https' and url.netloc
                external.append(uri)
        assert (1 if n == 2 else 2) in targets[n], (n, 'missing return')
        if 2 <= n < 30:
            assert n+1 in targets[n], n
        if n > 2:
            assert n-1 in targets[n], n
    assert {2, 3, 10, 18} <= set(targets[1])
    assert {3, 5, 6, 8, 10, 12, 14, 16, 17, 18, 20, 22, 24, 26, 27, 28, 29, 30} <= set(targets[2])
    assert {6, 7, 8, *range(12, 17), 18, 19, 20, 22, 23, 25, 26, 27} <= set(targets[30])
    assert len(set(external)) == len(external) == 18
    print(f'{internal} internal links verified, {len(external)} unique external HTTPS references (syntax only)')


def check_pdf(path):
    if not __debug__:
        raise RuntimeError('Run without -O')
    assert path.name == '21-04.pdf'
    pdf = PdfReader(path, strict=True)
    assert not pdf.is_encrypted and len(pdf.pages) == 30
    text = {n: p.extract_text() for n, p in enumerate(pdf.pages, 1)}
    for n, s in text.items():
        assert len(s) > 160 and not re.search('\ufffd|\\x00|TODO|FIXME|<!--', s), n
        if n > 1:
            assert f'{n:02d} / 30' in s
    check_chapters(text)
    check_links(pdf)
    with pdfplumber.open(path) as doc:
        for i, page in enumerate(doc.pages, 1):
            glyphs = [g for g in page.chars if g['text'].strip()]
            for g in glyphs:
                assert 37 <= g['x0'] < g['x1'] <= page.width-37, (i, g['text'], g['x1'])
                assert 12 <= g['top'] < g['bottom'] <= page.height-14, (i, g['text'])
            assert min(g['size'] for g in glyphs) >= 8.3, i
    print('T25 OK | 30 pages, 5 chapters, 25 cases + 4 extra SQL tests, 5 screen examples, embedded text and margins')
    print('SHA256', hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == '__main__':
    check_pdf(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT)
