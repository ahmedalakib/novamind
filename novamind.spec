# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for building NovaMind.exe (onedir, windowed, no console)."""

from pathlib import Path

ROOT = Path(SPECPATH)

datas = [
    (str(ROOT / "assets" / "branding"), "assets/branding"),
]

hiddenimports = [
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "starlette.middleware",
    "starlette.middleware.base",
    "fastapi",
    "pydantic",
    "httpx",
    "sqlite3",
    "myai.api.server",
    "myai.api.routes",
    "myai.core.database",
    "myai.core.ollama_client",
    "myai.core.ollama_manager",
    "myai.core.single_instance",
    "myai.core.logger",
    "myai.services.memory_service",
    "myai.services.knowledge_service",
    "myai.services.tools_registry",
    "myai.services.file_service",
    "myai.ui.main_window",
]

excludes = [
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DRender",
    "PySide6.QtCharts",
    "PySide6.QtDataVisualization",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtQuickWidgets",
    "pytest",
    "tkinter",
]

a = Analysis(
    [str(ROOT / "myai" / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="NovaMind",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=str(ROOT / "assets" / "branding" / "novamind.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="NovaMind",
)
