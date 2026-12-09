"""Bloc-notes par MTC : une note libre (fond blanc cassé) rattachée au numéro du programme, enregistrée localement
dans le dossier de l'utilisateur (%LOCALAPPDATA%\\MTCNotepad\\notes\\MTC<numéro>.txt).

La note suit le numéro (MTC034\\MTC34.MTC et ses archives partagent la même note), pas le fichier.
Partie logique sans Qt (note_key, note_path, load_note, save_note) ; panneau : NotesMixin.
"""
import datetime
import os
import re

from mtc_locate import project_key


def note_key(mtc_path):
    """« 34 » pour ...\\MTC034\\MTC34.MTC ; dossier MTCxxx prioritaire, sinon le nom du fichier ; "" sans fichier."""
    if not mtc_path:
        return ""
    folder = os.path.basename(os.path.dirname(os.path.abspath(mtc_path)))
    if re.fullmatch(r"MTC\s*\w+", folder, re.I):
        return project_key(folder)
    name = os.path.splitext(os.path.basename(mtc_path))[0]
    name = re.sub(r"_\d{6}(\.\d{3})?$", "", name)          # archive datée : même note que le programme
    return project_key(name)


def notes_dir(base=None):
    if base is None:
        from version import user_dir
        base = user_dir()
    path = os.path.join(base, "notes")
    os.makedirs(path, exist_ok=True)
    return path


def note_path(key, base=None):
    safe = re.sub(r"[^\w.-]", "_", key) or "sans_numero"
    return os.path.join(notes_dir(base), f"MTC{safe}.txt")


def load_note(key, base=None):
    """(texte, date de modification ou None)."""
    path = note_path(key, base)
    try:
        with open(path, encoding="utf-8") as f:
            return f.read(), datetime.datetime.fromtimestamp(os.path.getmtime(path))
    except OSError:
        return "", None


def save_note(key, text, base=None):
    """Enregistre la note (une note vide supprime le fichier). Écriture atomique."""
    path = note_path(key, base)
    if not text.strip():
        try:
            os.remove(path)
        except OSError:
            pass
        return
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


class NotesMixin:
    def create_notes_dock(self):
        from PyQt6.QtCore import Qt, QTimer
        from PyQt6.QtGui import QFont
        from PyQt6.QtWidgets import QDockWidget, QLabel, QPlainTextEdit, QVBoxLayout, QWidget
        from translations import tr
        self._note_key = ""
        self._note_loading = False
        self.notes_dock = QDockWidget(tr("note.title"), self)
        self.notes_dock.setObjectName("notes_dock")
        self.notes_dock.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(4, 4, 4, 4)
        self.note_edit = QPlainTextEdit()
        self.note_edit.setPlaceholderText(tr("note.placeholder"))
        self.note_edit.setStyleSheet("QPlainTextEdit { background:#FAF8F2; color:#303030; border:1px solid #D8D4C8; }")
        f = QFont(self.note_edit.font())
        f.setPointSizeF(max(9.0, f.pointSizeF() + 1) if f.pointSizeF() > 0 else 10.0)
        self.note_edit.setFont(f)
        self.note_edit.textChanged.connect(self._note_changed)
        lay.addWidget(self.note_edit, 1)
        self.lbl_note = QLabel("")
        self.lbl_note.setStyleSheet("color:#777777;")
        self.lbl_note.setWordWrap(True)
        lay.addWidget(self.lbl_note)
        self.notes_dock.setWidget(box)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.notes_dock)
        self.notes_dock.hide()
        self.notes_dock.visibilityChanged.connect(lambda v: self.action_notes.setChecked(bool(v)))
        self._note_timer = QTimer(self)
        self._note_timer.setSingleShot(True)
        self._note_timer.setInterval(800)
        self._note_timer.timeout.connect(self.save_current_note)
        self.update_note()

    def toggle_notes(self, checked):
        if checked and not self._note_key:
            from translations import tr
            self.status_bar.showMessage(tr("note.no_file"), 5000)
        self.notes_dock.setVisible(bool(checked))
        if checked:
            self.note_edit.setFocus()

    def _note_changed(self):
        if not self._note_loading and self._note_key:
            self._note_timer.start()

    def save_current_note(self):
        from translations import tr
        if not self._note_key or not hasattr(self, "note_edit"):
            return
        self._note_timer.stop()
        try:
            save_note(self._note_key, self.note_edit.toPlainText())
            self.lbl_note.setText(tr("note.saved", num=self._note_key,
                                     date=datetime.datetime.now().strftime("%d/%m/%Y %H:%M")))
        except OSError as exc:
            self.lbl_note.setText(tr("note.error", err=str(exc)))

    def update_note(self):
        """Programme ouvert ou fermé : enregistre la note précédente, charge celle du numéro de MTC."""
        from translations import tr
        if not hasattr(self, "note_edit"):
            return
        if self._note_timer.isActive():
            self.save_current_note()
        key = note_key(self.current_file_path)
        if key == self._note_key and key:
            return
        self._note_key = key
        self._note_loading = True
        text, when = load_note(key) if key else ("", None)
        self.note_edit.setPlainText(text)
        self.note_edit.setReadOnly(not key)
        self._note_loading = False
        self.notes_dock.setWindowTitle(tr("note.title_key", num=key) if key else tr("note.title"))
        if not key:
            self.lbl_note.setText(tr("note.no_file"))
        elif when:
            self.lbl_note.setText(tr("note.saved", num=key, date=when.strftime("%d/%m/%Y %H:%M")))
        else:
            self.lbl_note.setText(tr("note.empty", num=key))
        if key and text.strip() and not self.notes_dock.isVisible():
            self.notes_dock.show()                     # une note existe pour ce MTC : elle s'affiche
