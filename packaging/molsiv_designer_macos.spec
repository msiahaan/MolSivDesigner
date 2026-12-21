# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for MolSivDesigner.app on macOS (Apple Silicon / arm64)."""

from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT_DIR = Path(SPECPATH).resolve().parent
SRC_DIR = ROOT_DIR / "src"

cp_datas, cp_binaries, cp_hiddenimports = collect_all("CoolProp")
pf_datas, pf_binaries, pf_hiddenimports = collect_all("pyfluids")

EXCLUDES = [
    "tkinter",
    "unittest",
    "pytest",
    "_pytest",
    "pygments",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtWebChannel",
    "PySide6.QtWebSockets",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtQuickWidgets",
    "PySide6.QtQuickControls2",
    "PySide6.QtQuick3D",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DRender",
    "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic",
    "PySide6.Qt3DExtras",
    "PySide6.Qt3DAnimation",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtSpatialAudio",
    "PySide6.QtCharts",
    "PySide6.QtGraphs",
    "PySide6.QtGraphsWidgets",
    "PySide6.QtDataVisualization",
    "PySide6.QtNetwork",
    "PySide6.QtNetworkAuth",
    "PySide6.QtSql",
    "PySide6.QtBluetooth",
    "PySide6.QtNfc",
    "PySide6.QtPositioning",
    "PySide6.QtLocation",
    "PySide6.QtSensors",
    "PySide6.QtSerialPort",
    "PySide6.QtSerialBus",
    "PySide6.QtDesigner",
    "PySide6.QtHelp",
    "PySide6.QtTest",
    "PySide6.QtUiTools",
    "PySide6.QtXml",
    "PySide6.QtStateMachine",
    "PySide6.QtScxml",
    "PySide6.QtRemoteObjects",
    "PySide6.QtTextToSpeech",
    "PySide6.QtHttpServer",
    "PySide6.QtDBus",
]

DATAS = [
    (str(SRC_DIR / "molsiv_designer" / "data" / "components.json"), "molsiv_designer/data"),
    (str(SRC_DIR / "molsiv_designer" / "data" / "sieves.json"), "molsiv_designer/data"),
    (str(SRC_DIR / "molsiv_designer" / "reports" / "template.html.j2"), "molsiv_designer/reports"),
    (str(ROOT_DIR / "USER_GUIDE.md"), "."),
    (str(ROOT_DIR / "assets" / "molsiv_designer.ico"), "assets"),
]

ICNS_PATH = ROOT_DIR / "assets" / "molsiv_designer.icns"

a = Analysis(
    [str(ROOT_DIR / "main.py")],
    pathex=[str(SRC_DIR)],
    binaries=cp_binaries + pf_binaries,
    datas=DATAS + cp_datas + pf_datas,
    hiddenimports=[
        "jinja2.ext",
        "CoolProp",
        "CoolProp.CoolProp",
        "pyfluids",
        *cp_hiddenimports,
        *pf_hiddenimports,
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MolSivDesigner",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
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
    upx=False,
    upx_exclude=[],
    name="MolSivDesigner",
)

app = BUNDLE(
    coll,
    name="MolSivDesigner.app",
    icon=str(ICNS_PATH) if ICNS_PATH.exists() else None,
    bundle_identifier="com.processengineeringtools.molsivdesigner",
    info_plist={
        "CFBundleName": "MolSivDesigner",
        "CFBundleDisplayName": "MolSivDesigner",
        "CFBundleVersion": "1.0.1",
        "CFBundleShortVersionString": "1.0.1",
        "NSHighResolutionCapable": True,
        "CFBundleDocumentTypes": [
            {
                "CFBundleTypeName": "MolSivDesigner Project File",
                "CFBundleTypeExtensions": ["msiv"],
                "CFBundleTypeRole": "Editor",
            }
        ],
    },
)
