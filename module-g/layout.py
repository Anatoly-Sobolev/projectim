"""Drawing and pagination for the Russian A4 edition of the module G report."""
from html import escape
from pathlib import Path
import os
import re

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph

FONT = Path(os.getenv('PROJECTIM_FONTS', 'C:/Windows/Fonts'))
for key, name in [('S', 'segoeui.ttf'), ('B', 'segoeuib.ttf'), ('L', 'segoeuil.ttf')]:
    fm.registerFont(TTFont(key, str(FONT / name)))
fm.registerFontFamily('S', normal='S', bold='B', italic='S', boldItalic='B')

W, H = A4
X = 44
R = W - X
Z = R - X
PAGES = 30
NAVY, INK, SLATE = '#112F47', '#18364A', '#425D70'
SEA, MINT, OCEAN = '#006958', '#CCF4E2', '#0E4F68'
GOLD, AMBER = '#FAC778', '#854407'
BLUE, WHITE = '#364E91', '#FFFFFF'
PALE, RULE, ICE = '#EAF6F2', '#CADAE0', '#F3F7F9'


def box(c, x, top, w, h, color=WHITE, radius=0, border=None):
    c.setFillColor(HexColor(color))
    c.setStrokeColor(HexColor(border or color))
    c.setLineWidth(.65)
    c.roundRect(x, H-top-h, w, h, radius, stroke=int(bool(border)), fill=1)


def line(c, x, y, x2, y2, color=RULE, width=.7):
    c.setLineWidth(width)
    c.setStrokeColor(HexColor(color))
    c.line(x, H-y, x2, H-y2)


def text(c, x, top, s, size=11, font='S', color=INK, align='left', limit=None):
    if limit:
        size = min(size, size*limit/max(1, fm.stringWidth(s, font, size)))
    assert size >= 8.3, (s, size)
    c.setFillColor(HexColor(color))
    c.setFont(font, size)
    fn = {'left': c.drawString, 'center': c.drawCentredString, 'right': c.drawRightString}[align]
    fn(x, H-top-size, s)


def link(c, target, x, y, w, h):
    rect = (x, H-y-h, x+w, H-y)
    if isinstance(target, str):
        c.linkURL(target, rect, relative=0, thickness=0)
    else:
        c.linkAbsolute('', 'p'+str(target), Rect=rect, thickness=0)


def arrow(c, x, y, col=SEA, scale=1):
    line(c, x-12*scale, y, x, y, col, 1.25)
    for d in (-1, 1):
        line(c, x, y, x-4.5*scale, y+d*4.5*scale, col, 1.25)


def begin(c, n, title, level=0):
    c.bookmarkPage('p'+str(n))
    c.addOutlineEntry(f'{n:02d}   {title}', 'p'+str(n), level, closed=False)


def footer(c, n):
    y = H-46
    line(c, X, y-5, R, y-5)
    text(c, X, y+6, 'ПИН-код   /   21', 9.5, 'B', SLATE)
    text(c, W/2, y+6, ('К содержанию' if n != 2 else 'К обложке'), 10, 'B', SEA, 'center')
    link(c, 2 if n != 2 else 1, W/2-60, y-1, 120, 27)
    if n > 2:
        text(c, R-117, y+6, 'Назад', 9.5, 'S', SEA)
        link(c, n-1, R-127, y-1, 49, 27)
    if n < PAGES:
        text(c, R-75, y+6, 'Далее', 9.5, 'S', SEA)
        link(c, n+1, R-78, y-1, 37, 27)
    text(c, R, y+6, f'{n:02d} / {PAGES}', 9.5, 'B', NAVY, 'right')


def header(c, n, sec, title, col, sub='', level=0, outline=None):
    begin(c, n, outline or title, level)
    box(c, X, 32, 4, 14, col)
    text(c, X+12, 31, sec.upper(), 9.6, 'B', col, limit=347)
    text(c, R, 31, sub or 'ПРОЕКТИМ    /    МОДУЛЬ Г', 9.2, 'B', SLATE, 'right')
    text(c, X, 58, title, 23, 'B', NAVY, limit=Z)
    line(c, X, 99, R, 99)
    footer(c, n)


def para(s, size, width, lead=1.40, color=INK, bold=False):
    s = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', escape(s))
    s = re.sub(r'(?<!\w)([АВКСУИвкисуао]) ', r'\1&#160;', s)
    style = ParagraphStyle('p', fontName='B' if bold else 'S', fontSize=size,
                           leading=size*lead, textColor=HexColor(color),
                           splitLongWords=False, spaceBefore=0, spaceAfter=0)
    p = Paragraph(s, style)
    p.wrap(width, 3000)
    return p


def write(c, p, x, top):
    p.drawOn(c, x, H-top-p.height)


# Short reconstructions of the proposed screens. Every value also appears in the text.
VIEWS = {
    'calendar': ('Календарь   /   П01', 'Перенос защиты', 'Дата и время по Омску',
                 [('Текущая  •  v1', '17 мая, 10:00', 'Архив после переноса'),
                  ('Новая  •  v2', '18 мая, 14:30', 'Причина · Новый слот'),
                  ('Будут оповещены', '7 участников', 'А — 4     Б — 1     В — 2')]),
    'notice': ('П01   /   Оповещения', 'Журнал отправки', 'Версия 2',
               [('09:15   /   С07', '6 из 7', 'Нет квитанции С07'),
                ('Повтор   /   С07', 'Попытка 2', 'Тот же адресат'),
                ('09:20   /   С07', '7 из 7', 'Квитанция получена')]),
    'sheet': ('Документы   /   Группа А', 'Лист А', 'До 25 мая, 16:00',
              [('Черновик', '1 из 27', 'С04 готов'),
               ('Проверить ещё', '26 строк', 'С01 · Нет отзыва'),
               ('Полный пример', '27 из 27', 'Можно выпускать')]),
    'student': ('Мои проекты   /   П01', 'Расписание С04', 'Весна 2027',
                [('Работа', '17 мая, 09:00', 'Срок загрузки'),
                 ('Защита  •  v2', '18 мая, 14:30', 'По Омску'),
                 ('Моя практика', '1–28 мая', 'Личный период')]),
    'delivery': ('Мой заказ   /   П01', 'Сервис импорта', 'Журнал поставок',
                 [('Поставка v1', 'Возвращена', 'Требуется доработка'),
                  ('Проверка', '39 строк', 'Повтор · 0 новых'),
                  ('Поставка v2', 'Принята', 'Основание сохранено')]),
}


def view(c, y, key):
    crumb, title, meta, cells = VIEWS[key]
    box(c, X, y, Z, 126, WHITE, 6, RULE)
    box(c, X, y, Z, 28, NAVY, 6)
    box(c, X, y+19, Z, 9, NAVY)
    text(c, X+13, y+6, crumb, 10, 'B', WHITE)
    text(c, R-13, y+6, 'ЭСКИЗ', 9, 'B', MINT, 'right')
    text(c, X+13, y+33, title, 12, 'B', NAVY)
    text(c, R-13, y+35, meta, 9.7, 'S', SLATE, 'right')
    w = (Z-26)/3
    for j, (name, value, note) in enumerate(cells):
        x = X+13+j*w
        if j:
            line(c, x-4, y+60, x-4, y+113)
        text(c, x+4, y+56, name, 9.6, 'S', SLATE)
        text(c, x+4, y+73, value, 14, 'B', SEA if j else NAVY, limit=w-10)
        text(c, x+4, y+97, note, 9.4, 'S', SLATE, limit=w-10)


def parse(body):
    for block in body.strip().split('\n\n'):
        block = block.strip()
        if block.startswith('### '):
            yield 'h', block[4:]
        elif block.startswith('|'):
            rows = [[s.strip() for s in r.strip('|').split('|')] for r in block.splitlines()]
            yield 't', [rows[0], *rows[2:]]
        elif block.startswith('<!-- view:'):
            yield 'v', block[10:].split()[0]
        elif block.startswith('> '):
            yield 'q', block[2:]
        elif block.startswith(chr(96)*3):
            yield 'code', block.splitlines()[1:-1]
        elif re.match(r'^(\d+\. |\- )', block):
            for row in block.splitlines():
                marker, value = row.split(' ', 1)
                yield 'li', (marker.rstrip('.'), value)
        elif block:
            yield 'p', block.replace('\n', ' ')


def widths(head):
    if len(head) == 6:
        return [.10, .16, .14, .17, .15, .28]
    # The first column holds labels in some tables and long descriptions in others.
    return {'Код': [.10, .44, .46], 'Допущение': [.42, .58],
            'Срок': [.19, .36, .45], 'Группа': [.18, .60, .22],
            'Набор': [.23, .77], 'Проверка': [.21, .37, .42],
            'Когда': [.23, .77], 'Роль': [.22, .40, .38]}[head[0]]


def table(rows, size):
    fractions = widths(rows[0])
    layout = []
    for i, row in enumerate(rows):
        assert len(row) == len(fractions)
        cells = []
        for j, s in enumerate(row):
            p = para(s, size-.65, Z*fractions[j]-16, 1.31,
                     WHITE if not i else NAVY if not j else INK, i*j == 0)
            cells.append((Z*fractions[j], p))
        layout.append((max(p.height for w, p in cells) + (11 if not i else 15), cells))
    return layout


def measure(blocks, size):
    result = []
    prev = ''
    for tag, val in blocks:
        gap = 0 if not prev else 5 if prev == 'h' else 14 if tag == 'h' else 6 if tag == prev == 'li' else 10
        if tag == 't':
            val = table(val, size)
            h = sum(k for k, _ in val)
        elif tag == 'v':
            h = 126
        elif tag == 'code':
            h = len(val)*15+18
        elif tag == 'h':
            h = size*1.52
        elif tag == 'li':
            val = val[0], para(val[1], size, Z-23)
            h = val[1].height
        elif tag == 'q':
            val = para(val, size-.2, Z-31, 1.37, '#16483F')
            h = val.height+21
        else:
            val = para(val, size, Z)
            h = val.height
        result.append((tag, gap, h, val))
        prev = tag
    return result


def flow(c, n, body, col):
    blocks = list(parse(body))
    space = H-213
    for q in range(49, 38, -1):
        fs = q/4
        layout = measure(blocks, fs)
        gaps = sum(g for t, g, h, data in layout)
        height = sum(h for t, g, h, data in layout)
        if height+gaps*.86 <= space:
            break
    else:
        raise ValueError(f'Page {n} overfull, {height + gaps:.1f} pts')
    mult = min(1.63, (space-height)/gaps)
    y = 112
    for tag, gap, h, data in layout:
        y += gap*mult
        if tag == 'h':
            text(c, X, y-2, data, fs+1.65, 'B', col, limit=Z)
        elif tag == 'v':
            view(c, y, data)
        elif tag == 't':
            pos = y
            for i, (ht, cells) in enumerate(data):
                box(c, X, pos, Z, ht, col if i == 0 else ICE if i % 2 else WHITE)
                x = X
                for w, p in cells:
                    write(c, p, x+8, pos+(ht-p.height)/2-1)
                    x += w
                pos += ht
                if i:
                    line(c, X, pos, R, pos)
        elif tag == 'q':
            box(c, X, y, Z, h, PALE, 3)
            box(c, X, y, 3, h, SEA)
            write(c, data, X+15, y+9)
        elif tag == 'li':
            k, p = data
            if k == '-':
                box(c, X+3, y+fs*.55, 5, 5, col, 2.5)
            else:
                text(c, X, y, k+'.', fs, 'B', col)
            write(c, p, X+23, y)
        elif tag == 'code':
            box(c, X, y, Z, h, NAVY, 4)
            for i, s in enumerate(data):
                text(c, X+15, y+8+15*i, s, 10.8, 'S', WHITE if i < len(data)-1 else MINT)
        else:
            write(c, data, X, y)
        y += h
    assert y <= H-68
    print(f'p.{n:02d}  {fs:5.2f} pt   {H-y-51:4.0f} pt free')
    return y
