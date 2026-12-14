# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec untuk Aplikasi Penyusun Jadwal Pelajaran Otomatis."""
from PyInstaller.utils.hooks import collect_all

ortools_datas, ortools_binaries, ortools_hidden = collect_all("ortools")

a = Analysis(
    ["../app.py"],
    pathex=[".."],
    binaries=ortools_binaries,
    datas=[*ortools_datas, ("jadwal_icon.ico", "packaging")],
    hiddenimports=[
        "openpyxl",
        "reportlab",
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        *ortools_hidden,
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["PySide6.QtWebEngine", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="JadwalinSekolah",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    icon="jadwal_icon.ico",
)
