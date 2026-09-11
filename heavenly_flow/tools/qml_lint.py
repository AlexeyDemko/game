"""Static checker for QML that needs neither Qt nor a display.

`tools/qml_smoke.py` is the real proof — it renders the windows. But it needs
PySide6, and on machines where PySide6 is missing (CI, a sandbox, a fresh
checkout) there is still one class of mistake worth catching for free: the ones
that are pure text. A stray brace, two objects with the same id, a component
whose file nobody added, an id referenced after a rename. QML reports all of
those at runtime as a silently empty panel rather than as a crash.

    python -m tools.qml_lint
    python -m tools.qml_lint --path ui/qml/AscensionWindow.qml

Deliberately conservative: it only reports things that are certainly wrong, so
a clean run means something.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Names that are always in scope inside a delegate or an expression.
AMBIENT = {
    "parent", "model", "modelData", "index", "console", "Math", "JSON", "Qt",
    "Date", "Number", "String", "Object", "Array", "Boolean", "undefined",
    "arguments", "print", "isNaN", "parseInt", "parseFloat",
    # Context properties installed by the Python bridges.
    "ascensionBridge", "companionBridge", "gameBridge", "mecultivateBridge",
}

# QML grouped properties: `font.pixelSize` is one property, not a reference to
# an object called `font`.
GROUPED = {
    "anchors", "font", "border", "easing", "sourceSize", "gradient", "layer",
    "origin", "transform", "scale", "rotation", "children", "background",
    "contentItem", "palette", "cursorPosition", "anchorsFill", "ScrollBar",
    "Layout", "implicitWidth", "implicitHeight",
}

# A leading dot means this is a member of something else, not a root name.
IDENTIFIER = re.compile(r"(?<![.\w])([a-z][A-Za-z0-9_]*)\s*\.")
ID_DECLARATION = re.compile(r"\bid\s*:\s*([A-Za-z_][A-Za-z0-9_]*)")
PROPERTY_DECLARATION = re.compile(
    r"^\s*(?:readonly\s+|default\s+)?property\s+[A-Za-z_<>\"][A-Za-z0-9_<>.\"]*\s+([A-Za-z_][A-Za-z0-9_]*)",
    re.MULTILINE)
FUNCTION_DECLARATION = re.compile(r"\bfunction\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)")
# Parameters of anonymous and arrow functions are in scope just like named ones.
# Without these two the checker reports every `filter(function(value) ...)` as a
# missing id, and a checker that cries wolf stops being read.
ANONYMOUS_FUNCTION = re.compile(r"\bfunction\s*\(([^)]*)\)")
ARROW_FUNCTION = re.compile(r"(?:\(([^)]*)\)|([A-Za-z_][A-Za-z0-9_]*))\s*=>")
VAR_DECLARATION = re.compile(r"\b(?:var|let|const)\s+([A-Za-z_][A-Za-z0-9_]*)")
SIGNAL_DECLARATION = re.compile(r"^\s*signal\s+([A-Za-z_][A-Za-z0-9_]*)", re.MULTILINE)
INLINE_COMPONENT = re.compile(r"^\s*component\s+([A-Za-z_][A-Za-z0-9_]*)\s*:", re.MULTILINE)
TYPE_USAGE = re.compile(r"(?:^|[\s:\[])([A-Z][A-Za-z0-9_]*)\s*\{")
IMPORT_LINE = re.compile(r'^\s*import\s+(?:"([^"]+)"|([A-Za-z0-9_.]+))', re.MULTILINE)

# Свойство, повторяющее член базового типа, не переопределяет его, а ломает
# загрузку компонента целиком: «data is a read-only property». Без PySide6 это
# видно только так, поэтому список членов QQuickItem держится здесь.
# Полноэкранный MouseArea, объявленный последним, перекрывает все метки: при
# равном z побеждает объявленный ниже, и щелчок по метке не доходит никогда.
# Без Qt это видно только так — по порядку объявлений и отсутствию z.
MOUSE_AREA = re.compile(r"\bMouseArea\s*\{")
FULL_FILL = re.compile(r"anchors\.fill\s*:\s*parent")
Z_ASSIGNMENT = re.compile(r"^\s*z\s*:", re.MULTILINE)

# Имя метода или свойства, занятое глобальной функцией JavaScript, роняет
# загрузку компонента с «Illegal method name». Ошибка приходит только из
# движка, поэтому без Qt она видна одним способом — списком.
JS_GLOBALS = {
    "escape", "unescape", "eval", "parseInt", "parseFloat", "isNaN",
    "isFinite", "encodeURI", "decodeURI", "encodeURIComponent",
    "decodeURIComponent", "print", "gc", "Math", "JSON", "Date", "Object",
    "Array", "String", "Number", "Boolean", "Function", "RegExp", "Error",
    "Promise", "Symbol", "Map", "Set", "arguments",
}

ITEM_MEMBERS = {
    "data", "children", "resources", "state", "states", "transitions", "parent",
    "childrenRect", "anchors", "baselineOffset", "clip", "focus", "activeFocus",
    "activeFocusOnTab", "rotation", "scale", "transformOrigin", "transform",
    "smooth", "antialiasing", "implicitWidth", "implicitHeight", "layer",
    "containmentMask", "enabled", "visible", "visibleChildren", "opacity",
    "width", "height", "x", "y", "z", "objectName",
}

# Types that come from the modules this project imports. Not exhaustive Qt —
# just what the project may legitimately use.
KNOWN_TYPES = {
    "ApplicationWindow", "Window", "Item", "Rectangle", "Text", "TextInput", "TextEdit",
    "Image", "AnimatedImage", "BorderImage", "MouseArea", "Canvas", "Column", "Row",
    "Grid", "Flow", "Repeater", "ListView", "GridView", "PathView", "ListModel",
    "ListElement", "Loader", "Component", "Connections", "Binding", "Timer",
    "Gradient", "GradientStop", "Shape", "ShapePath", "Flickable", "FocusScope",
    "State", "Transition", "PropertyChanges", "AnchorChanges", "Behavior",
    "NumberAnimation", "ColorAnimation", "PropertyAnimation", "SequentialAnimation",
    "ParallelAnimation", "PauseAnimation", "SmoothedAnimation", "SpringAnimation",
    "ScriptAction", "PropertyAction", "RotationAnimation", "RotationAnimator",
    "OpacityAnimator", "ScaleAnimator", "XAnimator", "YAnimator", "Animator",
    "Button", "Label", "ScrollView", "ScrollBar", "TabBar", "TabButton", "Slider",
    "CheckBox", "RadioButton", "ComboBox", "SpinBox", "TextField", "TextArea",
    "ToolTip", "Popup", "Dialog", "Menu", "MenuItem", "MenuSeparator", "StackView", "SwipeView",
    "ItemDelegate", "Switch", "ProgressBar", "BusyIndicator", "Frame", "Pane",
    "RowLayout", "ColumnLayout", "GridLayout", "StackLayout", "Layout",
    "SystemPalette", "FontLoader", "Shortcut", "DragHandler", "TapHandler",
    "ScrollIndicator", "PageIndicator", "Tumbler", "DelayButton", "RangeSlider",
    "HoverHandler", "WheelHandler", "PinchHandler",
    "Scale", "SoundEffect",
}


def _strip(source: str) -> str:
    """Remove comments and string bodies so braces inside them do not count."""
    result: list[str] = []
    index = 0
    quote = None
    while index < len(source):
        char = source[index]
        if quote:
            if char == "\\":
                result.append("  ")
                index += 2
                continue
            if char == quote:
                quote = None
            result.append(" " if char != "\n" else "\n")
            index += 1
            continue
        if char in "\"'":
            quote = char
            result.append(" ")
            index += 1
            continue
        if char == "/" and index + 1 < len(source) and source[index + 1] == "/":
            end = source.find("\n", index)
            end = len(source) if end < 0 else end
            result.append(" " * (end - index))
            index = end
            continue
        if char == "/" and index + 1 < len(source) and source[index + 1] == "*":
            end = source.find("*/", index)
            end = len(source) if end < 0 else end + 2
            result.append("".join(" " if row != "\n" else "\n" for row in source[index:end]))
            index = end
            continue
        result.append(char)
        index += 1
    return "".join(result)


def _line_of(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def check_file(path: Path, available_types: set[str]) -> list[str]:
    raw = path.read_text(encoding="utf-8")
    code = _strip(raw)
    problems: list[str] = []

    depth = 0
    for position, char in enumerate(code):
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth < 0:
                problems.append(f"{path.name}:{_line_of(code, position)}: лишняя закрывающая скобка")
                depth = 0
    if depth:
        problems.append(f"{path.name}: не закрыто {depth} блок(ов) — фигурные скобки не сходятся")

    seen: dict[str, int] = {}
    for match in ID_DECLARATION.finditer(code):
        name = match.group(1)
        line = _line_of(code, match.start())
        if name in seen:
            problems.append(f"{path.name}:{line}: id '{name}' уже объявлен на строке {seen[name]}")
        else:
            seen[name] = line

    local = {row.group(1) for row in INLINE_COMPONENT.finditer(code)}
    for match in TYPE_USAGE.finditer(code):
        name = match.group(1)
        if name in KNOWN_TYPES or name in available_types or name in local:
            continue
        problems.append(f"{path.name}:{_line_of(code, match.start())}: неизвестный тип '{name}' — нет такого .qml и нет в импортированных модулях")

    for match in IMPORT_LINE.finditer(code):
        relative = match.group(1)
        if relative and not (path.parent / relative).is_dir():
            problems.append(f"{path.name}:{_line_of(code, match.start())}: импортируется папка '{relative}', которой нет")

    areas = [match.start() for match in MOUSE_AREA.finditer(code)]
    if len(areas) > 1 and not Z_ASSIGNMENT.search(code):
        last = areas[-1]
        # Опасен только тот, кто лежит прямо в корневом элементе: он накрывает
        # весь файл. Вложенные MouseArea живут в своих поддеревьях и не мешают.
        at_root = code[:last].count("{") - code[:last].count("}") == 1
        if at_root and FULL_FILL.search(code[last:last + 400]):
            problems.append(
                f"{path.name}:{_line_of(code, last)}: MouseArea во весь корень объявлен "
                f"после других MouseArea и перекроет их — тем, кто выше, нужен z")

    for match in PROPERTY_DECLARATION.finditer(code):
        name = match.group(1)
        if name in ITEM_MEMBERS:
            problems.append(
                f"{path.name}:{_line_of(code, match.start())}: свойство '{name}' "
                f"повторяет член базового типа — компонент не загрузится")

    declared = set(seen)
    declared |= {row.group(1) for row in PROPERTY_DECLARATION.finditer(code)}
    declared |= {row.group(1) for row in SIGNAL_DECLARATION.finditer(code)}
    declared |= {row.group(1) for row in VAR_DECLARATION.finditer(code)}
    for match in FUNCTION_DECLARATION.finditer(code):
        if match.group(1) in JS_GLOBALS:
            problems.append(
                f"{path.name}:{_line_of(code, match.start())}: метод "
                f"'{match.group(1)}' повторяет глобальную функцию JavaScript — "
                f"компонент не загрузится (Illegal method name)")
        declared.add(match.group(1))
        declared |= {row.strip() for row in match.group(2).split(",") if row.strip()}
    for match in ANONYMOUS_FUNCTION.finditer(code):
        declared |= {row.strip() for row in match.group(1).split(",") if row.strip()}
    for match in ARROW_FUNCTION.finditer(code):
        group = match.group(1) if match.group(1) is not None else match.group(2)
        declared |= {row.strip() for row in group.split(",") if row.strip()}

    reported: set[str] = set()
    for match in IDENTIFIER.finditer(code):
        name = match.group(1)
        if name in declared or name in AMBIENT or name in GROUPED or name in reported:
            continue
        reported.add(name)
        problems.append(f"{path.name}:{_line_of(code, match.start())}: ссылка на '{name}.…', но такой id/свойство в файле не объявлены")

    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", action="append", help="проверить только эти файлы")
    args = parser.parse_args()

    qml_root = PROJECT_ROOT / "ui" / "qml"
    files = [Path(row) for row in args.path] if args.path else sorted(qml_root.rglob("*.qml"))
    available = {row.stem for row in qml_root.rglob("*.qml")}

    print("Heavenly Flow · статическая проверка QML (без Qt)")
    problems: list[str] = []
    for path in files:
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        found = check_file(path, available)
        marker = "✗" if found else "✓"
        try:
            shown = path.relative_to(PROJECT_ROOT)
        except ValueError:
            shown = path
        print(f"  {marker} {shown}")
        problems.extend(found)

    if problems:
        print("\nПроблемы:")
        for row in problems:
            print(f"  - {row}")
        return 1
    print("\nПроблем не найдено.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
