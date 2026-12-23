"""Widgets de la fenêtre principale : mise à jour en arrière-plan, mini-carte, éditeur de code."""
from ui_common import *
from PyQt6.QtCore import QEvent
from PyQt6.QtGui import QPainterPath, QPalette


class Watermark(QWidget):
    """Filigrane « notepad / FOR MTC » en relief léger, avec un motif de grafcet au centre d'un éditeur vide ; ne reçoit aucun clic."""

    def __init__(self, editor):
        super().__init__(editor.viewport())
        self._host = editor.viewport()
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._host.installEventFilter(self)
        self.setGeometry(self._host.rect())
        self.hide()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Resize:
            self.setGeometry(self._host.rect())
        return False

    @staticmethod
    def _text(text, px, weight, italic=False, spacing=0.0):
        font = QFont("Segoe UI")
        font.setPixelSize(max(6, int(px)))
        font.setWeight(weight)
        font.setItalic(italic)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
        path = QPainterPath()
        path.addText(0, 0, font, text)
        return path

    def paintEvent(self, _event):
        """Motif de grafcet (deux étapes et une transition) + « notepad / FOR MTC » en relief léger."""
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.fillRect(self.rect(), self.palette().color(QPalette.ColorRole.Window))   # gris d'origine de la fenêtre
        if w < 120 or h < 80:
            return
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        DW, DH = 470.0, 170.0                                 # dessin en 470 x 170, mis à l'échelle
        sc = min(w * 0.58 / DW, h * 0.46 / DH)
        p.translate(w / 2 - DW / 2 * sc, h / 2 - DH / 2 * sc)
        p.scale(sc, sc)
        shapes = []                                           # (chemin, rempli ?, épaisseur du trait)
        for y in (0, 124):                                    # étapes 1 et 2
            r = QPainterPath()
            r.addRect(0, y, 46, 46)
            shapes.append((r, False, 4))
        liaison = QPainterPath()
        liaison.moveTo(23, 46)
        liaison.lineTo(23, 124)
        shapes.append((liaison, False, 4))
        barre = QPainterPath()                                # barre de transition
        barre.moveTo(6, 85)
        barre.lineTo(40, 85)
        shapes.append((barre, False, 7))
        for txt, cy in (("1", 23), ("2", 147)):
            chiffre = self._text(txt, 24, QFont.Weight.DemiBold)
            box = chiffre.boundingRect()
            chiffre.translate(23 - box.center().x(), cy - box.center().y())
            shapes.append((chiffre, True, 0))
        note = self._text("notepad", 74, QFont.Weight.Light, True, -1)
        note.translate(76, 80)
        fortil = self._text("FOR MTC", 28, QFont.Weight.Black, False, 8)
        fortil.translate(80, 132)
        for path in (note, fortil):
            shapes.append((path, True, 0))
        for dx, dy, color in ((-1.1, -1.1, QColor(255, 255, 255, 230)),      # lumière en haut à gauche
                              (1.1, 1.1, QColor(0, 0, 0, 55)),               # ombre en bas à droite
                              (0, 0, QColor(120, 130, 140, 40))):            # face
            p.save()
            p.translate(dx, dy)
            for path, filled, lw in shapes:
                if filled:
                    p.fillPath(path, color)
                else:
                    p.setPen(QPen(color, lw))
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.drawPath(path)
            p.restore()


class ClickLabel(QLabel):
    """Étiquette qui signale un double-clic."""
    doubleClicked = pyqtSignal()

    def mouseDoubleClickEvent(self, event):
        self.doubleClicked.emit()
        super().mouseDoubleClickEvent(event)


class UpdateWorker(QThread):
    """Vérifie la mise à jour en arrière-plan (l'interface ne se bloque pas)."""
    result_ready = pyqtSignal(dict)

    def __init__(self, source, current_version, parent=None):
        super().__init__(parent)
        self.source = source
        self.current_version = current_version

    def run(self):
        self.result_ready.emit(check_for_update(self.source, self.current_version))


class MiniMap(QWidget):
    """
    Aperçu réduit du document, placé à droite d'un éditeur :
    - une barre par ligne (longueur proportionnelle), commentaires en vert ;
    - les lignes modifiées en couleur ;
    - 1.17.4 : les lignes où se trouve une variable surveillée, dans la couleur de la variable (bord gauche) ;
    - le rectangle de la zone visible ; clic / glisser pour naviguer.
    """
    def __init__(self, editor, mark_color, parent=None):
        super().__init__(parent)
        self.editor = editor
        self._mark_color = QColor(mark_color)
        self._bg = QColor("#FFFFFF")
        self._rows = {}
        self._scale = 1.0
        self._marks = set()
        self._watch_marks = {}                 # ligne -> couleur de la variable surveillée (la plus récente)
        self._dragging = False

        self.setFixedWidth(MINIMAP_WIDTH)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(150)
        self._timer.timeout.connect(self.rebuild)

        editor.textChanged.connect(self.schedule_rebuild)
        editor.verticalScrollBar().valueChanged.connect(lambda _v: self.update())

    def set_background(self, color):
        self._bg = QColor(color)
        self.update()

    def set_marks(self, marks):
        self._marks = set(marks)
        self.update()

    def set_watch_marks(self, marks):
        """{ligne: couleur} des lignes qui contiennent une variable surveillée."""
        self._watch_marks = {ln: QColor(c) for ln, c in marks.items()}
        self.update()

    def schedule_rebuild(self):
        self._timer.start()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.schedule_rebuild()

    def rebuild(self):
        """Recalcule les barres (appelé après modification du texte ou redimensionnement)."""
        lines = LINE_SPLIT.split(self.editor.text())
        n = max(1, len(lines))
        h = max(1, self.height())
        self._scale = min(MINIMAP_MAX_LINE_PX, h / n)

        rows = {}
        for i, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                continue
            py = int(i * self._scale)
            start = len(line) - len(line.lstrip())
            length = len(stripped)
            current = rows.get(py)
            if current is None or current[1] < length:
                rows[py] = (start, length, stripped.startswith("/"))
        self._rows = rows
        self.update()

    def visible_range(self):
        """Première et dernière lignes (du document) affichées dans l'éditeur."""
        ed = self.editor
        first_vis = ed.SendScintilla(QsciScintilla.SCI_GETFIRSTVISIBLELINE)
        on_screen = ed.SendScintilla(QsciScintilla.SCI_LINESONSCREEN)
        first = ed.SendScintilla(QsciScintilla.SCI_DOCLINEFROMVISIBLE, first_vis)
        last = ed.SendScintilla(QsciScintilla.SCI_DOCLINEFROMVISIBLE, first_vis + on_screen)
        return first, max(first, last)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), self._bg)
        w = self.width()
        scale = self._scale
        mark_h = max(2, int(scale))

        # Zones modifiées
        band = QColor(self._mark_color)
        band.setAlpha(70)
        for ln in self._marks:
            y = int(ln * scale)
            p.fillRect(0, y, w, mark_h, band)
            p.fillRect(w - 4, y, 4, mark_h, self._mark_color)

        # Variables surveillées : bande légère et repère plein à gauche, dans la couleur de la variable
        for ln, color in self._watch_marks.items():
            y = int(ln * scale)
            light = QColor(color)
            light.setAlpha(60)
            p.fillRect(0, y, w, mark_h, light)
            p.fillRect(0, y, 4, mark_h, color)

        # Barres du texte
        bar_h = max(1, int(scale) - 1) if scale >= 2 else 1
        text_color = QColor("#A0A0A0")
        comment_color = QColor("#7DBB7D")
        for py, (start, length, is_comment) in self._rows.items():
            offset = min(start, 20)
            bw = max(2, min(int(length * 1.2), w - 12 - offset))
            p.fillRect(3 + offset, py, bw, bar_h, comment_color if is_comment else text_color)

        # Zone visible
        first, last = self.visible_range()
        y1 = int(first * scale)
        y2 = int((last + 1) * scale)
        h = max(10, y2 - y1)
        p.fillRect(0, y1, w, h, QColor(0, 0, 0, 35))
        p.setPen(QColor(110, 110, 110))
        p.drawRect(0, y1, w - 1, h - 1)
        p.end()

    def scroll_to_y(self, y):
        """Centre la vue de l'éditeur sur la ligne correspondant à la position y."""
        if self._scale <= 0:
            return
        line = int(y / self._scale)
        first, last = self.visible_range()
        target = max(0, line - (last - first) // 2)
        ed = self.editor
        visible = ed.SendScintilla(QsciScintilla.SCI_VISIBLEFROMDOCLINE, target)
        ed.SendScintilla(QsciScintilla.SCI_SETFIRSTVISIBLELINE, visible)
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self.scroll_to_y(event.position().y())

    def mouseMoveEvent(self, event):
        if self._dragging:
            self.scroll_to_y(event.position().y())

    def mouseReleaseEvent(self, event):
        self._dragging = False


class MTCCodeEditor(QsciScintilla):
    """
    Éditeur personnalisé basé sur QsciScintilla pour intégrer 
    la logique d'infobulle (Tooltip) au survol des variables.
    """
    def __init__(self, main_window, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.minimap = None
        self.mtc_lexer = None
        self.is_original = False     # True pour les éditeurs du volet « original »
        self.setMouseTracking(True)

    def word_at_point(self, pos):
        """Mot situé sous le point pos (coordonnées de l'éditeur), sinon chaîne vide."""
        position = self.SendScintilla(QsciScintilla.SCI_POSITIONFROMPOINTCLOSE, pos.x(), pos.y())
        if position < 0:
            return ""
        line, index = self.lineIndexFromPosition(position)
        return self.get_word_at_index(self.text(line), index)

    def keyPressEvent(self, event):
        """Ctrl+Espace : propose les variables (avec commentaire) même sans saisie préalable.
        Entrée en fin d'action d'une variable déclarée : ajoute « tabulation + commentaire » (option)."""
        if event.key() == Qt.Key.Key_Space and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.main_window.show_completion(self, force=True)
            event.accept()
            return
        if (event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not event.modifiers()
                and not self.isListActive() and hasattr(self.main_window, "add_action_comment")
                and self.main_window.add_action_comment(self)):
            event.accept()
            return
        super().keyPressEvent(event)

    def contextMenuEvent(self, event):
        """Clic droit : menu d'actions (édition, variable sous le curseur, signets)."""
        self.main_window.show_editor_menu(self, event.globalPos(), event.pos())
        event.accept()

    def mousePressEvent(self, event):
        """Ctrl + clic sur une variable : aller à sa déclaration."""
        if (event.button() == Qt.MouseButton.LeftButton
                and event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            pos = self.SendScintilla(QsciScintilla.SCI_POSITIONFROMPOINTCLOSE, event.pos().x(), event.pos().y())
            if pos >= 0 and hasattr(self.main_window, "open_exec_menu_at"):
                ln, _i = self.lineIndexFromPosition(pos)
                if self.text(ln).lstrip().startswith("/'") and self.main_window.open_exec_menu_at(self, ln):
                    event.accept()                       # Ctrl+clic sur /' : menu de l'exec sur ce groupe
                    return
            word = self.word_at_point(event.pos())
            step = parse_step(word) if word else None
            if step:
                word = f"{step[0]}T"      # étape kTm -> déclaration de la séquence kT
            if word and self.main_window.goto_declaration(word, self):
                event.accept()
                return
        super().mousePressEvent(event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()      # géré dans dropEvent (ouverture du fichier)
            if hasattr(self.main_window, "show_drop_hint"):
                self.main_window.show_drop_hint(event.mimeData().urls())   # bulle « Ouvrir » / « Comparer »
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            if hasattr(self.main_window, "show_drop_hint"):
                self.main_window.show_drop_hint(event.mimeData().urls())
            return
        super().dragMoveEvent(event)

    def dragLeaveEvent(self, event):
        if hasattr(self.main_window, "hide_drop_hint"):
            self.main_window.hide_drop_hint()
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            if hasattr(self.main_window, "hide_drop_hint"):
                self.main_window.hide_drop_hint()
            event.acceptProposedAction()
            urls = event.mimeData().urls()
            mw = self.main_window
            # déposé sur le volet Original : comparaison avec ce fichier
            if self in getattr(mw, "original_editors", []) and hasattr(mw, "compare_dropped") \
                    and mw.compare_dropped(urls):
                return
            mw.open_dropped_urls(urls)
            return
        super().dropEvent(event)

    def wheelEvent(self, event):
        """Ctrl + molette : zoom de la police (géré par la fenêtre principale)."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.main_window.change_font_size(1)
            elif delta < 0:
                self.main_window.change_font_size(-1)
            event.accept()
            return
        super().wheelEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        super().mouseMoveEvent(event)
        
        pos = event.pos()
        # Récupération de la position Scintilla via l'appel bas niveau natif
        position = self.SendScintilla(QsciScintilla.SCI_POSITIONFROMPOINTCLOSE, pos.x(), pos.y())
        
        if position >= 0:
            # Récupération de la ligne et de l'index à partir de la position
            line, index = self.lineIndexFromPosition(position)
            line_text = self.text(line)
            if line_text.lstrip().startswith("/'") and hasattr(self.main_window, "exec_line_tip"):
                tip = self.main_window.exec_line_tip(self, line)     # titre de groupe du menu de l'exec
                if tip:
                    self.show_persistent_tip(self.mapToGlobal(pos), f"<div style='white-space:pre'>{tip}</div>")
                    return

            word = self.get_word_at_index(line_text, index)
            
            step = parse_step(word) if word else None
            if step:
                seq_name = f"{step[0]}T"
                desc = self.main_window.find_variable_declaration(seq_name, self) or ""
                text = (f"<div style='white-space:pre'><b>{no_wrap_html(f'{step[0]}T{step[1]}')}</b>"
                        f"&nbsp;{no_wrap_html(tr('tip.step_is', n=step[1], seq=seq_name))}")
                if desc:
                    text += f"<br>{no_wrap_html(seq_name)}&nbsp;:&nbsp;{no_wrap_html(desc)}"
                text += f"<br><small><i>{no_wrap_html(tr('tip.goto_decl'))}</i></small></div>"
                self.show_persistent_tip(self.mapToGlobal(pos), text)
                return
            if word and len(word) > 1:
                tooltip_info = self.main_window.find_variable_declaration(word, self)
                if tooltip_info:
                    global_pos = self.mapToGlobal(pos)
                    # variables déclarées citées dans le commentaire : détails sous la description
                    cited = ""
                    for cname, cinfo in self.main_window.find_cited_variables(word, self):
                        detail = no_wrap_html(cname)
                        parts = [x for x in (cinfo["addr"],
                                             "[" + ",".join(cinfo["restr"]) + "]" if cinfo["restr"] else "") if x]
                        if parts:
                            detail = f"<b>{detail}</b>&nbsp;({no_wrap_html(' '.join(parts))})"
                        else:
                            detail = f"<b>{detail}</b>"
                        if cinfo["comment"]:
                            detail += f"&nbsp;:&nbsp;{no_wrap_html(cinfo['comment'])}"
                        cited += f"<br>&nbsp;&nbsp;&#8627;&nbsp;{detail}"
                    # utilisée par un écran / une routine PL/M du dossier du programme affiché : pas pour un autre
                    # programme comparé dans le volet Original
                    other = self.is_original and getattr(self.main_window, "compare_path", None) is not None
                    if hasattr(self.main_window, "gem_usage_text") and not other:
                        gem = self.main_window.gem_usage_text(word)
                        if gem:
                            cited += "<br>" + gem
                    # white-space:pre + espaces insécables : aucun retour à la ligne
                    self.show_persistent_tip(
                        global_pos,
                        f"<div style='white-space:pre'>"
                        f"<b>{no_wrap_html(word)}</b>&nbsp;:&nbsp;{no_wrap_html(tooltip_info)}"
                        f"{cited}"
                        f"<br><small><i>{no_wrap_html(tr('tip.goto_decl'))}</i></small>"
                        f"</div>"
                    )
                    return

        QToolTip.hideText()

    def show_persistent_tip(self, global_pos, text):
        """Infobulle qui reste affichée tant que la souris est sur le mot (elle est masquée quand on en sort)."""
        QToolTip.showText(global_pos, text, self, QRect(), 3600000)

    def get_word_at_index(self, line_text, index):
        """Mot (variable entière) autour de l'index : « SA1:0 » est un seul mot, pas « SA1 » puis « 0 »."""
        if not line_text or index >= len(line_text):
            if line_text:
                index = len(line_text) - 1
            else:
                return ""
        found = ""
        for m in RE_WORD.finditer(line_text):
            if m.start() <= index < m.end():
                return m.group(0)
            if m.end() == index:               # curseur juste après le mot
                found = m.group(0)
        return found
