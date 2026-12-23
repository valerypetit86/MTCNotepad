"""Contrôles du programme, panneau des problèmes, recherche d'occurrences et remplacement."""
from ui_common import *
from ui_widgets import *


import html as _html
from PyQt6.QtCore import QObject, QEvent, QPoint
from PyQt6.QtGui import QFontMetrics, QTextDocument
from PyQt6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem, QLayout
from mtc_tools import occurrence_regex, occurrence_hits

HL_ROLE = Qt.ItemDataRole.UserRole + 1          # ligne de résultat : mettre en gras la valeur cherchée
SEP_ROLE = Qt.ItemDataRole.UserRole + 2         # premier élément d'un résultat : trait de séparation au-dessus
STEP_ROLE = Qt.ItemDataRole.UserRole + 3        # 1.17.2 : titre d'une étape (recherche d'une séquence, « 0T1 (3) »)
STEP_BG = QColor("#E8EDF5")                     # fond du titre d'une étape
GRID_COLOR = QColor("#D6DBE3")                  # lignes des colonnes
SEP_COLOR = QColor("#9AA7BD")                   # trait entre deux résultats


class _HighlightDelegate(QStyledItemDelegate):
    """Colonne Texte des résultats : seule la valeur cherchée est en gras, le reste de la ligne normal."""

    def __init__(self, main):
        super().__init__(main.results_list)
        self.main = main

    def paint(self, painter, option, index):
        self._paint_cell(painter, option, index)
        if index.parent().isValid():               # lignes de résultat : grille des colonnes, trait entre résultats
            painter.save()
            r = option.rect
            painter.setPen(GRID_COLOR)
            painter.drawLine(r.right(), r.top(), r.right(), r.bottom())
            # pas de trait horizontal à l'intérieur d'une équation : seulement entre deux résultats
            if index.data(SEP_ROLE):
                painter.setPen(SEP_COLOR)
                painter.drawLine(r.left(), r.top(), r.right(), r.top())
            painter.restore()

    def _paint_cell(self, painter, option, index):
        regex = getattr(self.main, "_occ_regex", None)
        if index.column() != 2 or regex is None or not index.data(HL_ROLE):
            return super().paint(painter, option, index)
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        text = opt.text
        opt.text = ""
        widget = opt.widget
        style = widget.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, widget)
        rect = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, opt, widget)
        if opt.state & QStyle.StateFlag.State_Selected:
            color = opt.palette.highlightedText().color()
        else:
            fg = index.data(Qt.ItemDataRole.ForegroundRole)
            color = fg.color() if fg is not None else opt.palette.text().color()
        parts, pos = [], 0
        for m in regex.finditer(text):
            if m.end() <= m.start():
                continue
            parts.append(_html.escape(text[pos:m.start()]))
            parts.append("<b>" + _html.escape(m.group(0)) + "</b>")
            pos = m.end()
        parts.append(_html.escape(text[pos:]))
        doc = QTextDocument()
        doc.setDocumentMargin(0)
        doc.setDefaultFont(opt.font)
        doc.setHtml(f"<span style='white-space:pre; color:{color.name()}'>{''.join(parts)}</span>")
        painter.save()
        painter.setClipRect(rect)
        painter.translate(rect.left(), rect.top() + max(0.0, (rect.height() - doc.size().height()) / 2))
        doc.drawContents(painter)
        painter.restore()


class _DockMaximizeFilter(QObject):
    """Fenêtre Recherche flottante : double-clic sur le bandeau du haut = toute la hauteur de l'écran / revenir à la
    taille d'avant (au lieu de l'ancrer dans la fenêtre principale ; pour l'ancrer, la faire glisser sur un bord)."""

    def __init__(self, dock):
        super().__init__(dock)
        self.dock = dock
        self.normal = None

    def toggle(self):
        try:
            self._toggle()
        except RuntimeError:
            pass                                   # fenêtre détruite (fermeture)

    def _toggle(self):
        dock = self.dock
        if self.normal is not None:
            dock.setGeometry(self.normal)
            self.normal = None
            return
        screen = dock.screen() or QApplication.primaryScreen()
        if screen is None:
            return
        self.normal = dock.geometry()
        avail = screen.availableGeometry()
        # toute la hauteur de l'écran, largeur et position horizontale inchangées ; le cadre (bandeau) est en plus
        # de la géométrie : on le retire pour rester dans l'écran
        frame = dock.frameGeometry()
        geo = dock.geometry()
        top = geo.top() - frame.top()
        bottom = frame.bottom() - geo.bottom()
        dock.setGeometry(geo.left(), avail.top() + top, geo.width(), avail.height() - top - bottom)

    def eventFilter(self, obj, event):
        # fermeture de l'application : la fenêtre peut déjà être détruite côté Qt quand un dernier événement arrive
        try:
            if not self.dock.isFloating():
                self.normal = None
                return False
        except RuntimeError:
            return False
        t = event.type()
        if t == QEvent.Type.NonClientAreaMouseButtonDblClick or (
                t == QEvent.Type.MouseButtonDblClick and event.position().y() < 28):
            self.toggle()
            return True
        return False


class _ResultsTipFilter(QObject):
    """Infobulle de la liste des résultats de recherche : déclaration de la variable sous la souris."""

    def __init__(self, main):
        super().__init__(main)
        self.main = main

    def eventFilter(self, obj, event):
        if event.type() != QEvent.Type.ToolTip:
            return False
        try:
            html = self.main.results_word_tip(event.pos())
        except Exception:
            html = ""
        if not html:
            return False                       # infobulle ordinaire de la ligne
        QToolTip.showText(event.globalPos(), html, obj)
        return True


class _FlowLayout(QLayout):
    """Disposition « en ligne » : les cases à cocher se mettent sur une même ligne quand la place le permet."""

    def __init__(self, parent=None, spacing=10):
        super().__init__(parent)
        self._items = []
        self.setSpacing(spacing)
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._layout(QRect(0, 0, width, 0), True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._layout(rect, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for it in self._items:
            size = size.expandedTo(it.minimumSize())
        return size

    def _layout(self, rect, test):
        x, y, line_h = rect.x(), rect.y(), 0
        sp = self.spacing()
        for it in self._items:
            w = it.sizeHint()
            if x + w.width() > rect.right() + 1 and line_h > 0:
                x, y, line_h = rect.x(), y + line_h + 4, 0
            if not test:
                it.setGeometry(QRect(QPoint(x, y), w))
            x += w.width() + sp
            line_h = max(line_h, w.height())
        return y + line_h - rect.y()


SEARCH_HISTORY_MAX = 20                       # recherches gardées dans la liste déroulante (session)


class CheckMixin:
    # ------------------------------------------------------------------
    # Recherche d'occurrences
    # ------------------------------------------------------------------
    def create_occurrences_dock(self):
        """Crée le panneau latéral ancrable pour la recherche d'occurrences de variables."""
        self.occurrences_dock = QDockWidget(tr("dock.occurrences"), self)
        self.occurrences_dock.setAllowedAreas(Qt.DockWidgetArea.RightDockWidgetArea | Qt.DockWidgetArea.LeftDockWidgetArea)
        
        dock_widget = QWidget()
        dock_layout = QVBoxLayout(dock_widget)
        dock_layout.setContentsMargins(5, 5, 5, 5)
        
        search_layout = QHBoxLayout()
        # 1.17.2 : liste déroulante des recherches de la session (SEARCH_HISTORY_MAX, la plus récente en haut) ;
        # search_input reste le champ de saisie (QLineEdit de la liste)
        self.search_box = QComboBox()
        self.search_box.setEditable(True)
        self.search_box.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)   # historique tenu par la recherche
        self.search_box.setMaxVisibleItems(SEARCH_HISTORY_MAX)
        self.search_box.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.search_input = self.search_box.lineEdit()
        self.search_input.setPlaceholderText(tr("search.placeholder"))
        # 1.17.3 : le champ n'accepte que des majuscules (saisie, texte sélectionné repris, historique)
        self.search_input.textChanged.connect(self._search_text_upper)
        # Entrée et le choix dans la liste peuvent envoyer plusieurs signaux : une seule recherche
        self._search_pending = False
        self.search_input.returnPressed.connect(self.request_occurrence_search)
        self.search_box.activated.connect(lambda _i: self.request_occurrence_search())
        
        btn_search = QPushButton(tr("search.button"))
        btn_search.clicked.connect(self.perform_occurrence_search)
        
        search_layout.addWidget(self.search_box, 1)
        search_layout.addWidget(btn_search)
        dock_layout.addLayout(search_layout)

        # cases à cocher : sur une même ligne si la largeur du panneau le permet
        self.chk_case = QCheckBox(tr("search.case"))
        self.chk_case.setChecked(False)
        self.chk_word = QCheckBox(tr("search.word"))
        self.chk_word.setChecked(True)
        self.chk_code_only = QCheckBox(tr("search.code_only"))
        self.chk_equations = QCheckBox(tr("search.equations"))
        self.chk_equations.setToolTip(tr("search.equations_tip"))
        self.chk_equations.setChecked(True)
        self.chk_equations.toggled.connect(lambda _c: self.search_input.text().strip() and self.perform_occurrence_search())
        # bouton Imprimer : à la suite des cases à cocher
        self.btn_print_results = QPushButton(tr("search.print"))
        self.btn_print_results.setToolTip(tr("search.print_tip"))
        self.btn_print_results.clicked.connect(lambda *_: self.print_search_results())
        options_box = QWidget()
        options_flow = _FlowLayout(options_box)
        for w in (self.chk_case, self.chk_word, self.chk_code_only, self.chk_equations):
            options_flow.addWidget(w)
        dock_layout.addWidget(options_box)

        kind_layout = QHBoxLayout()
        kind_layout.addWidget(QLabel(tr("search.kind")))
        self.cmb_kind = QComboBox()
        self.cmb_kind.addItem(tr("kind.all"), "")
        for k in ("decl", "read", "write", "expr", "comment"):
            self.cmb_kind.addItem(tr("kind." + k), k)
        self.cmb_kind.currentIndexChanged.connect(lambda _i: self.search_input.text().strip() and self.perform_occurrence_search())
        kind_layout.addWidget(self.cmb_kind, 1)
        kind_layout.addWidget(self.btn_print_results)          # Imprimer : à droite
        dock_layout.addLayout(kind_layout)

        self.lbl_results = QLabel("")
        self.lbl_results.setWordWrap(True)
        dock_layout.addWidget(self.lbl_results)
        
        # résultats rangés par onglet (Historique, Déclarations, Programme) et en colonnes
        self.results_list = QTreeWidget()
        self.results_list.setColumnCount(3)
        self.results_list.setHeaderLabels([tr("search.col_line"), tr("search.col_kind"), tr("search.col_text")])
        self.results_list.headerItem().setToolTip(1, tr("search.kind_legend"))
        # pas de bande à gauche : ni flèches ni retrait (double-clic sur un onglet : replier / déplier)
        self.results_list.setRootIsDecorated(False)
        self.results_list.setIndentation(0)
        for col in (0, 1):
            self.results_list.headerItem().setTextAlignment(col, Qt.AlignmentFlag.AlignCenter)
        self.results_list.setUniformRowHeights(False)      # espaces réduits entre résultats
        self.results_list.setAlternatingRowColors(True)
        self.results_list.itemDoubleClicked.connect(self.jump_to_occurrence)
        self.results_list.itemActivated.connect(self.jump_to_occurrence)
        # infobulle : déclaration de la variable sous la souris
        self._occ_regex = None
        self.results_list.setItemDelegate(_HighlightDelegate(self))
        self._results_tip_filter = _ResultsTipFilter(self)
        self.results_list.viewport().installEventFilter(self._results_tip_filter)
        dock_layout.addWidget(self.results_list)
        
        self.occurrences_dock.setWidget(dock_widget)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.occurrences_dock)
        self.occurrences_dock.setFloating(True)          # flottante par défaut
        # double-clic sur le bandeau : agrandir / revenir (au lieu d'ancrer)
        self._occ_max_filter = _DockMaximizeFilter(self.occurrences_dock)
        self.occurrences_dock.installEventFilter(self._occ_max_filter)
        from PyQt6.QtGui import QGuiApplication
        app = QGuiApplication.instance()
        app.screenRemoved.connect(lambda *_: QTimer.singleShot(500, self.on_screens_changed))
        app.screenAdded.connect(lambda *_: QTimer.singleShot(500, self.on_screens_changed))
        self.occurrences_dock.hide()
        self._occ_placed = False

    def show_occurrences_dock(self):
        """Affiche la recherche ; à la première ouverture, fenêtre flottante placée à droite de la fenêtre principale."""
        dock = self.occurrences_dock
        if self._occ_placed:
            self.ensure_dock_on_screen(dock)             # écran débranché depuis : on la ramène
        if dock.isFloating() and not self._occ_placed:
            g = self.frameGeometry()
            w = max(420, min(620, g.width() // 3))
            h = max(360, int(g.height() * 0.7))
            dock.resize(w, h)
            dock.move(g.right() - w - 30, g.top() + 110)
        self._occ_placed = True
        dock.show()
        dock.raise_()
        dock.activateWindow()

    # ------------------------------------------------------------------
    # Vérification du code (parenthèses, doublons, variables non déclarées, R255)
    # ------------------------------------------------------------------
    def create_problems_dock(self):
        self.problems_dock = QDockWidget(tr("dock.problems"), self)
        self.problems_dock.setAllowedAreas(
            Qt.DockWidgetArea.BottomDockWidgetArea | Qt.DockWidgetArea.LeftDockWidgetArea
            | Qt.DockWidgetArea.RightDockWidgetArea)
        self.problems_list = QListWidget()
        self.problems_list.itemDoubleClicked.connect(self.jump_to_problem)
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(4, 4, 4, 4)
        row = QHBoxLayout()
        self.btn_recheck = QPushButton(self.action_recheck.icon(), " " + tr("act.recheck"))
        self.btn_recheck.setToolTip(tr("tip.recheck"))
        self.btn_recheck.clicked.connect(self.refresh_check)
        row.addWidget(self.btn_recheck)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addWidget(self.problems_list)
        self.problems_dock.setWidget(container)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.problems_dock)
        self.problems_dock.hide()
        self.update_problems_ui()

    def exclusion_words(self):
        return [w for w in re.split(r"[,;\s]+", self.check_exclusions) if w]

    def schedule_check(self):
        if self.check_enabled:
            self.check_timer.start()

    def clear_check_marks(self):
        for editor in self.editors_top:
            size = editor.SendScintilla(QsciScintilla.SCI_GETLENGTH)
            for ind in (IND_WARNING, IND_ERROR, IND_INFO):
                editor.SendScintilla(QsciScintilla.SCI_SETINDICATORCURRENT, ind)
                editor.SendScintilla(QsciScintilla.SCI_INDICATORCLEARRANGE, 0, size)

    def gme_check_args(self, texts):
        """1.17.0 : programme de GME (dossier GME…, ou « GME » dans l'en-tête) : séparateurs commentés, fichier
        $include lu dans le dossier du programme (relu seulement s'il a changé), fichier de déclarations seul."""
        import mtc_gme
        path = self.current_file_path
        if not mtc_gme.is_gme(path, texts[0] if texts else ""):
            return {}
        names = mtc_gme.includes(texts)
        key = [path]
        for name in names:
            found = mtc_gme.find_include(path, name)
            try:
                key.append((name, found, os.path.getmtime(found) if found else None))
            except OSError:
                key.append((name, found, None))
        cache = getattr(self, "_gme_include_cache", None)
        if cache is None or cache[0] != key:
            self._gme_include_cache = (key, mtc_gme.read_includes(path, texts))
        return {"gme": True, "include_texts": self._gme_include_cache[1],
                "decl_only": mtc_gme.is_declaration_file(path, "".join(texts))}

    def run_check(self):
        """Analyse le code en cours, souligne les anomalies et met à jour la liste."""
        self.check_timer.stop()
        if len(self.editors_top) < 3:
            return
        self.clear_check_marks()
        if not self.check_enabled:
            self.problems = []
            self.update_problems_ui()
            return

        texts = [ed.text() for ed in self.editors_top]
        gme_args = self.gme_check_args(texts)
        self.problems = check_mtc(texts, self.exclusion_words(), RE_REV_FORMAT, self.check_unused, **gme_args)
        # 1.14.0 : écritures et capacités propres à la série (dossier mtc80 / mtc86 / mtc90)
        try:
            import mtc_series
            self.problems += mtc_series.check_series(texts, mtc_series.series_of(self.current_file_path))
        except Exception:
            pass
        if self.check_unused and hasattr(self, "gem_used_names"):
            # variable affichée, saisie ou commandée par un écran GEM / une routine PL/M du dossier : utilisée
            try:
                gem = self.gem_used_names()
            except Exception:
                gem = set()
            if gem:
                self.problems = [p for p in self.problems if not (
                    p["key"] in ("chk.unused", "chk.unused_commented")
                    and (str(p["args"].get("name", "")).split() or [""])[0].upper() in gem)]
        try:                                   # contrôles de logique : avertissements, toujours actifs
            try:
                gem_names = self.gem_used_names() if hasattr(self, "gem_used_names") else set()
            except Exception:
                gem_names = set()
            self.problems += logic_problems(texts, self.exclusion_words(), gem_names)
        except Exception:
            pass
        if self.check_unused:                  # contrôles de flux : information seulement
            try:
                try:
                    gem_read = self.gem_used_names() if hasattr(self, "gem_used_names") else set()
                except Exception:
                    gem_read = set()
                # un flag lu (affiché, testé) par un écran GEM ou une routine PL/M est lu : pas « jamais lu »
                self.problems += [p for p in flow_problems(texts, self.exclusion_words())
                                  if not (p["key"] in ("chk.flag_never_read", "chk.flag_only_reset",
                                                       "chk.flag_never_written")
                                          and str(p["args"].get("name", "")).upper() in gem_read)]
                rank = {"error": 0, "warning": 1, "info": 2}
                self.problems.sort(key=lambda p: (rank[p["sev"]], p["tab"], p["line"], p["col"]))
            except Exception:
                pass
        if not gme_args:                       # GME : pas de menu de l'exec MTC86
            try:                               # groupes /' du menu de l'exec (titres, fermeture, place)
                import exec_menu
                groups, outside, marks = exec_menu.analyse_cached(texts)
                self.problems += exec_menu.problem_list(groups, outside, marks)
                rank = {"error": 0, "warning": 1, "info": 2}
                self.problems.sort(key=lambda p: (rank[p["sev"]], p["tab"], p["line"], p["col"]))
            except Exception:
                pass
        dlg = getattr(self, "_grafcet_dlg", None)
        if dlg is not None and dlg.isVisible():
            dlg.refresh()                      # le grafcet suit le programme (zoom et position conservés)
        self.refresh_outline()

        for p in self.problems:
            ind = {"error": IND_ERROR, "warning": IND_WARNING}.get(p["sev"], IND_INFO)
            editor = self.editors_top[p["tab"]]
            for line, col, length in p["ranges"]:
                if length > 0:
                    editor.fillIndicatorRange(line, col, line, col + length, ind)
        self.update_problems_ui()

    def update_problems_ui(self):
        """Liste du panneau + compteur de la barre d'état."""
        for widget in (getattr(self, "action_recheck", None), getattr(self, "btn_recheck", None)):
            if widget is not None:
                widget.setEnabled(self.check_enabled)
        if hasattr(self, "problems_list"):
            self.problems_list.clear()
            for p in self.problems:
                icon, color = {"error": ("✖", COLOR_ERROR), "warning": ("⚠", "#8A6100")}.get(
                    p["sev"], ("ℹ", COLOR_INFO))
                text = tr("chk.item", icon=icon, tab=tab_names()[p["tab"]],
                          line=p["line"] + 1, msg=tr(p["key"], **p["args"]))
                item = QListWidgetItem(text)
                item.setForeground(QBrush(QColor(color)))
                item.setData(Qt.ItemDataRole.UserRole, (p["tab"], p["line"], p["col"], p["length"]))
                self.problems_list.addItem(item)

        if not hasattr(self, "btn_problems"):
            return
        errors = sum(1 for p in self.problems if p["sev"] == "error")
        warnings = sum(1 for p in self.problems if p["sev"] == "warning")
        infos = len(self.problems) - errors - warnings
        if not self.check_enabled:
            self.btn_problems.setText(tr("chk.disabled"))
            self.btn_problems.setToolTip("")
            color = "#808080"
        elif not self.problems:
            self.btn_problems.setText(tr("chk.status_ok"))
            self.btn_problems.setToolTip("")
            color = "#155724"
        else:
            text = f"✖ {errors}   ⚠ {warnings}" if (errors or warnings) else tr("chk.status_ok")
            if infos:
                text += f"   ℹ {infos}"
            self.btn_problems.setText(text)
            self.btn_problems.setToolTip(tr("chk.tip", errors=errors, warnings=warnings, infos=infos))
            color = COLOR_ERROR if errors else ("#8A6100" if warnings else "#155724")
        self.btn_problems.setStyleSheet(
            f"QPushButton {{ border: none; padding: 2px 6px; font-weight: bold; color: {color}; }}")

    def refresh_check(self):
        """Bouton / F5 : relance immédiatement la vérification du code."""
        self.run_check()
        if self.check_enabled:
            self.status_bar.showMessage(tr("chk.refreshed", count=sum(1 for p in self.problems if p["sev"] != "info")), 5000)

    def show_problems_panel(self):
        self.problems_dock.show()
        self.problems_dock.raise_()

    def jump_to_problem(self, item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if not data:
            return
        tab, line, col, length = data
        self.tabs.setCurrentIndex(tab)
        editor = self.editors_top[tab]
        if length:
            editor.setSelection(line, col, line, col + length)
        else:
            editor.setCursorPosition(line, col)
        editor.ensureLineVisible(line)
        editor.setFocus()

    def show_replace(self):
        """Édition > Rechercher / Remplacer (Ctrl+H) : fenêtre non modale."""
        try:
            dlg = getattr(self, "_replace_dlg", None)
            if dlg is None:
                dlg = ReplaceDialog(self)
                self._replace_dlg = dlg
            editor = self.get_active_editor()
            word = editor.selectedText() if editor is not None and editor.hasSelectedText() else ""
            dlg.open_with(word)
        except Exception:
            import traceback
            self._replace_dlg = None
            QMessageBox.critical(self, tr("act.replace"), traceback.format_exc())

    def show_search_panel(self):
        """Ctrl+F : affiche le panneau ; sur une sélection ou une variable sous le curseur, la recherche est lancée
        tout de suite, sinon le curseur est placé dans le champ."""
        found = ""
        for editor in self.all_editors():
            if not editor.hasFocus():
                continue
            if editor.hasSelectedText():
                text = editor.selectedText().strip()
                if text and "\n" not in text and "\r" not in text:
                    found = text
            else:
                line, col = editor.getCursorPosition()
                s = editor.text(line)
                for m in re.finditer(r"[A-Za-z0-9_$]+(?::\d+)?", s):
                    if m.start() <= col <= m.end() and any(c.isalpha() for c in m.group()):
                        found = m.group()
                        break
            break
        self.show_occurrences_dock()
        if found:
            self.search_input.setText(found)
            self.perform_occurrence_search()
            self.search_input.setFocus()
            self.search_input.selectAll()
            return
        self.search_input.setFocus()
        self.search_input.selectAll()

    def reset_search(self):
        """Vide la recherche (champ, résultats, surlignage) : fermeture du projet ou ouverture d'un autre."""
        try:
            self.search_input.clear()
            self.results_list.clear()
            self.lbl_results.setText("")
            self._occ_regex = None
        except Exception:
            pass

    def _search_text_upper(self, text):
        """Passe en majuscules le texte du champ de recherche, sans déplacer le curseur."""
        upper = text.upper()
        if upper == text:
            return
        pos = self.search_input.cursorPosition()
        blocked = self.search_input.blockSignals(True)
        try:
            self.search_input.setText(upper)
            self.search_input.setCursorPosition(min(pos, len(upper)))
        finally:
            self.search_input.blockSignals(blocked)

    def request_occurrence_search(self):
        """Entrée dans le champ ou choix dans l'historique : lance une seule recherche (signaux regroupés)."""
        if self._search_pending:
            return
        self._search_pending = True

        def run():
            self._search_pending = False
            self.perform_occurrence_search()
        QTimer.singleShot(0, run)

    def remember_search(self, query):
        """Ajoute la recherche en tête de l'historique de la session (sans doublon, SEARCH_HISTORY_MAX au plus)."""
        box = getattr(self, "search_box", None)
        if box is None or not query:
            return
        blocked = box.blockSignals(True)
        try:
            i = box.findText(query, Qt.MatchFlag.MatchExactly | Qt.MatchFlag.MatchCaseSensitive)
            if i >= 0:
                box.removeItem(i)
            box.insertItem(0, query)
            while box.count() > SEARCH_HISTORY_MAX:
                box.removeItem(box.count() - 1)
            box.setCurrentIndex(0)
            self.search_input.setText(query)
        finally:
            box.blockSignals(blocked)

    def perform_occurrence_search(self):
        query = self.search_input.text().strip()
        if not query:
            active_ed = self.get_active_editor()
            if active_ed and active_ed.hasSelectedText():
                query = active_ed.selectedText().strip()
                self.search_input.setText(query)
            
        if not query:
            QMessageBox.warning(self, tr("search.title"), tr("search.empty"))
            return
        self.remember_search(query)

        regex, by_step = occurrence_regex(query, self.chk_word.isChecked(), self.chk_case.isChecked())
        self._occ_regex = regex

        self.results_list.clear()
        usage = Usage(self.program_texts())
        wanted = self.cmb_kind.currentData() or ""
        totals = {k: 0 for k in KIND_COLORS}
        count = 0
        bold = QFont()
        bold.setBold(True)

        from mtc_tools import equations, PROGRAM_TAB, spaced_line
        by_equation = self.chk_equations.isChecked()
        self.results_list.setAlternatingRowColors(not by_equation)     # le fond distingue les équations
        mono = QFont(getattr(self, "font_family", "") or DEFAULT_FONT_FAMILY)   # police de l'éditeur : retraits alignés
        mono.setStyleHint(QFont.StyleHint.Monospace)
        grey = QBrush(QColor("#808080"))

        def add_gap(group, n_entries):
            """Trait entre deux résultats : posé au-dessus du premier élément du résultat suivant."""
            return

        def mark_sep(item, n_entries):
            if n_entries:
                for col in (0, 1, 2):
                    item.setData(col, SEP_ROLE, True)

        def occurrence_item(n, text, kind, data):
            item = QTreeWidgetItem([str(n + 1), tr("kind.short_" + kind) if kind else "", text])
            item.setTextAlignment(0, Qt.AlignmentFlag.AlignCenter)
            item.setTextAlignment(1, Qt.AlignmentFlag.AlignCenter)
            if kind:
                item.setData(2, HL_ROLE, True)               # seule la valeur cherchée en gras
                item.setToolTip(1, tr("kind." + kind))
                for col in (1, 2):
                    item.setForeground(col, QBrush(QColor(KIND_COLORS[kind])))
            item.setData(0, Qt.ItemDataRole.UserRole, data)
            item.setToolTip(2, text)
            return item

        for tab_index, editor in enumerate(self.editors_top):
            lines = usage.lines[tab_index]
            eqs = equations(lines) if (by_equation and tab_index == PROGRAM_TAB) else {}
            group = None
            shown_eq = {}                     # id(équation) -> {ligne: élément}
            n_entries = 0
            step_head, step_count, last_step, just_headed = None, 0, object(), False
            for _step, line_idx, match in occurrence_hits(lines, regex, by_step):
                line_text = lines[line_idx]
                is_comment = line_text.lstrip().startswith("/")
                if is_comment and self.chk_code_only.isChecked():
                    continue
                kind = usage.kind_at(tab_index, line_idx, match.start())
                totals[kind] += 1
                if wanted and kind != wanted:
                    continue
                if group is None:
                    group = QTreeWidgetItem([tab_names()[tab_index], "", ""])
                    group.setFont(0, bold)
                    self.results_list.addTopLevelItem(group)
                    group.setFirstColumnSpanned(True)     # nom de l'onglet sur toute la largeur : jamais coupé
                if by_step and _step != last_step:     # séquence : titre de l'étape au-dessus de ses lignes
                    if step_head is not None:
                        step_head.setText(0, f"{step_head.data(0, STEP_ROLE)} ({step_count})")
                    last_step, step_count = _step, 0
                    label = query.upper() + ("" if _step < 0 else str(_step))
                    step_head = QTreeWidgetItem([label, "", ""])
                    step_head.setData(0, STEP_ROLE, label)
                    step_head.setFlags(Qt.ItemFlag.ItemIsEnabled)
                    step_head.setFont(0, bold)
                    for col in (0, 1, 2):
                        step_head.setBackground(col, QBrush(STEP_BG))
                        step_head.setData(col, SEP_ROLE, True)
                    group.addChild(step_head)
                    step_head.setFirstColumnSpanned(True)
                    just_headed = True                 # pas de trait de plus sous le titre
                data = (tab_index, line_idx, match.start(), match.end() - match.start())
                count += 1
                step_count += 1
                eq = eqs.get(line_idx) if not is_comment else None
                if tab_index == PROGRAM_TAB and (eq is None or (_step, id(eq)) not in shown_eq):
                    add_gap(group, n_entries)            # Historique / Déclarations : lignes serrées
                if eq is None:
                    shown = spaced_line(line_text) if tab_index == PROGRAM_TAB else line_text
                    item = occurrence_item(line_idx, shown.strip().expandtabs(8), kind, data)
                    mark_sep(item, n_entries and not just_headed)
                    just_headed = False
                    group.addChild(item)
                    n_entries += 1
                    continue
                # équation complète, écrite sur plusieurs lignes comme dans le programme, fond uniforme par équation
                eq_key = (_step, id(eq))              # séquence : une équation peut revenir sous chaque étape
                entry = shown_eq.get(eq_key)
                if entry is None:
                    pal = self.results_list.palette()      # mêmes blanc / gris que les lignes alternées habituelles
                    role = QPalette.ColorRole.AlternateBase if len(shown_eq) % 2 else QPalette.ColorRole.Base
                    shade = QBrush(pal.color(role))
                    children = {}
                    for i_n, n in enumerate(eq["lines"]):
                        # double-clic sur une ligne sans la variable : va à l'occurrence de l'équation
                        child = occurrence_item(n, spaced_line(lines[n]).rstrip().expandtabs(8), "", data)
                        child.setForeground(2, grey)
                        child.setForeground(0, grey)
                        child.setToolTip(2, eq["summary"])
                        child.setFont(2, mono)
                        for col in (0, 1, 2):
                            child.setBackground(col, shade)
                        if i_n == 0:
                            mark_sep(child, n_entries and not just_headed)
                        group.addChild(child)
                        children[n] = child
                    just_headed = False
                    entry = shown_eq[eq_key] = children
                    n_entries += 1
                child = entry.get(line_idx)
                if child is not None:
                    child.setText(1, tr("kind.short_" + kind))
                    child.setToolTip(1, tr("kind." + kind))
                    child.setData(0, Qt.ItemDataRole.UserRole, data)
                    child.setData(2, HL_ROLE, True)          # seule la valeur cherchée en gras
                    for col in (0, 1, 2):
                        child.setForeground(col, QBrush(QColor(KIND_COLORS[kind])))
            if step_head is not None:
                step_head.setText(0, f"{step_head.data(0, STEP_ROLE)} ({step_count})")
            if group is not None:
                group.setText(0, f"{tab_names()[tab_index]} ({n_entries})")
                group.setExpanded(True)
        for col in (0, 1):
            self.results_list.resizeColumnToContents(col)

        self.lbl_results.setText(tr("search.count", count=count) + "  –  " + tr("search.breakdown", **totals))
        if sum(totals.values()) == 0:
            QMessageBox.information(self, tr("search.title"), tr("search.none", query=query))

    def print_search_results(self):
        """Imprime les résultats de la recherche tels qu'affichés (onglets, équations, usages)."""
        from PyQt6.QtPrintSupport import QPrintDialog, QPrinter
        tree = self.results_list
        if tree.topLevelItemCount() == 0:
            QMessageBox.information(self, tr("search.title"), tr("search.print_empty"))
            return
        esc = _html.escape
        regex = getattr(self, "_occ_regex", None)
        font = esc(getattr(self, "font_family", "") or DEFAULT_FONT_FAMILY)
        name = os.path.basename(self.current_file_path or "")
        rows = []
        for i in range(tree.topLevelItemCount()):
            g = tree.topLevelItem(i)
            rows.append(f"<tr><td colspan='3' style='background:#DDDDDD; font-weight:bold; padding:3px'>{esc(g.text(0))}</td></tr>")
            for j in range(g.childCount()):
                it = g.child(j)
                if it.data(0, STEP_ROLE):            # titre d'une étape (recherche d'une séquence)
                    rows.append(f"<tr><td colspan='3' style='background:{STEP_BG.name()}; font-weight:bold; "
                                f"padding:2px'>{esc(it.text(0))}</td></tr>")
                    continue
                if it.flags() == Qt.ItemFlag.NoItemFlags:
                    rows.append("<tr><td colspan='3' style='font-size:3pt'>&nbsp;</td></tr>")
                    continue
                text = it.text(2)
                if regex is not None and it.data(2, HL_ROLE):
                    parts, pos = [], 0
                    for m in regex.finditer(text):
                        if m.end() > m.start():
                            parts += [esc(text[pos:m.start()]), "<b>" + esc(m.group(0)) + "</b>"]
                            pos = m.end()
                    parts.append(esc(text[pos:]))
                    body = "".join(parts)
                else:
                    body = esc(text)
                bg = it.background(2).color().name() if it.background(2).style() != Qt.BrushStyle.NoBrush else "#FFFFFF"
                fg = it.foreground(2).color().name() if it.foreground(2).style() != Qt.BrushStyle.NoBrush else "#000000"
                rows.append(f"<tr style='background:{bg}'><td align='right' style='color:#777777; padding-right:6px'>"
                            f"{esc(it.text(0))}</td><td align='center'>{esc(it.text(1))}</td>"
                            f"<td style='font-family:{font}; white-space:pre; color:{fg}'>{body}</td></tr>")
        doc_html = (f"<h3>{esc(tr('search.print_title', query=self.search_input.text().strip(), name=name))}</h3>"
                    f"<p>{esc(self.lbl_results.text())}</p>"
                    "<table cellspacing='0' cellpadding='1' width='100%' style='font-size:8pt'>"
                    + "".join(rows) + "</table>")
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dlg = QPrintDialog(printer, self)
        dlg.setWindowTitle(tr("search.print"))
        if dlg.exec() != QPrintDialog.DialogCode.Accepted:
            return
        doc = QTextDocument()
        doc.setHtml(doc_html)
        doc.print(printer)

    def ensure_dock_on_screen(self, dock):
        """Fenêtre flottante hors de tout écran (écran débranché) : la ramène au-dessus de la fenêtre principale."""
        if not dock.isFloating():
            return False
        from PyQt6.QtGui import QGuiApplication
        g = dock.frameGeometry()
        for scr in QGuiApplication.screens():
            inter = scr.availableGeometry().intersected(g)
            if inter.width() >= 80 and inter.height() >= 40:
                return False
        main = self.frameGeometry()
        scr = self.screen() or QGuiApplication.primaryScreen()
        area = scr.availableGeometry() if scr else main
        w, h = min(dock.width(), area.width() - 40), min(dock.height(), area.height() - 40)
        dock.resize(max(300, w), max(240, h))
        x = min(max(area.left() + 20, main.right() - dock.width() - 30), area.right() - dock.width() - 20)
        y = min(max(area.top() + 20, main.top() + 110), area.bottom() - dock.height() - 20)
        dock.move(x, y)
        return True

    def on_screens_changed(self, *_):
        """Écran ajouté ou retiré (station d'accueil) : aucune fenêtre flottante ne doit rester hors écran."""
        for dock in self.findChildren(QDockWidget):
            try:
                self.ensure_dock_on_screen(dock)
            except RuntimeError:
                pass
        if not any(s.availableGeometry().intersects(self.frameGeometry())
                   for s in __import__("PyQt6.QtGui", fromlist=["QGuiApplication"]).QGuiApplication.screens()):
            self.move(40, 40)

    def results_word_tip(self, pos):
        """HTML de l'infobulle pour le mot de la colonne Texte sous `pos` (coordonnées du viewport), ou ""."""
        tree = self.results_list
        item = tree.itemAt(pos)
        if item is None or item.parent() is None:
            return ""
        header = tree.header()
        if header.logicalIndexAt(pos.x()) != 2:
            return ""
        text = item.text(2)
        font = item.font(2).resolve(tree.font())
        fm = QFontMetrics(font)
        margin = tree.style().pixelMetric(QStyle.PixelMetric.PM_FocusFrameHMargin, None, tree) + 1
        x = pos.x() - header.sectionViewportPosition(2) - margin
        if x < 0:
            return ""
        index = None
        for i in range(len(text)):
            if fm.horizontalAdvance(text[:i + 1]) > x:
                index = i
                break
        if index is None:
            return ""
        word = ""
        for m in RE_WORD.finditer(text):
            if m.start() <= index < m.end():
                word = m.group(0)
                break
        return self.variable_tip_html(word) if word and len(word) > 1 else ""

    def variable_tip_html(self, word):
        """Infobulle d'une variable (même contenu que dans l'éditeur, sans « aller à la déclaration »), ou ""."""
        step = parse_step(word)
        if step:
            seq_name = f"{step[0]}T"
            desc = self.find_variable_declaration(seq_name) or ""
            text = (f"<div style='white-space:pre'><b>{no_wrap_html(f'{step[0]}T{step[1]}')}</b>"
                    f"&nbsp;{no_wrap_html(tr('tip.step_is', n=step[1], seq=seq_name))}")
            if desc:
                text += f"<br>{no_wrap_html(seq_name)}&nbsp;:&nbsp;{no_wrap_html(desc)}"
            return text + "</div>"
        info = self.find_variable_declaration(word)
        if not info:
            return ""
        cited = ""
        for cname, cinfo in self.find_cited_variables(word):
            detail = f"<b>{no_wrap_html(cname)}</b>"
            parts = [x for x in (cinfo["addr"], "[" + ",".join(cinfo["restr"]) + "]" if cinfo["restr"] else "") if x]
            if parts:
                detail += f"&nbsp;({no_wrap_html(' '.join(parts))})"
            if cinfo["comment"]:
                detail += f"&nbsp;:&nbsp;{no_wrap_html(cinfo['comment'])}"
            cited += f"<br>&nbsp;&nbsp;&#8627;&nbsp;{detail}"
        if hasattr(self, "gem_usage_text"):
            gem = self.gem_usage_text(word)
            if gem:
                cited += "<br>" + gem
        return (f"<div style='white-space:pre'><b>{no_wrap_html(word)}</b>&nbsp;:&nbsp;{no_wrap_html(info)}"
                f"{cited}</div>")

    def jump_to_occurrence(self, item, _col=0):
        data = item.data(0, Qt.ItemDataRole.UserRole) if isinstance(item, QTreeWidgetItem) \
            else item.data(Qt.ItemDataRole.UserRole)
        if data:
            tab_index, line_idx, col, length = data
            self.tabs.setCurrentIndex(tab_index)
            editor = self.pane_editor(tab_index)
            editor.setSelection(line_idx, col, line_idx, col + length)
            editor.ensureLineVisible(line_idx)
            editor.setFocus()
