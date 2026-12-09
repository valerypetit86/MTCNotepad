"""Fenêtre « Ouvrir » : numéro de projet MTC (recherche sur le réseau) ou choix classique d'un fichier."""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, QLineEdit, QPushButton, QDialogButtonBox, QFileDialog
)

from translations import tr
from mtc_locate import parse_number


class OpenDialog(QDialog):
    """Après exec() : .number (numéro saisi) ou .path (fichier choisi) ; l'autre est vide."""

    def __init__(self, start_dir="", parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("open.title"))
        self.setMinimumWidth(520)
        self._start = start_dir
        self.number = ""
        self.path = ""

        lay = QVBoxLayout(self)
        g1 = QGroupBox(tr("open.group_network"))
        r1 = QHBoxLayout(g1)
        r1.addWidget(QLabel(tr("open.enter_number")))
        self.edit_number = QLineEdit()
        self.edit_number.setMaxLength(12)
        self.edit_number.setFixedWidth(110)
        self.edit_number.setPlaceholderText("415")
        self.edit_number.setToolTip(tr("open.number_tip"))
        r1.addWidget(self.edit_number)
        r1.addStretch(1)
        lay.addWidget(g1)

        g2 = QGroupBox(tr("open.group_file"))
        r2 = QHBoxLayout(g2)
        btn = QPushButton(tr("open.choose"))
        btn.clicked.connect(self.choose_file)
        self.edit_path = QLineEdit()
        r2.addWidget(btn)
        r2.addWidget(self.edit_path, 1)
        lay.addWidget(g2)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("btn.ok"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("btn.cancel"))
        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)
        lay.addWidget(buttons)
        self.edit_number.setFocus()

    def choose_file(self):
        path, _f = QFileDialog.getOpenFileName(self, tr("file.open_title"), self._start, tr("file.filter"))
        if path:
            self.edit_path.setText(path)
            self.validate()

    def validate(self):
        path = self.edit_path.text().strip().strip('"')
        if path:
            self.path, self.number = path, ""
            self.accept()
            return
        number = parse_number(self.edit_number.text())
        if number:
            self.number, self.path = number, ""
            self.accept()
        else:
            self.edit_number.setFocus()
            self.edit_number.selectAll()
