"""Собирает отчёт из module-a/README.md. Каждый заголовок второго уровня открывает страницу."""

import re
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "module-a" / "README.md"
OUTPUT = ROOT / "output" / "pdf" / "21. Модуль А.pdf"
W, H = A4
LEFT = 40
WIDTH = W - 2 * LEFT
TOP, BOTTOM = H - 68, 61
INK = HexColor("#132F49")
TEXT = HexColor("#203A50")
MUTED = HexColor("#475F73")
TEAL = HexColor("#006E66")
LIGHT = HexColor("#E6F4F1")
PALE = HexColor("#F3F7FA")
LINE = HexColor("#D4E1E7")


def register_fonts():
    for folder, regular, bold in (
        ("C:/Windows/Fonts", "segoeui.ttf", "segoeuib.ttf"),
        ("/usr/share/fonts/truetype/dejavu", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
        ("/System/Library/Fonts/Supplemental", "Arial.ttf", "Arial Bold.ttf"),
    ):
        if all((Path(folder) / file).exists() for file in (regular, bold)):
            for name, file in (("Body", regular), ("Bold", bold)):
                pdfmetrics.registerFont(TTFont(name, str(Path(folder) / file)))
            pdfmetrics.registerFontFamily("Body", normal="Body", bold="Bold")
            return
    raise FileNotFoundError("Для отчёта нужен шрифт Segoe UI, DejaVu Sans или Arial.")


def rich_text(text):
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(text))
    return re.sub(
        r"\[([^\]]+)\]\((https://[^\s)]+)\)",
        lambda m: f'<a color="#006E66" href={quoteattr(m[2])}><u>{m[1]}</u></a>',
        text,
    )


def paragraph(text, size, leading=1.38, font="Body", color=TEXT):
    style = ParagraphStyle("p", fontName=font, fontSize=size, leading=size * leading,
                           textColor=color, splitLongWords=False)
    return Paragraph(rich_text(text), style)


def rows(block):
    data = [[s.strip() for s in line.strip("|").split("|")] for line in block.splitlines()]
    if not all(len(row) == len(data[0]) for row in data):
        raise ValueError(f"Проверьте число ячеек в таблице {data[0]}")
    return [data[0], *data[2:]]


def table(data, size):
    widths = {
        "Источник": (0.214, 0.374, 0.412),
        "Способ работы": (0.214, 0.374, 0.412),
        "Этап": (0.211, 0.374, 0.415),
        "Групп в проекте": (0.232, 0.17, 0.228, 0.37),
        "Показатель": (0.214, 0.445, 0.341),
    }[data[0][0]]
    cells = []
    for i, row in enumerate(data):
        cells.append([
            paragraph(s, size - (0.8 if i == 0 else 0.5), 1.29,
                      "Bold" if not i or not j else "Body",
                      TEAL if i and not j else INK)
            for j, s in enumerate(row)
        ])
    padding = (size - 9) * 1.25 + 4
    return Table(cells, colWidths=[w * WIDTH for w in widths], style=TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#DFEAF0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [PALE, HexColor("#FFFFFF")]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.45, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), padding),
        ("BOTTOMPADDING", (0, 0), (-1, -1), padding + 1),
    ]))


def chart(canvas, data, top):
    """По одному делению на проект или строку списка. Значения берём из таблицы."""
    for i, (label, part, total, share) in enumerate(data[1:]):
        part, total = int(part), int(total)
        if not (0 <= part <= total and total > 0):
            raise ValueError(label)
        if share != f"{100 * part / total:.1f} %".replace(".", ","):
            raise ValueError(f"Доля не совпадает с исходными числами. {label}")
        y = top - 19 - 54 * i
        canvas.setFillColor(INK)
        canvas.setFont("Bold", 11.6)
        canvas.drawString(LEFT, y, label)
        canvas.drawRightString(LEFT + WIDTH - 84, y, f"{part} из {total}")
        canvas.setFillColor(TEAL)
        canvas.setFont("Bold", 16)
        canvas.drawRightString(LEFT + WIDTH, y, share)
        step = (WIDTH + 2.4) / total
        for n in range(total):
            canvas.setFillColor(TEAL if n < part else LINE)
            canvas.roundRect(LEFT + step * n, y - 21, step - 2.4, 12, 1.4, fill=1, stroke=0)


def layout(section, size):
    title, *blocks = section.strip().split("\n\n")
    items = []

    def add(item, gap, kind="plain", pad=0):
        _, h = item.wrap(WIDTH - pad * 2, H)
        items.append((gap, h + pad * 2, kind, item, pad))

    add(paragraph(title, 24.7, 1.16, "Bold", INK), 0)
    for block in blocks:
        if block.startswith("### "):
            add(paragraph(block[4:], 14.4, 1.22, "Bold", TEAL), 14)
        elif block.startswith("> "):
            add(paragraph(block[2:], size + 0.35, 1.38, color=INK), 11, "quote", 12)
        elif block.startswith("|"):
            data = rows(block)
            if data[0][1:] == ["Часть", "Всего", "Доля"]:
                items.append((6, 54 * (len(data) - 1) - 5, "chart", data, 0))
            else:
                add(table(data, size), 8)
        else:
            add(paragraph(block, size), 8)
    return items


def draw_content(canvas, section):
    for quarter in range(46, 38, -1):
        items = layout(section, quarter / 4)
        remaining = TOP - BOTTOM - sum(g + h for g, h, *_ in items)
        if remaining >= 0:
            break
    else:
        raise ValueError(f"Сократите текст страницы «{section.splitlines()[0]}»")
    extra = min(7, remaining / (len(items) - 1))
    y = TOP
    for gap, height, kind, item, pad in items:
        y -= (gap + extra if gap else 0) + height
        if kind == "chart":
            chart(canvas, item, y + height)
            continue
        if kind == "quote":
            canvas.setFillColor(LIGHT)
            canvas.rect(LEFT, y, WIDTH, height, fill=1, stroke=0)
            canvas.setFillColor(TEAL)
            canvas.rect(LEFT, y, 3, height, fill=1, stroke=0)
        item.drawOn(canvas, LEFT + pad, y + pad)
    print(f"{section.splitlines()[0]} — кегль {quarter / 4:g}, нижнее поле {y:.0f} пт")


def frame(canvas, number, count):
    canvas.setFillColor(TEAL)
    canvas.setFont("Bold", 10)
    canvas.drawString(LEFT, H - 39, "ПРОЕКТИМ    /    iТИгры 2026")
    canvas.setFillColor(MUTED)
    canvas.drawRightString(W - LEFT, H - 39, "Модуль А    /    Анализ предметной области")
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.7)
    for y in (H - 51, 45):
        canvas.line(LEFT, y, W - LEFT, y)
    canvas.setFont("Body", 9.6)
    canvas.drawString(LEFT, 26, "Команда 21 «ПИН-код»     /     Омск, 15 декабря 2026 г.")
    canvas.setFont("Bold", 10)
    canvas.setFillColor(TEAL)
    canvas.drawRightString(W - LEFT, 26, f"{number:02}    /    {count:02}")


def build():
    register_fonts()
    title, *pages = SOURCE.read_text(encoding="utf-8-sig").split("\n## ")
    if not pages:
        raise ValueError("В исходнике пропущены заголовки второго уровня.")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    canvas = Canvas(str(OUTPUT), pagesize=A4, pageCompression=1, lang="ru-RU")
    canvas.setCreator("Проектим")
    canvas.setTitle(title.strip().removeprefix("# "))
    canvas.setAuthor("Команда 21 «ПИН-код»")
    canvas.setSubject(pages[0].splitlines()[0])
    for number, page in enumerate(pages, start=1):
        canvas.bookmarkPage(str(number))
        canvas.addOutlineEntry(page.splitlines()[0], str(number))
        frame(canvas, number, len(pages))
        draw_content(canvas, page)
        canvas.showPage()
    canvas.save()


if __name__ == "__main__":
    build()
