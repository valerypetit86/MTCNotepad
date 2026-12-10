import os
import sys

APP_NAME = "MTC Notepad"
__version__ = "1.15.3"
BUILD_DATE = "2026-12-10"
COMPANY = "SKF"
DEPARTMENT = "Service méthode"
AUTHOR = "Valery Petit"
CREDITS = "avec la participation de Claude"


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def user_dir():
    """Dossier des données de l'utilisateur (réglages, copies de secours, journal d'erreurs) : propre à chaque
    utilisateur, donc sans conflit quand le programme est lancé depuis un emplacement réseau partagé."""
    # LOCALAPPDATA (jamais itinérant) : un profil qui suit l'utilisateur d'un PC à l'autre ne mélange pas les fenêtres
    base = (os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
            or os.path.join(os.path.expanduser("~"), ".config"))
    path = os.path.join(base, "MTCNotepad")
    try:
        os.makedirs(path, exist_ok=True)
    except OSError:
        import tempfile
        path = os.path.join(tempfile.gettempdir(), "MTCNotepad_" + (os.environ.get("USERNAME") or os.environ.get("USER") or "user"))
        os.makedirs(path, exist_ok=True)
    return path


def resource_path(name):
    base = getattr(sys, "_MEIPASS", None)
    if base is None:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, name)
