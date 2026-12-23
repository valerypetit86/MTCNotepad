"""
p86_window.py - Éditeur des sources PL/M-86 (.P86) : écrans GEM et routines utilisateur des MTC série 86.

Fenêtre indépendante de la fenêtre principale (une par fichier) :
  * texte coloré (p86_lexer), lecture seule tant que le mode Édition n'est pas activé, enregistrement sûr ;
  * Aperçu : rendu estimé des écrans GEM 80 x 25 (clic sur un élément : ligne du code ; la ligne du curseur est
    encadrée dans l'aperçu), flags L à cocher pour voir les couleurs, navigation par les menus ;
  * Plan : écrans, textes, routines, inclusions, variables du programme MTC ;
  * Problèmes : longueurs de texte, TYP$LAST, positions, références inconnues, variables absentes du .MTC ;
  * infobulles : constantes GEM décodées, objets décrits, REG(n) / LF(n) avec la déclaration du programme MTC.
"""
import html
import os
import re

from PyQt6.QtCore import Qt, QTimer, QRectF, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QFont, QFontMetrics, QKeySequence, QPainter, QPen
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
    QMessageBox, QPushButton, QSplitter, QToolBar, QToolTip, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget, QScrollArea, QFrame,
)
from PyQt6.Qsci import QsciScintilla

import plm_model as pm
from icons import make_icon
from p86_lexer import P86Lexer
from translations import tr, current_language

IND_ERR, IND_WARN, IND_INFO, IND_SEL = 8, 9, 10, 11


def mtc_files_near(path):
    """Programmes .MTC du dossier d'un .P86 (même numéro que le dossier en premier : MTC034 -> MTC34.MTC)."""
    from mtc_locate import programs_in
    return programs_in(os.path.dirname(os.path.abspath(path)))


def mtc_names(mtc_path):
    """({nom: commentaire de déclaration}, {noms utilisés}) d'un programme MTC (pour les contrôles croisés)."""
    decls, used = {}, set()
    if not mtc_path or not os.path.isfile(mtc_path):
        return decls, used
    try:
        from mtc_parser import parse_mtc_file
        import mtc_tools
        data = parse_mtc_file(mtc_path, None)
        texts = [data["history"], data["declarations"], data["programme"]]
        for row in mtc_tools.variable_table(texts):
            for n in row.get("names") or [row["name"]]:
                decls[n.upper()] = row.get("comment", "")
        for t in texts:
            for w in re.findall(r"\b[A-Za-z]+\d+\b", t):
                used.add(w.upper())
    except Exception:
        pass
    return decls, used


# ================================================================================================= aperçu
class ScreenView(QWidget):
    """Écran 80 x 25 d'un arbre GEM (rendu estimé)."""
    object_clicked = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.screen = None
        self.selected = None
        self.show_zones = False
        self.blink_on = True
        self.setMouseTracking(True)
        self.setMinimumSize(480, 220)
        self.font_ = QFont("Consolas")
        self.font_.setStyleHint(QFont.StyleHint.Monospace)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._blink)
        self._timer.start(500)

    def _blink(self):
        if self.screen is not None and any(a & 0x88 for row in self.screen.attrs for a in row):
            self.blink_on = not self.blink_on
            self.update()

    def set_screen(self, screen):
        self.screen = screen
        self.update()

    def set_selected(self, obj):
        self.selected = obj
        self.update()

    def _geometry(self):
        w, h = self.width(), self.height()
        cw = w / pm.SCREEN_W
        ch = cw * 2.0
        if ch * pm.SCREEN_H > h:
            ch = h / pm.SCREEN_H
            cw = ch / 2.0
        ox = (w - cw * pm.SCREEN_W) / 2
        oy = (h - ch * pm.SCREEN_H) / 2
        return cw, ch, ox, oy

    def paintEvent(self, _event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#202020"))
        cw, ch, ox, oy = self._geometry()
        p.fillRect(QRectF(ox, oy, cw * pm.SCREEN_W, ch * pm.SCREEN_H), QColor("#000000"))
        if self.screen is None:
            p.end()
            return
        f = QFont(self.font_)
        f.setPixelSize(max(6, int(ch * 0.78)))
        p.setFont(f)
        fm = QFontMetrics(f)
        for y in range(pm.SCREEN_H):
            for x in range(pm.SCREEN_W):
                attr = self.screen.attrs[y][x]
                fg = pm.PALETTE[attr & 7]
                bg = pm.PALETTE[(attr >> 4) & 7]
                if (attr & 0x80) and not self.blink_on:
                    bg = pm.PALETTE[0]
                r = QRectF(ox + x * cw, oy + y * ch, cw + 0.6, ch + 0.6)
                if bg != pm.PALETTE[0]:
                    p.fillRect(r, QColor(bg))
                c = self.screen.chars[y][x]
                if c != " " and not ((attr & 0x08) and not self.blink_on) and fg != bg:
                    p.setPen(QColor(fg))
                    p.drawText(r, Qt.AlignmentFlag.AlignCenter, c)
                if self.screen.edit[y][x]:
                    p.setPen(QPen(QColor(fg), 1))
                    p.drawLine(int(r.left()), int(r.bottom() - 2), int(r.right()), int(r.bottom() - 2))
        _ = fm
        for (x, y, w, h, o) in self.screen.regions:
            sel = self.selected is not None and o is self.selected
            if sel or self.show_zones:
                p.setPen(QPen(QColor("#FFD54F" if sel else "#5C6BC0"), 2 if sel else 1,
                              Qt.PenStyle.SolidLine if sel else Qt.PenStyle.DotLine))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRect(QRectF(ox + x * cw - 1, oy + y * ch - 1, w * cw + 2, h * ch + 2))
        p.end()

    def region_at(self, pos):
        if self.screen is None:
            return None
        cw, ch, ox, oy = self._geometry()
        cx = (pos.x() - ox) / cw
        cy = (pos.y() - oy) / ch
        best = None
        for (x, y, w, h, o) in self.screen.regions:
            if x <= cx < x + w and y <= cy < y + h:
                best = o                       # le dernier dessiné est au-dessus
        return best

    def mouseMoveEvent(self, event):
        o = self.region_at(event.position())
        if o is not None and self.parent_window is not None:
            QToolTip.showText(event.globalPosition().toPoint(), self.parent_window.object_tip(o), self)
        else:
            QToolTip.hideText()

    parent_window = None

    def mousePressEvent(self, event):
        o = self.region_at(event.position())
        if o is not None:
            self.object_clicked.emit(o)


# ================================================================================================= éditeur
class P86Editor(QsciScintilla):
    def __init__(self, window):
        super().__init__(window)
        self.window_ = window
        self.setMouseTracking(True)

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        pos = event.pos()
        position = self.SendScintilla(QsciScintilla.SCI_POSITIONFROMPOINTCLOSE, pos.x(), pos.y())
        if position < 0:
            QToolTip.hideText()
            return
        line, index = self.lineIndexFromPosition(position)
        tip = self.window_.tip_at(line, index)
        if tip:
            QToolTip.showText(self.mapToGlobal(pos), tip, self)
        else:
            QToolTip.hideText()

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            line, index = self.getCursorPosition()
            self.window_.goto_definition(line, index)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_F and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.window_.find_edit.setFocus()
            self.window_.find_edit.selectAll()
            return
        super().keyPressEvent(event)


class P86Window(QMainWindow):
    def __init__(self, main, path):
        super().__init__(None)
        self.main = main
        self.path = os.path.abspath(path)
        self.model = None
        self.mtc_path = ""
        self.mtc_decls, self.mtc_used = {}, set()
        self.flags_on = set()
        self.bits_on = set()                   # voyants allumés dans l'aperçu (clic pour changer)
        self.choice = None                     # choix de l'opérateur sous le curseur (None = le premier)
        self.current_tree = ""
        self.line_objects = {}                 # ligne -> GemObject
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setWindowIcon(make_icon("screen"))
        self.resize(1520, 880)

        # --- éditeur ---
        self.editor = P86Editor(self)
        family = getattr(main, "font_family", "Consolas") if main is not None else "Consolas"
        size = getattr(main, "font_size", 10) if main is not None else 10
        self.lexer = P86Lexer(self.editor, family, size)
        self.editor.setLexer(self.lexer)
        self.editor.setUtf8(True)
        self.editor.setMarginType(0, QsciScintilla.MarginType.NumberMargin)
        self.editor.setMarginWidth(0, "00000")
        self.editor.setMarginLineNumbers(0, True)
        self.editor.setCaretLineVisible(True)
        self.editor.setCaretLineBackgroundColor(QColor("#FFF0F5"))
        self.editor.setTabWidth(8)
        self.editor.setIndentationGuides(True)
        self.editor.setBraceMatching(QsciScintilla.BraceMatch.SloppyBraceMatch)
        for ind, style, color in ((IND_ERR, QsciScintilla.IndicatorStyle.SquiggleIndicator, "#D32F2F"),
                                  (IND_WARN, QsciScintilla.IndicatorStyle.SquiggleIndicator, "#B07800"),
                                  (IND_INFO, QsciScintilla.IndicatorStyle.DotsIndicator, "#1976D2"),
                                  (IND_SEL, QsciScintilla.IndicatorStyle.FullBoxIndicator, "#FFD54F")):
            self.editor.indicatorDefine(style, ind)
            self.editor.setIndicatorForegroundColor(QColor(color), ind)
        self.editor.cursorPositionChanged.connect(self.on_cursor)
        self.editor.textChanged.connect(self.on_text_changed)
        self.editor.modificationChanged.connect(lambda *_: self.update_title())

        # --- aperçu ---
        self.combo_tree = QComboBox()
        self.combo_tree.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.combo_tree.setMinimumContentsLength(14)
        self.combo_tree.currentIndexChanged.connect(self.on_tree_changed)
        self.btn_home = QPushButton(tr("p86.home"))
        self.btn_home.clicked.connect(self.go_home)
        self.chk_zones = QCheckBox(tr("p86.zones"))
        self.chk_zones.toggled.connect(self.on_zones)
        self.screen_view = ScreenView()
        self.screen_view.parent_window = self
        self.screen_view.object_clicked.connect(self.on_object_clicked)
        self.links_box = QHBoxLayout()
        self.flags_box = QHBoxLayout()
        self.lbl_preview_note = QLabel(tr("p86.preview_note"))
        self.lbl_preview_note.setWordWrap(True)
        self.lbl_preview_note.setStyleSheet("color:#666666;")
        prev = QWidget()
        pv = QVBoxLayout(prev)
        top = QHBoxLayout()
        top.addWidget(QLabel(tr("p86.screen")))
        top.addWidget(self.combo_tree, 1)
        top.addWidget(self.btn_home)
        top.addWidget(self.chk_zones)
        pv.addLayout(top)
        pv.addWidget(self.screen_view, 1)
        # Les boutons de menu et les cases de flags sont dans des bandes défilantes : sinon un écran à nombreux
        # liens (VIS409 : 7 entrées de menu) imposait sa largeur au panneau et masquait le code à gauche.
        pv.addLayout(self._strip(tr("p86.links"), self.links_box))
        pv.addLayout(self._strip(tr("p86.flags"), self.flags_box))
        pv.addWidget(self.lbl_preview_note)

        # --- plan et problèmes ---
        self.outline = QTreeWidget()
        self.outline.setHeaderHidden(True)
        self.outline.itemActivated.connect(self.on_outline_item)
        self.outline.itemClicked.connect(self.on_outline_item)
        self.problems = QListWidget()
        self.problems.itemDoubleClicked.connect(self.on_problem_item)

        # --- espace de travail : fichiers du GEM (dossier) puis plan du fichier ouvert ---
        self.files = QTreeWidget()
        self.files.setHeaderHidden(True)
        self.files.setRootIsDecorated(False)
        self.files.itemActivated.connect(self.on_file_item)
        self.files.itemClicked.connect(self.on_file_item)
        self.lbl_files = QLabel(f"<b>{tr('p86.files')}</b>")
        self.lbl_outline = QLabel(f"<b>{tr('p86.tab_outline')}</b>")
        left = QSplitter(Qt.Orientation.Vertical)
        left.addWidget(self._titled(self.lbl_files, self.files))
        left.addWidget(self._titled(self.lbl_outline, self.outline))
        left.setSizes([220, 520])
        left.setChildrenCollapsible(False)

        # --- aperçu à droite du code, problèmes en bandeau dessous ---
        self.side = prev                       # panneau d'aperçu (nom conservé : make_help_images.py)
        code_prev = QSplitter(Qt.Orientation.Horizontal)
        code_prev.addWidget(self.editor)
        code_prev.addWidget(prev)
        code_prev.setSizes([640, 600])
        code_prev.setStretchFactor(0, 1)
        code_prev.setChildrenCollapsible(False)
        self.lbl_problems = QLabel(f"<b>{tr('p86.tab_problems')}</b>")
        center = QSplitter(Qt.Orientation.Vertical)
        center.addWidget(code_prev)
        center.addWidget(self._titled(self.lbl_problems, self.problems))
        center.setSizes([650, 130])
        center.setStretchFactor(0, 1)
        center.setChildrenCollapsible(False)

        split = QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(left)
        split.addWidget(center)
        split.setSizes([270, 1240])
        split.setStretchFactor(1, 1)
        split.setChildrenCollapsible(False)
        self.setCentralWidget(split)

        # --- barre d'outils ---
        tb = QToolBar()
        tb.setMovable(False)
        self.addToolBar(tb)
        self.toolbar = tb
        self.act_edit = QAction(make_icon("pencil"), tr("act.edit_mode"), self, checkable=True)
        self.act_edit.setShortcut("Ctrl+E")
        self.act_edit.setToolTip(tr("p86.tip_edit"))
        self.act_edit.toggled.connect(self.set_edit_mode)
        self.act_save = QAction(tr("act.save"), self)
        self.act_save.setShortcut(QKeySequence.StandardKey.Save)
        self.act_save.triggered.connect(self.save)
        self.act_undo = QAction(make_icon("undo"), tr("act.undo"), self)
        self.act_undo.triggered.connect(self.editor.undo)
        self.act_redo = QAction(make_icon("redo"), tr("act.redo"), self)
        self.act_redo.triggered.connect(self.editor.redo)
        self.act_refresh = QAction(tr("p86.refresh"), self)
        self.act_refresh.setShortcut("F5")
        self.act_refresh.triggered.connect(self.analyse)
        self.act_mtc = QAction(tr("p86.open_mtc"), self)
        self.act_mtc.setToolTip(tr("p86.tip_open_mtc"))
        self.act_mtc.triggered.connect(self.open_mtc)
        self.act_compile = QAction(make_icon("compile"), tr("act.compile"), self)
        self.act_compile.setShortcut("Ctrl+F9")
        self.act_compile.setToolTip(tr("p86.tip_compile"))
        self.act_compile.triggered.connect(self.compile)
        for a in (self.act_edit, self.act_undo, self.act_redo):
            tb.addAction(a)
        tb.addSeparator()
        tb.addAction(self.act_save)
        tb.addAction(self.act_refresh)
        tb.addSeparator()
        tb.addAction(self.act_mtc)
        tb.addAction(self.act_compile)
        tb.addSeparator()
        self.find_edit = QLineEdit()
        self.find_edit.setPlaceholderText(tr("p86.find"))
        self.find_edit.setClearButtonEnabled(True)
        self.find_edit.setMaximumWidth(220)
        self.find_edit.returnPressed.connect(self.find_next)
        tb.addWidget(self.find_edit)

        self.lbl_status = QLabel("")
        self.statusBar().addWidget(self.lbl_status, 1)
        self.lbl_mode = QLabel("")
        self.statusBar().addPermanentWidget(self.lbl_mode)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(700)
        self._timer.timeout.connect(self.analyse)

        self.load()

    # ------------------------------------------------------------------ fichier
    def load(self):
        text, self.encoding, self.eol, self.eof = pm.read_source(self.path)
        self.editor.blockSignals(True)
        self.editor.setText(text)
        self.editor.blockSignals(False)
        self.editor.setEolMode({"\r\n": QsciScintilla.EolMode.EolWindows, "\n": QsciScintilla.EolMode.EolUnix}
                               .get(self.eol, QsciScintilla.EolMode.EolWindows))
        self.editor.SendScintilla(QsciScintilla.SCI_EMPTYUNDOBUFFER)
        self.editor.setModified(False)
        self._archived = False                     # nouvelle ouverture : l'original sera archivé à la 1re sauvegarde
        self.network = self.is_network(self.path)
        # crayon gris : fichier sur le réseau, non modifiable (un clic explique pourquoi)
        from icons import LOCKED_GREY
        self.act_edit.setIcon(make_icon("pencil", color=LOCKED_GREY) if self.network else make_icon("pencil"))
        self.act_edit.setToolTip(tr("p86.network") if self.network else tr("p86.tip_edit"))
        self.set_edit_mode(False)
        mtcs = mtc_files_near(self.path)
        self.mtc_path = mtcs[0] if mtcs else ""
        self.mtc_decls, self.mtc_used = mtc_names(self.mtc_path)
        self.act_mtc.setEnabled(bool(self.mtc_path))
        self.act_compile.setEnabled(bool(self.mtc_path))
        self.analyse()
        self.go_home()

    @staticmethod
    def is_network(path):
        if path.startswith("\\\\") or path.startswith("//"):
            return True
        try:
            import ctypes
            drive = os.path.splitdrive(path)[0]
            if drive:
                return ctypes.windll.kernel32.GetDriveTypeW(drive + "\\") == 4
        except Exception:
            pass
        return False

    def set_edit_mode(self, on):
        if on and self.network:
            QMessageBox.information(self, tr("p86.title_short"), tr("p86.network"))
            on = False
        self.act_edit.blockSignals(True)
        self.act_edit.setChecked(on)
        self.act_edit.blockSignals(False)
        self.editor.setReadOnly(not on)
        self.editor.setPaper(QColor("#FFFDF0" if on else "#FFFFFF"))
        self.lexer.apply_paper(QColor("#FFFDF0" if on else "#FFFFFF"))
        self.act_save.setEnabled(on)
        self.lbl_mode.setText(tr("p86.mode_edit") if on else tr("p86.mode_view"))
        self.update_title()

    def update_title(self):
        t = tr("p86.title", file=os.path.basename(self.path))
        if self.editor.isModified():
            t += " *"
        self.setWindowTitle(t)

    def save(self):
        if self.editor.isReadOnly():
            return False
        try:
            if not self.archive_original():
                return False
            pm.write_source(self.path, self.editor.text(), self.encoding, self.eof)
        except OSError as e:
            QMessageBox.critical(self, tr("p86.title_short"), str(e))
            return False
        self.editor.setModified(False)
        self.statusBar().showMessage(tr("p86.saved", path=self.path), 6000)
        if self.main is not None:
            self.main._p86_checked = (None, 0.0)    # 1.17.5 : le dossier des .P86 sera relu à la prochaine vérification
        self.analyse()
        return True

    def archive_original(self):
        """Première sauvegarde depuis l'ouverture : archive l'original comme pour les programmes .MTC
        (NOM_JJMMAA.nnn.P86, JJMMAA = date de l'original), selon le paramètre d'archivage (demander / toujours /
        jamais) de la fenêtre principale. « Jamais » : copie de secours .bak comme avant. False = annulé."""
        import shutil
        import datetime as _dt
        if getattr(self, "_archived", False) or not os.path.exists(self.path):
            return True
        mode = getattr(self.main, "archive_mode", "ask") if self.main is not None else "ask"
        folder, name = os.path.split(self.path)
        stem, ext = os.path.splitext(name)
        stamp = _dt.datetime.fromtimestamp(os.path.getmtime(self.path)).strftime("%d%m%y")
        archive = next((os.path.join(folder, f"{stem}_{stamp}.{n:03d}{ext}") for n in range(1000)
                        if not os.path.exists(os.path.join(folder, f"{stem}_{stamp}.{n:03d}{ext}"))),
                       os.path.join(folder, f"{stem}_{stamp}.999{ext}"))
        do = mode == "always"
        if mode == "ask":
            r = QMessageBox.question(self, tr("p86.title_short"),
                                     tr("p86.archive_ask", archive=os.path.basename(archive), file=name),
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                                     | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Yes)
            if r == QMessageBox.StandardButton.Cancel:
                return False
            do = r == QMessageBox.StandardButton.Yes
        if do:
            shutil.copy2(self.path, archive)
            self.statusBar().showMessage(tr("p86.archived", archive=os.path.basename(archive)), 8000)
        elif not os.path.exists(self.path + ".bak"):
            shutil.copy2(self.path, self.path + ".bak")
        self._archived = True
        return True

    def closeEvent(self, event):
        if self.editor.isModified():
            r = QMessageBox.question(self, tr("p86.title_short"), tr("p86.unsaved"),
                                     QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
                                     | QMessageBox.StandardButton.Cancel)
            if r == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return
            if r == QMessageBox.StandardButton.Save and not self.save():
                event.ignore()
                return
        if self.main is not None and hasattr(self.main, "_p86_windows"):
            self.main._p86_windows = [w for w in self.main._p86_windows if w is not self]
        super().closeEvent(event)

    # ------------------------------------------------------------------ analyse
    def on_text_changed(self):
        self._timer.start()

    def analyse(self):
        self._timer.stop()
        text = self.editor.text()
        try:
            # les autres .P86 du dossier sont liés au même GEM (LINK86) : leurs noms PUBLIC et leurs écrans
            # sont connus (pas de fausse « référence inconnue », navigation vers leurs écrans)
            self.model = pm.PlmFile(text, self.path, peers=pm.folder_peers(self.path))
        except Exception as e:                  # une analyse ratée ne doit jamais bloquer l'édition
            self.model = None
            self.lbl_status.setText(tr("p86.parse_error", err=e))
            return
        m = self.model
        self.lexer.procs = {pm.norm(p["name"]) for p in m.procs}
        self.line_objects = {o.line: o for _n, objs in m.trees for o in objs}
        problems = list(m.problems)
        if self.mtc_path:
            names = set(self.mtc_decls) | self.mtc_used
            problems += m.check_against(names)
        rank = {"error": 0, "warning": 1, "info": 2}
        problems.sort(key=lambda p: (rank[p.sev], p.line, p.col))
        self.problem_list = problems
        self.show_problems()
        self.fill_outline()
        self.fill_trees()
        n_err = sum(1 for p in problems if p.sev == "error")
        n_warn = sum(1 for p in problems if p.sev == "warning")
        prog = os.path.basename(self.mtc_path) if self.mtc_path else tr("p86.no_mtc")
        self.lbl_status.setText(tr("p86.status", trees=len(m.trees), procs=len([p for p in m.procs if not
                                                                                  p["external"]]),
                                   errors=n_err, warnings=n_warn, mtc=prog, enc=self.encoding))
        self.lbl_problems.setText(f"<b>{tr('p86.tab_problems')}</b>" + (f" ({len(problems)})" if problems else ""))
        self.fill_files()
        self.editor.recolor()

    def show_problems(self):
        ed = self.editor
        size = ed.length()
        for ind in (IND_ERR, IND_WARN, IND_INFO):
            ed.SendScintilla(QsciScintilla.SCI_SETINDICATORCURRENT, ind)
            ed.SendScintilla(QsciScintilla.SCI_INDICATORCLEARRANGE, 0, size)
        self.problems.clear()
        for p in self.problem_list:
            ind = {"error": IND_ERR, "warning": IND_WARN}.get(p.sev, IND_INFO)
            if p.length > 0:
                ed.fillIndicatorRange(p.line, p.col, p.line, p.col + p.length, ind)
            icon = {"error": "✖", "warning": "⚠"}.get(p.sev, "ℹ")
            item = QListWidgetItem(f"{icon}  {tr('p86.line', n=p.line + 1)} : {tr(p.key, **p.args)}")
            item.setForeground(QColor({"error": "#C62828", "warning": "#8A6100"}.get(p.sev, "#1565C0")))
            item.setData(Qt.ItemDataRole.UserRole, (p.line, p.col))
            self.problems.addItem(item)
        if not self.problem_list:
            self.problems.addItem(QListWidgetItem("✔ " + tr("p86.no_problem")))

    def fill_outline(self):
        m = self.model
        self.outline.clear()

        def group(title, rows):
            g = QTreeWidgetItem([f"{title} ({len(rows)})"])
            f = g.font(0)
            f.setBold(True)
            g.setFont(0, f)
            self.outline.addTopLevelItem(g)
            for label, line in rows:
                it = QTreeWidgetItem([label])
                it.setData(0, Qt.ItemDataRole.UserRole, line)
                g.addChild(it)
            g.setExpanded(len(rows) <= 40)
            return g

        if m.trees:
            group(tr("p86.o_screens"), [(f"{n}  —  {len(objs)} " + tr("p86.objects"), objs[0].line if objs else 0)
                                        for n, objs in m.trees])
        group(tr("p86.o_procs"), [(p["name"] + ("  (" + tr("p86.external") + ")" if p["external"] else
                                                 "  (PUBLIC)" if p["public"] else ""), p["line"]) for p in m.procs])
        if m.strings:
            group(tr("p86.o_texts"), [(f"{s['name']} : « {pm.shown_text(s).strip()} »", s["line"])
                                      for s in sorted(m.strings.values(), key=lambda s: s["line"])])
        usage = m.usage()
        if usage:
            rows = []
            for var in sorted(usage, key=lambda v: (v[0], int(v[1:]) if v[1:].isdigit() else 0)):
                roles = sorted({tr("p86.role_" + r[0]) for r in usage[var]})
                desc = self.mtc_decls.get(var, "")
                label = f"{var}  —  {', '.join(roles)}" + (f"  ·  {desc}" if desc else "")
                rows.append((label, usage[var][0][2]))
            group(tr("p86.o_vars"), rows)
        if m.includes:
            group(tr("p86.o_includes"), [(spec + ("" if found else "  (" + tr("p86.not_found") + ")"), line)
                                         for spec, found, line in m.includes])

    def fill_trees(self):
        m = self.model
        names = [n for n, _o in m.trees]
        keep = self.current_tree if self.current_tree in names else (m.home_tree() if names else "")
        self.combo_tree.blockSignals(True)
        self.combo_tree.clear()
        for n in names:
            self.combo_tree.addItem(n, n)
        if keep:
            self.combo_tree.setCurrentIndex(max(0, self.combo_tree.findData(keep)))
        self.combo_tree.blockSignals(False)
        self.side.setEnabled(bool(names))
        self.current_tree = keep
        self.render_tree()

    # ------------------------------------------------------------------ aperçu
    def on_tree_changed(self, _i):
        self.current_tree = self.combo_tree.currentData() or ""
        self.render_tree()

    def go_home(self):
        if self.model and self.model.trees:
            home = self.model.home_tree()
            self.combo_tree.setCurrentIndex(max(0, self.combo_tree.findData(home)))

    def show_tree(self, name):
        i = self.combo_tree.findData(name)
        if i >= 0:
            self.combo_tree.setCurrentIndex(i)
            return
        # écran défini dans un autre .P86 du même GEM : il s'ouvre dans sa propre fenêtre
        path = self.model.tree_file(name) if self.model is not None else ""
        if path and os.path.normcase(path) != os.path.normcase(self.path):
            w = self.switch_file(path)
            if w is not None:
                w.show_tree(name)

    def on_zones(self, on):
        self.screen_view.show_zones = on
        self.screen_view.update()

    def render_tree(self):
        m = self.model
        if not m or not self.current_tree:
            self.screen_view.set_screen(None)
            return
        scr = self._render()
        self.screen_view.set_screen(scr)
        self._clear_layout(self.links_box)
        for text, target in pm.links_of(m, self.current_tree):
            b = QPushButton(text[:28])
            other = m.tree_file(target)
            b.setToolTip(target + (f" ({os.path.basename(other)})"
                                   if other and os.path.normcase(other) != os.path.normcase(self.path) else ""))
            b.clicked.connect(lambda _c=False, t=target: self.show_tree(t))
            self.links_box.addWidget(b)
        self._clear_layout(self.flags_box)
        for var in pm.flags_of_tree(m, self.current_tree):
            c = QCheckBox(var)
            c.setChecked(var in self.flags_on)
            desc = self.mtc_decls.get(var, "")
            c.setToolTip(desc or tr("p86.flag_tip", var=var))
            c.toggled.connect(lambda on, v=var: self.toggle_flag(v, on))
            self.flags_box.addWidget(c)
        self.on_cursor()

    @staticmethod
    def _titled(label, widget):
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(2, 2, 2, 0)
        lay.setSpacing(2)
        lay.addWidget(label)
        lay.addWidget(widget, 1)
        return box

    # ------------------------------------------------------------------ espace de travail
    def fill_files(self):
        """Fichiers .P86 du dossier (même GEM) avec leur nombre d'écrans ; le fichier ouvert en gras."""
        self.files.clear()
        folder = os.path.dirname(self.path)
        peers = {os.path.normcase(m.path): m for m in pm.folder_peers(self.path)}
        try:
            names = sorted(n for n in os.listdir(folder) if n.upper().endswith(".P86"))
        except OSError:
            names = []
        for n in names:
            p = os.path.join(folder, n)
            current = os.path.normcase(p) == os.path.normcase(self.path)
            m = self.model if current else peers.get(os.path.normcase(p))
            n_trees = len(m.trees) if m is not None else 0
            n_procs = len([x for x in m.procs if not x["external"]]) if m is not None else 0
            detail = tr("p86.file_detail", trees=n_trees, procs=n_procs)
            it = QTreeWidgetItem([f"{n}   {detail}"])
            it.setData(0, Qt.ItemDataRole.UserRole, p)
            it.setToolTip(0, p)
            if current:
                f = it.font(0)
                f.setBold(True)
                it.setFont(0, f)
            self.files.addTopLevelItem(it)

    def on_file_item(self, item, _col=0):
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if path:
            self.switch_file(path)

    def switch_file(self, path):
        """Ouvre un autre .P86 du GEM dans cette fenêtre (ou active la fenêtre qui l'affiche déjà)."""
        path = os.path.abspath(path)
        if os.path.normcase(path) == os.path.normcase(self.path):
            return self
        for w in list(getattr(self.main, "_p86_windows", []) if self.main is not None else []):
            try:
                if w is not self and os.path.normcase(w.path) == os.path.normcase(path):
                    w.show()
                    w.raise_()
                    w.activateWindow()
                    return w
            except RuntimeError:
                continue
        if self.editor.isModified():
            r = QMessageBox.question(self, tr("p86.title_short"), tr("p86.unsaved"),
                                     QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
                                     | QMessageBox.StandardButton.Cancel)
            if r == QMessageBox.StandardButton.Cancel:
                return None
            if r == QMessageBox.StandardButton.Save and not self.save():
                return None
        self.path = path
        self.current_tree = ""
        self.choice = None
        self.bits_on = set()
        self.load()
        return self

    @staticmethod
    def _strip(title, box):
        """Libellé + bande horizontale défilante contenant `box` (sa largeur ne dépend plus du contenu)."""
        inner = QWidget()
        box.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout(inner)
        row.setContentsMargins(0, 0, 0, 0)
        row.addLayout(box)
        row.addStretch(1)
        area = QScrollArea()
        area.setWidget(inner)
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        area.setFixedHeight(QPushButton("X").sizeHint().height() + 22)     # une ligne + barre de défilement
        area.setMinimumWidth(80)
        lay = QHBoxLayout()
        lay.addWidget(QLabel(title))
        lay.addWidget(area, 1)
        return lay

    @staticmethod
    def _clear_layout(lay):
        while lay.count():
            it = lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

    def toggle_flag(self, var, on):
        if on:
            self.flags_on.add(var)
        else:
            self.flags_on.discard(var)
        self.screen_view.set_screen(self._render())
        self.on_cursor()

    def _render(self):
        choice = self.choice if self.choice is not None and self.choice.tree == self.current_tree else None
        return pm.render(self.model, self.current_tree, self.flags_on, bits_on=self.bits_on, selected=choice)

    def on_object_clicked(self, o):
        if isinstance(o, pm.BitMark):            # voyant : simulation de l'état de l'entrée / sortie
            self.bits_on ^= {o.key}
            self.screen_view.set_screen(self._render())
            return
        fl = o.flags()
        if o.kind == "text" and fl["edit"] and fl["follow"]:   # choix de l'opérateur : passe sous le curseur
            self.choice = o
            self.screen_view.set_screen(self._render())
        self.goto(o.line, 0)

    def on_cursor(self, *_):
        line, _i = self.editor.getCursorPosition()
        o = self.line_objects.get(line)
        if o is not None and self.model is not None:
            if o.tree != self.current_tree:
                self.screen_view.set_selected(None)
            else:
                self.screen_view.set_selected(o)
        else:
            self.screen_view.set_selected(None)

    # ------------------------------------------------------------------ navigation
    def goto(self, line, col=0):
        self.editor.setCursorPosition(line, col)
        self.editor.ensureLineVisible(line)
        self.editor.SendScintilla(QsciScintilla.SCI_SETFIRSTVISIBLELINE, max(0, line - 5))
        self.editor.setFocus()

    def on_outline_item(self, item, _col=0):
        line = item.data(0, Qt.ItemDataRole.UserRole)
        if isinstance(line, int):
            self.goto(line)
            o = self.line_objects.get(line)
            if o is not None:
                self.show_tree(o.tree)

    def on_problem_item(self, item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if data:
            self.goto(*data)

    def find_next(self):
        text = self.find_edit.text()
        if text and not self.editor.findFirst(text, False, False, False, True):
            self.statusBar().showMessage(tr("p86.not_found_text", text=text), 4000)

    def word_at(self, line, index):
        t = self.editor.text(line)
        for mm in re.finditer(r"[A-Za-z_][\w$]*", t):
            if mm.start() <= index < mm.end():
                return mm.group(0), mm.start(), t
        return "", -1, t

    def goto_definition(self, line, index):
        word, _s, _t = self.word_at(line, index)
        if not word or self.model is None:
            return
        n = pm.norm(word)
        m = self.model
        for p in m.procs:
            if pm.norm(p["name"]) == n and not p["external"]:
                return self.goto(p["line"])
        d = m.decls.get(n)
        if d is not None:
            return self.goto(m.line_of(d.pos), m.col_of(d.pos))
        if self.model.tree(word):
            self.show_tree(word)

    # ------------------------------------------------------------------ infobulles
    def object_tip(self, o):
        m = self.model
        lang = current_language()
        if isinstance(o, pm.BitMark):
            state = tr("p86.bit_on") if o.key in self.bits_on else tr("p86.bit_off")
            kind = tr("p86.bit_in") if o.is_input else tr("p86.bit_out")
            return (f"<div style='white-space:pre'><b>{html.escape(kind)}</b> {html.escape(o.label)} : "
                    f"{html.escape(state)}<br><small><i>{html.escape(tr('p86.bit_click'))}</i></small></div>")
        lines = [f"<b>{html.escape(o.tree)} [{o.index + 1}]</b> : {html.escape(m.describe_object(o, lang))}"]
        for value in (o.obj, o.flag):
            if isinstance(value, tuple) and value[0] == "mtc" and isinstance(value[2], int):
                var = f"{pm.MTC_ARRAYS[value[1]]}{value[2]}"
                desc = self.mtc_decls.get(var)
                lines.append(f"{var} : " + (html.escape(desc) if desc else tr("p86.var_unknown")))
        lines.append(f"<small><i>{html.escape(tr('p86.tip_click'))}</i></small>")
        return "<div style='white-space:pre'>" + "<br>".join(lines) + "</div>"

    def tip_at(self, line, index):
        m = self.model
        if m is None:
            return ""
        word, start, text = self.word_at(line, index)
        if not word:
            return ""
        up, n = word.upper(), pm.norm(word)
        rows = []
        # REG(n) / LF(n) / EF(n) : variable du programme MTC
        if up in pm.MTC_ARRAYS:
            mm = re.match(r"\s*\(\s*([^()]*)\)", text[start + len(word):])
            if mm:
                idx = m.eval(mm.group(1))
                if isinstance(idx, int):
                    var = f"{pm.MTC_ARRAYS[up]}{idx}"
                    desc = self.mtc_decls.get(var)
                    rows.append(f"<b>{word}({idx})</b> = <b>{var}</b> " + tr("p86.of_mtc"))
                    rows.append(html.escape(desc) if desc else tr("p86.var_unknown"))
                    roles = sorted({tr("p86.role_" + r[0]) for r in m.usage().get(var, [])})
                    if roles:
                        rows.append(tr("p86.roles", roles=", ".join(roles)))
        elif n in m.lits and (m.lit_origin.get(n) is not None or n in pm.BUILTIN_LIT):
            v = m.eval(m.lits[n])
            val = f"{v} = {v:X}H" if isinstance(v, int) else html.escape(m.lits[n])
            origin = m.lit_origin.get(n)
            rows.append(f"<b>{html.escape(word)}</b> = {val}"
                        + (f"  <small>({html.escape(os.path.basename(origin))})</small>" if origin else ""))
            meaning = tr("p86.lit_" + n) if tr("p86.lit_" + n) != "p86.lit_" + n else ""
            if not meaning and (n.startswith("BCK") or n.startswith("FOR")) and isinstance(v, int):
                names = pm.COLOR_NAMES if current_language() == "fr" else pm.COLOR_NAMES_EN
                meaning = (tr("p86.bg") if n.startswith("BCK") else tr("p86.fg")) + " : " + \
                    (names[(v >> 4) & 7] if n.startswith("BCK") else names[v & 7])
            if meaning:
                rows.append(html.escape(meaning))
        elif n in m.strings:
            s = m.strings[n]
            rows.append(f"<b>{html.escape(s['name'])}</b> : « {html.escape(pm.shown_text(s))} »")
            rows.append(tr("p86.str_info", declared=s["declared"], actual=len(s["text"])))
        else:
            for p in m.procs:
                if pm.norm(p["name"]) == n:
                    kind = tr("p86.external") if p["external"] else ("PUBLIC" if p["public"] else "")
                    rows.append(f"<b>{html.escape(p['name'])}</b> : " + tr("p86.proc_tip", line=p["line"] + 1)
                                + (f" ({kind})" if kind else ""))
                    break
            else:
                if m.tree(word):
                    rows.append(f"<b>{html.escape(word)}</b> : " + tr("p86.tree_tip", n=len(m.tree(word))))
        o = self.line_objects.get(line)
        if o is not None:
            rows.append(f"<hr><b>{html.escape(o.tree)} [{o.index + 1}]</b> : "
                        f"{html.escape(m.describe_object(o, current_language()))}")
        if not rows:
            return ""
        return "<div style='white-space:pre'>" + "<br>".join(rows) + "</div>"

    # ------------------------------------------------------------------ programme MTC, compilation
    def open_mtc(self):
        if self.mtc_path and self.main is not None:
            if getattr(self.main, "current_file_path", None) and os.path.normcase(
                    os.path.abspath(self.main.current_file_path)) == os.path.normcase(self.mtc_path):
                self.main.raise_()
                self.main.activateWindow()
                return
            if self.main.confirm_discard_changes():
                self.main.load_file(self.mtc_path)
                self.main.raise_()

    def compile(self):
        if not self.mtc_path or self.main is None:
            return
        if self.editor.isModified():
            r = QMessageBox.question(self, tr("p86.title_short"), tr("p86.save_before_compile"),
                                     QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Cancel)
            if r != QMessageBox.StandardButton.Save or not self.save():
                return
        from ui_compile import compile_available
        ok, why = compile_available()
        if not ok:
            QMessageBox.warning(self, tr("bld.title_short"), tr("bld.no_engine", err=why))
            return
        from compile_dialog import CompileDialog
        from ui_common import V30_ROOT
        dlg = CompileDialog(self.main, self.mtc_path, self.main.settings, V30_ROOT)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        dlg.show()
        dlg.raise_()
