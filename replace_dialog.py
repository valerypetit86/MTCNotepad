"""Fenêtre Rechercher / Remplacer (Édition > Rechercher / Remplacer, Ctrl+H). Non modale."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout,
)

from replace_core import (build_regex, find_matches, find_next, line_index_to_offset, line_starts,
                          offset_to_line_index)
from translations import tr


class ReplaceDialog(QDialog):
    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.setWindowTitle(tr("rep.title"))
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        self.resize(520, 250)

        self.find_edit = QLineEdit()
        self.find_edit.setClearButtonEnabled(True)
        self.repl_edit = QLineEdit()
        self.repl_edit.setClearButtonEnabled(True)
        self.chk_case = QCheckBox(tr("rep.case"))
        self.chk_whole = QCheckBox(tr("rep.whole"))
        self.chk_whole.setChecked(True)
        self.chk_whole.setToolTip(tr("rep.whole_tip"))
        self.chk_code = QCheckBox(tr("rep.code_only"))
        self.scope = QComboBox()
        self.scope.addItem(tr("rep.scope_tab"), "tab")
        self.scope.addItem(tr("rep.scope_all"), "all")

        grid = QGridLayout()
        grid.addWidget(QLabel(tr("rep.find")), 0, 0)
        grid.addWidget(self.find_edit, 0, 1)
        grid.addWidget(QLabel(tr("rep.replace_with")), 1, 0)
        grid.addWidget(self.repl_edit, 1, 1)
        grid.addWidget(QLabel(tr("rep.scope")), 2, 0)
        grid.addWidget(self.scope, 2, 1)

        buttons = QHBoxLayout()
        self.btn_next = QPushButton(tr("rep.next"))
        self.btn_replace = QPushButton(tr("rep.replace"))
        self.btn_all = QPushButton(tr("rep.replace_all"))
        btn_close = QPushButton(tr("btn.close"))
        for b in (self.btn_next, self.btn_replace, self.btn_all):
            buttons.addWidget(b)
        buttons.addStretch(1)
        buttons.addWidget(btn_close)

        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet("color: #404040;")

        lay = QVBoxLayout(self)
        lay.addLayout(grid)
        lay.addWidget(self.chk_case)
        lay.addWidget(self.chk_whole)
        lay.addWidget(self.chk_code)
        lay.addLayout(buttons)
        lay.addWidget(self.status)

        self.find_edit.returnPressed.connect(self.find_next)
        self.btn_next.clicked.connect(self.find_next)
        self.btn_replace.clicked.connect(self.replace_current)
        self.btn_all.clicked.connect(self.replace_everything)
        btn_close.clicked.connect(self.close)
        self.find_edit.textChanged.connect(lambda _t: self.status.setText(""))

    # ------------------------------------------------------------------
    def open_with(self, text=""):
        if text and "\n" not in text and "\r" not in text:
            self.find_edit.setText(text.strip())
        self.refresh_mode()
        self.show()
        self.raise_()
        self.activateWindow()
        self.find_edit.setFocus()
        self.find_edit.selectAll()

    def refresh_mode(self):
        editable = bool(self.main.is_edit_mode and self.main.current_file_path)
        self.btn_replace.setEnabled(editable)
        self.btn_all.setEnabled(editable)
        self.repl_edit.setEnabled(editable)
        if not editable:
            self.status.setText(tr("rep.need_edit"))

    def _regex(self):
        query = self.find_edit.text()
        if not query:
            self.status.setText(tr("rep.empty"))
            return None
        return build_regex(query, self.chk_case.isChecked(), self.chk_whole.isChecked())

    def _tab_order(self):
        """Onglets à parcourir, en commençant par l'onglet courant."""
        n = len(self.main.editors_top)
        current = self.main.tabs.currentIndex()
        if self.scope.currentData() == "tab":
            return [current]
        return [(current + k) % n for k in range(n)]

    # ------------------------------------------------------------------
    def find_next(self, _checked=False):
        regex = self._regex()
        if regex is None:
            return False
        code_only = self.chk_code.isChecked()
        order = self._tab_order()
        main = self.main
        for k, tab in enumerate(order):
            editor = main.editors_top[tab]
            text = editor.text()
            starts = line_starts(text)
            if k == 0:
                line, index = editor.getCursorPosition()
                lf, if_, lt, it = editor.getSelection()
                if lt >= 0:                                  # une sélection : on repart après elle
                    line, index = lt, it
                begin = line_index_to_offset(starts, line, index)
                hit = find_next(text, regex, begin, code_only, wrap=False)
                if hit is None and len(order) == 1:           # un seul onglet : on boucle
                    hit = find_next(text, regex, 0, code_only, wrap=True)
            else:
                hit = find_next(text, regex, 0, code_only, wrap=False)
            if hit is not None:
                self._select(tab, text, starts, hit)
                self.status.setText("")
                return True
        if len(order) > 1:                                    # retour au début de l'onglet courant
            tab = order[0]
            text = main.editors_top[tab].text()
            starts = line_starts(text)
            hit = find_next(text, regex, 0, code_only, wrap=False)
            if hit is not None:
                self._select(tab, text, starts, hit)
                self.status.setText(tr("rep.wrapped"))
                return True
        self.status.setText(tr("rep.not_found", text=self.find_edit.text()))
        return False

    def _select(self, tab, text, starts, hit):
        main = self.main
        main.tabs.setCurrentIndex(tab)
        editor = main.editors_top[tab]
        l1, i1 = offset_to_line_index(starts, hit[0])
        l2, i2 = offset_to_line_index(starts, hit[1])
        editor.setSelection(l1, i1, l2, i2)
        editor.ensureLineVisible(l1)

    def replace_current(self, _checked=False):
        regex = self._regex()
        if regex is None or not self.main.is_edit_mode:
            self.refresh_mode()
            return
        editor = self.main.editors_top[self.main.tabs.currentIndex()]
        l1, i1, l2, i2 = editor.getSelection()
        if l1 >= 0:
            text = editor.text()
            starts = line_starts(text)
            start = line_index_to_offset(starts, l1, i1)
            end = line_index_to_offset(starts, l2, i2)
            m = regex.match(text, start)
            if m and m.end() == end and not (self.chk_code.isChecked() and text[starts[l1]:].lstrip().startswith("/")):
                editor.replaceSelectedText(self.repl_edit.text())
        self.find_next()

    def replace_everything(self, _checked=False):
        regex = self._regex()
        if regex is None or not self.main.is_edit_mode:
            self.refresh_mode()
            return
        code_only = self.chk_code.isChecked()
        replacement = self.repl_edit.text()
        total = tabs_touched = 0
        for tab in self._tab_order():
            editor = self.main.editors_top[tab]
            text = editor.text()
            matches = find_matches(text, regex, code_only)
            if not matches:
                continue
            starts = line_starts(text)
            editor.beginUndoAction()                        # un seul « Annuler » pour tout l'onglet
            try:
                for start, end in reversed(matches):        # de la fin vers le début : les décalages restent valides
                    l1, i1 = offset_to_line_index(starts, start)
                    l2, i2 = offset_to_line_index(starts, end)
                    editor.setSelection(l1, i1, l2, i2)
                    editor.replaceSelectedText(replacement)
            finally:
                editor.endUndoAction()
            total += len(matches)
            tabs_touched += 1
        self.status.setText(tr("rep.done", n=total, tabs=tabs_touched) if total
                            else tr("rep.not_found", text=self.find_edit.text()))
