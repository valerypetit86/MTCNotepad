"""Sources PL/M-86 (.P86 : écrans GEM et routines) : classe « mixin » de la fenêtre principale.

Menu Outils > Ouvrir un fichier PL/M (.P86)… et Fichiers PL/M du programme ; bouton « écran » dans la barre
d'outils quand le dossier du programme contient des .P86 ; usage des variables par les écrans dans les infobulles
et dans la vérification (une variable affichée ou commandée par un écran n'est pas « jamais utilisée »).
L'éditeur lui-même est dans p86_window.py, l'analyse dans plm_model.py.
"""
import glob
import os

from ui_common import *


def p86_files_in(folder):
    if not folder or not os.path.isdir(folder):
        return []
    return sorted((p for p in glob.glob(os.path.join(folder, "*")) if p.upper().endswith(".P86")),
                  key=lambda p: (not os.path.basename(p).upper().startswith("VIS"), p.upper()))


class P86Mixin:
    def create_p86_actions(self, menu):
        """Entrées du menu Outils et bouton de la barre d'outils (à créer avant la barre d'outils)."""
        self._p86_windows = []
        self._p86_cache = (None, None, {})
        self.action_open_p86 = QAction(tr("p86.act_open"), self)
        self.action_open_p86.setToolTip(tr("p86.tip_open"))
        self.action_open_p86.triggered.connect(lambda *_: self.open_p86_dialog())
        self.p86_menu = QMenu(tr("p86.menu_folder"), self)
        self.p86_menu.aboutToShow.connect(self.fill_p86_menu)
        menu.addSeparator()
        menu.addAction(self.action_open_p86)
        menu.addMenu(self.p86_menu)

        self.action_p86 = QAction(make_icon("screen"), tr("p86.act_tb"), self)
        self.action_p86.setToolTip(tr("p86.tip_tb"))
        self.action_p86.triggered.connect(lambda *_: self.open_p86_of_program())
        self.action_p86.setVisible(False)

        # écrans de l'exec (menu « MTC-Registers/SA ») : bouton à gauche du bouton « Écrans »
        self.action_exec_screens = QAction(make_icon("exec"), tr("tb.exec"), self)
        self.action_exec_screens.setToolTip(tr("tip.exec_menu"))
        self.action_exec_screens.triggered.connect(lambda *_: self.open_exec_screens())
        self.action_exec_screens.setVisible(False)

    def program_folder(self):
        return os.path.dirname(os.path.abspath(self.current_file_path)) if self.current_file_path else ""

    def fill_p86_menu(self):
        self.p86_menu.clear()
        files = p86_files_in(self.program_folder())
        if not files:
            a = self.p86_menu.addAction(tr("p86.menu_none"))
            a.setEnabled(False)
            return
        for p in files:
            a = self.p86_menu.addAction(os.path.basename(p))
            a.triggered.connect(lambda _c=False, path=p: self.open_p86(path))

    def update_p86_button(self):
        if not hasattr(self, "action_p86"):
            return
        files = p86_files_in(self.program_folder())
        self.action_p86.setVisible(bool(files))
        if hasattr(self, "update_compile_action"):
            self.update_compile_action()
        if hasattr(self, "action_exec_screens"):
            # écrans « MTC-Registers/SA » : seulement avec un terminal vidéo 80 x 25 (exec EXCVnn / GEM dans le
            # script du dossier). Séries 80 / 90 et certains 86 (MTC033, MTC459...) : afficheur de deux lignes.
            ok = self.exec_screens_available()
            self.action_exec_screens.setVisible(ok)
            if hasattr(self, "action_exec_menu"):
                self.action_exec_menu.setEnabled(ok)
        if files:
            self.action_p86.setToolTip(tr("p86.tip_tb") + "\n" + "\n".join(os.path.basename(p) for p in files))

    def open_p86_of_program(self):
        files = p86_files_in(self.program_folder())
        if files:            # ouverture directe : les autres .P86 du GEM sont listés dans la fenêtre (à gauche)
            self.open_p86(files[0])
        else:
            self.open_p86_dialog()

    def open_p86_dialog(self):
        start = self.program_folder() or ""
        path, _f = QFileDialog.getOpenFileName(self, tr("p86.act_open").rstrip("…."), start,
                                               tr("p86.filter"))
        if path:
            self.open_p86(path)

    def open_p86(self, path):
        from p86_window import P86Window
        path = os.path.abspath(path)
        for w in list(self._p86_windows):
            try:
                if os.path.normcase(w.path) == os.path.normcase(path):
                    w.show()
                    w.raise_()
                    w.activateWindow()
                    return w
            except RuntimeError:
                self._p86_windows.remove(w)
        try:
            w = P86Window(self, path)
        except Exception as e:
            QMessageBox.critical(self, tr("p86.title_short"), str(e))
            return None
        self._p86_windows.append(w)
        w.show()
        return w

    def program_series(self):
        """Série du programme ouvert d'après son chemin (…\\MTC86\\…) : "80", "86", "90" ou None."""
        import re as _re
        for part in reversed(_re.split(r"[\\/]", os.path.abspath(self.current_file_path or "").upper())):
            if part in ("MTC80", "MTC86", "MTC90"):
                return part[3:]
        return None

    def exec_terminal(self):
        """Type d'afficheur du programme ouvert (exec_menu.terminal_of) ; None sans programme."""
        if not self.current_file_path:
            return None
        import exec_menu
        return exec_menu.terminal_of(os.path.dirname(os.path.abspath(self.current_file_path)))

    def exec_screens_available(self):
        if self.program_series() in ("80", "90"):
            return False
        term = self.exec_terminal()
        return bool(term) and term["kind"] == "video"

    def exec_lang(self):
        term = self.exec_terminal()
        return term["lang"] if term else "en"

    def open_exec_screens(self, select=None):
        """Écrans de l'exec (menu « MTC-Registers/SA ») construits à partir du programme ouvert."""
        import exec_menu
        return exec_menu.open_dialog(self, select)

    # --- usage des variables MTC par les écrans et routines du dossier ---
    P86_RECHECK_S = 5.0          # 1.17.5 : dossier relu (liste + dates des .P86) au plus toutes les 5 s

    def gem_usage(self):
        """{variable : [(rôle, écran ou routine, fichier)]} pour les .P86 du dossier du programme (mis en cache).
        1.17.5 : appelé à chaque vérification (3 fois) et à chaque survol d'une variable ; la liste du dossier et
        les dates des fichiers ne sont relues qu'au plus toutes les P86_RECHECK_S secondes (dossier réseau, dossier
        de projet chargé d'anciens fichiers : un listage par survol ralentissait l'éditeur)."""
        import time
        folder = self.program_folder()
        now = time.monotonic()
        checked = getattr(self, "_p86_checked", (None, 0.0))
        if self._p86_cache[0] == folder and checked[0] == folder and now - checked[1] < self.P86_RECHECK_S:
            return self._p86_cache[2]
        self._p86_checked = (folder, now)
        files = p86_files_in(folder)
        try:
            key = tuple((p, os.path.getmtime(p)) for p in files)
        except OSError:
            key = ()
        if self._p86_cache[0] == folder and self._p86_cache[1] == key:
            return self._p86_cache[2]
        usage = {}
        try:
            import plm_model as pm
            for p in files:
                text, _enc, _eol, _eof = pm.read_source(p)
                model = pm.PlmFile(text, p, includes=False)
                for var, rows in model.usage().items():
                    for role, where, _line in rows:
                        usage.setdefault(var, []).append((role, where, os.path.basename(p)))
        except Exception:
            usage = {}
        self._p86_cache = (folder, key, usage)
        return usage

    def gem_usage_text(self, word):
        """Lignes HTML de l'infobulle d'une variable utilisée par un écran ou une routine PL/M."""
        rows = self.gem_usage().get(word.upper()) if hasattr(self, "_p86_cache") else None
        if not rows:
            return ""
        seen, out = set(), []
        for role, where, fname in rows:
            k = (role, where, fname)
            if k in seen:
                continue
            seen.add(k)
            out.append(tr("p86.mtc_tip", role=tr("p86.role_" + role), where=where, file=fname))
        return "<br>".join(f"&nbsp;&nbsp;&#9635;&nbsp;{no_wrap_html(x)}" for x in out[:6])

    def gem_used_names(self):
        return set(self.gem_usage()) if hasattr(self, "_p86_cache") else set()
