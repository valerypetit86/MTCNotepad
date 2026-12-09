"""Bouton « ? » : affiche dans une petite fenêtre lisible l'aide d'une fenêtre (au lieu d'un texte gris sous celle-ci)."""
import html
import re

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QTextBrowser, QToolButton, QVBoxLayout

from translations import tr


def help_html(text):
    """Texte d'aide en paragraphes courts : une phrase (ou un élément séparé par « · ») par ligne à puces."""
    items = []
    for part in re.split(r"(?<=[.:;])\s+(?=[A-ZÀ-ÖØ-Ý«(])|\s+·\s+", " ".join(str(text or "").split())):
        if part.strip():
            items.append("<li>" + html.escape(part.strip()) + "</li>")
    return "<ul style='margin-left:-14px'>" + "".join(items) + "</ul>"


def show_help(parent, title, text):
    dlg = QDialog(parent)
    dlg.setWindowTitle(title)
    dlg.resize(620, 460)
    lay = QVBoxLayout(dlg)
    view = QTextBrowser()
    view.setOpenExternalLinks(False)
    view.setHtml("<div style='font-size:10.5pt; line-height:135%'>" + help_html(text) + "</div>")
    lay.addWidget(view, 1)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.rejected.connect(dlg.reject)
    lay.addWidget(buttons)
    dlg.exec()


def help_button(parent, title, text_fn):
    """Petit bouton rond « ? » ; text_fn() donne le texte au moment du clic."""
    b = QToolButton(parent)
    b.setText("?")
    b.setToolTip(tr("common.help_tip"))
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setFixedSize(24, 24)
    b.setStyleSheet("QToolButton { border:1px solid #8A9BB5; border-radius:12px; background:#EEF3FA; color:#1B3A6B;"
                    " font-weight:bold; } QToolButton:hover { background:#DCE7F6; }")
    b.clicked.connect(lambda: show_help(parent, title, text_fn()))
    return b
