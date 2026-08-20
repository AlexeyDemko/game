"""Лист печатей: как выглядят все двенадцать клеток матрицы.

Печать появляется только с Золотого ядра, поэтому увидеть двенадцать вариантов
в игре означало бы двенадцать раз дойти до Ядра. Этот лист рисует их разом, по
тем же правилам, что и `ui/qml/ascension/CoreSigil.qml`: форма от пути, знак и
цвет от ремесла.

    python -m tools.ascension_sigil_sheet [--out .artifacts/sigils.png]

Инструмент для глаза, а не для игры: он ничего не проверяет и ни на что не
влияет, но позволяет судить о картинке, не играя восемь часов.
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core.ascension.paths import PATHS
from core.ascension.techniques import COLUMN_TITLES, MATRIX
from core.ascension.visuals import craft_mark, scene

CELL = 190
# Кириллица во встроенном шрифте PIL отсутствует; без настоящего файла подписи
# превращаются в квадраты, и лист становится бесполезен.
FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "C:/Windows/Fonts/georgia.ttf",
    "C:/Windows/Fonts/arial.ttf",
)


def font(size: int):
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()
PAPER = (239, 231, 214)
INK = (63, 76, 71)
DIM = (138, 125, 105)


def rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def draw_seal(draw: ImageDraw.ImageDraw, cx: float, cy: float, radius: float,
              kind: str, mark: str, tone: tuple[int, int, int]) -> None:
    faded = .72 if mark == "broken" else 1.0
    outer = tone + (int(255 * .85 * faded),)
    inner = tone + (int(255 * .55 * faded),)
    width = 2 if mark != "broken" else 1

    def ring(r: float, colour, start=0.0, end=360.0):
        box = (cx - r, cy - r, cx + r, cy + r)
        draw.arc(box, start, end, fill=colour, width=width)

    if kind == "faceted":
        for sides, r, colour in ((7, radius, outer), (5, radius * .58, inner)):
            points = [(cx + math.cos(math.tau * i / sides - math.pi / 2) * r,
                       cy + math.sin(math.tau * i / sides - math.pi / 2) * r) for i in range(sides + 1)]
            draw.line(points, fill=colour, width=width, joint="curve")
        for k in range(7):
            a = math.tau * k / 7 - math.pi / 2
            draw.line([(cx + math.cos(a) * radius, cy + math.sin(a) * radius),
                       (cx + math.cos(a) * radius * .3, cy + math.sin(a) * radius * .3)], fill=outer, width=width)
    elif kind == "rings":
        for i in range(3):
            gap = math.degrees(.5 + i * .35)
            ring(radius * (1 - i * .17), outer, gap, gap + math.degrees(math.pi * 1.62))
        for i in range(2):
            gap = math.degrees(1.1 + i * .4)
            ring(radius * (.5 - i * .16), inner, gap, gap + math.degrees(math.pi * 1.62))
    else:
        ring(radius, outer)
        for i in range(-3, 4):
            y = cy + i * radius * .22
            half = math.sqrt(max(0.0, radius * radius * .62 - (i * radius * .22) ** 2))
            draw.line([(cx - half, y), (cx + half, y)], fill=inner, width=1)

    if mark == "embers":
        for i in range(9):
            a = math.tau * i / 9 + math.pi / 18
            r = radius * (1.02 if i % 2 == 0 else .9)
            size = 3.0 if i % 2 == 0 else 1.9
            x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
            draw.ellipse((x - size, y - size, x + size, y + size), fill=tone + (200,))
    elif mark == "glyphs":
        for k in range(16):
            g = math.tau * k / 16
            length = 8 if k % 4 == 0 else 5
            draw.line([(cx + math.cos(g) * (radius + 1), cy + math.sin(g) * (radius + 1)),
                       (cx + math.cos(g) * (radius + 1 + length), cy + math.sin(g) * (radius + 1 + length))],
                      fill=outer, width=width)
    elif mark == "broken":
        draw.line([(cx, cy + radius * .72), (cx, cy + radius * 1.28)], fill=tone + (130,), width=width)


def build() -> Image.Image:
    columns = ("pure", "alchemy", "scripts", "yin")
    width = CELL * (len(columns) + 1)
    height = CELL * (len(PATHS) + 1)
    sheet = Image.new("RGB", (width, height), PAPER)
    draw = ImageDraw.Draw(sheet, "RGBA")
    for index, column in enumerate(columns):
        title = COLUMN_TITLES[column].replace(" и ", "\nи ")
        draw.multiline_text((CELL * (index + 1) + CELL / 2, CELL - 46), title, fill=INK,
                            font=font(16), anchor="ma", align="center", spacing=4)
    for row, (path_id, path) in enumerate(PATHS.items()):
        draw.text((14, CELL * (row + 1) + CELL / 2 - 10), path["short"], fill=INK, font=font(16))
        for index, column in enumerate(columns):
            cell = MATRIX[(path_id, column)]
            look = scene(path_id, 3, 40.0, 90.0, 16.0, False, cell.definition_id)
            draw_seal(draw, CELL * (index + 1) + CELL / 2, CELL * (row + 1) + CELL / 2, CELL * .32,
                      path["sigil"], craft_mark(cell.definition_id)["mark"], rgb(look["sigilTone"]))
            draw.text((CELL * (index + 1) + CELL / 2, CELL * (row + 2) - 30), cell.name, fill=DIM,
                      font=font(12), anchor="ma")
    return sheet


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=".artifacts/sigils.png")
    args = parser.parse_args()
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    build().save(target)
    print(f"Лист печатей: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
