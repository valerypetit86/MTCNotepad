"""
Fenêtre d'affichage graphique des grafcets (séquences nT) d'un programme MTC.

Un onglet par grafcet. Survol d'une étape : description ; survol d'une barre de transition :
réceptivité ; double-clic : retour à la ligne du programme. Zoom (Ctrl+molette), déplacement
à la souris, impression (séquence affichée ou toutes) et export PDF (une séquence par page).
"""
import datetime
import html
import os
import re
import textwrap

from PyQt6.QtCore import Qt, QRectF, QPointF, QTimer, pyqtSignal, QEvent, QRect
from PyQt6.QtGui import (
    QCursor, QFontMetricsF, QPen, QBrush, QColor, QPainter, QFont, QPdfWriter, QPageSize, QPageLayout,
    QPolygonF, QPixmap,
)
from PyQt6.QtWidgets import (
    QStyle,
    QDialog, QVBoxLayout, QHBoxLayout, QGraphicsView, QGraphicsScene,
    QGraphicsRectItem, QGraphicsPathItem, QGraphicsPolygonItem, QGraphicsSimpleTextItem,
    QPushButton, QFileDialog, QLabel, QMessageBox, QCheckBox, QLineEdit,
    QSplitter, QStackedWidget, QWidget, QApplication, QMenu, QInputDialog, QScrollArea, QTableWidget, QTableWidgetItem, QAbstractItemView,
)
from PyQt6.QtGui import QPainterPath, QFontMetrics, QKeySequence, QShortcut

from grafcet_place import place_conditions
from toast import notify
from mtc_parser import rev_register_of


def draw_title_block(painter, rect, cells, label_pt=7, value_pt=11):
    """Cartouche : cadre divisé en cases verticales ; cells = [(libellé, valeur, largeur relative)]."""
    painter.save()
    pen = QPen(QColor("#000000"))
    pen.setWidthF(max(1.0, rect.height() / 90))
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRect(rect)
    total = float(sum(c[2] for c in cells)) or 1.0
    label_font = QFont()
    label_font.setPointSizeF(label_pt)
    value_font = QFont()
    value_font.setPointSizeF(value_pt)
    value_font.setBold(True)
    pad = rect.height() * 0.08
    x = rect.left()
    align_l = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    for i, (label, value, stretch) in enumerate(cells):
        w = rect.width() * stretch / total
        if i:
            painter.setPen(pen)
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
        painter.setFont(label_font)
        painter.setPen(QColor("#555555"))
        painter.drawText(QRectF(x + pad, rect.top() + pad / 2, w - 2 * pad, rect.height() * 0.3), align_l, label)
        painter.setFont(value_font)
        painter.setPen(QColor("#000000"))
        text = painter.fontMetrics().elidedText(str(value), Qt.TextElideMode.ElideRight, int(w - 2 * pad))
        painter.drawText(QRectF(x + pad, rect.top() + rect.height() * 0.35, w - 2 * pad, rect.height() * 0.6),
                         align_l, text)
        x += w
    painter.restore()

def draw_title_block_vertical(painter, rect, cells):
    """Cartouche en colonne (à droite de la page) : une case par ligne, libellé au-dessus de la valeur."""
    painter.save()
    pen = QPen(QColor("#000000"))
    pen.setWidthF(max(1.0, rect.width() / 260))
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRect(rect)
    label_font = QFont()
    label_font.setPointSizeF(6)
    value_font = QFont()
    value_font.setPointSizeF(8.5)
    value_font.setBold(True)
    row_h = rect.height() / max(1, len(cells))
    pad = rect.width() * 0.05
    align_l = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
    for i, (label, value, _stretch) in enumerate(cells):
        y = rect.top() + i * row_h
        if i:
            painter.setPen(pen)
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
        painter.setFont(label_font)
        painter.setPen(QColor("#555555"))
        painter.drawText(QRectF(rect.left() + pad, y + row_h * 0.04, rect.width() - 2 * pad, row_h * 0.38), align_l, label)
        painter.setFont(value_font)
        painter.setPen(QColor("#000000"))
        text = painter.fontMetrics().elidedText(str(value), Qt.TextElideMode.ElideRight, int(rect.width() - 2 * pad))
        painter.drawText(QRectF(rect.left() + pad, y + row_h * 0.4, rect.width() - 2 * pad, row_h * 0.55), align_l, text)
    painter.restore()


TB_STRIP_MM = 11          # cartouche en bandeau (bas de page) : hauteur
TB_COL_MM = 40            # cartouche en colonne (à droite) : largeur
TB_ROW_MM = 10            # cartouche en colonne : hauteur d'une case


def best_page_layout(scene_w, scene_h, page_w_mm, page_h_mm, n_cells=6):
    """Orientation et place du cartouche qui donnent le grafcet le plus grand :
    -> (paysage ?, « bas » ou « droite », échelle). Les deux orientations et les deux places sont essayées."""
    best = None
    for landscape in (False, True):
        pw, ph = (page_h_mm, page_w_mm) if landscape else (page_w_mm, page_h_mm)
        for place in ("bottom", "right"):
            aw, ah = (pw, ph - TB_STRIP_MM - 3) if place == "bottom" else (pw - TB_COL_MM - 3, ph)
            if place == "right" and ph < n_cells * TB_ROW_MM:
                continue
            k = min(aw / max(1.0, scene_w), ah / max(1.0, scene_h))
            if best is None or k > best[2] + 1e-9:
                best = (landscape, place, k)
    return best


from mtc_grafcet import HOP_R as mg_HOP_R, display_receptivity, extract_grafcets, layout, parse_step, wrap_condition
from translations import tr

STATUS_COLORS = {
    "ok": "#FFFFFF",
    "unreachable": "#FFD9A0",
    "dead_end": "#FFB3B3",
    "never_activated": "#FFF0A8",
}
INK = QColor("#222222")
JUNCTION_W = 2.0                     # épaisseur des lignes de divergence / convergence (traits fins : 1.2)
TAG_COLOR = QColor("#7A7A7A")
NOTE_COLOR = QColor("#6A1B9A")
RETURN_COLOR = QColor("#4F7396")       # retours en arrière et renvois
HILITE_COLOR = QColor("#E65100")       # variable recherchée
HILITE_FILL = QColor("#FFE0B2")


def highlight_regex(text):
    """Expression reconnaissant les noms saisis (séparés par espaces, virgules ou ;), ou None."""
    names = [re.escape(x) for x in re.split(r"[\s,;]+", text.strip()) if x]
    if not names:
        return None
    return re.compile(r"(?<![A-Za-z0-9_$])(?:" + "|".join(names) + r")(?![A-Za-z0-9_$])(?!:\d)", re.IGNORECASE)


def _tip(title, body_lines):
    """Infobulle HTML sans retour à la ligne automatique."""
    body = "<br>".join(html.escape(x).replace(" ", "&nbsp;") for x in body_lines)
    return f"<div style='white-space:pre'><b>{html.escape(title)}</b><br>{body}</div>"


def _step_num(name):
    """« 4T1 » -> 1 (première étape citée d'un nom de bloc « 4T1, 4T2 ») ; None sinon."""
    m = re.search(r'\d+[Tt](\d+)', str(name or ""))
    return int(m.group(1)) if m else None


def link_lines(g, src, dst):
    """Liens entre séquences d'une transition src → dst (1.14.0) : qui pose les flags attendus, quelle étape d'une
    autre séquence est attendue, quel sous-programme doit être revenu à 0."""
    out = []
    for l in getattr(g, "links", []):
        if l["dst"] != (g.seq, src) or l["to"] != dst:
            continue
        (k, j) = l["src"]
        if l["kind"] == "flag":
            out.append(tr("graf.link_flag", name=l["name"], step=f"{k}T{j}"))
        elif l["kind"] == "step" and j != 0:
            out.append(tr("graf.link_step", step=f"{k}T{j}", seq=f"{k}T"))
        elif l["kind"] == "step":
            out.append(tr("graf.link_step0", step=f"{k}T{j}", seq=f"{k}T"))
    return out


def recept_tip(title, recept, declare=None, extra=None):
    """Bulle d'une réceptivité : la condition avec un espace autour des opérateurs, puis la déclaration de chacune
    de ses variables (« SQ1   34/BI/00   'capteur porte »)."""
    from mtc_tools import spaced_line
    text = str(recept or "")
    lines = []
    for part in text.split("\n"):
        lines.extend(wrap_condition(spaced_line(" ".join(part.split())), 90) if part.strip() else [part])
    if not lines or not text.strip():
        lines = ["(" + tr("graf.always") + ")"]
    if extra:
        lines += [""] + ["⇠ " + x for x in extra]
    return _with_decls(_tip(title, lines), text, declare)


def action_tip(it, step, declare=None):
    """Bulle d'une ligne d'actions : comme une transition (condition avec des espaces autour des opérateurs,
    actions, commentaires, puis la déclaration de chaque variable citée)."""
    from mtc_tools import spaced_line
    if it.get("kind") == "comment":
        return _tip(tr("graf.step_comment", step=step), it["comment"].split("\n"))
    if it.get("kind") == "call":
        return _tip(tr("graf.call_title", seq=f"{it['call']}T"), [tr("graf.call_tip", seq=f"{it['call']}T", step=step)])
    lines = []
    eqs = it.get("eqs")
    if eqs:
        # équation complète du programme (étape comprise), sur une seule ligne : « 1T1 & B ⇒ YV1, YV2 »
        lines += [(spaced_line(c) + " ⇒ " if c else "") + acts for c, acts in eqs]
    elif it.get("cond"):
        lines.append(spaced_line(" ".join(it["cond"].split())) + " ⇒ " + (it.get("action") or ""))
    else:
        lines.append(it.get("action") or it.get("text", ""))
    if it.get("comment") and not (eqs and it["text"].startswith("…")):
        lines += it["comment"].split("\n")
    names = " ".join(f"{c} {a}" for c, a in eqs) if eqs else f"{it.get('cond', '')} {it.get('action', '')}"
    return _with_decls(_tip(it.get("action") or it.get("text") or step, lines), names, declare)


def _with_decls(html_tip, text, declare):
    """Ajoute à une bulle le tableau des déclarations des variables citées dans `text`."""
    rows = []
    if declare is not None:
        for name in _variables(text):
            try:
                info = declare(name)
            except Exception:
                info = ""
            rows.append((name,) + (decl_fields(info) if str(info or "").strip()
                                   else ("", "(" + tr("graf.tip_undeclared") + ")", "")))
    if rows:
        # tableau : nom, adresse, commentaire et « Num » alignés en colonnes, sans retour à la ligne
        cell = "<td style='white-space:pre;padding:0 14px 0 0'>{}</td>"
        body = "".join("<tr>" + "".join(cell.format(html.escape(x)) for x in row) + "</tr>" for row in rows)
        html_tip = (html_tip[:-len("</div>")] + f"<hr><b>{html.escape(tr('graf.tip_decls'))}</b>"
                    f"<table cellspacing='0' cellpadding='0'>{body}</table></div>")
    return html_tip


def decl_fields(info):
    """Texte d'une déclaration (après le nom) -> (adresse, commentaire, « Num nnn ») sur une seule ligne chacun."""
    from mtc_checker import parse_declaration
    raw = str(info or "").replace("\r", " ").replace("\n", " ").strip()
    parsed = parse_declaration("X\t" + raw) or {"addr": "", "comment": raw}
    addr = parsed.get("addr", "")
    comment = parsed.get("comment", "")
    num = ""
    m = re.search(r"\s(Num\.?\s*\d+)\s*$", " " + comment, re.I)
    if m:
        num = " ".join(m.group(1).split())
        comment = (" " + comment)[:m.start()].strip()
    comment = " ".join(comment.replace("\t", " ").split()).strip("' ")
    return addr, comment, num


def _variables(text):
    """Noms (avec au moins une lettre) cités dans une réceptivité ou une action, sans doublon."""
    out = []
    for w in re.findall(r"[A-Za-z0-9_$]+(?::\d+)?", text or ""):
        if any(c.isalpha() for c in w) and w.upper() not in (x.upper() for x in out):
            out.append(w)
    return out


def _word_at(text, x, font):
    """Mot situé à l'abscisse x (pixels depuis le début du texte), ou ''."""
    fm = QFontMetricsF(font)
    for m in re.finditer(r"[A-Za-z0-9_$]+(?::\d+)?", text):
        if fm.horizontalAdvance(text[:m.start()]) <= x <= fm.horizontalAdvance(text[:m.end()]):
            return m.group(0) if any(c.isalpha() for c in m.group(0)) else ""
    return ""


def _wrap(text, width=72):
    """Coupe une réceptivité longue en lignes lisibles (aux opérateurs & et #)."""
    spaced = text.replace(" & ", " &\n").replace(" # ", " #\n")
    out = []
    for part in spaced.split("\n"):
        out.extend(textwrap.wrap(part, width) or [""])
    return out


ACTION_SET = QColor("#1B5E20")       # mise à 1 (YV1)
ACTION_RESET = QColor("#B71C1C")     # remise à 0 (\YV1)
ACTION_CALC = QColor("#0D47A1")      # affectation, calcul, appel (R10=..., DT5=..., CALL)


def _action_color(action):
    """Couleur d'une action : verte = mise à 1, rouge = remise à 0, bleue = calcul / temporisation / appel."""
    a = (action or "").strip()
    if a.startswith("\\"):
        return ACTION_RESET
    if "=" in a or "(" in a or a.upper().startswith(("CALL", "USER")):
        return ACTION_CALC
    return ACTION_SET if a else INK


class _CondText(QGraphicsSimpleTextItem):
    """Texte d'une condition : la souris sur une variable affiche le commentaire de sa déclaration ;
    double-clic : ligne de la transition dans l'éditeur ; clic : surbrillance de la variable."""

    def __init__(self, text, font, describe, line, jump, pick=None, fallback=""):
        super().__init__(text)
        self.setFont(font)
        self._describe, self._line, self._jump, self._pick, self._fallback = describe, line, jump, pick, fallback
        self._lines = text.split("\n")
        self.setAcceptHoverEvents(True)
        self.setToolTip(fallback)
        if line is not None:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

    def word_at(self, pos):
        fm = QFontMetricsF(self.font())
        k = int(pos.y() // max(1.0, fm.height()))
        if not 0 <= k < len(self._lines):
            return ""
        return _word_at(self._lines[k], pos.x(), self.font())

    def hoverMoveEvent(self, event):
        word = self.word_at(event.pos())
        tip = self._describe(word) if (word and self._describe) else ""
        self.setToolTip(tip or self._fallback)
        super().hoverMoveEvent(event)

    def mousePressEvent(self, event):
        event.accept()
        word = self.word_at(event.pos())
        if self._pick is not None and word and event.button() == Qt.MouseButton.LeftButton:
            self._pick([word])

    def mouseDoubleClickEvent(self, event):
        if self._line is not None:
            self._jump(self._line)
        event.accept()


class _Hit(QGraphicsRectItem):
    """Zone sensible (survol + double-clic) avec un rappel vers l'éditeur."""

    def __init__(self, rect, tooltip, line, jump, click=None, context=None):
        super().__init__(rect)
        self._line, self._jump, self._click, self._context = line, jump, click, context
        self.setPen(QPen(Qt.PenStyle.NoPen))
        self.setBrush(QBrush(Qt.BrushStyle.NoBrush))
        self.setToolTip(tooltip)
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor if line is not None else Qt.CursorShape.ArrowCursor)

    def mousePressEvent(self, event):
        event.accept()      # nécessaire pour recevoir le double-clic
        if self._click is not None and event.button() == Qt.MouseButton.LeftButton:
            self._click(event)

    def contextMenuEvent(self, event):
        if self._context is not None:
            self._context(event)
        event.accept()

    def mouseDoubleClickEvent(self, event):
        if self._line is not None:
            self._jump(self._line)
        event.accept()


class NavPane(QWidget):
    """Boutons de navigation à gauche (un par séquence) + page à droite."""

    currentChanged = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self._split = QSplitter(Qt.Orientation.Horizontal)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self._holder = QWidget()
        self._col = QVBoxLayout(self._holder)
        self._col.setContentsMargins(2, 2, 6, 2)
        self._col.setSpacing(2)
        self._col.addStretch(1)
        self._scroll.setWidget(self._holder)
        self._stack = QStackedWidget()
        self._split.addWidget(self._scroll)
        self._split.addWidget(self._stack)
        self._split.setStretchFactor(0, 0)
        self._split.setStretchFactor(1, 1)
        self._split.setSizes([150, 750])
        self._split.setChildrenCollapsible(False)
        lay.addWidget(self._split)
        self._buttons, self._titles = [], []
        self._current = -1

    def _style(self, hit):
        border = "#E65100" if hit else "#A0A0A0"
        return ("QPushButton { text-align: left; padding: 3px 6px; border: 1px solid %s; border-radius: 4px;"
                " background: #F6F6F6; } QPushButton:hover { background: #E8F0FA; }"
                " QPushButton:checked { background: #CFE3F8; border: 2px solid #2F6DB5; font-weight: bold; }" % border)

    def addTab(self, widget, title):
        self._stack.addWidget(widget)
        index = len(self._buttons)
        btn = QPushButton(self._elided(title))      # volet étroit : titre raccourci, complet en infobulle
        btn.setCheckable(True)
        btn.setToolTip(title)
        btn.setStyleSheet(self._style("●" in title))
        btn.clicked.connect(lambda _c=False, i=index: self.setCurrentIndex(i))
        self._col.insertWidget(index, btn)
        self._buttons.append(btn)
        self._titles.append(title)
        self._fit_width()
        if self._current < 0:
            self.setCurrentIndex(0)
        return index

    MAX_TEXT = 210            # largeur maxi du texte des boutons : le volet ne mange pas la place du grafcet

    def _elided(self, title):
        font = QFont(self.font())
        font.setBold(True)
        return QFontMetrics(font).elidedText(title, Qt.TextElideMode.ElideMiddle, self.MAX_TEXT)

    def _fit_width(self):
        """Volet de gauche à la taille du texte le plus large (police grasse du bouton actif), plafonnée."""
        font = QFont(self.font())
        font.setBold(True)
        fm = QFontMetrics(font)
        widest = min(self.MAX_TEXT, max((fm.horizontalAdvance(t) for t in self._titles), default=60))
        width = widest + 2 * 6 + 6 + 8 + self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)
        self._scroll.setFixedWidth(width)

    def setTabText(self, i, title):
        """Change le titre d'un onglet (bouton, infobulle, couleur du cadre si « ● »)."""
        if 0 <= i < len(self._buttons):
            self._titles[i] = title
            btn = self._buttons[i]
            btn.setText(self._elided(title))
            btn.setToolTip(title)
            btn.setStyleSheet(self._style("●" in title))
            self._fit_width()

    def count(self):
        return self._stack.count()

    def widget(self, i):
        return self._stack.widget(i)

    def tabText(self, i):
        return self._titles[i] if 0 <= i < len(self._titles) else ""

    def currentIndex(self):
        return self._current

    def setCurrentIndex(self, i):
        if not (0 <= i < len(self._buttons)):
            return
        for k, b in enumerate(self._buttons):
            b.setChecked(k == i)
        self._scroll.ensureWidgetVisible(self._buttons[i])
        changed = i != self._current
        self._current = i
        self._stack.setCurrentIndex(i)
        if changed:
            self.currentChanged.emit(i)

    def step(self, delta):
        if self._buttons:
            self.setCurrentIndex(max(0, min(len(self._buttons) - 1, self._current + delta)))

    def currentWidget(self):
        return self._stack.currentWidget()

    def clear(self):
        for b in self._buttons:
            self._col.removeWidget(b)
            b.deleteLater()
        self._buttons, self._titles, self._current = [], [], -1
        while self._stack.count():
            self._stack.removeWidget(self._stack.widget(0))


class GrafcetOverview(QWidget):
    """Aperçu de tout le grafcet (en bas à droite) : le cadre orange montre la zone affichée ; un clic ou un
    glisser dessus déplace la vue. Masqué quand le grafcet tient entièrement dans la fenêtre."""
    SIZE = 170

    def __init__(self, view):
        super().__init__(view.viewport())
        self.view = view
        self._pm = None
        self._scale = 1.0
        self._origin = QPointF(0, 0)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tr("graf.overview_tip"))
        self.hide()

    def _rebuild(self):
        rect = self.view.scene().sceneRect()
        if rect.width() <= 0 or rect.height() <= 0:
            return False
        self._scale = min(self.SIZE / rect.width(), self.SIZE / rect.height())
        pw, ph = max(1, int(rect.width() * self._scale)), max(1, int(rect.height() * self._scale))
        pm = QPixmap(pw, ph)
        pm.fill(QColor("#FFFFFF"))
        painter = QPainter(pm)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.view.scene().render(painter, QRectF(0, 0, pw, ph), rect)
        painter.end()
        self._pm, self._origin = pm, rect.topLeft()
        self.setFixedSize(pw + 2, ph + 2)
        return True

    def refresh(self):
        """Met à jour la position, la visibilité et le cadre de la zone visible."""
        scene = self.view.scene()
        if scene is None:
            return
        if self._pm is None and not self._rebuild():
            return
        visible = self.view.mapToScene(self.view.viewport().rect()).boundingRect()
        fits = visible.contains(scene.sceneRect().adjusted(2, 2, -2, -2))
        self.setVisible(not fits)
        vp = self.view.viewport()
        self.move(max(0, vp.width() - self.width() - 8), max(0, vp.height() - self.height() - 8))
        self.raise_()
        self.update()

    def paintEvent(self, _event):
        if self._pm is None:
            return
        p = QPainter(self)
        p.setOpacity(0.92)
        p.fillRect(self.rect(), QColor("#FFFFFF"))
        p.drawPixmap(1, 1, self._pm)
        p.setOpacity(1.0)
        vis = self.view.mapToScene(self.view.viewport().rect()).boundingRect()
        r = QRectF((vis.x() - self._origin.x()) * self._scale + 1, (vis.y() - self._origin.y()) * self._scale + 1,
                   vis.width() * self._scale, vis.height() * self._scale)
        p.setPen(QPen(QColor("#E65100"), 1.5))
        p.setBrush(QBrush(QColor(230, 81, 0, 40)))
        p.drawRect(r.intersected(QRectF(1, 1, self._pm.width(), self._pm.height())))
        p.setPen(QPen(QColor("#9E9E9E"), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(self.rect().adjusted(0, 0, -1, -1))

    def _goto(self, pos):
        if self._scale <= 0:
            return
        self.view.centerOn(self._origin.x() + (pos.x() - 1) / self._scale, self._origin.y() + (pos.y() - 1) / self._scale)
        self.refresh()

    def mousePressEvent(self, event):
        self._goto(event.position())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._goto(event.position())


class GrafcetView(QGraphicsView):
    def __init__(self, scene):
        super().__init__(scene)
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setBackgroundBrush(QBrush(QColor("#FFFFFF")))
        self.background_menu = None          # fonction(pos globale) fournie par la fenêtre
        self.overview = GrafcetOverview(self)
        QTimer.singleShot(0, self.overview.refresh)

    def scrollContentsBy(self, dx, dy):
        super().scrollContentsBy(dx, dy)
        if hasattr(self, "overview"):
            self.overview.refresh()

    def viewportEvent(self, event):
        """Bulles sans limite de temps : elles restent tant que la souris est sur la zone (une transition, une
        action, une étape) ; sur le texte d'une condition, la zone est le mot survolé (bulle de sa déclaration)."""
        if event.type() == QEvent.Type.ToolTip:
            from PyQt6.QtWidgets import QToolTip
            item = self.itemAt(event.pos())
            while item is not None and not item.toolTip():
                item = item.parentItem()
            if item is None:
                QToolTip.hideText()
                event.ignore()
                return True
            if isinstance(item, _CondText):
                p = event.pos()
                area = QRect(p.x() - 4, p.y() - 6, 8, 12)     # le mot change : nouvelle bulle
            else:
                area = self.mapFromScene(item.sceneBoundingRect()).boundingRect()
            QToolTip.showText(event.globalPos(), item.toolTip(), self.viewport(), area, 3_600_000)
            return True
        return super().viewportEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "overview"):
            self.overview.refresh()

    def zoom(self, factor):
        current = self.transform().m11()
        target = max(0.2, min(4.0, current * factor))
        self.scale(target / current, target / current)
        if hasattr(self, "overview"):
            self.overview.refresh()

    def reset_zoom(self):
        self.resetTransform()
        if hasattr(self, "overview"):
            self.overview.refresh()           # 1.17.8 : cadre de la zone visible recalculé

    def fit_width(self):
        """Toute la largeur du grafcet dans la fenêtre, bord gauche visible (le volet des séquences et la barre de
        défilement verticale qui apparaît après le zoom ne doivent rien masquer)."""
        rect = self.scene().itemsBoundingRect()
        if rect.width() <= 0:
            return
        self.resetTransform()
        # la barre de défilement verticale apparaît après le zoom : sa largeur est toujours réservée
        sb = 0 if self.verticalScrollBar().isVisible() else self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)
        avail = max(100, self.viewport().width() - 24 - sb)
        factor = max(0.05, min(2.0, avail / rect.width()))
        self.scale(factor, factor)
        # centré horizontalement sur le dessin, étape initiale en haut de la fenêtre : rien ne sort à gauche ni à droite
        # l'étape initiale est toujours dessinée en haut : on part du haut du dessin pour garder entiers les retours
        # et forçages qui arrivent au-dessus d'elle
        top = min(rect.top(), float(getattr(self.scene(), "initial_top", rect.top()))) - 8
        vh = self.viewport().height() / factor
        self.centerOn(rect.center().x(), top + vh / 2)
        if hasattr(self, "overview"):
            self.overview.refresh()

    def contextMenuEvent(self, event):
        item = self.itemAt(event.pos())
        if isinstance(item, _Hit) or self.background_menu is None:
            super().contextMenuEvent(event)
        else:
            self.background_menu(event.globalPos())
            event.accept()

    def wheelEvent(self, event):
        """Molette : défilement de haut en bas ; Ctrl + molette : zoom sous le pointeur ; Maj + molette : défilement
        de gauche à droite (barres et glisser : déplacement)."""
        mods = event.modifiers()
        if mods & Qt.KeyboardModifier.ControlModifier:
            self.zoom(1.15 if event.angleDelta().y() > 0 else 1 / 1.15)
            event.accept()
            return
        if mods & Qt.KeyboardModifier.ShiftModifier:
            bar = self.horizontalScrollBar()
            delta = event.angleDelta().y() or event.angleDelta().x()
            bar.setValue(bar.value() - int(delta / 120 * bar.singleStep() * 3))
            event.accept()
            return
        super().wheelEvent(event)


def build_scene(g, jump, renvois=False, actions=True, highlight=None, pick=None, menu=None, conditions=True, oneline=False,
                describe=None, colors=False, declare=None, goto_seq=None):
    """Construit la scène graphique d'un grafcet. `highlight` : expression des variables à surligner
    (le nombre d'éléments surlignés est dans scene.hits)."""
    lay = layout(g, renvois, actions, conditions, oneline)
    for b in lay["bars"]:                  # condition lue sur le dessin : sans l'étape source (déjà dessinée)
        b["label"] = display_receptivity(b["recept"], b.get("src", ""))
    for n in lay["notes"]:                 # forçage : « ↯ Forçage » au-dessus de sa barre
        if n["text"].startswith("↯"):
            n["text"] = "↯ " + tr("graf.forcing_lbl") + n["text"][1:]
    scene = QGraphicsScene()
    hits = 0

    def found(*texts):
        return bool(highlight) and any(highlight.search(t or "") for t in texts)
    scene.setSceneRect(0, 0, lay["width"], lay["height"])
    pen = QPen(INK, 1.2)
    thick = QPen(INK, 2.4)             # barre de transition fine, comme sur un grafcet normalisé
    thick.setCapStyle(Qt.PenCapStyle.FlatCap)
    small = QFont()
    small.setPointSizeF(7.5)
    small.setItalic(True)
    cond_font = QFont()
    cond_font.setPointSizeF(7.5)
    num_font = QFont()
    num_font.setPointSizeF(10)
    num_font.setBold(False)

    # --- liaisons (traits fins)
    for pts in lay["paths"]:
        path = QPainterPath(QPointF(*pts[0]))
        for px, py in pts[1:]:
            path.lineTo(px, py)
        item = QGraphicsPathItem(path)
        item.setPen(pen)
        scene.addItem(item)
    rpen = QPen(RETURN_COLOR, 1.4)
    spans = lay.get("return_spans") or [(0, len(p) - 1) for p in lay["return_paths"]]
    for pts, (c0, c1) in zip(lay["return_paths"], spans):
        # le retour n'est coloré qu'entre la divergence qu'il quitte et la convergence où il arrive : le tronc sous
        # l'étape et l'arrivée commune sur l'étape restent noirs
        for i0, i1, p in ((0, c0, pen), (c0, c1, rpen), (c1, len(pts) - 1, pen)):
            if i1 <= i0:
                continue
            path = QPainterPath(QPointF(*pts[i0]))
            for px, py in pts[i0 + 1:i1 + 1]:
                path.lineTo(px, py)
            item = QGraphicsPathItem(path)
            item.setPen(p)
            scene.addItem(item)
    # lignes de divergence et de convergence : trait légèrement gras, d'une seule couleur sur toute leur largeur
    for jy, jx1, jx2, _ju, _jv, jt in lay.get("junction_lines", []):
        jpen = QPen(INK, JUNCTION_W)
        jpen.setCapStyle(Qt.PenCapStyle.FlatCap)
        jl = scene.addLine(jx1, jy, jx2, jy, jpen)
        jl.setZValue(0.3)
    # petits ponts aux croisements : on efface l'horizontale autour du croisement, on redessine le vertical, puis un
    # demi-cercle relie les deux morceaux de l'horizontale par-dessus
    for hp in lay.get("hops", []):
        hx, hy, r = hp["x"], hp["y"], mg_HOP_R
        mask = scene.addLine(hx - r - 0.5, hy, hx + r + 0.5, hy, QPen(QColor("#FFFFFF"), 3.2))
        mask.setZValue(0.5)
        vline = scene.addLine(hx, hy - r - 1, hx, hy + r + 1, rpen if hp["v"] == "r" else pen)
        vline.setZValue(0.6)
        arc = QPainterPath(QPointF(hx - r, hy))
        arc.arcTo(QRectF(hx - r, hy - r, 2 * r, 2 * r), 180, -180)
        item = QGraphicsPathItem(arc)
        item.setPen(rpen if hp["h"] == "r" else pen)
        item.setZValue(0.7)
        scene.addItem(item)
    for lb in lay["labels"]:
        label = QGraphicsSimpleTextItem(lb["text"])
        label.setFont(small)
        label.setBrush(QBrush(RETURN_COLOR))
        if found(lb["recept"]):
            hits += 1
            label.setBrush(QBrush(HILITE_COLOR))
            bold = QFont(small)
            bold.setBold(True)
            label.setFont(bold)
        r = label.boundingRect()
        label.setPos(lb["x"] - (r.width() if lb["left"] else 0), lb["y"] - r.height() / 2)
        label.setZValue(6)
        scene.addItem(label)
        tip = _tip(tr("graf.return_to", dst=lb["dst"]), _wrap(lb["recept"]))
        scene.addItem(_Hit(QRectF(label.x() - 2, label.y(), r.width() + 4, r.height()), tip, lb["line"], jump))
    for ax, ay in lay["arrows"]:
        tri = QGraphicsPolygonItem(QPolygonF([QPointF(ax, ay), QPointF(ax - 4, ay - 9), QPointF(ax + 4, ay - 9)]))
        tri.setPen(QPen(INK, 1))
        tri.setBrush(QBrush(INK))
        scene.addItem(tri)

    cond_pos = {}
    if conditions:
        fm_c, fm_s = QFontMetricsF(cond_font), QFontMetricsF(small)

        def lines_for(text, width):
            out = wrap_condition(text, width)
            if len(out) > 6:
                out = out[:6]
                out[-1] = out[-1][:max(1, width - 4)] + " …"
            return out

        def measure(lines):
            return (max(fm_c.horizontalAdvance(x) for x in lines) + 2, fm_c.height() * len(lines))

        def measure_small(text):
            return (fm_s.horizontalAdvance(text) + 2, fm_s.height())

        cond_pos = place_conditions(lay, lines_for, measure, measure_small, oneline)
    # --- barres de transition (+ doubles traits des divergences / convergences en ET)
    for k, t in enumerate(lay["bars"]):
        for xa, xb, yy in t["double"]:
            scene.addLine(xa, yy, xb, yy, QPen(INK, 1.8))
        x1, y1, x2, y2 = t["bar"]
        if found(t["recept"]):
            hits += 1
            halo = scene.addRect(QRectF(x1 - 6, y1 - 9, (x2 - x1) + 12, 18), QPen(HILITE_COLOR, 1.2), QBrush(HILITE_FILL))
            halo.setZValue(1)
            bar = scene.addLine(x1, y1, x2, y2, QPen(HILITE_COLOR, 4.0))
        else:
            fpen = QPen(thick)
            if t.get("forced"):
                fpen.setColor(NOTE_COLOR)
            bar = scene.addLine(x1, y1, x2, y2, fpen)
        bar.setZValue(2)
        title = tr("graf.forcing", dst=t["dst"]) if t.get("forced") else tr("graf.recept", src=t["src"], dst=t["dst"])
        tip = recept_tip(title, t["recept"], declare,
                         None if t.get("forced") else link_lines(g, _step_num(t.get("src")), _step_num(t.get("dst"))))
        scene.addItem(_Hit(QRectF(x1 - 4, y1 - 8, (x2 - x1) + 8, 16), tip, t["line"], jump,
                           (lambda _e, names=_variables(t["recept"]): pick(names)) if pick else None,
                           (lambda e, t=t: menu({"line": t["line"], "names": _variables(t["recept"]),
                                                 "copy": t["recept"]}, e.screenPos())) if menu else None))
        if conditions and k in cond_pos:
            cx, top, lines, _rect = cond_pos[k]
            cond = _CondText("\n".join(lines), cond_font, describe, t["line"], jump, pick, tip)
            cond.setBrush(QBrush(HILITE_COLOR if found(t["recept"]) else NOTE_COLOR if t.get("forced")
                                 else QColor("#1B3A6B")))
            cr = cond.boundingRect()
            cond.setPos(cx, top)
            cond.setZValue(6)
            back = scene.addRect(cond.sceneBoundingRect().adjusted(-1, 0, 1, 0), QPen(Qt.PenStyle.NoPen),
                                 QBrush(QColor("#FFFFFF")))
            back.setZValue(5.5)
            scene.addItem(cond)
            near_x = x2 if cx > x2 else x1                    # texte éloigné de sa barre : trait pointillé de rappel
            edge_x = cx if cx > x2 else cx + cr.width()
            if abs(top + cr.height() / 2 - y1) > cr.height() / 2 + 2 or abs(edge_x - near_x) > 14:
                leader = scene.addLine(near_x, y1, edge_x, min(max(y1, top), top + cr.height()),
                                       QPen(QColor("#9AA7BD"), 0.8, Qt.PenStyle.DotLine))
                leader.setZValue(5)
        if t["tags"] and not conditions:                     # conditions affichées : pas de liens vers les autres grafcets
            label = QGraphicsSimpleTextItem("  ".join(t["tags"]))
            label.setFont(small)
            label.setBrush(QBrush(TAG_COLOR))
            tx, ty = t["tag_pos"]
            if t["tag_left"]:
                tx -= label.boundingRect().width()
            label.setPos(tx, ty)
            label.setZValue(6)
            back = scene.addRect(label.sceneBoundingRect().adjusted(-1, 0, 1, 0), QPen(Qt.PenStyle.NoPen),
                                 QBrush(QColor("#FFFFFF")))
            back.setZValue(5.5)
            scene.addItem(label)

    # --- forçages / initialisations (activation sans étape source) : entrée par le haut
    for n in lay["notes"]:
        path = QPainterPath(QPointF(*n["points"][0]))
        for x, y in n["points"][1:]:
            path.lineTo(x, y)
        item = QGraphicsPathItem(path)
        item.setPen(QPen(NOTE_COLOR, 1.4))
        scene.addItem(item)
        label = QGraphicsSimpleTextItem(n["text"])
        label.setFont(small)
        label.setBrush(QBrush(NOTE_COLOR))
        r = label.boundingRect()
        label.setPos(n["x"] - (r.width() if n.get("left") else 0), n["y"] - r.height() / 2)   # branche à gauche du tronc
        scene.addItem(label)
        name = f"{g.seq}T{n['dst']}"
        if n["returns"]:
            lines = []
            if n["forced"]:
                lines += [tr("graf.forcing", dst=name)] + _wrap(n["forced"])
            for src, rec in n["returns"]:
                lines += [tr("graf.return_from", src=src)] + _wrap(rec)
            tip = _tip(tr("graf.return_in", dst=name), lines)
        else:
            tip = _tip(tr("graf.forcing", dst=name), _wrap(n["forced"]))
        # forçage : la barre et ses conditions ont leur propre bulle ; seul le libellé garde celle-ci
        tall = 0 if n["forced"] else n["points"][1][1] - n["y"]
        scene.addItem(_Hit(QRectF(label.x() - 8, label.y(), r.width() + 8, r.height() + tall), tip, n["line"], jump))

    # --- actions (rectangles à droite des étapes)
    mono = QFont("Consolas")
    mono.setStyleHint(QFont.StyleHint.Monospace)
    mono.setPointSizeF(8)
    boxes = list(lay["actions"])
    free = lay.get("free")
    if free:
        # cadre « Hors étapes » : actions conditionnées seulement par des étapes non actives (\1T0 & …)
        free = dict(free, step=tr("graf.free"))
        boxes.append(free)
        title = QGraphicsSimpleTextItem(tr("graf.free"))
        title.setFont(small)
        title.setBrush(QBrush(NOTE_COLOR))
        title.setPos(free["x"], free["y"] - title.boundingRect().height() - 2)
        scene.addItem(title)
    for ab in boxes:
        if ab.get("link"):
            (lx1, ly1), (lx2, ly2) = ab["link"]
            scene.addLine(lx1, ly1, lx2, ly2, pen)
        for i, it in enumerate(ab["items"]):
            ry = ab["y"] + i * ab["line_h"]
            if found(it["text"], it["cond"]):
                hits += 1
                rect = scene.addRect(QRectF(ab["x"], ry, ab["w"], ab["line_h"]), QPen(HILITE_COLOR, 2.0), QBrush(HILITE_FILL))
            else:
                rect = scene.addRect(QRectF(ab["x"], ry, ab["w"], ab["line_h"]), pen, QBrush(QColor("#FFFFFF")))
            rect.setZValue(3)
            label = QGraphicsSimpleTextItem(it["text"])
            if it.get("kind") == "call":                    # sous-programme lancé depuis l'étape (« ↪ 5T »)
                f_it = QFont(mono)
                f_it.setBold(True)
                label.setFont(f_it)
                label.setBrush(QBrush(NOTE_COLOR))
            elif it.get("kind") == "comment":               # commentaire d'étape (« / 3T20 : … »)
                f_it = QFont(mono)
                f_it.setItalic(True)
                label.setFont(f_it)
                label.setBrush(QBrush(QColor("#5F6B7A")))
            else:
                label.setFont(mono)
                label.setBrush(QBrush(_action_color(it["action"]) if colors else INK))
            r = label.boundingRect()
            label.setPos(ab["x"] + 6, ry + (ab["line_h"] - r.height()) / 2)
            label.setZValue(4)
            scene.addItem(label)
            click = None
            if it.get("kind") == "call" and goto_seq:
                click = (lambda _e, k=it["call"]: goto_seq(k))
            elif pick:
                click = (lambda e, text=it["text"], x0=ab["x"] + 6:
                         pick([w for w in (_word_at(text, e.scenePos().x() - x0, mono),) if w]))
            ctx = None
            if menu:
                def ctx(e, it=it, x0=ab["x"] + 6):
                    word = _word_at(it["text"], e.scenePos().x() - x0, mono)
                    names = _variables(it["text"])
                    if word and word.upper() in (n.upper() for n in names):
                        names = [word] + [n for n in names if n.upper() != word.upper()]
                    menu({"line": it["line"], "names": names, "copy": it["text"]}, e.screenPos())
            hit = _Hit(QRectF(ab["x"], ry, ab["w"], ab["line_h"]), action_tip(it, ab["step"], declare), it["line"], jump,
                       click, ctx)
            hit.setZValue(5)
            scene.addItem(hit)

    # --- étapes
    for s in lay["steps"]:
        x, y, size = s["x"], s["y"], s["size"]
        step_hit = found(s["name"])
        hits += 1 if step_hit else 0
        rect = scene.addRect(QRectF(x, y, size, size), QPen(HILITE_COLOR, 3.0) if step_hit else pen,
                             QBrush(QColor(STATUS_COLORS[s["status"]])))
        rect.setZValue(3)
        if s["initial"]:
            outer = scene.addRect(QRectF(x - 4, y - 4, size + 8, size + 8), pen, QBrush(Qt.BrushStyle.NoBrush))
            outer.setZValue(3)
        text = QGraphicsSimpleTextItem(str(s["n"]))
        text.setFont(num_font)
        text.setBrush(QBrush(INK))
        r = text.boundingRect()
        text.setPos(x + (size - r.width()) / 2, y + (size - r.height()) / 2)
        text.setZValue(4)
        scene.addItem(text)

        desc = f" ({g.name})" if g.name else ""
        lines = [tr("tip.step", n=s["n"], seq=g.seq) + desc]
        if s["status"] != "ok":
            lines.append(tr("graf.status_" + s["status"]))
        if g.steps.get(s["n"], {}).get("comment"):
            lines.append("« " + g.steps[s["n"]]["comment"] + " »")
        # liens entre séquences (1.14.0) : sous-programme appelé / appelant, flags posés ici et attendus ailleurs
        callers = sorted({f"{l['src'][0]}T{l['src'][1]}" for l in getattr(g, "links", [])
                          if l["kind"] == "call" and l["dst"] == (g.seq, s["n"])})
        if callers:
            lines.append("↩ " + tr("graf.called_by", steps=", ".join(callers)))
        for l in getattr(g, "links", []):
            if l["kind"] == "flag" and l["src"] == (g.seq, s["n"]):
                lines.append("⇢ " + tr("graf.link_waited", name=l["name"],
                                        step=f"{l['dst'][0]}T{l['dst'][1]}", to=f"{l['dst'][0]}T{l['to']}"))
        hit = _Hit(QRectF(x - 4, y - 4, size + 8, size + 8), _tip(s["name"], lines), s["line"], jump,
                   (lambda _e, name=s["name"]: pick([name])) if pick else None,
                   (lambda e, s=s: menu({"line": s["line"], "names": [s["name"]], "copy": s["name"],
                                         "step": (g.seq, s["n"]),
                                         "comment": g.steps.get(s["n"], {}).get("comment", ""),
                                         "comment_line": g.steps.get(s["n"], {}).get("comment_line")},
                                        e.screenPos()))
                   if menu else None)
        hit.setZValue(5)
        scene.addItem(hit)
    # cadre de la scène : tout le dessin, conditions placées en bordure comprises
    scene.setSceneRect(scene.itemsBoundingRect().adjusted(-16, -16, 16, 16).united(QRectF(0, 0, lay["width"], lay["height"])))
    scene.hits = hits
    init = next((st for st in lay["steps"] if st.get("initial")), lay["steps"][0] if lay["steps"] else None)
    # « Ajuster » : étape initiale en haut de la fenêtre (avec l'éventuel forçage qui arrive au-dessus)
    scene.initial_top = (init["y"] - 40) if init else 0.0
    return scene


class GrafcetDialog(QDialog):
    """Fenêtre non modale : l'édition du programme reste possible pendant son affichage."""

    def __init__(self, parent, get_texts, goto_line, settings=None):
        super().__init__(parent)
        self._settings = settings
        self._get_texts = get_texts
        self._goto_line = goto_line
        self._graveyard = []
        self._graphs = {}
        self.setWindowTitle(tr("graf.title"))
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.setWindowFlag(Qt.WindowType.WindowMinimizeButtonHint, True)
        self.resize(980, 820)

        lay = QVBoxLayout(self)
        bar = QHBoxLayout()
        for text, tip, slot in (
            ("◀", tr("graf.prev"), lambda: self.tabs.step(-1)),
            ("▶", tr("graf.next"), lambda: self.tabs.step(1)),
            (tr("graf.refresh"), tr("graf.refresh_tip"), self.refresh),
            ("−", tr("graf.zoom_out"), lambda: self._current_view_do("zoom", 1 / 1.25)),
            ("+", tr("graf.zoom_in"), lambda: self._current_view_do("zoom", 1.25)),
            ("100 %", tr("graf.zoom_100"), lambda: self._current_view_do("reset_zoom")),
            (tr("graf.fit"), tr("graf.fit_tip"), lambda: self._current_view_do("fit_width")),
            (tr("graf.print"), tr("graf.print_tip"), self.print_grafcets),
            (tr("graf.pdf"), tr("graf.pdf_tip"), self.export_pdf),
            (tr("graf.links"), tr("graf.links_tip"), self.show_links),
        ):
            btn = QPushButton(text)
            btn.setFixedWidth(btn.fontMetrics().horizontalAdvance(text) + 22)
            btn.setToolTip(tip)
            btn.clicked.connect(lambda _checked=False, f=slot: f())
            bar.addWidget(btn)
        self.chk_actions = QCheckBox(tr("graf.actions"))
        self.chk_actions.setToolTip(tr("graf.actions_tip"))
        self.chk_actions.setChecked(self._flag("grafcet_actions", True))
        self.chk_actions.toggled.connect(lambda _c: (self._save_flags(), self.refresh(keep_view=False)))
        bar.addWidget(self.chk_actions)
        self.chk_conditions = QCheckBox(tr("graf.conditions"))
        self.chk_conditions.setToolTip(tr("graf.conditions_tip"))
        self.chk_conditions.setChecked(self._flag("grafcet_conditions", True))
        self.chk_conditions.toggled.connect(lambda _c: (self._save_flags(), self.refresh(keep_view=False)))
        bar.addWidget(self.chk_conditions)
        self.chk_oneline = QCheckBox(tr("graf.oneline"))
        self.chk_oneline.setToolTip(tr("graf.oneline_tip"))
        self.chk_oneline.setChecked(self._flag("grafcet_oneline", False))
        self.chk_oneline.toggled.connect(lambda _c: (self._save_flags(), self.refresh(keep_view=False)))
        bar.addWidget(self.chk_oneline)
        self.chk_renvois = QCheckBox(tr("graf.renvois"))
        self.chk_renvois.setToolTip(tr("graf.renvois_tip"))
        self.chk_renvois.setChecked(self._flag("grafcet_renvois", True))
        self.chk_renvois.toggled.connect(lambda _c: (self._save_flags(), self.refresh(keep_view=False)))
        bar.addWidget(self.chk_renvois)
        bar.addStretch(1)
        from help_popup import help_button
        bar.addWidget(help_button(self, tr("graf.title"), lambda: tr("graf.legend")))
        lay.addLayout(bar)

        # Surbrillance d'une (ou plusieurs) variable(s) dans toutes les séquences
        var_bar = QHBoxLayout()
        var_bar.addWidget(QLabel(tr("graf.var")))
        self.var_edit = QLineEdit()
        self.var_edit.setPlaceholderText(tr("graf.var_placeholder"))
        self.var_edit.setToolTip(tr("graf.var_tip"))
        self.var_edit.setClearButtonEnabled(True)
        self.var_edit.setMaximumWidth(320)
        self._var_timer = QTimer(self)
        self._var_timer.setSingleShot(True)
        self._var_timer.setInterval(450)
        self._var_timer.timeout.connect(lambda: self.refresh())
        self.var_edit.textChanged.connect(lambda _t: self._var_timer.start())
        self.var_edit.returnPressed.connect(lambda: (self._var_timer.stop(), self.refresh()))
        var_bar.addWidget(self.var_edit)
        self.var_info = QLabel("")
        self.var_info.setStyleSheet("color: #E65100;")
        var_bar.addWidget(self.var_info, 1)
        lay.addLayout(var_bar)

        # Clic sur une variable : surbrillance après le délai de double-clic (le double-clic saute à la ligne)
        self._pick_names = []
        self._pick_timer = QTimer(self)
        self._pick_timer.setSingleShot(True)
        self._pick_timer.timeout.connect(self._do_pick)
        self.tabs = NavPane()
        lay.addWidget(self.tabs, 1)
        # Ctrl+F : zone de recherche de variable
        find = QShortcut(QKeySequence(QKeySequence.StandardKey.Find), self)
        find.activated.connect(lambda: (self.var_edit.setFocus(), self.var_edit.selectAll()))
        # aide : bouton « ? » en haut à droite (le texte gris sous le dessin était illisible)
        self.refresh()

    # ------------------------------------------------------------------
    def _flag(self, key, default):
        try:
            v = self._settings.value(key, default) if self._settings is not None else default
            return v if isinstance(v, bool) else str(v).lower() in ("1", "true", "yes")
        except Exception:
            return default

    def _save_flags(self):
        try:
            if self._settings is not None:
                self._settings.setValue("grafcet_actions", self.chk_actions.isChecked())
                self._settings.setValue("grafcet_renvois", self.chk_renvois.isChecked())
                self._settings.setValue("grafcet_conditions", self.chk_conditions.isChecked())
                self._settings.setValue("grafcet_oneline", self.chk_oneline.isChecked())
        except Exception:
            pass

    def _declaration_text(self, word):
        """Déclaration d'une variable en texte simple (étape : celle de sa séquence) ; "" si non déclarée."""
        parent = self.parent()
        if not word or not hasattr(parent, "find_variable_declaration"):
            return ""
        step = parse_step(word)
        return parent.find_variable_declaration(f"{step[0]}T" if step else word) or ""

    def _describe_variable(self, word):
        """Infobulle d'une variable des conditions : commentaire de sa déclaration (étape : sa séquence)."""
        parent = self.parent()
        if not word or not hasattr(parent, "find_variable_declaration"):
            return ""
        step = parse_step(word)
        name = f"{step[0]}T" if step else word
        info = parent.find_variable_declaration(name)
        if not info:
            return ""
        title = word + (f"  ({name})" if step else "")
        return _tip(title, [info])

    def _jump(self, line):
        self._pick_timer.stop()                # un double-clic n'est pas un clic de sélection
        self._goto_line(line)

    def request_pick(self, names):
        self._pick_names = [n for n in names if n]
        if self._pick_names:
            self._pick_timer.start(QApplication.doubleClickInterval())

    def _do_pick(self):
        names = self._pick_names
        if len(names) == 1:
            self.set_variable(names[0])
        elif names:
            menu = QMenu(self)
            for n in names:
                menu.addAction(n).setData(n)
            chosen = menu.exec(QCursor.pos())
            if chosen is not None:
                self.set_variable(chosen.data())

    def show_links(self):
        """Liens entre séquences : qui attend qui (flags, étapes, sous-programmes). Double-clic : aller à la séquence
        et à la ligne du programme."""
        links = getattr(self, "_links", [])
        cur = self.tabs.tabText(self.tabs.currentIndex()).split(" ")[0]
        try:
            seq = int(cur[:-1]) if cur.endswith("T") else None
        except ValueError:
            seq = None
        dlg = QDialog(self)
        dlg.setWindowTitle(tr("graf.links_title", seq=cur or "—"))
        dlg.resize(760, 420)
        lay = QVBoxLayout(dlg)
        only = QCheckBox(tr("graf.links_only", seq=cur))
        only.setChecked(seq is not None)
        lay.addWidget(only)
        table = QTableWidget(0, 3)
        table.setHorizontalHeaderLabels([tr("graf.links_from"), tr("graf.links_what"), tr("graf.links_to")])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.horizontalHeader().setStretchLastSection(True)
        lay.addWidget(table, 1)
        info = QLabel(tr("graf.links_help"))
        info.setWordWrap(True)
        info.setStyleSheet("color:#606060;")
        lay.addWidget(info)

        def fill():
            rows = [l for l in links if not only.isChecked() or seq in (l["src"][0], l["dst"][0])]
            order = {"call": 0, "flag": 1, "step": 2}
            rows.sort(key=lambda l: (order[l["kind"]], l["src"], l["dst"]))
            table.setRowCount(len(rows))
            for i, l in enumerate(rows):
                a = f"{l['src'][0]}T{l['src'][1]}"
                b = f"{l['dst'][0]}T{l['dst'][1]} → {l['dst'][0]}T{l['to']}"
                what = (tr("graf.links_call", seq=l["name"]) if l["kind"] == "call" else
                        tr("graf.links_flag", name=l["name"]) if l["kind"] == "flag" else
                        tr("graf.links_step", step=l["name"]))
                for c, txt in enumerate((a, what, b)):
                    it = QTableWidgetItem(txt)
                    it.setData(Qt.ItemDataRole.UserRole, (l["dst"][0], l["line"]))
                    table.setItem(i, c, it)
            table.resizeColumnsToContents()
        only.toggled.connect(lambda _c: fill())
        fill()

        def go(row, _col):
            it = table.item(row, 0)
            if it:
                k, line = it.data(Qt.ItemDataRole.UserRole)
                self.select_sequence(k)
                self._jump(line)
        table.cellDoubleClicked.connect(go)
        dlg.show()

    def select_sequence(self, seq):
        for i in range(self.tabs.count()):
            if self.tabs.tabText(i).split(" ")[0] == f"{seq}T":
                self.tabs.setCurrentIndex(i)
                return

    def _later(self, fn):
        """Exécute après la fermeture du menu : un rafraîchissement détruit la scène dont vient le clic."""
        QTimer.singleShot(0, fn)

    def show_item_menu(self, info, pos):
        """Clic droit sur une étape, une transition ou une action."""
        parent = self.parent()
        menu = QMenu(self)
        todo = {}
        if info.get("line") is not None:
            todo[menu.addAction(tr("ctx.goto_line"))] = lambda: self._goto_line(info["line"])
        names = info.get("names", [])[:8]
        for name in names:
            target = menu if len(names) == 1 else menu.addMenu(name)
            step = parse_step(name)
            decl = f"{step[0]}T" if step else name
            todo[target.addAction(tr("ctx.graf_highlight", name=name))] = lambda n=name: self.set_variable(n)
            if hasattr(parent, "show_references"):
                todo[target.addAction(tr("ctx.refs", name=name))] = lambda n=name: parent.show_references(n)
            if hasattr(parent, "goto_declaration"):
                todo[target.addAction(tr("ctx.goto_decl", name=decl))] = lambda d=decl: parent.goto_declaration(d)
        if info.get("copy"):
            todo[menu.addAction(tr("ctx.copy_text"))] = lambda: QApplication.clipboard().setText(info["copy"])
        if info.get("step") and hasattr(parent, "set_step_comment"):
            # 1.15.0 : commentaire d'étape (ligne « / 3T20 : texte » du programme), en mode Édition seulement
            menu.addSeparator()
            act = menu.addAction(tr("graf.comment_edit" if info.get("comment") else "graf.comment_add"))
            editable = bool(getattr(parent, "is_edit_mode", False))
            act.setEnabled(editable)
            if not editable:
                menu.setToolTipsVisible(True)
                act.setToolTip(tr("graf.comment_need_edit"))
            todo[act] = lambda: self.edit_step_comment(info)
        chosen = menu.exec(pos)
        if chosen in todo:
            self._later(todo[chosen])

    def edit_step_comment(self, info):
        """Saisie du commentaire d'une étape ; texte vide : commentaire supprimé."""
        seq, n = info["step"]
        old = info.get("comment", "") or ""
        text, ok = QInputDialog.getText(self, tr("graf.comment_title"), tr("graf.comment_prompt", step=f"{seq}T{n}"),
                                        text=old)
        if not ok:
            return
        text = " ".join(text.split())
        if text == old:
            return
        if self.parent().set_step_comment(seq, n, text, info.get("comment_line"), info.get("line")):
            self.refresh()

    def show_background_menu(self, pos):
        menu = QMenu(self)
        todo = {
            menu.addAction(tr("graf.fit")): lambda: self._current_view_do("fit_width"),
            menu.addAction(tr("graf.zoom_100")): lambda: self._current_view_do("reset_zoom"),
            menu.addAction(tr("graf.refresh")): lambda: self.refresh(),
        }
        menu.addSeparator()
        todo[menu.addAction(tr("graf.print"))] = self.print_grafcets
        todo[menu.addAction(tr("graf.pdf"))] = self.export_pdf
        if self.var_edit.text().strip():
            menu.addSeparator()
            todo[menu.addAction(tr("ctx.graf_clear"))] = lambda: self.set_variable(self.var_edit.text().strip())
        chosen = menu.exec(pos)
        if chosen in todo:
            self._later(todo[chosen])

    def set_variable(self, name, toggle=True):
        """Surligne `name` partout ; un second clic sur la même variable efface la surbrillance."""
        new = "" if toggle and self.var_edit.text().strip().upper() == name.upper() else name
        self.var_edit.blockSignals(True)
        self.var_edit.setText(new)
        self.var_edit.blockSignals(False)
        self._var_timer.stop()
        self.refresh()

    def _current_view_do(self, method, *args):
        view = self.tabs.currentWidget()
        if isinstance(view, GrafcetView):
            getattr(view, method)(*args)

    def refresh(self, keep_view=True):
        """Relit le programme de l'éditeur et reconstruit les onglets (zoom et position conservés)."""
        programme, declarations = self._get_texts()
        current = self.tabs.currentIndex()
        saved = {}
        if keep_view:
            for i in range(self.tabs.count()):
                w = self.tabs.widget(i)
                if isinstance(w, GrafcetView):
                    saved[self.tabs.tabText(i).split(" ")[0]] = (
                        w.transform(), w.horizontalScrollBar().value(), w.verticalScrollBar().value())
        try:
            self._graphs = extract_grafcets(programme, declarations)
            # liens entre séquences (1.14.0) : chaque grafcet garde ceux qui le concernent
            from mtc_grafcet import sequence_links
            self._links = sequence_links(self._graphs)
            for seq, g in self._graphs.items():
                g.links = [l for l in self._links if seq in (l["src"][0], l["dst"][0])]
        except Exception:
            import traceback
            self._graphs = {}
            self.tabs.clear()
            box = QLabel(traceback.format_exc())
            box.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            box.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
            box.setStyleSheet("color: #B00020; font-family: Consolas, monospace;")
            self.tabs.addTab(box, "!")
            return
        try:
            self.tabs.currentChanged.disconnect(self._fit_once)
        except TypeError:
            pass
        old = [self.tabs.widget(i) for i in range(self.tabs.count())]
        self.tabs.clear()
        for w in old:                         # QTabWidget.clear() ne détruit pas les pages
            w.deleteLater()
        self._graveyard = getattr(self, "_scenes", [])     # les anciennes scènes survivent à ce rafraîchissement
        self._scenes = []
        self._scene_seqs = []                 # numéro de séquence de chaque scène (même ordre que _scenes)
        self._fitted = set()
        if not self._graphs:
            label = QLabel(tr("graf.empty"))
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabs.addTab(label, "—")
            return
        # 1.17.5 : seul l'onglet affiché est dessiné ; les autres le sont à leur première ouverture (un programme
        # de 60 séquences : 1,2 s de redessin à chaque vérification automatique, fenêtre ouverte). Avec une
        # variable mise en évidence, tout est dessiné, pour compter ses occurrences dans chaque séquence.
        highlight = highlight_regex(self.var_edit.text())
        self._highlight = highlight
        self._pending = {}
        for seq, g in self._graphs.items():
            title = f"{seq}T" + (f" – {g.name}" if g.name else "")
            view = GrafcetView(None)
            view.background_menu = self.show_background_menu
            idx = self.tabs.addTab(view, title)
            self._scenes.append(None)
            self._scene_seqs.append(seq)
            self._pending[idx] = (g, title, saved.get(f"{seq}T"))
        if highlight:
            total_hits = total_seq = 0
            self.materialize_all()
            for i, scene in enumerate(self._scenes):
                if scene and scene.hits:
                    total_hits += scene.hits
                    total_seq += 1
                    self.tabs.setTabText(i, self.tabs.tabText(i) + f"   ● {scene.hits}")
            self.var_info.setText(tr("graf.var_hits", n=total_hits, seq=total_seq) if total_hits
                                  else tr("graf.var_none"))
        else:
            self.var_info.setText("")
        self.tabs.currentChanged.connect(self._fit_once)
        if 0 <= current < self.tabs.count():
            self.tabs.setCurrentIndex(current)
        self._fit_once(self.tabs.currentIndex())

    def materialize(self, index):
        """Dessine la séquence de l'onglet `index` si ce n'est pas encore fait. Retourne sa scène, ou None si elle
        est en erreur (le texte de l'erreur s'affiche alors dans l'onglet)."""
        pending = getattr(self, "_pending", {})
        if index not in pending:
            scene = self._scenes[index] if 0 <= index < len(self._scenes) else None
            return scene or None
        g, title, saved = pending.pop(index)
        view = self.tabs.widget(index)
        try:
            scene = build_scene(g, self._jump, self.chk_renvois.isChecked(), self.chk_actions.isChecked(),
                                self._highlight, self.request_pick, self.show_item_menu,
                                self.chk_conditions.isChecked(), self.chk_oneline.isChecked(),
                                self._describe_variable, self._flag("grafcet_colors", False),
                                self._declaration_text, goto_seq=lambda k: QTimer.singleShot(
                                    0, lambda: self.select_sequence(k)))
            self._scenes[index] = scene
        except Exception:                      # une séquence en erreur ne doit pas faire planter l'application
            import traceback
            scene = QGraphicsScene()
            err = scene.addText(traceback.format_exc(), QFont("Consolas", 9))
            err.setDefaultTextColor(QColor("#B00020"))
            err.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self._scenes[index] = False        # pas de page à l'impression
            self.tabs.setTabText(index, (title + " !")[:40])
        view.setScene(scene)
        view.overview._pm = None
        if saved is not None:
            tf, hv, vv = saved
            view.setTransform(tf)
            view.horizontalScrollBar().setValue(hv)
            view.verticalScrollBar().setValue(vv)
            self._fitted.add(index)
        QTimer.singleShot(0, view.overview.refresh)
        return self._scenes[index] or None

    def materialize_all(self):
        """Dessine toutes les séquences pas encore dessinées (impression, PDF, mise en évidence)."""
        for index in sorted(getattr(self, "_pending", {})):
            self.materialize(index)

    def _fit_once(self, index):
        """Ajuste chaque onglet à la largeur de la fenêtre la première fois qu'il est affiché (après la mise en
        place des volets : sinon la largeur utilisée est fausse et le bord gauche se retrouve masqué)."""
        if 0 <= index < len(getattr(self, "_scenes", [])):
            self.materialize(index)                # première ouverture de l'onglet : la séquence est dessinée
        view = self.tabs.widget(index)
        if isinstance(view, GrafcetView) and view.scene() is not None and self._scenes[index] \
                and index not in getattr(self, "_fitted", set()):
            self._fitted.add(index)
            view.fit_width()
            QTimer.singleShot(0, lambda v=view: v.fit_width() if not v.isHidden() else None)

    # ------------------------------------------------------------------
    @staticmethod
    def _bounds(scene):
        return scene.itemsBoundingRect().adjusted(-20, -20, 20, 20)

    def _current_scene_index(self):
        """Index dans _scenes de la séquence affichée, None si l'onglet courant n'est pas un grafcet."""
        index = self.tabs.currentIndex()
        if not (0 <= index < len(self._scenes)):
            return None
        return index if self.materialize(index) is not None else None

    def print_grafcets(self):
        """Imprime la séquence affichée ou tous les grafcets (choix dans le dialogue d'impression), mise en page
        du PDF : une séquence par page A4, avec cartouche."""
        if not self._scenes:
            return
        self.materialize_all()
        from PyQt6.QtPrintSupport import QPrinter, QPrintDialog
        plc, _rev, _today = self._title_block_info()
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        printer.setDocName(f"grafcets_{plc}")
        cur = self._current_scene_index()
        dlg = QPrintDialog(printer, self)
        dlg.setWindowTitle(tr("graf.print"))
        dlg.setOption(QPrintDialog.PrintDialogOption.PrintPageRange, False)
        dlg.setOption(QPrintDialog.PrintDialogOption.PrintCurrentPage, cur is not None)
        if cur is not None:
            printer.setPrintRange(QPrinter.PrintRange.CurrentPage)      # proposé par défaut : la séquence affichée
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        if printer.printRange() == QPrinter.PrintRange.CurrentPage and cur is not None:
            pages = [cur]
        else:
            pages = [i for i, sc in enumerate(self._scenes) if sc]
        if not self._paint_pages(printer, pages):
            QMessageBox.warning(self, tr("common.warning"), tr("graf.print_error"))

    def _title_block_info(self):
        """Automate (nom du fichier), révision R255 et date pour le cartouche."""
        main = self.parent()
        path = getattr(main, "current_file_path", None) or ""
        plc = os.path.splitext(os.path.basename(path))[0] or "—"
        from mtc_parser import Revision
        get = getattr(main, "revision_reg", None)
        rev = Revision(str(getattr(main, "current_rev_value", "") or "—"), get() if callable(get) else "R255")
        return plc, rev, datetime.date.today().strftime("%d/%m/%Y")

    def export_pdf(self):
        if not self._graphs:
            return
        plc, rev, today = self._title_block_info()
        path, _f = QFileDialog.getSaveFileName(self, tr("graf.pdf"),
                                               os.path.join(self._pdf_folder(), f"grafcets_{plc}.pdf"), "PDF (*.pdf)")
        if not path:
            return
        self.write_pdf(path)
        notify(self, tr("toast.saved", name=os.path.basename(path)), path)

    def _pdf_folder(self):
        """Dossier proposé pour le PDF : celui du projet dans V30_root (…\\mtc86\\appli\\MTC492), sinon celui du
        programme."""
        main = self.parent()
        path = getattr(main, "current_file_path", "") or ""
        if not path:
            return ""
        here = os.path.dirname(os.path.abspath(path))
        try:
            from ui_common import V30_ROOT
            import v30_send
            root = os.path.normcase(os.path.abspath(V30_ROOT))
            if os.path.normcase(here).startswith(root + os.sep):
                return here
            found = v30_send.find_project_folders(path, V30_ROOT)
            if found:
                return found[0]
        except Exception:
            pass
        return here

    def write_pdf(self, path):
        """Écrit tous les grafcets dans un PDF (sans dialogue). Retourne le nombre de pages."""
        if not self._scenes:
            return 0
        self.materialize_all()
        pages = [i for i, sc in enumerate(self._scenes) if sc]
        if not pages:
            return 0
        writer = QPdfWriter(path)
        writer.setResolution(150)
        writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        self._paint_pages(writer, pages)
        return len(pages)

    def _paint_pages(self, writer, pages):
        """Dessine les grafcets d'index « pages » (une séquence par page A4, cartouche) sur un PDF ou une
        imprimante. Le numéro de page du cartouche reste celui de la séquence dans l'ensemble. Retourne False si
        l'impression n'a pas pu commencer."""
        plc, rev, today = self._title_block_info()
        painter = None
        seqs = getattr(self, "_scene_seqs", [])
        try:
            for i in pages:
                scene = self.materialize(i)        # séquence pas encore affichée : dessinée ici
                if scene is None:
                    continue                       # séquence en erreur : pas de page
                rect = self._bounds(scene)
                # orientation et place du cartouche (bandeau en bas ou colonne à droite) : le grafcet le plus grand
                landscape, place, _k = best_page_layout(rect.width(), rect.height(), 210.0, 297.0)
                orientation = QPageLayout.Orientation.Landscape if landscape else QPageLayout.Orientation.Portrait
                writer.setPageOrientation(orientation)
                if painter is None:
                    painter = QPainter()
                    if not painter.begin(writer):
                        return False
                    painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
                else:
                    writer.newPage()
                mm = writer.resolution() / 25.4
                width, height = float(writer.width()), float(writer.height())
                if place == "bottom":
                    block = QRectF(0, height - TB_STRIP_MM * mm, width, TB_STRIP_MM * mm)
                    target = QRectF(0, 0, width, height - (TB_STRIP_MM + 3) * mm)
                else:
                    bh = 6 * TB_ROW_MM * mm
                    block = QRectF(width - TB_COL_MM * mm, height - bh, TB_COL_MM * mm, bh)
                    target = QRectF(0, 0, width - (TB_COL_MM + 3) * mm, height)
                # grafcet centré dans la place libre (render() le collerait en haut à gauche)
                k = min(target.width() / max(1.0, rect.width()), target.height() / max(1.0, rect.height()))
                w_, h_ = rect.width() * k, rect.height() * k
                target = QRectF(target.left() + (target.width() - w_) / 2, target.top() + (target.height() - h_) / 2,
                                w_, h_)
                scene.render(painter, target, rect, Qt.AspectRatioMode.KeepAspectRatio)

                seq = seqs[i] if i < len(seqs) else None
                g = self._graphs.get(seq) if seq is not None else None
                decl = (g.decl if g is not None and g.decl else
                        (f"{seq}T  ({tr('graf.cart_nodecl')})" if seq is not None else ""))
                cells = [
                    (tr("graf.cart_plc"), plc, 20),
                    (tr("graf.cart_grafcet"), f"{seq}T" if seq is not None else "", 8),
                    (tr("graf.cart_decl"), decl, 38),
                    (tr("graf.cart_rev", reg=rev_register_of(rev)), rev, 14),
                    (tr("graf.cart_date"), today, 11),
                    (tr("graf.cart_page"), f"{i + 1} / {len(self._scenes)}", 9),
                ]
                if place == "bottom":
                    draw_title_block(painter, block, cells, 6, 9)
                else:
                    draw_title_block_vertical(painter, block, cells)
        finally:
            if painter is not None and painter.isActive():
                painter.end()
        return True
