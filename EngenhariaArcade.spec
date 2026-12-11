# -*- mode: python ; coding: utf-8 -*-


from pathlib import Path
raiz = Path(SPECPATH)
recursos = [(str(p), str(p.relative_to(raiz).parent))
            for p in (raiz / 'assets').rglob('*')
            if p.is_file() and p.suffix.lower() in ('.png', '.wav', '.json', '.ttf', '.otf')
            and not {'originais', 'previews', '__pycache__'} & set(p.relative_to(raiz).parts)]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=recursos,
    hiddenimports=[],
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
    name='EngenhariaArcade',
    icon=str(raiz / 'assets/icons/engenharia_arcade.ico'),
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
)
