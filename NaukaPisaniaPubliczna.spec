# -*- mode: python ; coding: utf-8 -*-
import os
import sys

sys.path.insert(0, os.path.join(SPECPATH, "src"))
import wersja_exe

# Publiczny wariant bez binariów accessible-output2. NVDA DLL jest plikiem obok EXE.
licencje = os.path.join(SPECPATH, 'dist-publiczne', 'licencje')
licencje_datas = [(licencje, 'licencje')] if os.path.isdir(licencje) else []


a = Analysis(
    ['src/main.py'],
    pathex=[os.path.join(SPECPATH, "src")],
    binaries=[],
    datas=[('lekcje', 'lekcje'), ('PODRECZNIK.md', '.')] + [('store/publiczny.flag', '.')] + licencje_datas,
    hiddenimports=['win32com.client', 'pythoncom', 'pywintypes'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # NumPy jest zależnością wxPython, ale aplikacja nie używa jego API.
    excludes=['accessible_output2', 'libloader', 'platform_utils', 'numpy'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='NaukaPisania',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    icon=os.path.join(SPECPATH, 'assets', 'NaukaPisania.ico'),
    version=wersja_exe.informacje(),
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
