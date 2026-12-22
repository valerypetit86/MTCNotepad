"""Fenêtres associées à mtc_tools : table des mnémoniques et plan du programme."""
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QBrush, QColor, QFont, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QLabel, QTableWidget,
    QTableWidgetItem, QAbstractItemView, QFileDialog, QMessageBox, QTreeWidget, QTreeWidgetItem,
    QHeaderView, QCheckBox, QApplication, QScrollArea, QWidget, QButtonGroup,
)

import datetime
import os
import re

from mtc_tools import Usage, address_key, natural_key, reading_list, table_to_csv, variable_table, write_xlsx
from toast import notify
from translations import tr

GREY = QBrush(QColor("#909090"))


class _SortItem(QTableWidgetItem):
    """Cellule triée sur une clé (adresse : 32/BI/09 après 4/BI/09 ; nombres)."""

    def __init__(self, text, key):
        super().__init__(text)
        self._key = key

    def __lt__(self, other):
        k = getattr(other, "_key", None)
        return self._key < k if k is not None else super().__lt__(other)


def _setting_bool(settings, key, default):
    try:
        v = settings.value(key, default) if settings is not None else default
        return v in (True, "true", "1", 1) if not isinstance(v, bool) else v
    except Exception:
        return default


_TITLE_CLEAN = re.compile(r"\x1b(?:[-A-Za-z]\d?|.)?|[\x00-\x1f]")     # codes imprimante (ESC r2, ESC -1...)


def _heading_of(line):
    """Titre lisible d'une ligne de commentaire de la partie déclarations (« /' FLAGS GENERAUX »,
    « /<ESC>r7 ENTREES »), ou "" pour une ligne décorative (*****, -----, cadres)."""
    if not line.startswith("/") or line.startswith("//"):
        return ""
    t = _TITLE_CLEAN.sub("", line)[1:]
    t = t.lstrip("'").strip()
    t = re.sub(r"^r\d\s*", "", t)                      # reste d'un code imprimante (ESC r7)
    if sum(c.isalpha() for c in t) < 3 or re.fullmatch(r"[\W_]*", t):
        return ""
    return t.strip(" *-=_")


def mnemonic_entries(texts, rows, counts, separators=False):
    """Lignes de la table des mnémoniques : une par déclaration (DT8/LT8 regroupés), compteurs L / E cumulés ;
    avec `separators`, ordre du fichier et lignes de titre (kind "sep") tirées des commentaires des déclarations."""
    from mtc_tools import declaration_texts, LINE_SPLIT
    out, by_line = [], {}
    for r in rows:
        if r.get("free"):
            out.append({"kind": "var", "free": True, "name": r["name"], "names": [r["name"]], "addr": r["addr"],
                        "type": r["type"], "restr": r["restr"], "comment": "", "counts": (0, 0),
                        "tab": None, "line": None, "source": ""})
            continue
        key = (r["tab"], r["line"])
        e = by_line.get(key)
        c = counts.get(r["name"].upper(), (0, 0))
        if e is None:
            e = {"kind": "var", "free": False, "name": r["name"], "names": [r["name"]], "addr": r["addr"],
                 "type": r["type"], "restr": r["restr"], "comment": r["comment"], "counts": (c[0], c[1]),
                 "tab": r["tab"], "line": r["line"], "source": ""}
            by_line[key] = e
            out.append(e)
        elif r["name"] not in e["names"]:
            e["names"].append(r["name"])
            e["name"] = "/".join(e["names"])
            e["counts"] = (e["counts"][0] + c[0], e["counts"][1] + c[1])
            if e["type"] not in ADDR_TYPES and not e["addr"]:
                # déclaration double sans adresse : type double (« DT8/LT8 » -> DT/LT, « R450/LR450 » -> R/LR) ;
                # un R seul reste R, une temporisation sur module (« DT1/LT1  16/TM/00 ») reste TM
                types = e.setdefault("_types", [e["type"]])
                if r["type"] not in types:
                    types.append(r["type"])
                e["type"] = "/".join(types)
    lines = {tab: LINE_SPLIT.split(text) for tab, text in declaration_texts(texts)}
    for e in out:
        tab_lines = lines.get(e["tab"], [])
        if not e["free"] and e["line"] < len(tab_lines):
            e["source"] = tab_lines[e["line"]]                 # ligne de déclaration (copier)
    if not separators:
        return out
    decl = sorted((e for e in out if not e["free"]), key=lambda e: (e["tab"], e["line"]))
    result, prev = [], None
    for e in decl:
        tab, line = e["tab"], e["line"]
        start = prev[1] + 1 if prev is not None and prev[0] == tab else 0
        heads = [(n, _heading_of(lines[tab][n])) for n in range(start, line)]
        heads = [(n, h) for n, h in heads if h]
        if heads:
            n, h = heads[-1]
            result.append({"kind": "sep", "title": h, "tab": tab, "line": n})
        result.append(e)
        prev = (tab, line)
    return _place_free(result, [e for e in out if e["free"]])


def _place_free(result, free):
    """Mode séparations (ordre du fichier) : chaque adresse libre BI / BO juste après l'adresse déclarée de la même
    carte qui la précède ; avant le premier bit déclaré de la carte : juste avant celui-ci."""
    from mtc_tools import RE_IO_ADDR
    if not free:
        return result

    def card_bit(e):
        m = RE_IO_ADDR.match(e.get("addr") or "")
        return ((int(m.group(1)), m.group(2).upper()), int(m.group(3))) if m else (None, None)
    declared = {}
    for e in result:
        if e["kind"] == "var":
            card, bit = card_bit(e)
            if card is not None:
                declared.setdefault(card, []).append((bit, id(e)))
    before, after = {}, {}
    for f in sorted(free, key=lambda f: card_bit(f)[1]):
        card, bit = card_bit(f)
        bits = sorted(declared.get(card, []))
        if not bits:
            continue
        lower = [k for b, k in bits if b < bit]
        if lower:
            after.setdefault(max((b, k) for b, k in bits if b < bit)[1], []).append(f)
        else:
            before.setdefault(bits[0][1], []).append(f)
    placed = []
    for e in result:
        placed += before.get(id(e), [])
        placed.append(e)
        placed += after.get(id(e), [])
    return placed


# types dont l'adresse est affichée (xx/BI/yy, xx/BO/yy, xx/TM/yy ; 1.17.1 : entrées / sorties des GME, x/GIO/yy)
ADDR_TYPES = ("BI", "BO", "TM", "GIO")
def type_group(typ):
    """Bouton de type d'une ligne : son type (« DT/LT » pour DT8/LT8, « R/LR » pour R450/LR450, « R », « TM »...)."""
    return typ


def type_label(group):
    """Nom du bouton et du titre : le type tel quel (BI, BO, DT/LT, E, L, LR/R, R, SA, T, TM)."""
    return group or tr("mnem.type_none")


class MnemonicsDialog(QDialog):
    """Toutes les variables déclarées, par ordre d'adresse. Fenêtre non modale.
    Une déclaration à plusieurs noms (DT8/LT8) tient sur une ligne ; option « Séparations » : ordre du fichier avec
    les titres de la partie déclarations ; colonnes L (lue) et E (écrite) ; édition directe en mode Édition."""

    # colonnes : adresse, nom, type, restricteurs, L (lue), E (écrite), commentaire, raccordement (1.14.0)
    DEFAULT_WIDTHS = (110, 130, 70, 120, 50, 50, 440, 200)
    NCOLS = 8
    EDITABLE = {0: "addr", 1: "name", 6: "comment"}       # colonne -> champ modifiable

    def __init__(self, parent, get_texts, goto, show_refs, settings=None, edit_field=None, can_edit=None,
                 get_path=None):
        super().__init__(parent)
        self._get_path = get_path or (lambda: "")
        self._settings = settings
        self._get_texts, self._goto, self._show_refs = get_texts, goto, show_refs
        self._edit_field = edit_field
        self._can_edit = can_edit or (lambda: False)
        self._rows, self._counts, self._entries = [], {}, []
        self._filling = False
        self.setWindowTitle(tr("mnem.title"))
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(980, 640)

        lay = QVBoxLayout(self)
        bar = QHBoxLayout()
        self.chk_free = QCheckBox(tr("mnem.free_chk"))
        self.chk_free.setToolTip(tr("mnem.free_tip"))
        self.chk_free.setChecked(True)
        self.chk_free.toggled.connect(lambda _c: self.refresh())
        bar.addWidget(self.chk_free)
        self.chk_sep = QCheckBox(tr("mnem.sep_chk"))
        self.chk_sep.setToolTip(tr("mnem.sep_tip"))
        self.chk_sep.setChecked(_setting_bool(settings, "mnem_separators", False))
        self.chk_sep.toggled.connect(self._on_sep_toggled)
        bar.addWidget(self.chk_sep)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText(tr("mnem.filter"))
        self.filter.setClearButtonEnabled(True)
        self.filter.textChanged.connect(self.apply_filter)
        bar.addWidget(self.filter, 1)
        for text, tip, slot in (
            (tr("mnem.refs"), tr("mnem.refs_tip"), self.open_refs),
            (tr("graf.refresh"), tr("graf.refresh_tip"), self.refresh),
            (tr("mnem.xlsx"), tr("mnem.xlsx_tip"), self.export_xlsx),
            (tr("mnem.csv"), tr("mnem.csv_tip"), self.export_csv),
        ):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(lambda _c=False, f=slot: f())
            bar.addWidget(b)
        lay.addLayout(bar)

        self.table = QTableWidget(0, self.NCOLS)
        self.table.setHorizontalHeaderLabels([tr("mnem.col_addr"), tr("mnem.col_name"), tr("mnem.col_type"),
                                              tr("mnem.col_restr"), tr("mnem.col_read_short"),
                                              tr("mnem.col_write_short"), tr("mnem.col_comment"),
                                              tr("mnem.col_wire")])
        for col, key in ((4, "mnem.col_read_tip"), (5, "mnem.col_write_tip"), (0, "mnem.col_addr_tip"),
                         (7, "mnem.col_wire_tip")):
            self.table.horizontalHeaderItem(col).setToolTip(tr(key))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        # édition : clic sur une cellule déjà sélectionnée ou F2 (le double-clic reste « aller à la ligne »)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.SelectedClicked
                                   | QAbstractItemView.EditTrigger.EditKeyPressed)
        self.table.itemChanged.connect(self.on_item_changed)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.on_context_menu)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        vh = self.table.verticalHeader()               # lignes plus fines
        vh.setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        vh.setDefaultSectionSize(max(18, self.table.fontMetrics().height() + 4))
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)      # largeur réglable à la souris
        header.setStretchLastSection(False)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        header.sortIndicatorChanged.connect(lambda *_a: QTimer.singleShot(0, self.apply_filter))   # le tri déplace les lignes
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        for col, w in enumerate(self._saved_widths()):
            self.table.setColumnWidth(col, w)
        self.table.cellDoubleClicked.connect(self.on_double_click)

        # Colonne de boutons à gauche : un bouton par type de variable (SA, L, R, BI, BO...)
        self._type = None          # None = tous les types ("" = variables sans type)
        self._type_group = QButtonGroup(self)
        self._type_group.setExclusive(True)
        self._type_panel = QWidget()
        self._type_lay = QVBoxLayout(self._type_panel)
        self._type_lay.setContentsMargins(0, 0, 4, 0)
        self._type_lay.setSpacing(3)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFixedWidth(150)
        scroll.setWidget(self._type_panel)
        body = QHBoxLayout()
        body.addWidget(scroll)
        body.addWidget(self.table, 1)
        lay.addLayout(body, 1)

        self.status = QLabel("")
        self.status.setStyleSheet("color: #606060;")
        lay.addWidget(self.status)
        self.refresh()

    def _on_sep_toggled(self, on):
        if self._settings is not None:
            self._settings.setValue("mnem_separators", bool(on))
        self.refresh()

    def refresh(self):
        texts = self._get_texts()
        try:
            import mtc_series
            series = mtc_series.series_of(self._get_path() or "")
        except Exception:
            series = None
        # adresses libres BI / BO : de /00 à la fin de la carte (MTC80/86 : /31, MTC90 : /23 ; sinon groupe de 8 entamé)
        self._rows = variable_table(texts, self.chk_free.isChecked(), full_card=True, series=series)
        self._counts = Usage(texts).counts()
        self._entries = mnemonic_entries(texts, self._rows, self._counts, self.chk_sep.isChecked())
        editable = bool(self._edit_field) and self._can_edit()
        t = self.table
        self._filling = True
        t.setSortingEnabled(False)
        t.clearSpans()
        t.setRowCount(len(self._entries))
        bold = QFont()
        bold.setBold(True)
        sep_bg = QBrush(QColor("#E4E8EE"))
        for i, e in enumerate(self._entries):
            if e["kind"] == "sep":
                item = _SortItem(e["title"], i)
                item.setData(Qt.ItemDataRole.UserRole, i)
                item.setFont(bold)
                item.setBackground(sep_bg)
                item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                item.setToolTip(e["title"])
                t.setItem(i, 0, item)
                for col in range(1, self.NCOLS):
                    filler = QTableWidgetItem("")
                    filler.setFlags(Qt.ItemFlag.ItemIsEnabled)
                    filler.setBackground(sep_bg)
                    t.setItem(i, col, filler)
                t.setSpan(i, 0, 1, self.NCOLS)
                continue
            free = e["free"]
            rd, wr = e["counts"]
            unused = free or rd + wr == 0
            # adresse : entrées / sorties logiques (BI, BO, GIO des GME) et TM (xx/TM/yy) seulement
            # BI, BO, TM, GIO : une colonne adresse et une colonne nom ; les autres (R10, L105, DT8/LT8…) : le nom tient
            # lieu d'adresse, dans la première colonne
            with_addr = e["type"] in ADDR_TYPES or free
            first = e["addr"] if with_addr else e["name"]
            cells = (
                _SortItem(first, address_key(e["addr"], e["name"]) if with_addr else (1, 0, natural_key(e["name"]), 0, "")),
                _SortItem((tr("mnem.free") if free else e["name"]) if with_addr else "", natural_key(e["name"])),
                _SortItem(e["type"], e["type"]),
                _SortItem(e["restr"], e["restr"]),
                _SortItem("" if free else str(rd), -1 if free else rd),
                _SortItem("" if free or e["type"] == "BI" else str(wr), -1 if free or e["type"] == "BI" else wr),
                _SortItem(e["comment"], e["comment"].upper()),
                _SortItem(self._wire(series, e), self._wire(series, e)),
            )
            for col, item in enumerate(cells):
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, i)          # index dans self._entries
                item.setTextAlignment((Qt.AlignmentFlag.AlignLeft if col in (6, 7) else Qt.AlignmentFlag.AlignHCenter)
                                      | Qt.AlignmentFlag.AlignVCenter)
                flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
                if editable and not free and col in self.EDITABLE and (col != 1 or with_addr):
                    flags |= Qt.ItemFlag.ItemIsEditable
                    item.setToolTip(tr("mnem.edit_tip"))
                item.setFlags(flags)
                if unused:
                    item.setForeground(GREY)
                if free:
                    font = item.font()
                    font.setItalic(True)
                    item.setFont(font)
                t.setItem(i, col, item)
        if not self.chk_sep.isChecked():           # ordre du fichier avec séparations : pas de tri
            t.setSortingEnabled(True)
            t.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self._filling = False
        self._fill_types()
        self.apply_filter()

    def _entry_at(self, row):
        item = self.table.item(row, 0) if row >= 0 else None
        return self._entries[item.data(Qt.ItemDataRole.UserRole)] if item is not None else None

    def on_item_changed(self, item):
        if self._filling or self._edit_field is None:
            return
        field = self.EDITABLE.get(item.column())
        e = self._entry_at(item.row())
        if field is None or e is None or e["kind"] != "var" or e["free"]:
            return
        if field == "addr" and e["type"] not in ADDR_TYPES:
            field = "name"                            # première colonne d'un R, L, DT… : c'est le nom
        old = e["addr"] if field == "addr" else e["name"] if field == "name" else e["comment"]
        new = item.text().strip()
        if new == old:
            return
        if not self._can_edit():
            QMessageBox.information(self, tr("mnem.title"), tr("mnem.edit_need_mode"))
        elif not self._edit_field(e["tab"], e["line"], field, old, new):
            QMessageBox.warning(self, tr("mnem.title"), tr("mnem.edit_failed"))
        QTimer.singleShot(0, self.refresh)

    def on_context_menu(self, pos):
        from PyQt6.QtWidgets import QMenu
        row = self.table.rowAt(pos.y())
        e = self._entry_at(row)
        if e is None or e["kind"] != "var" or e["free"]:
            return
        self.table.selectRow(row)
        menu = QMenu(self)
        a_name = menu.addAction(tr("mnem.copy_name", name=e["name"]))
        a_comment = menu.addAction(tr("mnem.copy_comment"))
        a_comment.setEnabled(bool(e["comment"]))
        a_line = menu.addAction(tr("ctx.copy_decl"))
        menu.addSeparator()
        a_refs = menu.addAction(tr("mnem.refs"))
        a_goto = menu.addAction(tr("mnem.goto"))
        chosen = menu.exec(self.table.viewport().mapToGlobal(pos))
        clip = QApplication.clipboard()
        if chosen is a_name:
            clip.setText(e["name"])
        elif chosen is a_comment:
            clip.setText(e["comment"])
        elif chosen is a_line:
            clip.setText(e.get("source", ""))
        elif chosen is a_refs:
            self._show_refs(e["names"][0])
        elif chosen is a_goto and e["tab"] is not None:
            self._goto(e["tab"], e["line"])

    def _fill_types(self):
        """Boutons des types présents (SA, L, R/LR, BI, BO, DT/LT...) avec leur nom complet et leur effectif ;
        DT et LT d'une part, R et LR d'autre part, partagent un bouton ; la sélection est conservée."""
        counts = {}
        for r in self._entries:
            if r["kind"] == "var":
                g = type_group(r["type"])
                counts[g] = counts.get(g, 0) + 1
        if self._type is not None and self._type not in counts:
            self._type = None
        while self._type_lay.count():
            item = self._type_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                self._type_group.removeButton(w)
                w.setParent(None)
                w.deleteLater()
        entries = [(None, tr("mnem.type_all", n=sum(counts.values())))]
        entries += [(typ, f"{type_label(typ)}  ({counts[typ]})")
                    for typ in sorted(counts, key=lambda x: (x == "", x))]
        for typ, label in entries:
            b = QPushButton(label)
            b.setCheckable(True)
            b.setToolTip(tr("mnem.type_tip"))
            b.setMinimumHeight(30)
            b.setStyleSheet("QPushButton { text-align: left; padding: 3px 8px; }")
            b.setChecked(typ == self._type)
            b.clicked.connect(lambda _c=False, t=typ: self._select_type(t))
            self._type_group.addButton(b)
            self._type_lay.addWidget(b)
        self._type_lay.addStretch(1)

    def update_name_column(self):
        """Colonne « Nom » seulement s'il y a des BI, BO, TM ou GIO dans ce qui est affiché."""
        shown = any(e["kind"] == "var" and (e["type"] in ADDR_TYPES or e["free"])
                    and (self._type is None or type_group(e["type"]) == self._type) for e in self._entries)
        self.table.setColumnHidden(1, not shown)
        self.table.horizontalHeaderItem(0).setText(tr("mnem.col_addr"))   # le nom des R, L... tient lieu d'adresse

    def _select_type(self, typ):
        self._type = typ
        self.setWindowTitle(tr("mnem.title") + ("" if typ is None else " — " + type_label(typ)))
        self.apply_filter()

    @staticmethod
    def _wire(series, e):
        """Raccordement d'une entrée / sortie (bornier, borne) selon la série ; vide pour les autres variables."""
        if not series or e["type"] not in ("BI", "BO"):
            return ""
        import mtc_series
        return mtc_series.wiring(series, e["addr"])

    def _saved_widths(self):
        try:
            raw = str(self._settings.value("mnem_widths2", "")) if self._settings is not None else ""
            widths = [int(x) for x in raw.split(",")]
            if len(widths) == len(self.DEFAULT_WIDTHS) and all(20 <= w <= 2000 for w in widths):
                return widths
        except Exception:
            pass
        return list(self.DEFAULT_WIDTHS)

    def _save_widths(self):
        try:
            if self._settings is not None:
                self._settings.setValue("mnem_widths2", ",".join(str(self.table.columnWidth(c)) for c in range(self.NCOLS)))
        except Exception:
            pass

    def closeEvent(self, event):
        self._save_widths()
        super().closeEvent(event)

    def apply_filter(self):
        words = self.filter.text().casefold().split()
        wanted = self._type
        shown = shown_free = 0
        last_sep, sep_has = None, False
        for i in range(self.table.rowCount()):
            e = self._entry_at(i)
            if e is None:
                continue
            if e["kind"] == "sep":
                if last_sep is not None:
                    self.table.setRowHidden(last_sep, not sep_has)
                last_sep, sep_has = i, False
                continue
            hay = f"{e['addr']} {tr('mnem.free') if e['free'] else e['name']} {e['type']} {e['restr']} {e['comment']}".casefold()
            hide = not all(w in hay for w in words) or (wanted is not None and type_group(e['type']) != wanted)
            self.table.setRowHidden(i, hide)
            if not hide:
                sep_has = True
                shown_free += 1 if e["free"] else 0
                shown += 0 if e["free"] else 1
        if last_sep is not None:
            self.table.setRowHidden(last_sep, not sep_has)
        self.update_name_column()
        total = sum(1 for e in self._entries if e["kind"] == "var" and not e["free"])
        text = tr("mnem.count", shown=shown, total=total)
        if shown_free:
            text += " " + tr("mnem.free_count", n=shown_free)
        hint = tr("mnem.unused_hint") + ("   " + tr("mnem.edit_hint") if self._edit_field and self._can_edit() else "")
        self.status.setText(text + "   " + hint)

    def _current_row(self, row=None):
        row = self.table.currentRow() if row is None else row
        e = self._entry_at(row)
        return e if e is not None and e["kind"] == "var" else None

    def on_double_click(self, row, _col):
        e = self._entry_at(row)
        if e is not None and e.get("tab") is not None:
            self._goto(e["tab"], e["line"])

    def open_refs(self):
        r = self._current_row()
        if r and r["name"] and not r["free"]:
            self._show_refs(r["names"][0])

    def visible_entries(self, separators=False):
        """Variables affichées (filtre, type et adresses libres pris en compte), dans l'ordre du tableau ; avec
        `separators`, lignes de séparation affichées comprises (une séparation vide est déjà masquée)."""
        out = []
        for i in range(self.table.rowCount()):
            e = self._entry_at(i)
            if e is not None and (e["kind"] == "var" or separators) and not self.table.isRowHidden(i):
                out.append(e)
        return out

    def export_xlsx(self):
        """Tableau affiché (filtre en cours) vers Excel, avec les nombres de lectures et d'écritures."""
        stamp = datetime.date.today().strftime("%Y%m%d")
        path, _f = QFileDialog.getSaveFileName(self, tr("mnem.xlsx"), f"mnemoniques_{stamp}.xlsx", "Excel (*.xlsx)")
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        rows = []
        try:
            import mtc_series
            series = mtc_series.series_of(self._get_path() or "")
        except Exception:
            series = None
        for e in self.visible_entries(separators=self.chk_sep.isChecked()):
            if e["kind"] == "sep":
                rows.append({"title": e["title"]})        # séparation affichée : conservée dans l'export
                continue
            if e["free"]:
                rows.append([e["addr"], "", e["type"], "", "", "", tr("mnem.free"), self._wire(series, e)])
                continue
            rd, wr = e["counts"]
            with_addr = e["type"] in ADDR_TYPES
            rows.append([e["addr"] if with_addr else e["name"], e["name"] if with_addr else "", e["type"], e["restr"],
                         rd, wr, e["comment"], self._wire(series, e)])
        try:
            write_xlsx(path, tr("dm.sheet_mnemo"),
                       [tr("mnem.col_addr"), tr("mnem.col_name"), tr("mnem.col_type"), tr("mnem.col_restr"),
                        tr("mnem.col_read"), tr("mnem.col_write"), tr("mnem.col_comment"), tr("mnem.col_wire")],
                       rows, (14, 16, 8, 14, 8, 8, 60, 26), center=(0, 2, 4, 5),
                       header_text="&C" + tr("dm.sheet_mnemo").replace("&", "&&"), footer_text="&C&P / &N")
        except OSError:
            QMessageBox.warning(self, tr("common.warning"), tr("graf.export_error", path=path))
            return
        notify(self, tr("toast.saved", name=os.path.basename(path)), path)

    def export_csv(self):
        path, _f = QFileDialog.getSaveFileName(self, tr("mnem.csv"), "mnemoniques.csv", "CSV (*.csv)")
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8-sig", newline="") as f:      # BOM : s'ouvre correctement dans Excel
                f.write(table_to_csv(self._rows, self._counts))
        except OSError:
            QMessageBox.warning(self, tr("common.warning"), tr("graf.export_error", path=path))
            return
        notify(self, tr("toast.saved", name=os.path.basename(path)), path)


class OutlinePanel(QTreeWidget):
    """Plan du programme : séquences, routines et sections ; double-clic = aller à la ligne."""

    def __init__(self, goto):
        super().__init__()
        self._goto = goto
        self.setHeaderHidden(True)
        self.setUniformRowHeights(True)
        self.itemActivated.connect(self._activate)
        self.itemClicked.connect(self._activate)

    def _activate(self, item, _col=0):
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if data:
            self._goto(*data)

    def set_outline(self, data):
        self.setUpdatesEnabled(False)
        expanded = {self.topLevelItem(i).data(0, Qt.ItemDataRole.UserRole + 1): self.topLevelItem(i).isExpanded()
                    for i in range(self.topLevelItemCount())}
        self.clear()
        bold = QFont()
        bold.setBold(True)
        for key, title in (("sequences", tr("outline.sequences")), ("routines", tr("outline.routines")),
                           ("sections", tr("outline.sections")), ("execgroups", tr("outline.execgroups"))):
            items = data.get(key, [])
            if not items:
                continue
            top = QTreeWidgetItem([f"{title} ({len(items)})"])
            top.setFont(0, bold)
            top.setData(0, Qt.ItemDataRole.UserRole + 1, key)
            self.addTopLevelItem(top)
            last_title = None
            for label, detail, tab, line in items:
                text = ("* " + label) if key == "sections" else label
                if key == "sequences" and detail:
                    text += "   " + tr("outline.steps", n=detail)
                child = QTreeWidgetItem([text])
                child.setData(0, Qt.ItemDataRole.UserRole, (tab, line))
                if key in ("routines", "execgroups"):
                    child.setToolTip(0, detail)
                if key == "sections" and detail == "2":
                    small = QFont(self.font())
                    small.setPointSizeF(max(6.0, small.pointSizeF() - 1.5) if small.pointSizeF() > 0 else 8.0)
                    child.setFont(0, small)
                    child.setForeground(0, QBrush(QColor("#505050")))
                if key == "sections" and detail == "2" and last_title is not None:
                    last_title.addChild(child)                  # sous-titre : sous le titre qui le précède
                    continue
                if key == "sections":
                    last_title = child
                top.addChild(child)
            top.setExpanded(expanded.get(key, False))        # tous les groupes fermés par défaut ; état conservé
        self.setUpdatesEnabled(True)


class ReadingDialog(QDialog):
    """Relevé des valeurs SA / R avant intervention : tableau « valeur relevée, variable, commentaires »
    (la première colonne peut être remplie ici) exportable en Excel."""

    def __init__(self, parent, get_texts, get_name):
        super().__init__(parent)
        self._get_texts, self._get_name = get_texts, get_name
        self._rows, self._values = [], {}
        self.setWindowTitle(tr("read.title"))
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(760, 640)
        lay = QVBoxLayout(self)

        bar = QHBoxLayout()
        self.chk_sa = QCheckBox("SA")
        self.chk_r = QCheckBox("R")
        for chk in (self.chk_sa, self.chk_r):
            chk.setChecked(True)
            chk.toggled.connect(lambda _c: self.fill())
            bar.addWidget(chk)
        bar.addStretch(1)
        for text, tip, slot in (
            (tr("graf.refresh"), tr("graf.refresh_tip"), self.refresh),
            (tr("read.copy"), tr("read.copy_tip"), self.copy),
            (tr("read.xlsx"), tr("read.xlsx_tip"), self.export),
        ):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(lambda _c=False, f=slot: f())
            bar.addWidget(b)
        lay.addLayout(bar)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels([tr("read.col_value"), tr("read.col_var"), tr("read.col_comment")])
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(True)
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        for col, w in enumerate((130, 110, 400)):
            self.table.setColumnWidth(col, w)
        self.table.itemChanged.connect(self._edited)
        # Ctrl+C : copie des cellules sélectionnées (Ctrl+A puis Ctrl+C : tout le tableau, avec les titres)
        copy_key = QShortcut(QKeySequence(QKeySequence.StandardKey.Copy), self.table)
        copy_key.setContext(Qt.ShortcutContext.WidgetShortcut)
        copy_key.activated.connect(self.copy_selection)
        lay.addWidget(self.table, 1)
        self.status = QLabel("")
        self.status.setStyleSheet("color: #606060;")
        lay.addWidget(self.status)
        self.refresh()

    def kinds(self):
        return tuple(k for k, c in (("SA", self.chk_sa), ("R", self.chk_r)) if c.isChecked())

    def refresh(self):
        self._texts = self._get_texts()
        self.fill()

    def fill(self):
        self._rows = reading_list(self._texts, self.kinds())
        t = self.table
        t.blockSignals(True)
        t.setRowCount(len(self._rows))
        for i, r in enumerate(self._rows):
            cells = (QTableWidgetItem(self._values.get(r["name"], "")), QTableWidgetItem(r["name"]),
                     QTableWidgetItem(r["comment"]))
            for col, item in enumerate(cells):
                item.setTextAlignment((Qt.AlignmentFlag.AlignLeft if col == 2 else Qt.AlignmentFlag.AlignHCenter)
                                      | Qt.AlignmentFlag.AlignVCenter)
                if col > 0:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                t.setItem(i, col, item)
        t.blockSignals(False)
        self.status.setText(tr("read.count", n=len(self._rows)))

    def _edited(self, item):
        if item.column() == 0 and 0 <= item.row() < len(self._rows):
            self._values[self._rows[item.row()]["name"]] = item.text().strip()

    def _table_rows(self):
        return [[self._values.get(r["name"], ""), r["name"], r["comment"]] for r in self._rows]

    def selection_text(self):
        """Cellules sélectionnées en texte tabulé (lignes et colonnes de la sélection, dans l'ordre du tableau) ;
        tout le tableau sélectionné : avec la ligne de titres, comme le bouton Copier. None si rien de sélectionné."""
        t = self.table
        rows = sorted({ix.row() for ix in t.selectedIndexes() if 0 <= ix.row() < len(self._rows)})
        cols = sorted({ix.column() for ix in t.selectedIndexes()})
        if not rows or not cols:
            return None
        data = self._table_rows()
        lines = []
        if len(rows) == len(self._rows) and len(cols) == t.columnCount():
            lines.append("\t".join([tr("read.col_value"), tr("read.col_var"), tr("read.col_comment")]))
        lines += ["\t".join(data[r][c] for c in cols) for r in rows]
        return "\n".join(lines)

    def copy_selection(self):
        text = self.selection_text()
        if text is None:
            return
        QApplication.clipboard().setText(text)
        self.status.setText(tr("read.copied", n=len({ix.row() for ix in self.table.selectedIndexes()})))

    def copy(self):
        lines = ["\t".join([tr("read.col_value"), tr("read.col_var"), tr("read.col_comment")])]
        lines += ["\t".join(row) for row in self._table_rows()]
        QApplication.clipboard().setText("\n".join(lines))
        self.status.setText(tr("read.copied", n=len(self._rows)))

    def export(self):
        if not self._rows:
            return
        base = os.path.splitext(os.path.basename(self._get_name() or ""))[0]
        stamp = datetime.date.today().strftime("%Y%m%d")
        default = "_".join(x for x in ("Releve", "_".join(self.kinds()), base, stamp) if x) + ".xlsx"
        path, _f = QFileDialog.getSaveFileName(self, tr("read.xlsx"), default, "Excel (*.xlsx)")
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        try:
            write_xlsx(path, tr("read.sheet"),
                       [tr("read.col_value"), tr("read.col_var"), tr("read.col_comment")],
                       self._table_rows(), (18, 14, 70), center=(0, 1),
                       header_text="&L" + (base or "MTC").replace("&", "&&") + "&C" + tr("read.title").replace("&", "&&")
                       + "&R" + datetime.date.today().strftime("%d/%m/%Y"),
                       footer_text="&C" + tr("read.page"))
        except OSError:
            QMessageBox.warning(self, tr("common.warning"), tr("graf.export_error", path=path))
            return
        notify(self, tr("toast.saved", name=os.path.basename(path)), path)


class OperatorMenusDialog(QDialog):
    """Aperçu des menus de l'écran de l'automate, construits à partir des déclarations (titres « /'…' » et textes
    entre apostrophes). Double-clic sur une variable : aller à sa déclaration."""

    def __init__(self, parent, get_texts, goto, get_path):
        super().__init__(parent)
        self._get_texts, self._goto, self._get_path = get_texts, goto, get_path
        self.setWindowTitle(tr("menu.title"))
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(720, 620)
        lay = QVBoxLayout(self)
        self.info = QLabel("")
        self.info.setWordWrap(True)
        self.info.setStyleSheet("color:#606060;")
        lay.addWidget(self.info)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tr("menu.col_entry"), tr("menu.col_text")])
        self.tree.setAlternatingRowColors(True)
        self.tree.itemDoubleClicked.connect(self._activate)
        lay.addWidget(self.tree, 1)
        bar = QHBoxLayout()
        b = QPushButton(tr("graf.refresh"))
        b.clicked.connect(lambda _c=False: self.refresh())
        bar.addWidget(b)
        bar.addStretch(1)
        lay.addLayout(bar)
        self.refresh()

    def refresh(self):
        import mtc_menus
        import mtc_series
        series = mtc_series.series_of(self._get_path() or "") or "86"
        self.info.setText(tr("menu.info_" + ("80" if series == "80" else "86"), model="MTC" + series))
        self.tree.clear()
        bold = QFont()
        bold.setBold(True)
        for main, subs in mtc_menus.operator_menus(self._get_texts(), series):
            top = QTreeWidgetItem([tr(main), ""])
            top.setFont(0, bold)
            self.tree.addTopLevelItem(top)
            if not subs:
                top.addChild(QTreeWidgetItem(["", tr("menu.diag_text")]))
            for sub, entries in subs:
                label = tr(sub) if sub.startswith("menu.") else sub
                it = QTreeWidgetItem([label, tr("menu.count", n=len(entries))])
                top.addChild(it)
                for name, text, tab, line in entries:
                    leaf = QTreeWidgetItem([name, text or "—"])
                    leaf.setData(0, Qt.ItemDataRole.UserRole, (tab, line))
                    if not text:
                        leaf.setForeground(1, GREY)
                        leaf.setToolTip(1, tr("menu.no_text"))
                    it.addChild(leaf)
            top.setExpanded(True)
        self.tree.resizeColumnToContents(0)

    def _activate(self, item, _col=0):
        data = item.data(0, Qt.ItemDataRole.UserRole)
        if data:
            self._goto(*data)
