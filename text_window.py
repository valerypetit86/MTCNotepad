"""Visionneuse des fichiers texte d'un dossier de programme (scripts .CSD, listings, notes, HEX...).

Ouverte depuis l'espace de travail. Comme l'éditeur PL/M : consultation par défaut, Ctrl+E pour
modifier (refusé sur un lecteur réseau), copie .bak avant le premier enregistrement.
Coloration légère selon le type : scripts DOS/UDI, assembleur, fichiers Intel HEX.
"""
import os
import re
import shutil

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QColor, QFont, QKeySequence
from PyQt6.QtWidgets import QLabel, QLineEdit, QMainWindow, QMessageBox, QToolBar, QToolTip
from PyQt6.Qsci import QsciLexerCustom, QsciScintilla

import project_files as pf
from icons import make_icon
from translations import tr

# Commandes reconnues dans les scripts (DOS + outils Intel lancés sous UDI/UDISIS)
SCRIPT_CMDS = {"COPY", "DEL", "DELETE", "ERASE", "REN", "RENAME", "TYPE", "PAUSE", "ECHO", "CD", "MD",
               "SET", "PATH", "EXIT", "CALL", "REM", "SUBMIT", "ATTACH", "CLS"}
SCRIPT_TOOLS = {"UDI", "UDISIS", "MCO", "MCO80", "MCO86", "OH80", "OH80.86", "OH86", "ASM80", "ASM86",
                "PLM80", "PLM86", "LINK", "LINK86", "LOCATE", "LOC86", "OBJHEX", "HEXOBJ", "GENTAB", "CREDIT",
                "LIB", "LIB86"}


class TextLexer(QsciLexerCustom):
    DEFAULT, COMMENT, COMMAND, TOOL, STRING, NUMBER, F1, F2, F3, F4, BAD = range(11)
    STYLES = {
        DEFAULT: ("#333333", False, False),
        COMMENT: ("#008000", False, True),
        COMMAND: ("#1F3A93", True, False),
        TOOL: ("#B35C00", True, False),
        STRING: ("#A31515", False, False),
        NUMBER: ("#098658", False, False),
        F1: ("#7F7F7F", False, False),          # HEX : « : » et longueur
        F2: ("#1F3A93", True, False),           # HEX : adresse
        F3: ("#8E24AA", False, False),          # HEX : type d'enregistrement
        F4: ("#B35C00", False, False),          # HEX : somme de contrôle
        BAD: ("#D32F2F", True, False),
    }

    def __init__(self, parent, mode, family="Consolas", size=10):
        super().__init__(parent)
        self.mode = mode
        for st, (color, bold, italic) in self.STYLES.items():
            self.setColor(QColor(color), st)
            f = QFont(family)
            f.setPointSize(size)
            f.setBold(bold)
            f.setItalic(italic)
            self.setFont(f, st)
        base = QFont(family)
        base.setPointSize(size)
        self.setDefaultFont(base)
        self.set_paper(QColor("#FFFFFF"))

    def set_paper(self, color):
        self.setDefaultPaper(color)
        for st in self.STYLES:
            self.setPaper(color, st)

    def language(self):
        return "Text"

    def description(self, style):
        return str(style)

    def styleText(self, start, end):
        ed = self.editor()
        if ed is None:
            return
        try:
            data = bytes(ed.bytes(0, ed.length()))
        except (AttributeError, TypeError):
            data = ed.text().encode("utf-8")
        text = data.decode("latin-1")
        self.startStyling(0)
        for line in text.splitlines(keepends=True):
            for n, st in self.style_line(line):
                if n > 0:
                    self.setStyling(n, st)

    def style_line(self, line):
        """[(longueur, style)] couvrant toute la ligne (fin de ligne comprise)."""
        body = line.rstrip("\r\n")
        tail = len(line) - len(body)
        out = []
        if self.mode == "hex":
            m = re.match(r"^(\s*:)([0-9A-Fa-f]{2})([0-9A-Fa-f]{4})([0-9A-Fa-f]{2})([0-9A-Fa-f]*)$", body)
            if m:
                data, ck = m.group(5)[:-2], m.group(5)[-2:]
                out = [(len(m.group(1)) + 2, self.F1), (4, self.F2), (2, self.F3),
                       (len(data), self.DEFAULT), (len(ck), self.F4)]
                if not pf_hex_ok(body):
                    out[-1] = (len(ck), self.BAD)
            else:
                out = [(len(body), self.DEFAULT)]
        elif self.mode == "script":
            s = body.lstrip()
            ind = len(body) - len(s)
            word = re.match(r"^[^\s]+", s)
            w = word.group(0) if word else ""
            up = w.upper().lstrip("@")
            if s.startswith((";", "::")) or up == "REM":
                out = [(len(body), self.COMMENT)]
            else:
                st = self.COMMAND if up in SCRIPT_CMDS else (self.TOOL if up in SCRIPT_TOOLS else self.DEFAULT)
                out = [(ind, self.DEFAULT), (len(w), st), (len(s) - len(w), self.DEFAULT)]
        elif self.mode == "asm":
            code, sep, comment = body.partition(";")
            pos = 0
            for m in re.finditer(r"'[^']*'?|\b[0-9][0-9A-Fa-f]*[HhBbOoQqDd]?\b", code):
                out.append((m.start() - pos, self.DEFAULT))
                out.append((m.end() - m.start(), self.STRING if m.group(0).startswith("'") else self.NUMBER))
                pos = m.end()
            out.append((len(code) - pos, self.DEFAULT))
            if sep:
                out.append((1 + len(comment), self.COMMENT))
        else:
            out = [(len(body), self.DEFAULT)]
        out.append((tail, self.DEFAULT))
        return out


def pf_hex_ok(record):
    """Somme de contrôle d'un enregistrement Intel HEX correcte ?"""
    r = record.strip().lstrip(":")
    try:
        b = bytes.fromhex(r)
    except ValueError:
        return False
    return len(b) >= 5 and sum(b) & 0xFF == 0


class _Editor(QsciScintilla):
    """Éditeur de la visionneuse ; pour du code MTC (.MAN), infobulle des variables déclarées dans le programme."""

    def __init__(self, window):
        super().__init__(window)
        self.window_ = window
        self.setMouseTracking(True)

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        tip = ""
        if self.window_.mtc_mode:
            pos = event.pos()
            p = self.SendScintilla(QsciScintilla.SCI_POSITIONFROMPOINTCLOSE, pos.x(), pos.y())
            if p >= 0:
                line, index = self.lineIndexFromPosition(p)
                tip = self.window_.mtc_tip(self.text(line), index)
        if tip:
            QToolTip.showText(self.mapToGlobal(event.pos()), tip, self)
        else:
            QToolTip.hideText()


class TextWindow(QMainWindow):
    def __init__(self, main, path):
        super().__init__(None)
        self.main = main
        self.path = os.path.abspath(path)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setWindowIcon(make_icon("report"))
        self.resize(1000, 760)
        family = getattr(main, "font_family", "Consolas") if main is not None else "Consolas"
        size = getattr(main, "font_size", 10) if main is not None else 10

        self.mtc_mode = False
        self.editor = _Editor(self)
        self.editor.setUtf8(True)
        mode = pf.lexer_of(os.path.basename(self.path))
        if mode == "mtc":                      # code MTC (.MAN) : même coloration que l'éditeur principal
            from mtc_lexer import MTCLexer
            self.lexer = MTCLexer(self.editor, family, size)
        else:
            self.lexer = TextLexer(self.editor, mode, family, size)
        self.mtc_mode = mode == "mtc"
        self.editor.setLexer(self.lexer)
        self.editor.setMarginType(0, QsciScintilla.MarginType.NumberMargin)
        self.editor.setMarginWidth(0, "00000")
        self.editor.setMarginLineNumbers(0, True)
        self.editor.setCaretLineVisible(True)
        self.editor.setCaretLineBackgroundColor(QColor("#FFF0F5"))
        self.editor.setTabWidth(8)
        self.editor.modificationChanged.connect(lambda *_: self.update_title())
        self.setCentralWidget(self.editor)

        tb = QToolBar()
        tb.setMovable(False)
        self.addToolBar(tb)
        self.act_edit = QAction(make_icon("pencil"), tr("act.edit_mode"), self, checkable=True)
        self.act_edit.setShortcut("Ctrl+E")
        self.act_edit.setToolTip(tr("p86.tip_edit"))
        self.act_edit.toggled.connect(self.set_edit_mode)
        self.act_save = QAction(tr("act.save"), self)
        self.act_save.setShortcut(QKeySequence.StandardKey.Save)
        self.act_save.triggered.connect(self.save)
        self.act_reload = QAction(tr("txt.reload"), self)
        self.act_reload.setShortcut("F5")
        self.act_reload.triggered.connect(self.reload)
        tb.addAction(self.act_edit)
        tb.addAction(self.act_save)
        tb.addAction(self.act_reload)
        tb.addSeparator()
        self.find_edit = QLineEdit()
        self.find_edit.setPlaceholderText(tr("p86.find"))
        self.find_edit.setClearButtonEnabled(True)
        self.find_edit.setMaximumWidth(240)
        self.find_edit.returnPressed.connect(self.find_next)
        tb.addWidget(self.find_edit)
        self.act_find = QAction(self)
        self.act_find.setShortcut(QKeySequence.StandardKey.Find)
        self.act_find.triggered.connect(lambda: (self.find_edit.setFocus(), self.find_edit.selectAll()))
        self.addAction(self.act_find)

        self.lbl_info = QLabel("")
        self.statusBar().addWidget(self.lbl_info, 1)
        self.lbl_mode = QLabel("")
        self.statusBar().addPermanentWidget(self.lbl_mode)
        self.load()

    def mtc_tip(self, line_text, index):
        """Déclaration de la variable sous la souris, d'après le programme ouvert dans la fenêtre principale
        (s'il est dans le même dossier)."""
        m = self.main
        cur = getattr(m, "current_file_path", None) if m is not None else None
        if not cur or os.path.normcase(os.path.dirname(os.path.abspath(cur))) != os.path.normcase(
                os.path.dirname(self.path)):
            return ""
        for mm in re.finditer(r"[A-Za-z0-9_$]+(?::\d+)?", line_text):
            if mm.start() <= index <= mm.end():
                word = mm.group(0)
                if len(word) < 2:
                    return ""
                try:
                    info = m.find_variable_declaration(word)
                except Exception:
                    info = ""
                if info:
                    import html as _h
                    return f"<div style='white-space:pre'><b>{_h.escape(word)}</b> : {_h.escape(info)}</div>"
                return ""
        return ""

    def load(self):
        text, self.encoding, self.eol, self.eof = pf.read_text(self.path)
        self.editor.setText(text)
        self.editor.setEolMode({"\n": QsciScintilla.EolMode.EolUnix}.get(self.eol, QsciScintilla.EolMode.EolWindows))
        self.editor.SendScintilla(QsciScintilla.SCI_EMPTYUNDOBUFFER)
        self.editor.setModified(False)
        from p86_window import P86Window
        self.network = P86Window.is_network(self.path)
        from icons import LOCKED_GREY                  # crayon gris : fichier sur le réseau, non modifiable
        self.act_edit.setIcon(make_icon("pencil", color=LOCKED_GREY) if self.network else make_icon("pencil"))
        self.act_edit.setToolTip(tr("p86.network") if self.network else tr("p86.tip_edit"))
        self.set_edit_mode(False)
        cat = pf.category_of(os.path.basename(self.path))
        self.lbl_info.setText(tr("pf." + (cat or "other")) + " — " + self.encoding.upper()
                              + " — " + self.path)

    def reload(self):
        if self.editor.isModified() and QMessageBox.question(
                self, tr("txt.title_short"), tr("txt.reload_lose")) != QMessageBox.StandardButton.Yes:
            return
        self.load()

    def set_edit_mode(self, on):
        if on and self.network:
            QMessageBox.information(self, tr("txt.title_short"), tr("p86.network"))
            on = False
        self.act_edit.blockSignals(True)
        self.act_edit.setChecked(on)
        self.act_edit.blockSignals(False)
        self.editor.setReadOnly(not on)
        paper = QColor("#FFFDF0" if on else "#FFFFFF")
        self.editor.setPaper(paper)
        (self.lexer.set_paper if hasattr(self.lexer, "set_paper") else self.lexer.apply_paper)(paper)
        self.act_save.setEnabled(on)
        self.lbl_mode.setText(tr("p86.mode_edit") if on else tr("p86.mode_view"))
        self.update_title()

    def update_title(self):
        t = tr("txt.title", file=os.path.basename(self.path))
        if self.editor.isModified():
            t += " *"
        self.setWindowTitle(t)

    def save(self):
        if self.editor.isReadOnly():
            return False
        try:
            if not os.path.exists(self.path + ".bak"):
                shutil.copy2(self.path, self.path + ".bak")
            pf.write_text(self.path, self.editor.text(), self.encoding, self.eof)
        except OSError as e:
            QMessageBox.critical(self, tr("txt.title_short"), str(e))
            return False
        self.editor.setModified(False)
        self.statusBar().showMessage(tr("p86.saved", path=self.path), 6000)
        return True

    def find_next(self):
        s = self.find_edit.text()
        if s and not self.editor.findFirst(s, False, False, False, True):
            self.statusBar().showMessage(tr("txt.not_found", text=s), 4000)

    def closeEvent(self, event):
        if self.editor.isModified():
            r = QMessageBox.question(self, tr("txt.title_short"), tr("txt.unsaved"),
                                     QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
                                     | QMessageBox.StandardButton.Cancel)
            if r == QMessageBox.StandardButton.Cancel or (
                    r == QMessageBox.StandardButton.Save and not self.save()):
                event.ignore()
                return
        if self.main is not None and hasattr(self.main, "_text_windows"):
            self.main._text_windows = [w for w in self.main._text_windows if w is not self]
        super().closeEvent(event)

