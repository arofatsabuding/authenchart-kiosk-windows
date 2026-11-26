# -*- mode: python ; coding: utf-8 -*-
# build:  .venv\Scripts\python.exe -m PyInstaller kiosk.spec --noconfirm --distpath dist-release --workpath build

a = Analysis(
    ['kiosk.py'],
    pathex=[],
    binaries=[],
    datas=[('overlay.js', '.')],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=['tkinter'],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='AuthenChartKiosk',
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=['logo.ico'],
)
