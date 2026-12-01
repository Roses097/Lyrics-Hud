# -*- mode: python ; coding: utf-8 -*-
import subprocess

try:
    version = subprocess.check_output(
        ['git', 'describe', '--tags', '--abbrev=0'],
        text=True
    ).strip().lstrip('v')
except Exception:
    version = '0.0.0'
    
    


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('song_data.scpt', '.')],
    hiddenimports=['AppKit', 'Foundation'],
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
    [],
    exclude_binaries=True,
    name='Lyrics',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Lyrics',
)

app = BUNDLE(
    coll,
    name='Lyrics.app',
    icon=None,
    bundle_identifier='com.roses097.lyrics-hud',
    info_plist={
        'CFBundleShortVersionString': '1.2.0',
        'CFBundleVersion': '1.2.0',
        'NSAppleEventsUsageDescription': 'Lyrics needs to read the currently playing song and timestamp from Apple Music.',
        'NSHighResolutionCapable': True,
    },
)