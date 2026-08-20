# -*- mode: python ; coding: utf-8 -*-
"""Сборка в один исполняемый файл.

QML, картинки и звуки не импортируются питоном, поэтому PyInstaller их не найдёт
сам: всё, что игра читает с диска в рантайме, перечислено здесь явно. Данные
кампании (`data/`) лежат рядом с проектом, а не внутри пакета, и добавляются
тем же списком.

    pyinstaller heavenly_flow.spec

Результат — `dist/HeavenlyFlow.exe`. Проверять обязательно на машине без Python:
собственная машина разработчика прощает недостающие зависимости.
"""

from pathlib import Path

PROJECT = Path(SPECPATH)

datas = [
    (str(PROJECT / "ui" / "qml"), "ui/qml"),
    (str(PROJECT / "ui" / "assets"), "ui/assets"),
]
if (PROJECT.parent / "data").is_dir():
    datas.append((str(PROJECT.parent / "data"), "data"))

a = Analysis(
    ["main.py"],
    pathex=[str(PROJECT)],
    binaries=[],
    datas=datas,
    # QtMultimedia подтягивается только через звук и попадает в сборку не всегда;
    # без него игра работает, но молча, а это не то, что мы собираем.
    hiddenimports=["PySide6.QtMultimedia"],
    hookspath=[],
    runtime_hooks=[],
    # Тяжёлые модули Qt, которых в игре нет. Каждый исключённый — десятки мегабайт.
    excludes=["PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.Qt3DCore",
              "PySide6.QtCharts", "PySide6.QtDataVisualization", "tkinter", "matplotlib"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="HeavenlyFlow",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    # Окно без консоли: чёрный терминал за игрой выглядит как ошибка сборки.
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
