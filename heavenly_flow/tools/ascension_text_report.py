"""Вычитка игровых строк без человека.

Текст — такая же часть механики, как число: игрок читает «ступень» и «уровень»
как разные вещи, а один и тот же результат, названный дважды по-разному,
выглядит как две системы. Этот отчёт не оценивает стиль. Он ловит ровно то, что
машина ловит лучше глаза: разнобой в терминах, английские остатки, кривую
типографику и слишком похожие друг на друга тексты.

    python -m tools.ascension_text_report
"""

from __future__ import annotations

import argparse
import ast
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Только то, что видит игрок: контент режима, движок и его окна.
SOURCES = (
    "core/ascension",
    "core/ascension_incremental.py",
    "ui/ascension_bridge.py",
    "ui/qml/AscensionWindow.qml",
    "ui/qml/ascension",
)

CYRILLIC = re.compile(r"[А-Яа-яЁё]")
PLACEHOLDER = re.compile(r"\{[^}]*\}")
QML_STRING = re.compile(r'"((?:[^"\\\n]|\\.)*)"')

# Слева — то, что писать нельзя, справа — почему.
FORBIDDEN = (
    (re.compile(r"Золотое Ядро"), "царство пишется «Золотое ядро»"),
    (re.compile(r"Зарождающаяся душа"), "царство пишется «Зарождающаяся Душа»"),
    (re.compile(r"Закалка Тела"), "царство пишется «Закалка тела»"),
    (re.compile(r"Собирание ци"), "царство пишется «Собирание Ци»"),
    (re.compile(r"уровень царства|уровня царства"), "у царства ступени, а не уровни"),
    (re.compile(r"ступень занятия|ступени занятия"), "у занятия уровни, а не ступени"),
    (re.compile(r"\bци\b"), "Ци — имя собственное силы, всегда с большой буквы"),
    (re.compile(r"\bдао\b"), "Дао — имя собственное, всегда с большой буквы"),
    (re.compile(r"реинкарнац|престиж|апгрейд|бонус|левел|скилл"),
     "чужой словарь: перерождение, наследие, усиление"),
    # Четыре характеристики — имена собственные. Со строчной буквы «дух» и
    # «постижение» читаются как обычные слова, и панель перестаёт совпадать с
    # текстом, который на неё ссылается.
    (re.compile(r"(?<![А-ЯЁа-яё])(постижени[ея]|духа?|ци)\s*(?:×|x|\+|−|-)\s*\d"),
     "характеристика в формуле пишется с большой буквы"),
    (re.compile(r"(?:[уУ]скоря|[уУ]силива|[пП]овыша|[рР]аст[иья]\w*|[дД]а[ёе]т|[дД]ают|[сС]нижа)"
                r"\w*\s+(постижени[ея]|дух[аи]?|ци|тел[ао])(?![а-яё])"),
     "характеристика пишется с большой буквы"),
    (re.compile(r"пут[иья]\s+(тела|души|духа)(?![а-яё])"),
     "путь Тела, путь Ци, путь Духа — с большой буквы"),
    # Игра говорит с игроком на «ты» либо безлично. Вежливое «вы» появляется
    # там, где текст писали как интерфейсную подсказку, и сразу выпадает из тона.
    (re.compile(r"(?<![А-ЯЁа-яё])[Вв](ы|ам|ас|ами|аш\w*)(?![а-яё])"),
     "обращение на «вы»: игра говорит на «ты» или безлично"),
    (re.compile(r"(?<![А-ЯЁа-яё])[А-Яа-яЁё]{3,}(?:ите|ьте|йте)(?![а-яё])"),
     "вежливое повеление: игра обращается на «ты»"),
    (re.compile(r"\(\s*[а-яё]{1,3}\s*\)|\([а-яё]\)"),
     "скобки вместо согласования: «воспоминание(й)» — не текст"),
)

TYPOGRAPHY = (
    (re.compile(r"\.\.\."), "многоточие — один знак …"),
    (re.compile(r"(?<=\s)-(?=\s)"), "тире — знак —, а не дефис"),
    (re.compile(r"[\"“”]"), "кавычки — «ёлочки»"),
    (re.compile(r"\s[,.;:!?]"), "пробел перед знаком препинания"),
    (re.compile(r"[а-яё]{2}  +[а-яё]{2}"), "двойной пробел"),
)


def python_strings(path: Path):
    """Строковые литералы без документации: docstring игрок не читает."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                docs.add(id(body[0].value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            if CYRILLIC.search(node.value):
                yield node.lineno, node.value


def qml_strings(path: Path):
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        code = line.split("//", 1)[0] if not line.strip().startswith("//") else ""
        for match in QML_STRING.finditer(code):
            if CYRILLIC.search(match.group(1)):
                yield number, match.group(1)


def collect() -> list[tuple[str, int, str]]:
    rows = []
    for entry in SOURCES:
        target = ROOT / entry
        paths = sorted(target.rglob("*.py")) + sorted(target.rglob("*.qml")) if target.is_dir() else [target]
        for path in paths:
            reader = python_strings if path.suffix == ".py" else qml_strings
            for number, text in reader(path):
                rows.append((str(path.relative_to(ROOT)), number, text))
    return rows


def similar_pairs(rows, threshold: float) -> list[tuple[str, str, float]]:
    """Две реплики, похожие как близнецы, читаются как одна и та же."""
    long_rows = [row for row in rows if len(row[2]) >= 60]
    pairs = []
    for i in range(len(long_rows)):
        for j in range(i + 1, len(long_rows)):
            ratio = SequenceMatcher(None, long_rows[i][2], long_rows[j][2]).ratio()
            if ratio >= threshold:
                pairs.append((f"{long_rows[i][0]}:{long_rows[i][1]}",
                              f"{long_rows[j][0]}:{long_rows[j][1]}", ratio))
    return sorted(pairs, key=lambda row: -row[2])


def opening_words(rows) -> Counter:
    counter = Counter()
    for _, _, text in rows:
        if len(text) < 40:
            continue
        first = re.sub(r"[^А-Яа-яЁё]", "", text.split(" ", 1)[0]).lower()
        if first:
            counter[first] += 1
    return counter


def problems() -> list[tuple[str, int, str, str]]:
    """Жёсткие нарушения: термины, типографика, английские остатки."""
    found = []
    for path, number, text in collect():
        stripped = PLACEHOLDER.sub("", text)
        for pattern, reason in FORBIDDEN + TYPOGRAPHY:
            if pattern.search(stripped):
                found.append((path, number, reason, text))
        if re.search(r"[A-Za-z]{2,}", stripped):
            found.append((path, number, "английский остаток", text))
    return found


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--similar", type=float, default=.62,
                        help="порог похожести двух текстов")
    args = parser.parse_args()
    rows = collect()
    print("Путь Вознесения · вычитка текста")
    print(f"  игровых строк: {len(rows)}")

    problems = 0
    for label, checks in (("Термины", FORBIDDEN), ("Типографика", TYPOGRAPHY)):
        found = []
        for path, number, text in rows:
            stripped = PLACEHOLDER.sub("", text)
            for pattern, reason in checks:
                if pattern.search(stripped):
                    found.append((path, number, reason, text))
        problems += len(found)
        print(f"\n{label}: {len(found)}")
        for path, number, reason, text in found[:40]:
            print(f"  {path}:{number}  {reason}\n      {text[:96]}")

    latin = []
    for path, number, text in rows:
        stripped = PLACEHOLDER.sub("", text)
        if re.search(r"[A-Za-z]{2,}", stripped):
            latin.append((path, number, text))
    problems += len(latin)
    print(f"\nАнглийские остатки: {len(latin)}")
    for path, number, text in latin[:20]:
        print(f"  {path}:{number}  {text[:96]}")

    pairs = similar_pairs(rows, args.similar)
    print(f"\nСлишком похожие тексты (порог {args.similar}): {len(pairs)}")
    for left, right, ratio in pairs[:20]:
        print(f"  {ratio:.2f}  {left}  ~  {right}")

    starts = [(word, count) for word, count in opening_words(rows).most_common(8) if count >= 4]
    print("\nОдинаковые зачины")
    if starts:
        for word, count in starts:
            print(f"  «{word}…» — {count} раз")
    else:
        print("  нет")

    # Похожесть и повторяющиеся зачины — повод посмотреть, а не приговор: два
    # предупреждения об одном и том же сбросе обязаны звучать одинаково.
    print("\nПроблем не найдено." if not problems else f"\nК правке: {problems}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
