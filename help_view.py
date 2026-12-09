"""
Fenêtre d'aide : sommaire arborescent à gauche, une page à la fois à droite,
recherche dans toutes les pages et navigation page précédente / suivante.
"""
import html
import os
import re

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QColor, QDesktopServices, QImageReader, QTextCharFormat, QTextCursor
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSplitter, QTextBrowser,
    QTextEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from help_texts import help_groups, help_ui
from version import app_dir, resource_path

_TAGS = re.compile(r"<[^>]+>")
_IMG = re.compile(r"<!--img:([\w-]+)-->")      # capture placée dans le texte : <!--img:nom--> -> help_images/<langue>/nom.png


IMAGES_DIR = "help_images"          # captures d'écran : help_images/<langue>/<page>.png, <page>_2.png...


def page_images(anchor, lang):
    """Captures d'écran d'une page d'aide (créées par make_help_images.py). Un dossier help_images placé à
    côté de l'exécutable est prioritaire sur celui qui est embarqué ; langue absente : repli sur le français."""
    for base in (os.path.join(app_dir(), IMAGES_DIR), resource_path(IMAGES_DIR)):
        for code in (lang, "fr"):
            folder = os.path.join(base, code)
            first = os.path.join(folder, anchor + ".png")
            if os.path.isfile(first):
                found, n = [first], 2
                while os.path.isfile(os.path.join(folder, f"{anchor}_{n}.png")):
                    found.append(os.path.join(folder, f"{anchor}_{n}.png"))
                    n += 1
                return found
    return []


def named_image(name, lang):
    """Capture nommée (repère <!--img:nom--> du texte d'aide), ou "" si elle n'existe pas."""
    for base in (os.path.join(app_dir(), IMAGES_DIR), resource_path(IMAGES_DIR)):
        for code in (lang, "fr"):
            path = os.path.join(base, code, name + ".png")
            if os.path.isfile(path):
                return path
    return ""


def has_images(anchor, body, lang):
    return bool(_IMG.search(body)) or bool(page_images(anchor, lang))


def _plain(body):
    """Texte brut d'une page (pour la recherche), en minuscules."""
    return html.unescape(_TAGS.sub(" ", body)).lower()


class HelpDialog(QDialog):
    """Aide à pages : `HelpDialog(parent, lang, title, anchor=None)`."""

    def __init__(self, parent, lang, title, anchor=None):
        super().__init__(parent)
        self.ui = help_ui(lang)
        self.lang = lang
        self.setWindowTitle(title)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.setWindowFlag(Qt.WindowType.WindowMinimizeButtonHint, True)
        self.resize(1040, 700)

        # --- données : pages à plat + groupes ---
        self.pages = {}          # ancre -> (groupe, titre, html, texte brut)
        self.order = []          # ancres dans l'ordre d'affichage
        self.groups = help_groups(lang)
        for group, sections in self.groups:
            for a, t, body in sections:
                self.pages[a] = (group, t, body, _plain(body) + " " + t.lower())
                self.order.append(a)
        self.items = {}          # ancre -> QTreeWidgetItem
        self.group_items = []    # (QTreeWidgetItem, [ancres])
        self.current = None
        self.term = ""

        # --- colonne gauche : recherche + sommaire ---
        self.search = QLineEdit()
        self.search.setPlaceholderText(self.ui["search"])
        self.search.setClearButtonEnabled(True)
        self.lbl_count = QLabel("")
        self.lbl_count.setStyleSheet("color: gray;")

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(16)
        self.tree.setUniformRowHeights(True)
        self.tree.setStyleSheet("QTreeWidget::item { padding: 4px 2px; }")
        for group, sections in self.groups:
            g = QTreeWidgetItem([group])
            font = g.font(0)
            font.setBold(True)
            g.setFont(0, font)
            g.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.tree.addTopLevelItem(g)
            for a, t, _b in sections:
                it = QTreeWidgetItem([t])
                it.setData(0, Qt.ItemDataRole.UserRole, a)
                g.addChild(it)
                self.items[a] = it
            self.group_items.append((g, [a for a, _t, _b in sections]))
            g.setExpanded(True)

        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 6, 0)
        lv.addWidget(self.search)
        lv.addWidget(self.lbl_count)
        lv.addWidget(self.tree, 1)

        # --- colonne droite : fil d'Ariane, page, navigation ---
        self.lbl_path = QLabel("")
        self.lbl_path.setStyleSheet("color: gray;")
        self.browser = QTextBrowser()
        self.browser.setOpenLinks(False)
        self.browser.setReadOnly(True)
        self.btn_prev = QPushButton(self.ui["prev"])
        self.btn_next = QPushButton(self.ui["next"])
        self.btn_prev.setShortcut("Alt+Left")
        self.btn_next.setShortcut("Alt+Right")
        self.lbl_page = QLabel("")
        self.lbl_page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav = QHBoxLayout()
        nav.addWidget(self.btn_prev)
        nav.addWidget(self.lbl_page, 1)
        nav.addWidget(self.btn_next)

        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(6, 0, 0, 0)
        rv.addWidget(self.lbl_path)
        rv.addWidget(self.browser, 1)
        rv.addLayout(nav)

        split = QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(left)
        split.addWidget(right)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        split.setSizes([290, 750])
        split.setChildrenCollapsible(False)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        btn_close = QPushButton(self.ui["close"])
        btn_close.clicked.connect(self.close)
        bottom.addWidget(btn_close)

        lay = QVBoxLayout(self)
        lay.addWidget(split, 1)
        lay.addLayout(bottom)

        # --- signaux ---
        self.tree.currentItemChanged.connect(self._on_tree)
        self.search.textChanged.connect(self._on_search)
        self.search.returnPressed.connect(self._find_next)
        self.browser.anchorClicked.connect(self._on_link)
        self.btn_prev.clicked.connect(lambda: self._step(-1))
        self.btn_next.clicked.connect(lambda: self._step(1))

        self._update_count()
        first = anchor if anchor in self.pages else (self.order[0] if self.order else None)
        if first:
            self.show_page(first)

    # ------------------------------------------------------------------ pages
    def _css(self):
        pal = self.palette()
        code_bg = pal.alternateBase().color().name()
        head_bg = pal.mid().color().lighter(150).name()
        return (
            "h1 { font-size: 21pt; font-weight: 600; margin-bottom: 8px; }"
            "h2 { font-size: 15pt; }"
            "h3 { font-size: 12pt; margin-top: 16px; margin-bottom: 4px; }"
            "p, li { line-height: 140%; }"
            f"pre {{ background-color: {code_bg}; font-family: Consolas, 'Courier New', monospace; }}"
            f"code {{ background-color: {code_bg}; font-family: Consolas, 'Courier New', monospace; }}"
            f"th {{ background-color: {head_bg}; }}"
            "td, th { padding: 4px; }"
        )

    def show_page(self, anchor):
        if anchor not in self.pages:
            return
        group, title, body, _plain_text = self.pages[anchor]
        self.current = anchor
        self.browser.document().setDefaultStyleSheet(self._css())
        self.browser.setHtml(f"<h1>{title}</h1>{self._with_images(anchor, body)}")
        self.browser.verticalScrollBar().setValue(0)
        self.lbl_path.setText(f"{group}  ›  {title}")
        self.tree.blockSignals(True)
        self.tree.setCurrentItem(self.items[anchor])
        self.tree.blockSignals(False)
        self._highlight(scroll=True)
        self._update_nav()

    def _visible(self):
        return [a for a in self.order if not self.items[a].isHidden()]

    def _update_nav(self):
        pages = self._visible()
        if self.current in pages:
            i = pages.index(self.current)
            self.btn_prev.setEnabled(i > 0)
            self.btn_next.setEnabled(i < len(pages) - 1)
            self.lbl_page.setText(self.ui["page"].format(n=i + 1, total=len(pages)))
        else:
            self.btn_prev.setEnabled(False)
            self.btn_next.setEnabled(False)
            self.lbl_page.setText("")

    def _step(self, delta):
        pages = self._visible()
        if self.current in pages:
            i = pages.index(self.current) + delta
            if 0 <= i < len(pages):
                self.show_page(pages[i])

    def _on_tree(self, item, _previous):
        if item is None:
            return
        anchor = item.data(0, Qt.ItemDataRole.UserRole)
        if anchor and anchor != self.current:
            self.show_page(anchor)

    def _figure(self, path):
        """Image centrée, réduite à la largeur de la page si besoin (clic : taille réelle)."""
        max_w = max(320, self.browser.viewport().width() - 40)
        size = QImageReader(path).size()
        w = min(size.width(), max_w) if size.width() > 0 else max_w
        url = QUrl.fromLocalFile(path).toString()
        # <div> et non <p> : la règle « line-height: 140% » des paragraphes s'appliquerait à la hauteur de l'image
        # et laisserait un grand vide dessous.
        return (f'<div align="center" style="margin-top:6px; margin-bottom:10px">'
                f'<a href="{url}"><img src="{url}" width="{w}"></a></div>')

    def _with_images(self, anchor, body):
        """Captures d'écran : aux repères <!--img:nom--> du texte s'il y en a, sinon celles de la page
        (help_images/<langue>/<page>.png, <page>_2.png...) après le premier paragraphe."""
        if _IMG.search(body):
            return _IMG.sub(lambda m: (lambda p: self._figure(p) if p else "")(named_image(m.group(1), self.lang)),
                            body)
        paths = page_images(anchor, self.lang)
        if not paths:
            return body
        block = "".join(self._figure(p) for p in paths)
        cut = body.find("</p>")
        if 0 <= cut < 1500:
            return body[:cut + 4] + block + body[cut + 4:]
        return block + body

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cur = getattr(self, "current", None)
        if cur and has_images(cur, self.pages[cur][2], self.lang):     # images ajustées à la largeur
            pos = self.browser.verticalScrollBar().value()
            self.browser.setHtml(f"<h1>{self.pages[self.current][1]}</h1>"
                                 f"{self._with_images(self.current, self.pages[self.current][2])}")
            if self.term:
                self._highlight()
            self.browser.verticalScrollBar().setValue(pos)

    def _on_link(self, url):
        if url.scheme() in ("http", "https", "file"):
            QDesktopServices.openUrl(url)
        elif url.fragment() in self.pages:
            self.show_page(url.fragment())

    # --------------------------------------------------------------- recherche
    def _update_count(self):
        if len(self.term) < 2:
            self.lbl_count.setText(self.ui["all"].format(n=len(self.order)))
            return
        n = len(self._visible())
        key = "found" if n else "none"
        self.lbl_count.setText(self.ui[key].format(n=n, text=self.term))

    def _on_search(self, text):
        self.term = text.strip().lower()
        active = len(self.term) >= 2
        for a in self.order:
            self.items[a].setHidden(active and self.term not in self.pages[a][3])
        for g, anchors in self.group_items:
            g.setHidden(active and all(self.items[a].isHidden() for a in anchors))
        self._update_count()
        pages = self._visible()
        if active and not pages:
            self.browser.setExtraSelections([])
            self._update_nav()
        elif self.current not in pages and pages:
            self.show_page(pages[0])
        else:
            self._highlight(scroll=True)
            self._update_nav()

    def _highlight(self, scroll=False):
        """Surligne toutes les occurrences du texte cherché dans la page affichée."""
        if len(self.term) < 2:
            self.browser.setExtraSelections([])
            return
        doc = self.browser.document()
        selections = []
        cursor = QTextCursor(doc)
        while len(selections) < 500:
            cursor = doc.find(self.term, cursor)
            if cursor.isNull():
                break
            fmt = QTextCharFormat()
            fmt.setBackground(QColor("#ffe066"))
            fmt.setForeground(QColor("#000000"))
            sel = QTextEdit.ExtraSelection()
            sel.cursor = cursor
            sel.format = fmt
            selections.append(sel)
        self.browser.setExtraSelections(selections)
        if scroll and selections:
            self.browser.setTextCursor(selections[0].cursor)
            self.browser.ensureCursorVisible()

    def _find_next(self):
        """Entrée : occurrence suivante dans la page, puis page suivante qui contient le texte."""
        if len(self.term) < 2:
            return
        if self.browser.find(self.term):
            return
        pages = self._visible()
        if not pages:
            return
        i = pages.index(self.current) if self.current in pages else -1
        nxt = pages[(i + 1) % len(pages)]
        if nxt != self.current:
            self.show_page(nxt)
        else:                                            # une seule page : on repart du début
            self.browser.moveCursor(QTextCursor.MoveOperation.Start)
            self.browser.find(self.term)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_F and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.search.setFocus()
            self.search.selectAll()
            return
        super().keyPressEvent(event)
