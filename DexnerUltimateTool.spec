# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

# Pozor: firebase_admin_key.json sa ZAMERNE nebalí do .exe (obsahuje admin prava).
# Kluc patri len na admin PC do %APPDATA%\DexnerUltimateTool\firebase_admin_key.json
datas = [('i18n.py', '.'), ('ticket.py', '.'), ('admin.py', '.'), ('auth.py', '.'), ('login_window.py', '.'), ('updater.py', '.'), ('update_window.py', '.'), ('firebase_config.json', '.')]
binaries = []
hiddenimports = ['firebase_admin', 'firebase_admin.firestore', 'firebase_admin.credentials', 'google.cloud.firestore', 'google.auth']
tmp_ret = collect_all('customtkinter')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['wincleaner.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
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
    name='DexnerUltimateTool',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['icon.ico'],
)
