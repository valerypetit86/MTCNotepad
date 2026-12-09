"""Association des fichiers .mtc à MTC Notepad (Windows, sans droits administrateur).

Les clés sont écrites sous HKEY_CURRENT_USER\\Software\\Classes : elles ne concernent que l'utilisateur courant.
Sous Windows 10/11, le choix fait par l'utilisateur dans « Applications par défaut » (UserChoice) reste prioritaire ;
status() le signale pour que l'interface puisse ouvrir ce panneau.
"""
import os
import sys

EXT = ".mtc"
PROGID = "MTCNotepad.mtc"
_CLASSES = r"Software\Classes"


def available():
    return os.name == "nt"


def command_line():
    """Commande enregistrée pour ouvrir un fichier : l'exécutable en cours (ou python + main.py hors version compilée)."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" "%1"'
    py = sys.executable
    if os.name == "nt" and py.lower().endswith("python.exe"):
        w = py[:-len("python.exe")] + "pythonw.exe"
        if os.path.exists(w):
            py = w
    main = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
    return f'"{py}" "{main}" "%1"'


def _icon():
    return f'"{sys.executable}",0' if getattr(sys, "frozen", False) else ""


def _exe_of(command):
    """Chemin de l'exécutable d'une commande « "chemin" "%1" »."""
    command = (command or "").strip()
    if command.startswith('"'):
        end = command.find('"', 1)
        return command[1:end] if end > 0 else ""
    return command.split(" ")[0]


def _read(winreg, path):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
            return winreg.QueryValue(k, "")
    except OSError:
        return None


def _notify():
    try:
        import ctypes
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)     # SHCNE_ASSOCCHANGED
    except Exception:
        pass


def registered_command():
    """Commande actuellement associée à .mtc par ce programme, ou None."""
    if not available():
        return None
    import winreg
    if _read(winreg, f"{_CLASSES}\\{EXT}") != PROGID:
        return None
    return _read(winreg, f"{_CLASSES}\\{PROGID}\\shell\\open\\command")


def status():
    """'unsupported' | 'none' | 'ok' (association à cet exécutable) | 'other' (autre dossier ou autre version)
    | 'overridden' (le choix de l'utilisateur dans Windows pointe vers un autre programme)."""
    if not available():
        return "unsupported"
    cmd = registered_command()
    if not cmd:
        return "none"
    if os.path.normcase(_exe_of(cmd)) != os.path.normcase(_exe_of(command_line())) or \
            (not getattr(sys, "frozen", False) and cmd != command_line()):
        return "other"
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\{EXT}\UserChoice") as k:
            prog = winreg.QueryValueEx(k, "ProgId")[0]
    except OSError:
        prog = None
    if prog and prog != PROGID:
        return "overridden"
    return "ok"


def register():
    """Associe .mtc à cet exécutable. Retourne (ok, message d'erreur)."""
    if not available():
        return False, "Windows uniquement"
    import winreg
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{_CLASSES}\\{EXT}") as k:
            winreg.SetValue(k, "", winreg.REG_SZ, PROGID)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{_CLASSES}\\{EXT}\\OpenWithProgids") as k:
            winreg.SetValueEx(k, PROGID, 0, winreg.REG_NONE, b"")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{_CLASSES}\\{PROGID}") as k:
            winreg.SetValue(k, "", winreg.REG_SZ, "Programme MTC")
        if _icon():
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{_CLASSES}\\{PROGID}\\DefaultIcon") as k:
                winreg.SetValue(k, "", winreg.REG_SZ, _icon())
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{_CLASSES}\\{PROGID}\\shell\\open") as k:
            winreg.SetValue(k, "", winreg.REG_SZ, "Ouvrir avec MTC Notepad")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{_CLASSES}\\{PROGID}\\shell\\open\\command") as k:
            winreg.SetValue(k, "", winreg.REG_SZ, command_line())
    except OSError as e:
        return False, str(e)
    _notify()
    return True, ""


def unregister():
    """Retire l'association faite par register(). Retourne (ok, message d'erreur)."""
    if not available():
        return False, "Windows uniquement"
    import winreg

    def delete_tree(path):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path, 0, winreg.KEY_ALL_ACCESS) as k:
                while True:
                    try:
                        sub = winreg.EnumKey(k, 0)
                    except OSError:
                        break
                    delete_tree(path + "\\" + sub)
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
        except FileNotFoundError:
            pass

    try:
        if _read(winreg, f"{_CLASSES}\\{EXT}") == PROGID:
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{_CLASSES}\\{EXT}", 0, winreg.KEY_SET_VALUE) as k:
                    winreg.DeleteValue(k, "")
            except FileNotFoundError:
                pass
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{_CLASSES}\\{EXT}\\OpenWithProgids", 0, winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, PROGID)
        except FileNotFoundError:
            pass
        delete_tree(f"{_CLASSES}\\{PROGID}")
    except OSError as e:
        return False, str(e)
    _notify()
    return True, ""


def refresh_if_stale():
    """Si l'association existe mais que son exécutable a disparu (dossier renommé, nouvelle version), la réécrit
    vers l'exécutable en cours. Retourne True si elle a été réécrite."""
    cmd = registered_command()
    if not cmd or not getattr(sys, "frozen", False):
        return False
    exe = _exe_of(cmd)
    if exe and not os.path.exists(exe) and cmd != command_line():
        return register()[0]
    return False
