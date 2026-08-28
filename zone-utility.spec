# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for Zone Utility (Windows onedir)."""

from pathlib import Path

ROOT = Path(SPECPATH)
ICON_PNG = ROOT / "assets" / "zone-utility-icon.png"
ICON_ICO = ROOT / "assets" / "zone-utility-icon.ico"

a = Analysis(
    [str(ROOT / "run.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[(str(ICON_PNG), "assets")],
    hiddenimports=[
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "shiboken6",
        "app",
        "app.main_window",
        "app.conflict_dialog",
        "app.theme",
        "app.worker",
        "core",
        "core.paths",
        "core.repak",
        "core.merge",
        "core.cfg",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "numpy",
        "PIL",
        "pytest",
        "unittest",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ZoneUtility",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=str(ICON_ICO) if ICON_ICO.exists() else str(ICON_PNG),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="ZoneUtility",
)
