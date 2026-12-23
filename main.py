import os
import sys

# Processus fils de compilation (compile_worker.py) : pas d'interface, et surtout pas d'import de Qt
if __name__ == "__main__" and "--compile-job" in sys.argv:
    _i = sys.argv.index("--compile-job")
    import compile_worker
    compile_worker.child_main(sys.argv[_i + 1])

# Avertissements Qt sans conséquence (police bitmap « Fixedsys » de Windows énumérée par DirectWrite)
os.environ.setdefault("QT_LOGGING_RULES", "qt.qpa.fonts.warning=false")
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QPalette, QColor, QIcon
from PyQt6.QtCore import Qt, QTimer
from version import APP_NAME, __version__, resource_path, user_dir
# 1.17.7 : ui_main (et tout le reste de l'application) est importé après l'affichage de l'écran d'attente


def apply_light_theme(app):
    """Force le mode clair, quel que soit le thème de Windows."""
    app.setStyle("Fusion")

    # Qt >= 6.8 : force le schéma de couleurs clair (ignoré si indisponible)
    try:
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    except AttributeError:
        pass

    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#f0f0f0"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#202020"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#f5f5f5"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#202020"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#f0f0f0"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#202020"))
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#ff0000"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#ffffe1"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#202020"))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#808080"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#0078d7"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.Link, QColor("#0066cc"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor("#a0a0a0"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#a0a0a0"))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, QColor("#a0a0a0"))
    app.setPalette(palette)


def install_grips(app):
    """Poignées visibles (petits points) sur les séparateurs que la souris peut saisir : panneaux (espace de travail,
    plan, occurrences…) et volets fractionnés. L'image est dessinée au lancement dans le dossier utilisateur."""
    try:
        from PyQt6.QtGui import QPixmap, QPainter
        path = os.path.join(user_dir(), "grip.png")
        pm = QPixmap(9, 9)
        pm.fill(QColor(0, 0, 0, 0))
        p = QPainter(pm)
        for x in (1, 4, 7):
            for y in (1, 4, 7):
                p.fillRect(x, y, 2, 2, QColor("#7A7A7A"))
        p.end()
        pm.save(path, "PNG")
        url = path.replace("\\", "/")
        app.setStyleSheet(app.styleSheet() + f"""
QSplitter::handle {{ background: #E3E3E3; image: url({url}); }}
QSplitter::handle:horizontal {{ width: 7px; }}
QSplitter::handle:vertical {{ height: 7px; }}
QSplitter::handle:hover {{ background: #C5D5EA; }}
QMainWindow::separator {{ background: #E3E3E3; image: url({url}); width: 7px; height: 7px; }}
QMainWindow::separator:hover {{ background: #C5D5EA; }}
""")
    except Exception:
        pass


def close_exe_splash():
    """Ferme l'image affichée par le lanceur de l'exécutable (PyInstaller, splash.png) dès le démarrage."""
    try:
        import pyi_splash
        pyi_splash.close()
    except Exception:
        pass


def show_splash(app):
    """1.17.7 : écran d'attente (logo du filigrane + version) pendant le chargement des modules et la construction
    de la fenêtre. Il prend le relais de l'image du lanceur de l'exécutable. Retourne le QSplashScreen, ou None."""
    try:
        from PyQt6.QtGui import QPixmap, QPainter
        from PyQt6.QtWidgets import QSplashScreen
        from logo_paint import paint_splash, SPLASH_W, SPLASH_H
        ratio = app.primaryScreen().devicePixelRatio() if app.primaryScreen() else 1.0
        pm = QPixmap(int(SPLASH_W * ratio), int(SPLASH_H * ratio))
        pm.setDevicePixelRatio(ratio)
        p = QPainter(pm)
        paint_splash(p, f"{APP_NAME} {__version__}")
        p.end()
        splash = QSplashScreen(pm)
        splash.show()
        close_exe_splash()
        app.processEvents()
        return splash
    except Exception:
        close_exe_splash()
        return None


def fade_in(app, window, ms=300, steps=15, splash=None):
    """1.17.7 : apparition progressive de la fenêtre (opacité 0 -> 1) avant tout travail long ; l'écran d'attente
    éventuel s'estompe en même temps (1 -> 0), puis se ferme."""
    import time
    try:
        for i in range(1, steps + 1):
            window.setWindowOpacity(i / steps)
            if splash is not None:
                splash.setWindowOpacity(1.0 - i / steps)
            app.processEvents()
            time.sleep(ms / 1000.0 / steps)
    finally:
        window.setWindowOpacity(1.0)
        if splash is not None:
            splash.finish(window)


def show_painted(app, window, timeout=2.0):
    """Attend que Windows ait réellement affiché la fenêtre (exposée), puis la dessine entièrement, avant de lancer
    un travail long (chargement du programme). Au plus `timeout` secondes."""
    import time
    from PyQt6.QtCore import QEventLoop
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
        handle = window.windowHandle()
        if handle is not None and handle.isExposed():
            break
        time.sleep(0.01)
    app.processEvents()
    window.repaint()


if __name__ == "__main__":
    # Identifiant Windows propre à l'application (icône correcte dans la barre des tâches)
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SKF.MTCNotepad")
    except Exception:
        pass

    app = QApplication(sys.argv)

    def _excepthook(exc_type, exc, tb):
        """Affiche l'erreur (et l'écrit dans mtc_notepad_erreur.log) au lieu de fermer l'application."""
        import traceback
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        try:
            with open(os.path.join(user_dir(), "mtc_notepad_erreur.log"),
                      "a", encoding="utf-8") as f:
                f.write(text + "\n")
        except Exception:
            pass
        try:
            from PyQt6.QtWidgets import QMessageBox
            QMessageBox.critical(None, APP_NAME, text)
        except Exception:
            pass
    sys.excepthook = _excepthook

    # Plantage « natif » (émulateur, Qt) : Python ne peut pas l'intercepter ; faulthandler écrit au moins
    # la pile de chaque thread dans mtc_notepad_plantage.log (dossier utilisateur) avant la fermeture.
    try:
        import faulthandler
        import datetime
        _crash_path = os.path.join(user_dir(), "mtc_notepad_plantage.log")
        _mode = "w" if os.path.exists(_crash_path) and os.path.getsize(_crash_path) > 200_000 else "a"
        _crash_log = open(_crash_path, _mode, encoding="utf-8")
        _crash_log.write(f"\n=== {datetime.datetime.now():%Y-%m-%d %H:%M:%S} — {APP_NAME} {__version__} ===\n")
        _crash_log.flush()
        faulthandler.enable(_crash_log, all_threads=True)
    except Exception:
        pass
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    apply_light_theme(app)
    splash = show_splash(app)            # le plus tôt possible : avant le chargement des modules de l'application
    install_grips(app)
    from ui_main import MTCNotepad, get_settings
    from translations import set_language

    # Langue de l'interface (choisie dans Édition > Paramètres, lue dans mtc_notepad.ini)
    set_language(str(get_settings().value("language", "fr")))

    icon_path = resource_path("icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    secondary = "--new-window" in sys.argv[1:]

    window = MTCNotepad()
    if secondary:
        window.secondary = True          # sauvegarde de récupération propre, pas de proposition de restauration
        window.move(window.x() + 40, window.y() + 40)     # décalée pour qu'on la distingue de la première
    # 1.17.7 : la fenêtre apparaît en fondu, entièrement dessinée, avant de charger le programme (plus d'écran
    # blanc) ; l'écran d'attente se ferme ensuite et le chargement montre sa progression dans la barre d'état
    window.setWindowOpacity(0.0)
    window.show()
    show_painted(app, window)
    fade_in(app, window, splash=splash)

    # Fichier passé en argument (« Ouvrir avec » / association de fichiers / nouvelle fenêtre)
    if args and os.path.isfile(args[0]):
        QTimer.singleShot(50, lambda: window.load_file(args[0]))
    sys.exit(app.exec())
