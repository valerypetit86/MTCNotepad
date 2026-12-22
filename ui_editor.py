"""Éditeur : création, thème, police, saisie semi-automatique, signets, menu contextuel."""
from ui_common import *
from ui_widgets import *


class EditorMixin:
    def all_editors(self):
        return self.editors_top + self.editors_bottom + self.original_editors

    def make_editor_container(self, editor, mark_color):
        """Place un éditeur et sa minimap côte à côte."""
        container = QWidget()
        lay = QHBoxLayout(container)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        minimap = MiniMap(editor, mark_color)
        editor.minimap = minimap
        lay.addWidget(editor)
        # colonne de droite : flèches « occurrence précédente / suivante » de la variable sélectionnée, puis minimap
        side = QVBoxLayout()
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(0)
        arrows = QWidget()
        alay = QHBoxLayout(arrows)
        alay.setContentsMargins(0, 0, 0, 0)
        alay.setSpacing(0)
        editor.occ_buttons = []
        for sym, step, key in (("▲", -1, "occ.prev"), ("▼", 1, "occ.next")):
            btn = QToolButton()
            btn.setText(sym)
            btn.setAutoRaise(True)
            btn.setToolTip(tr(key))
            btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            btn.setFixedHeight(18)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn.clicked.connect(lambda _c=False, ed=editor, st=step: self.goto_selected_occurrence(ed, st))
            alay.addWidget(btn)
            editor.occ_buttons.append(btn)
        arrows.setFixedWidth(max(MINIMAP_WIDTH, 36))
        arrows.setVisible(False)
        editor.occ_arrows = arrows
        side.addWidget(arrows)
        side.addWidget(minimap, 1)
        lay.addLayout(side)
        editor.selectionChanged.connect(lambda ed=editor: self.update_occurrence_arrows(ed))
        self.apply_editor_theme(editor)
        return container

    # --- variable sélectionnée : flèches au-dessus de la minimap -------------------------------------------
    @staticmethod
    def _selected_variable(editor):
        """Nom de variable sélectionné (un seul mot, avec au moins une lettre), sinon None."""
        if not editor.hasSelectedText():
            return None
        l1, c1, l2, c2 = editor.getSelection()
        if l1 != l2:
            return None
        word = editor.selectedText()
        if not re.fullmatch(r"[A-Za-z0-9_$]+(?::\d+)?", word or "") or not re.search(r"[A-Za-z]", word):
            return None
        return word

    @staticmethod
    def _occurrence_spans(editor, word):
        """[(ligne, colonne de début, colonne de fin)] de chaque occurrence du mot entier (SA1 ≠ SA1:0 ≠ SA11)."""
        rx = re.compile(r"(?<![A-Za-z0-9_$:])" + re.escape(word) + r"(?![A-Za-z0-9_$])(?!:\d)", re.IGNORECASE)
        out = []
        for n, line in enumerate(editor.text().split("\n")):
            for m in rx.finditer(line):
                out.append((n, m.start(), m.end()))
        return out

    def update_occurrence_arrows(self, editor):
        arrows = getattr(editor, "occ_arrows", None)
        if arrows is None:
            return
        word = self._selected_variable(editor)
        spans = self._occurrence_spans(editor, word) if word else []
        show = len(spans) > 1
        arrows.setVisible(show)
        if show:
            l1, c1, _l2, _c2 = editor.getSelection()
            pos = next((i for i, (n, a, _b) in enumerate(spans) if (n, a) == (l1, c1)), None)
            where = f"{pos + 1}/{len(spans)}" if pos is not None else str(len(spans))
            for btn, key in zip(editor.occ_buttons, ("occ.prev", "occ.next")):
                btn.setToolTip(tr(key) + f"  ({word} : {where})")

    def goto_selected_occurrence(self, editor, step):
        """Occurrence précédente (-1) ou suivante (+1) de la variable sélectionnée, en boucle."""
        word = self._selected_variable(editor)
        if not word:
            return
        spans = self._occurrence_spans(editor, word)
        if not spans:
            return
        l1, c1, _l2, _c2 = editor.getSelection()
        if step > 0:
            nxt = next((sp for sp in spans if (sp[0], sp[1]) > (l1, c1)), spans[0])
        else:
            nxt = next((sp for sp in reversed(spans) if (sp[0], sp[1]) < (l1, c1)), spans[-1])
        n, a, b = nxt
        # colonnes en caractères : la sélection Scintilla attend des index de caractère par ligne
        editor.setSelection(n, a, n, b)
        editor.ensureLineVisible(n)
        editor.setFocus()

    def create_split_editor_tab(self):
        """Crée un conteneur vertical (Splitter) contenant deux vues d'un même document texte."""
        splitter = QSplitter(Qt.Orientation.Vertical)
        
        doc = QsciDocument()
        
        editor_top = MTCCodeEditor(self)
        editor_top.setDocument(doc)
        self.setup_editor_style(editor_top)
        
        editor_bottom = MTCCodeEditor(self)
        editor_bottom.setDocument(doc)
        self.setup_editor_style(editor_bottom)

        container_top = self.make_editor_container(editor_top, MODIFIED_MARK_COLOR)
        container_bottom = self.make_editor_container(editor_bottom, MODIFIED_MARK_COLOR)
        
        splitter.addWidget(container_top)
        splitter.addWidget(container_bottom)
        
        self.editors_top.append(editor_top)
        self.editors_bottom.append(editor_bottom)
        self.containers_bottom.append(container_bottom)
        
        return splitter

    def create_original_tab(self):
        """Crée un éditeur en lecture seule (avec minimap) pour l'original d'un onglet."""
        editor = MTCCodeEditor(self)
        editor.is_original = True
        self.setup_editor_style(editor, connect_signals=False)
        editor.setReadOnly(True)
        container = self.make_editor_container(editor, REMOVED_MARK_COLOR)
        self.original_editors.append(editor)
        return container

    def editor_background(self, editor):
        if editor.is_original:
            return ORIGINAL_BG_COLOR
        return EDIT_BG_COLOR if self.is_edit_mode else EDITOR_BG_COLOR

    def apply_editor_theme(self, editor):
        """
        Applique les couleurs claires et les options d'affichage de l'éditeur.
        À rappeler après le lexer et après un changement de police : le lexer
        réinitialise le style des numéros de ligne (fond blanc) quand il est
        branché ou modifié.
        """
        bg = QColor(self.editor_background(editor))

        if editor.mtc_lexer is not None:
            editor.mtc_lexer.apply_paper(bg)
        editor.setPaper(bg)
        editor.setColor(QColor(EDITOR_FG_COLOR))
        editor.setCaretForegroundColor(QColor("#000000"))

        if editor.minimap is not None:
            editor.minimap.set_background(bg)
            editor.minimap.setVisible(self.show_minimap)

        # Retour à la ligne automatique
        if self.wrap_lines:
            editor.setWrapMode(QsciScintilla.WrapMode.WrapWord)
        else:
            editor.setWrapMode(QsciScintilla.WrapMode.WrapNone)

        # Ligne courante en rose pâle
        editor.setCaretLineVisible(self.highlight_caret_line)
        editor.setCaretLineBackgroundColor(QColor(CARET_LINE_COLOR))

        # Numéros de ligne sur fond gris pâle
        editor.setMarginsBackgroundColor(QColor(MARGIN_BG_COLOR))
        editor.setMarginsForegroundColor(QColor(MARGIN_FG_COLOR))

        # Espaces (points) et tabulations (flèches) en orange clair
        editor.setWhitespaceForegroundColor(QColor(WHITESPACE_COLOR))
        editor.setWhitespaceSize(2)
        if self.show_whitespace:
            editor.setWhitespaceVisibility(QsciScintilla.WhitespaceVisibility.WsVisible)
        else:
            editor.setWhitespaceVisibility(QsciScintilla.WhitespaceVisibility.WsInvisible)

        # Autocomplétion : proposée dès 2 caractères avec le commentaire de chaque variable (Ctrl+Espace : forcer)
        editor.setAutoCompletionThreshold(-1)      # remplacée par la liste avec commentaires (show_completion)

    def setup_editor_style(self, editor, connect_signals=True):
        """Configure l'apparence visuelle d'une zone de texte avec le lexer MTC."""
        editor.setUtf8(True)
        editor.setMarginLineNumbers(1, True)
        editor.setMarginWidth(1, "00000")  
        
        lexer = MTCLexer(editor, self.font_family, self.font_size)
        editor.setLexer(lexer)
        editor.mtc_lexer = lexer
        self.lexers.append(lexer)

        if not editor.is_original:
            api = QsciAPIs(lexer)
            lexer.setAPIs(api)
            self.apis.append(api)
            editor.setAutoCompletionSource(QsciScintilla.AutoCompletionSource.AcsAPIs)
            editor.setAutoCompletionCaseSensitivity(True)
            editor.setAutoCompletionUseSingle(QsciScintilla.AutoCompletionUseSingle.AcusNever)
            editor.setAutoCompletionFillupsEnabled(False)

            # Soulignements de la vérification (avertissement : orange, erreur : rouge)
            editor.indicatorDefine(QsciScintilla.IndicatorStyle.SquiggleIndicator, IND_WARNING)
            editor.setIndicatorForegroundColor(QColor(COLOR_WARNING), IND_WARNING)
            editor.indicatorDefine(QsciScintilla.IndicatorStyle.SquiggleIndicator, IND_ERROR)
            editor.setIndicatorForegroundColor(QColor(COLOR_ERROR), IND_ERROR)
            editor.indicatorDefine(QsciScintilla.IndicatorStyle.DotsIndicator, IND_INFO)
            editor.setIndicatorForegroundColor(QColor(COLOR_INFO), IND_INFO)

        # Marqueur de fond pour les lignes modifiées (vert) ou, dans l'original, rouge pâle
        editor.markerDefine(QsciScintilla.MarkerSymbol.Background, MARKER_CHANGED)
        marker_color = REMOVED_COLOR if editor.is_original else MODIFIED_COLOR
        editor.setMarkerBackgroundColor(QColor(marker_color), MARKER_CHANGED)

        # Marqueur d'insertion (original) : trait vert sous la ligne qui précède l'ajout
        editor.markerDefine(QsciScintilla.MarkerSymbol.Underline, MARKER_INSERTED)
        editor.setMarkerBackgroundColor(QColor(MODIFIED_MARK_COLOR), MARKER_INSERTED)
        editor.setMarkerForegroundColor(QColor(MODIFIED_MARK_COLOR), MARKER_INSERTED)

        # Ligne correspondante dans l'autre volet (clic dans l'original ou dans le code en cours)
        editor.markerDefine(QsciScintilla.MarkerSymbol.Background, MARKER_SYNC)
        editor.setMarkerBackgroundColor(QColor("#FFD54F"), MARKER_SYNC)

        # Signets : cercle bleu dans une marge dédiée (clic dans la marge = poser / retirer)
        if not editor.is_original:
            editor.markerDefine(QsciScintilla.MarkerSymbol.Circle, MARKER_BOOKMARK)
            editor.setMarkerBackgroundColor(QColor("#1E88E5"), MARKER_BOOKMARK)
            editor.setMarkerForegroundColor(QColor("#0D47A1"), MARKER_BOOKMARK)
            editor.setMarginType(2, QsciScintilla.MarginType.SymbolMargin)
            editor.setMarginWidth(2, 14)
            editor.setMarginMarkerMask(2, 1 << MARKER_BOOKMARK)
            editor.setMarginSensitivity(2, True)
            editor.marginClicked.connect(
                lambda margin, line, _mods, ed=editor: self.toggle_bookmark(ed, line) if margin == 2 else None)

        # Surveillance de variables : fond coloré semi-transparent sous le texte (10 couleurs)
        for ind, color in zip(IND_WATCH, WATCH_COLORS):
            editor.indicatorDefine(QsciScintilla.IndicatorStyle.StraightBoxIndicator, ind)
            editor.setIndicatorForegroundColor(QColor(color), ind)
            editor.SendScintilla(QsciScintilla.SCI_INDICSETALPHA, ind, 110)
            editor.SendScintilla(QsciScintilla.SCI_INDICSETOUTLINEALPHA, ind, 200)
            editor.SendScintilla(QsciScintilla.SCI_INDICSETUNDER, ind, True)
        editor.SCN_DOUBLECLICK.connect(lambda pos, line, mods, ed=editor: self.on_editor_double_click(ed, pos, mods))

        # Après le lexer (sinon le fond des numéros de ligne repasse à blanc)
        self.apply_editor_theme(editor)
        
        editor.cursorPositionChanged.connect(lambda line, index: self.update_cursor_position())
        editor.cursorPositionChanged.connect(lambda line, index, ed=editor: self.on_cursor_line_changed(ed, line))
        if not editor.is_original:
            # Autocomplétion à liste personnalisée : nom de la variable + son commentaire
            editor.SCN_CHARADDED.connect(lambda ch, ed=editor: self.on_char_added(ed, ch))
            editor.userListActivated.connect(lambda lid, text, ed=editor: self.on_completion_chosen(ed, lid, text))
        if connect_signals:
            editor.textChanged.connect(self.update_undo_actions)
            editor.textChanged.connect(self.check_and_update_revision)
            editor.textChanged.connect(self.invalidate_declaration_index)
            editor.textChanged.connect(self.schedule_diff)
            editor.textChanged.connect(self.schedule_check)
            editor.textChanged.connect(self.schedule_watch)
            editor.textChanged.connect(lambda ed=editor: self.schedule_resplit(ed))
            editor.modificationChanged.connect(lambda modified: self.update_window_title())

    # ------------------------------------------------------------------
    # Paramètres (Édition > Paramètres...)
    # ------------------------------------------------------------------
    def current_settings_values(self):
        """Valeurs actuelles de tous les paramètres, pour la fenêtre Paramètres."""
        return {
            "font_family": self.font_family,
            "font_size": self.font_size,
            "show_whitespace": self.show_whitespace,
            "wrap_lines": self.wrap_lines,
            "show_minimap": self.show_minimap,
            "highlight_caret_line": self.highlight_caret_line,
            "sync_scroll": self.sync_scroll_enabled,
            "archive_mode": self.archive_mode,
            "show_load_message": self.show_load_message,
            "show_save_message": self.show_save_message,
            "update_source": saved_update_source(self.settings.value("update_source", "")),
            "check_updates_startup": self.check_updates_startup,
            "language": str(self.settings.value("language", self.language) or self.language),
            "default_folder": self.default_folder,
            "warn_rev_unchanged": self.warn_rev_unchanged,
            "auto_rev_increment": self.auto_rev_increment,
            "autocomplete": self.autocomplete,
            "decl_comment_help": self.decl_comment_help,
            "auto_spaces": self.auto_spaces,
            "check_enabled": self.check_enabled,
            "check_exclusions": self.check_exclusions,
            "check_unused": self.check_unused,
            "warn_problems_on_save": self.warn_problems_on_save,
            "workspace_visible": self.action_workspace.isChecked(),
            "v30_send_enabled": self.v30_send_enabled,
            "diff_align": self.diff_align,
            "toolbar_labels": self.toolbar_labels,
            "toasts": self.toasts,
            "line_sync": self.line_sync,
            "watch_dblclick": self.watch_dblclick,
            "open_by_number": self.open_by_number,
            "mtc_roots": self.mtc_roots,
            "schematics_root": self.schematics_root,
            "grafcet_conditions": setting_bool(self.settings.value("grafcet_conditions", True), True),
            "grafcet_oneline": setting_bool(self.settings.value("grafcet_oneline", False), False),
            "grafcet_colors": setting_bool(self.settings.value("grafcet_colors", False), False),
        }

    def open_settings(self):
        dlg = SettingsDialog(
            self.current_settings_values(),
            DEFAULT_SETTINGS,
            lambda source, parent: self.check_updates(manual=True, source=source, parent=parent),
            MIN_FONT_SIZE,
            MAX_FONT_SIZE,
            self,
        )
        dlg.applied.connect(self.apply_settings)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.apply_settings(dlg.values())

    def apply_settings(self, v):
        """Applique les paramètres validés, les enregistre dans le .ini et rafraîchit l'affichage."""
        self.font_family = v["font_family"] or DEFAULT_FONT_FAMILY
        self.font_size = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, int(v["font_size"])))
        self.show_whitespace = bool(v["show_whitespace"])
        self.wrap_lines = bool(v["wrap_lines"])
        self.show_minimap = bool(v["show_minimap"])
        self.highlight_caret_line = bool(v["highlight_caret_line"])
        self.sync_scroll_enabled = bool(v["sync_scroll"])
        self.archive_mode = v["archive_mode"] if v["archive_mode"] in ARCHIVE_MODES else "ask"
        self.show_load_message = bool(v["show_load_message"])
        self.show_save_message = bool(v["show_save_message"])
        self.check_updates_startup = bool(v["check_updates_startup"])
        self.default_folder = str(v.get("default_folder", "") or "").strip()
        self.warn_rev_unchanged = bool(v.get("warn_rev_unchanged", True))
        self.auto_rev_increment = bool(v.get("auto_rev_increment", False))
        self.autocomplete = bool(v.get("autocomplete", True))
        self.decl_comment_help = bool(v.get("decl_comment_help", True))
        self.auto_spaces = bool(v.get("auto_spaces", False))
        self.check_enabled = bool(v.get("check_enabled", True))
        self.check_exclusions = str(v.get("check_exclusions", "") or "").strip()
        self.check_unused = bool(v.get("check_unused", True))
        self.warn_problems_on_save = bool(v.get("warn_problems_on_save", False))
        self.v30_send_enabled = bool(v.get("v30_send_enabled", True))
        self.diff_align = bool(v.get("diff_align", True))
        self.toolbar_labels = bool(v.get("toolbar_labels", False))
        self.toasts = bool(v.get("toasts", True))
        import toast
        toast.ENABLED = self.toasts
        self.apply_toolbar_style()
        from ui_diff import DIRTY
        self._align_key = [DIRTY, DIRTY, DIRTY]
        self.apply_alignment()
        self.line_sync = bool(v.get("line_sync", True))
        self.watch_dblclick = bool(v.get("watch_dblclick", True))
        self.open_by_number = bool(v.get("open_by_number", True))
        self.mtc_roots = str(v.get("mtc_roots", "") or DEFAULT_SETTINGS["mtc_roots"])
        self.schematics_root = str(v.get("schematics_root", "") or DEFAULT_SETTINGS["schematics_root"])
        v = dict(v, schematics_root=self.schematics_root)
        v = dict(v, mtc_roots=self.mtc_roots)
        if not self.line_sync:
            self.clear_line_sync()
        want_ws = bool(v.get("workspace_visible", False))
        if want_ws != self.action_workspace.isChecked():
            self.action_workspace.setChecked(want_ws)
            self.toggle_workspace(want_ws)

        saved = dict(v)
        saved["font_family"] = self.font_family
        saved["font_size"] = self.font_size
        saved["archive_mode"] = self.archive_mode
        saved["language"] = str(v.get("language", self.language) or self.language)
        saved["default_folder"] = self.default_folder
        for key in DEFAULT_SETTINGS:
            self.settings.setValue(key, saved[key])
        self.settings.sync()

        # Menus liés aux paramètres
        self.action_toggle_whitespace.setChecked(self.show_whitespace)
        self.action_sync_scroll.setChecked(self.sync_scroll_enabled)

        # Police + thème (espaces, retour à la ligne, minimap, ligne courante)
        self.apply_font(save=False)
        self.update_workspace()
        self.run_check()
        self.update_v30_button()
        dlg = getattr(self, "_grafcet_dlg", None)
        if dlg is not None and dlg.isVisible():
            try:
                dlg.chk_conditions.setChecked(setting_bool(self.settings.value("grafcet_conditions", True), True))
                dlg.refresh(keep_view=False)       # couleurs des actions relues dans les paramètres
            except Exception:
                pass

        # Langue : prise en compte au prochain démarrage
        new_lang = str(v.get("language", self.language) or self.language)
        if new_lang == self.language:
            self._lang_notified = None
        elif new_lang != self._lang_notified:
            self._lang_notified = new_lang
            QMessageBox.information(
                self, tr_in(new_lang, "set.group_lang"), tr_in(new_lang, "lang.restart")
            )

    # ------------------------------------------------------------------
    # Police et taille du texte
    # ------------------------------------------------------------------
    def apply_font(self, save=True):
        """Applique la police courante à tous les éditeurs et lexers."""
        font = QFont(self.font_family)
        font.setPointSize(self.font_size)

        for lexer in self.lexers:
            lexer.apply_font(self.font_family, self.font_size)

        for editor in self.all_editors():
            editor.setFont(font)
            editor.setMarginsFont(font)
            editor.setMarginWidth(1, "00000")
            self.apply_editor_theme(editor)

        if hasattr(self, "lbl_font"):
            self.lbl_font.setText(tr("status.font", family=self.font_family, size=self.font_size))

        if save:
            self.settings.setValue("font_family", self.font_family)
            self.settings.setValue("font_size", self.font_size)
            self.settings.sync()

    def change_font_size(self, delta):
        new_size = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, self.font_size + delta))
        if new_size != self.font_size:
            self.font_size = new_size
            self.apply_font()

    def reset_font(self):
        self.font_family = DEFAULT_FONT_FAMILY
        self.font_size = DEFAULT_FONT_SIZE
        self.apply_font()

    def choose_font(self):
        """Ouvre la boîte de choix de police (polices à chasse fixe uniquement)."""
        current = QFont(self.font_family)
        current.setPointSize(self.font_size)
        font, ok = QFontDialog.getFont(
            current,
            self,
            tr("font.dialog_title"),
            QFontDialog.FontDialogOption.MonospacedFonts,
        )
        if ok:
            self.font_family = font.family()
            self.font_size = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, font.pointSize()))
            self.apply_font()

    def toggle_whitespace(self, checked):
        """Affiche ou masque les espaces et tabulations (affichage seulement)."""
        self.show_whitespace = checked
        for editor in self.all_editors():
            self.apply_editor_theme(editor)
        self.settings.setValue("show_whitespace", checked)
        self.settings.sync()

    # ------------------------------------------------------------------
    # Infobulles : index des déclarations
    # ------------------------------------------------------------------
    def invalidate_declaration_index(self):
        """Le texte a changé : l'index sera reconstruit au prochain survol."""
        self._decl_index = None
        self._decl_pos = {}
        self.api_timer.start()

    def build_declaration_index(self):
        """
        Construit {nom: description} et {nom: (onglet, ligne)} à partir de
        l'onglet Déclarations (et de l'onglet Historique seulement si la balise
        DECLARATIONS est absente). La première occurrence est conservée.
        """
        index, positions, infos = self.scan_declarations(self.editors_top)
        self._decl_pos = positions
        self._decl_info = infos
        return index

    @staticmethod
    def scan_declarations(editors):
        """({nom: description}, {nom: (onglet, ligne)}, {nom: infos}) des déclarations des onglets `editors`
        (programme affiché, ou programme comparé du volet Original)."""
        index = {}
        positions = {}
        infos = {}
        if len(editors) >= 2:
            # L'historique n'est qu'un ensemble de commentaires : on ne l'analyse que si
            # l'onglet Déclarations est vide (fichier sans repère DECLARATIONS, où les
            # déclarations se trouvent encore dans l'onglet Historique).
            tabs_to_scan = (1,) if editors[1].text().strip() else (1, 0)
            for tab in tabs_to_scan:
                for line_no, line in enumerate(LINE_SPLIT.split(editors[tab].text())):
                    # Onglet Historique : une ligne commençant par « / » est un commentaire.
                    # Les autres lignes sont des déclarations (cas où le repère DECLARATIONS est absent).
                    if not line.strip() or line[0] in " \t./":
                        continue          # vide, suite de description, directive ou commentaire
                    parts = line.split(None, 1)
                    if not parts:
                        continue
                    names = declared_names(parts[0])
                    if not names:
                        continue
                    desc = parts[1].strip().lstrip("' ").strip() if len(parts) > 1 else ""
                    info = parse_declaration(line)
                    for name in names:
                        positions.setdefault(name.upper(), (tab, line_no))
                        if desc:
                            index.setdefault(name.upper(), desc)
                        if info:
                            infos.setdefault(name.upper(), info)
        return index, positions, infos

    def declarations_for(self, editor=None):
        """(index, positions, infos) des déclarations du programme auquel appartient `editor` : celles du programme
        comparé pour un éditeur du volet Original (1.17.1 : chaque programme a ses propres déclarations), sinon celles
        du programme affiché."""
        if editor is not None and getattr(editor, "is_original", False):
            originals = list(getattr(self, "original_editors", []))
            key = tuple((len(e.text()), hash(e.text())) for e in originals)
            cache = getattr(self, "_orig_decl_cache", None)
            if cache is None or cache[0] != key:
                self._orig_decl_cache = (key, self.scan_declarations(originals))
            return self._orig_decl_cache[1]
        if self._decl_index is None:
            self._decl_index = self.build_declaration_index()
        return self._decl_index, self._decl_pos, self._decl_info

    def goto_declaration(self, name, editor=None):
        """Va à la ligne où 'name' est déclarée. Retourne True si trouvée.
        `editor` : éditeur d'où vient la demande ; dans le volet Original, la déclaration est cherchée et montrée
        dans le programme comparé."""
        _index, positions, _infos = self.declarations_for(editor)
        pos = positions.get(name.upper())
        if pos is None:
            self.status_bar.showMessage(tr("goto.none", name=name), 5000)
            return False
        tab, line = pos
        if editor is not None and getattr(editor, "is_original", False):
            self.original_tabs.setCurrentIndex(tab)
            target = self.original_editors[tab]
        else:
            self.tabs.setCurrentIndex(tab)
            target = self.editors_top[tab]
        col = max(0, target.text(line).upper().find(name.upper()))
        target.setSelection(line, col, line, col + len(name))
        target.ensureLineVisible(line)
        target.setFocus()
        return True

    def declaration_line(self, name, editor=None):
        """Texte de la ligne de déclaration de `name` (sans fin de ligne), ou "" ; `editor` : voir goto_declaration."""
        _index, positions, _infos = self.declarations_for(editor)
        pos = positions.get(name.upper())
        if pos is None:
            return ""
        tab, line = pos
        editors = self.original_editors if editor is not None and getattr(editor, "is_original", False) \
            else self.editors_top
        return editors[tab].text(line).rstrip("\r\n")

    def refresh_apis(self):
        """Met à jour les listes d'autocomplétion avec les variables déclarées."""
        if self._decl_index is None:
            self._decl_index = self.build_declaration_index()
        names = set(self._decl_pos) | set(self._decl_index)
        names = sorted(n for n in names if any(c.isalpha() for c in n))
        for api in self.apis:
            api.clear()
            for n in names:
                api.add(n)
            api.prepare()

    COMPLETION_SEP = "  –  "

    RE_COMPLETION_PREFIX = re.compile(r"[A-Za-z0-9_$]+(?::\d*)?$")

    def is_program_editor(self, editor):
        from mtc_tools import PROGRAM_TAB
        return any(len(eds) > PROGRAM_TAB and eds[PROGRAM_TAB] is editor
                   for eds in (self.editors_top, self.editors_bottom))

    def action_comment_for(self, line_text, index):
        """Commentaire à ajouter (« tabulation + commentaire ») après l'action d'une variable déclarée, sinon None.
        Ligne d'action : « condition ⇥ action » ou « ⇥ action », curseur en fin de ligne, pas encore de commentaire."""
        if line_text[index:].strip() or line_text.lstrip().startswith(("/", ".")):
            return None
        head = line_text[:index].rstrip()
        if head.count("\t") != 1:
            return None
        action = head.split("\t", 1)[1].strip()
        m = re.match(r"^\\?\s*([A-Za-z0-9_$]+)(?::\d+)?", action)
        if not m or not re.search(r"[A-Za-z]", m.group(1)) or re.fullmatch(r"\d+[Tt]\d+", m.group(1)):
            return None                           # étape (activation) : pas de commentaire proposé
        if self._decl_index is None:
            self._decl_index = self.build_declaration_index()
        name = m.group(1).upper()
        comment = " ".join(str((self._decl_info.get(name) or {}).get("comment", "")
                               or self._decl_index.get(name, "")).split()).lstrip("' ").strip()
        return comment or None

    def add_action_comment(self, editor):
        """Entrée en fin d'action d'une variable déclarée : « tabulation + commentaire » ajoutés ; True si fait."""
        if not getattr(self, "decl_comment_help", True) or editor.isReadOnly() \
                or getattr(editor, "is_original", False) or not self.is_program_editor(editor):
            return False
        line, index = editor.getCursorPosition()
        text = editor.text(line).rstrip("\r\n")
        comment = self.action_comment_for(text, index)
        if not comment:
            return False
        stripped = text[:index].rstrip()
        editor.beginUndoAction()
        if len(stripped) < index:                  # espaces en fin d'action : retirés
            editor.setSelection(line, len(stripped), line, index)
            editor.removeSelectedText()
        editor.insertAt("\t" + comment, line, len(stripped))
        editor.setCursorPosition(line, len(stripped) + 1 + len(comment))
        editor.endUndoAction()
        return True

    def on_char_added(self, editor, ch):
        """Après chaque caractère saisi : espaces autour de & et # (option), puis propose les variables qui
        commencent par le mot en cours."""
        c = chr(ch) if 0 < ch < 0x110000 else ""
        if c in "&#" and getattr(self, "auto_spaces", False) and not editor.isReadOnly() \
                and self.is_program_editor(editor):
            self.space_operator(editor)
            return
        if not self.autocomplete or editor.isReadOnly():
            return
        if c.isalnum() or c in "_$:":
            self.show_completion(editor)

    def space_operator(self, editor):
        """Opérateur & ou # tapé dans une condition : un espace de chaque côté (« 1T1&B » -> « 1T1 & B »)."""
        line, index = editor.getCursorPosition()
        text = editor.text(line)
        before = text[:index - 1]
        if "\t" in before or before.lstrip().startswith(("/", ".")) or not before.strip():
            return                                    # action, commentaire ou début de ligne : rien
        editor.beginUndoAction()
        pos = index
        if not before.endswith(" "):
            editor.insertAt(" ", line, index - 1)
            pos += 1
        after = editor.text(line)[pos:pos + 1]
        if after != " ":
            editor.insertAt(" ", line, pos)
        editor.setCursorPosition(line, pos + 1)
        editor.endUndoAction()

    def show_completion(self, editor, force=False):
        """Liste « NOM – commentaire » des variables déclarées commençant par le mot en cours."""
        if editor.isReadOnly() or getattr(editor, "is_original", False):
            return
        line, index = editor.getCursorPosition()
        before = editor.text(line)[:index]
        stripped = before.lstrip()
        if stripped.startswith("/") or before.count("\t") >= 2:
            editor.cancelList()                       # commentaire : pas de proposition
            return
        m = self.RE_COMPLETION_PREFIX.search(before)
        prefix = m.group(0).upper() if m else ""
        if len(prefix) < (1 if force else 2):
            editor.cancelList()
            return
        if self._decl_index is None:
            self._decl_index = self.build_declaration_index()
        names = sorted(n for n in (set(self._decl_pos) | set(self._decl_index))
                       if n.startswith(prefix) and any(ch.isalpha() for ch in n))
        if not names or names == [prefix]:
            editor.cancelList()
            return
        items = []
        for n in names[:80]:
            comment = " ".join(str((self._decl_info.get(n) or {}).get("comment", "")).split())
            if len(comment) > 70:
                comment = comment[:67] + "..."
            items.append(n + self.COMPLETION_SEP + comment if comment else n)
        editor.showUserList(1, items)

    def on_completion_chosen(self, editor, list_id, text):
        """Remplace le mot en cours par le nom choisi (sans son commentaire)."""
        if list_id != 1:
            return
        name = text.split(self.COMPLETION_SEP)[0].strip()
        line, index = editor.getCursorPosition()
        m = self.RE_COMPLETION_PREFIX.search(editor.text(line)[:index])
        start = index - len(m.group(0)) if m else index
        editor.setSelection(line, start, line, index)
        editor.replaceSelectedText(name)

    def find_cited_variables(self, var_name, editor=None):
        """Variables déclarées citées dans le commentaire de var_name : [(nom, infos de déclaration)].
        `editor` : voir goto_declaration."""
        _index, _positions, decl_info = self.declarations_for(editor)
        info = decl_info.get(var_name.upper())
        if not info or not info["comment"]:
            return []
        names = cited_variables(info["comment"], decl_info.keys(), exclude=info["names"])
        return [(n, decl_info[n]) for n in names]

    def find_variable_declaration(self, var_name, editor=None):
        """Retourne la description d'une variable pour l'infobulle, ou None. `editor` : voir goto_declaration."""
        return self.declarations_for(editor)[0].get(var_name.upper())

    def get_active_editor(self):
        index = self.tabs.currentIndex()
        if 0 <= index < len(self.editors_top):
            return self.editors_top[index]
        return None

    def get_full_text(self):
        return "\n".join(ed.text() for ed in self.editors_top)

    def copy_selection(self):
        """Copie la sélection de l'éditeur qui a le focus (haut, bas ou original)."""
        for editor in self.all_editors():
            if editor.hasFocus():
                editor.copy()
                return
        editor = self.get_active_editor()
        if editor:
            editor.copy()

    def update_cursor_position(self):
        editor = self.get_active_editor()
        if editor:
            line, index = editor.getCursorPosition()
            total_lines = editor.lines()
            self.lbl_cursor.setText(tr("status.cursor", line=line + 1, total=total_lines))
        self.update_undo_actions()

    # ------------------------------------------------------------------
    # Table des mnémoniques, plan du programme
    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # Annuler / rétablir, signets, menu contextuel
    # ------------------------------------------------------------------
    def update_undo_actions(self):
        """Annuler / Rétablir grisés quand ils n'ont plus d'effet (rien à annuler, ou lecture seule)."""
        if not hasattr(self, "action_undo") or not hasattr(self, "action_redo"):
            return
        try:
            editor = next((e for e in self.editors_top + self.editors_bottom if e.hasFocus()), None) \
                or self.get_active_editor()
            can = editor is not None and not editor.isReadOnly()
            self.action_undo.setEnabled(bool(can and editor.isUndoAvailable()))
            self.action_redo.setEnabled(bool(can and editor.isRedoAvailable()))
        except Exception:
            pass

    def editor_command(self, name):
        """undo / redo sur l'éditeur qui a le focus (sinon l'onglet courant)."""
        editor = next((e for e in self.editors_top + self.editors_bottom if e.hasFocus()), None) or self.get_active_editor()
        if editor is not None and not editor.isReadOnly():
            getattr(editor, name)()

    def toggle_bookmark(self, editor=None, line=None):
        editor = editor or self.get_active_editor()
        if editor is None or editor.is_original:
            return
        if line is None:
            line = editor.getCursorPosition()[0]
        if editor.markersAtLine(line) & (1 << MARKER_BOOKMARK):
            editor.markerDelete(line, MARKER_BOOKMARK)
        else:
            editor.markerAdd(line, MARKER_BOOKMARK)
        self.update_bookmark_buttons()

    def update_bookmark_buttons(self):
        """Boutons signet précédent / suivant : visibles tant qu'au moins un signet est posé."""
        if not hasattr(self, "action_bm_next_tb"):
            return
        mask = 1 << MARKER_BOOKMARK
        any_bm = any(ed.markerFindNext(0, mask) >= 0 for ed in self.editors_top)
        for act in (self.act_bm_sep, self.action_bm_prev_tb, self.action_bm_next_tb):
            act.setVisible(any_bm)

    def goto_bookmark(self, forward=True):
        editor = self.get_active_editor()
        if editor is None:
            return
        mask = 1 << MARKER_BOOKMARK
        line = editor.getCursorPosition()[0]
        if forward:
            found = editor.markerFindNext(line + 1, mask)
            if found < 0:
                found = editor.markerFindNext(0, mask)
        else:
            found = editor.markerFindPrevious(line - 1, mask) if line > 0 else -1
            if found < 0:
                found = editor.markerFindPrevious(editor.lines() - 1, mask)
        if found < 0:
            self.status_bar.showMessage(tr("bookmark.none"), 4000)
            return
        editor.setCursorPosition(found, 0)
        editor.ensureLineVisible(found)
        editor.setFocus()

    def clear_bookmarks(self):
        for editor in self.editors_top:
            editor.markerDeleteAll(MARKER_BOOKMARK)
        self.update_bookmark_buttons()

    def show_editor_menu(self, editor, global_pos, pos):
        """Menu du clic droit dans le code."""
        word = ""
        if editor.hasSelectedText() and re.fullmatch(r"[A-Za-z0-9_$]+(?::\d+)?", editor.selectedText().strip() or "-"):
            word = editor.selectedText().strip()
        elif editor.word_at_point(pos):
            word = editor.word_at_point(pos)
        position = editor.SendScintilla(QsciScintilla.SCI_POSITIONFROMPOINTCLOSE, pos.x(), pos.y())
        line = editor.lineIndexFromPosition(position)[0] if position >= 0 else editor.getCursorPosition()[0]
        step = parse_step(word) if word else None
        menu = QMenu(self)
        read_only = editor.isReadOnly()
        acts = {}
        for key, label, enabled in (
            ("undo", tr("act.undo"), not read_only and editor.isUndoAvailable()),
            ("redo", tr("act.redo"), not read_only and editor.isRedoAvailable()),
        ):
            acts[key] = menu.addAction(label)
            acts[key].setEnabled(enabled)
        menu.addSeparator()
        for key, label, enabled in (
            ("cut", tr("ctx.cut"), not read_only and editor.hasSelectedText()),
            ("copy", tr("act.copy"), editor.hasSelectedText()),
            ("paste", tr("ctx.paste"), not read_only),
            ("select_all", tr("ctx.select_all"), True),
        ):
            acts[key] = menu.addAction(label)
            acts[key].setEnabled(enabled)
        if word and any(c.isalpha() for c in word):
            menu.addSeparator()
            target = f"{step[0]}T" if step else word
            acts["decl"] = menu.addAction(tr("ctx.goto_decl", name=target))
            acts["refs"] = menu.addAction(tr("ctx.refs", name=word))
            acts["graf"] = menu.addAction(tr("ctx.graf_highlight", name=word))
            if step:
                acts["seq"] = menu.addAction(tr("ctx.graf_show", seq=f"{step[0]}T"))
            watched = word.upper() in getattr(self, "watch_words", [])
            acts["watch"] = menu.addAction(tr("ctx.unwatch" if watched else "ctx.watch", name=word))
            acts["copy_name"] = menu.addAction(tr("ctx.copy_name"))
            decl_line = self.declaration_line(f"{step[0]}T" if step else word, editor)
            acts["copy_decl"] = menu.addAction(tr("ctx.copy_decl"))
            acts["copy_decl"].setEnabled(bool(decl_line))
            if decl_line:
                acts["copy_decl"].setToolTip(decl_line)
        if not editor.is_original:
            menu.addSeparator()
            acts["bookmark"] = menu.addAction(tr("act.bookmark"))
            acts["bm_next"] = menu.addAction(tr("act.bookmark_next"))
            acts["bm_prev"] = menu.addAction(tr("act.bookmark_prev"))
        chosen = menu.exec(global_pos)
        if chosen is None:
            return
        key = next((k for k, a in acts.items() if a is chosen), None)
        if key in ("undo", "redo", "cut", "copy", "paste"):
            getattr(editor, key)()
        elif key == "select_all":
            editor.selectAll()
        elif key == "decl":
            self.goto_declaration(f"{step[0]}T" if step else word, editor)
        elif key == "refs":
            self.show_references(word)
        elif key == "graf":
            self.show_grafcets()
            if getattr(self, "_grafcet_dlg", None) is not None:
                self._grafcet_dlg.set_variable(word, toggle=False)
        elif key == "seq":
            self.show_grafcets()
            if getattr(self, "_grafcet_dlg", None) is not None:
                self._grafcet_dlg.select_sequence(step[0])
        elif key == "watch":
            self.toggle_watch(word)
        elif key == "copy_name":
            QApplication.clipboard().setText(word)
        elif key == "copy_decl":
            QApplication.clipboard().setText(decl_line)
            self.status_bar.showMessage(tr("ctx.copied", text=decl_line.strip()), 4000)
        elif key == "bookmark":
            self.toggle_bookmark(editor, line)
        elif key == "bm_next":
            self.goto_bookmark(True)
        elif key == "bm_prev":
            self.goto_bookmark(False)

    def program_texts(self):
        """Textes des onglets [Historique, Déclarations, Programme]."""
        return [ed.text() for ed in self.editors_top]

    def track_editor_focus(self, _old, new):
        """Retient le volet (haut / bas) utilisé en dernier quand l'écran est scindé."""
        if new is None:
            return
        if new in self.editors_bottom:
            self._last_pane_bottom = True
        elif new in self.editors_top:
            self._last_pane_bottom = False

    def pane_editor(self, tab):
        """Éditeur de l'onglet dans le volet sélectionné : celui du bas si l'écran est scindé et qu'il a servi en
        dernier (plan du programme, mnémoniques, menu de l'exec agissent alors sur ce volet)."""
        if getattr(self, "is_split_visible", False) and getattr(self, "_last_pane_bottom", False) \
                and tab < len(self.editors_bottom):
            return self.editors_bottom[tab]
        return self.editors_top[tab]

    def goto_position(self, tab, line):
        """Sélectionne une ligne entière d'un onglet (dans le volet sélectionné si l'écran est scindé)."""
        if not (0 <= tab < len(self.editors_top)):
            return
        self.tabs.setCurrentIndex(tab)
        editor = self.pane_editor(tab)
        line = max(0, min(int(line), editor.lines() - 1))
        editor.setSelection(line, 0, line, len(editor.text(line).rstrip("\r\n")))
        editor.ensureLineVisible(line)
        editor.setFocus()
