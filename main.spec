# -*- mode: python ; coding: utf-8 -*-
import os
import sys

sys.path.insert(0, SPECPATH)
from version import APP_NAME
from PyInstaller.utils.hooks import collect_dynamic_libs, collect_submodules

# Mode choisi par build.bat : MTC_ONEFILE=1 -> un seul .exe, sinon dossier (onedir)
ONEFILE = os.environ.get("MTC_ONEFILE", "0") == "1"

# Modules Qt non utilisés : leur exclusion réduit nettement la taille.
# (QtSerialPort est conservé : injection du .HEX dans un MTC90 par le câble série USB.)
# (QtPrintSupport est volontairement conservé : QScintilla en dépend.)
EXCLUDES = [
    "tkinter", "unittest", "pydoc", "doctest", "sqlite3",
    "PyQt6.QtBluetooth", "PyQt6.QtDBus", "PyQt6.QtDesigner", "PyQt6.QtHelp",
    "PyQt6.QtMultimedia", "PyQt6.QtMultimediaWidgets", "PyQt6.QtNetwork",
    "PyQt6.QtNfc", "PyQt6.QtOpenGL", "PyQt6.QtOpenGLWidgets", "PyQt6.QtPdf",
    "PyQt6.QtPdfWidgets", "PyQt6.QtPositioning", "PyQt6.QtQml", "PyQt6.QtQuick",
    "PyQt6.QtQuickWidgets", "PyQt6.QtRemoteObjects", "PyQt6.QtSensors",
    "PyQt6.QtSql", "PyQt6.QtSvg", "PyQt6.QtSvgWidgets",
    "PyQt6.QtTest", "PyQt6.QtWebChannel", "PyQt6.QtWebSockets", "PyQt6.QtXml",
]

# translations.csv : textes de l'interface (français / anglais / suédois)
DATA_FILES = ["icon.png", "CHANGELOG.md", "logo.png", "translations.csv"]
datas = [(f, ".") for f in DATA_FILES if os.path.exists(os.path.join(SPECPATH, f))]
# Captures d'écran de l'aide (créées par make_help_images.py)
if os.path.isdir(os.path.join(SPECPATH, "help_images")):
    datas.append(("help_images", "help_images"))

# Compilation sans DOSBox : émulateur 8086 Unicorn (unicorn.dll embarquée avec son module Python)
binaries = collect_dynamic_libs("unicorn")
hiddenimports = ["unicorn", "unicorn.x86_const", "ui_compile", "compile_dialog", "mtc_compile",
                 "ui_p86", "p86_window", "p86_lexer", "plm_model", "help_use", "help_compile",
                 "mtc_toolchain", "mtc_dosemu", "project_files", "text_window", "compile_worker", "exec_menu", "notes", "help_popup", "schematics",
                 "mtc_inject", "inject_dialog", "eprom", "PyQt6.QtSerialPort"]
# unicorn 2.1+ importe ses architectures à la demande (importlib) : PyInstaller ne les voit pas
hiddenimports += ["mtc_series", "mtc_menus", "help_mtc90", "help_mtc8086"]     # 1.13.0 / 1.14.0
hiddenimports += ["compile_history"]                                           # 1.14.2
hiddenimports += ["mtc_gme"]                                                   # 1.17.0
hiddenimports += ["logo_paint"]                                                # 1.17.7 (import différé)
hiddenimports += collect_submodules("unicorn")

icon_file = os.path.join(SPECPATH, "icon.ico")
version_file = os.path.join(SPECPATH, "version_info.txt")

a = Analysis(
    ["main.py"],
    pathex=[SPECPATH],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=EXCLUDES,
    noarchive=False,
)
pyz = PYZ(a.pure)

# 1.17.7 : image affichée par le lanceur dès le démarrage de l'exécutable (avant Python), créée par make_assets.py ;
# l'écran d'attente de main.py prend le relais. Nécessite Tcl/Tk dans le Python de compilation : sinon l'exécutable
# est construit sans cette image.
splash = None
_splash_png = os.path.join(SPECPATH, "splash.png")
if os.path.exists(_splash_png):
    try:
        splash = Splash(_splash_png, binaries=a.binaries, datas=a.datas, text_pos=None, always_on_top=False)
    except (Exception, SystemExit) as _e:
        print(f"*** Image de demarrage ignoree : {_e}")
splash_exe = [splash, splash.binaries] if splash is not None else []
splash_dir = [splash] if splash is not None else []
splash_bin = splash.binaries if splash is not None else []

if ONEFILE:
    # Un seul .exe : binaires et données embarqués (décompression au lancement)
    exe = EXE(
        pyz,
        a.scripts,
        *splash_exe,
        a.binaries,
        a.datas,
        [],
        name="MTCNotepad",
        console=False,
        upx=False,
        icon=icon_file if os.path.exists(icon_file) else None,
        version=version_file if os.path.exists(version_file) else None,
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        *splash_dir,
        [],
        exclude_binaries=True,
        name="MTCNotepad",
        console=False,
        upx=False,
        icon=icon_file if os.path.exists(icon_file) else None,
        version=version_file if os.path.exists(version_file) else None,
    )

    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        splash_bin,
        strip=False,
        upx=False,
        name="MTCNotepad",
    )
