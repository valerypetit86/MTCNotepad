"""Fenêtre principale de MTC Notepad : construction de l'interface. Les fonctions sont réparties
dans ui_editor, ui_diff, ui_check, ui_files et ui_tools (classes « mixin »)."""
from ui_common import *
from version import __version__
from ui_widgets import *
from ui_editor import EditorMixin
from ui_diff import DiffMixin
from ui_check import CheckMixin
from ui_files import FileMixin
from ui_tools import ToolsMixin
from ui_watch import WatchMixin
from ui_compile import CompileMixin
from notes import NotesMixin
from ui_p86 import P86Mixin


class MTCNotepad(EditorMixin, DiffMixin, CheckMixin, FileMixin, ToolsMixin, WatchMixin, CompileMixin, P86Mixin, NotesMixin,
                 QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1200, 800)
        
        # État initial de l'application
        self.is_edit_mode = False
        self.is_split_visible = False  
        self.current_revision = "N/A"  
        self.loaded_revision = "N/A"   # Révision du fichier tel que lu sur le disque
        self.current_file_path = None  
        self.parse_meta = {}           # Ordre des sections, BOM, fin de ligne, encodage d'origine
        self._decl_index = None        # Index des déclarations (construit à la demande)
        self._decl_info = {}           # nom -> {addr, restr, comment} (déclarations détaillées)
        self._workspace_root = None    # Racine actuelle de l'arborescence
        self._lang_notified = None     # Langue pour laquelle l'avertissement « redémarrage » a été montré
        self.loaded_mtime = None       # Date de modification du fichier à l'ouverture
        self._diff_cache = [None, None, None]
        self.setAcceptDrops(True)
        self.loaded_rev_value = ""     # valeur R255 lue à l'ouverture
        self.current_rev_value = ""    # valeur R255 actuelle (texte en cours)
        self._decl_pos = {}            # {nom: (onglet, ligne)} pour Ctrl+clic
        self.apis = []                 # listes d'autocomplétion (une par éditeur)
        self.api_timer = QTimer(self)
        self.api_timer.setSingleShot(True)
        self.api_timer.setInterval(700)
        self.api_timer.timeout.connect(self.refresh_apis)
        self.problems = []             # résultats de la vérification du code
        self.init_watch()
        self.check_timer = QTimer(self)
        self.check_timer.setSingleShot(True)
        self.check_timer.setInterval(1000)
        self.check_timer.timeout.connect(self.run_check)

        # Version de référence (celle du disque) pour repérer les zones modifiées
        self.baseline = None           # [historique, déclarations, programme]
        self._v30_saved_path = None    # fichier enregistré pendant cette session (bouton d'envoi vers V30_root)
        self._v30_targets = []
        self.secondary = False         # True : fenêtre ouverte via « Ouvrir dans une nouvelle fenêtre »
        self.baseline_full = ""

        # Volet « original » (affiché à la demande, jamais enregistré)
        self.original_editors = []
        self.compare_path = None       # fichier de référence si on compare avec un autre fichier
        self.disk_sections = None      # contenu du fichier ouvert tel que sur le disque
        self.diff_counts = [0, 0, 0]
        self._syncing_scroll = False

        # Vérification de mise à jour
        self._update_worker = None
        self._update_manual = False
        self._update_parent = None
        
        # Paramètres : chargés depuis le fichier .ini (valeurs par défaut sinon)
        self.settings = get_settings()
        self.restore_window_state()
        self.font_family = str(self.settings.value("font_family", DEFAULT_FONT_FAMILY))
        try:
            self.font_size = int(self.settings.value("font_size", DEFAULT_FONT_SIZE))
        except (TypeError, ValueError):
            self.font_size = DEFAULT_FONT_SIZE
        self.font_size = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, self.font_size))

        self.show_whitespace = setting_bool(self.settings.value("show_whitespace", True), True)
        self.wrap_lines = setting_bool(self.settings.value("wrap_lines", True), True)
        self.show_minimap = setting_bool(self.settings.value("show_minimap", True), True)
        self.highlight_caret_line = setting_bool(self.settings.value("highlight_caret_line", True), True)
        self.sync_scroll_enabled = setting_bool(self.settings.value("sync_scroll", True), True)
        self.show_load_message = setting_bool(self.settings.value("show_load_message", True), True)
        self.show_save_message = setting_bool(self.settings.value("show_save_message", True), True)
        # 1.10.0 : vérification des mises à jour au démarrage activée par défaut (une fois, pour tous)
        if not setting_bool(self.settings.value("updates_default_1_10", False), False):
            self.settings.setValue("check_updates_startup", True)
            self.settings.setValue("updates_default_1_10", True)
        self.check_updates_startup = setting_bool(self.settings.value("check_updates_startup", True), True)
        self.language = current_language()   # langue appliquée au démarrage (voir main.py)
        self.default_folder = str(self.settings.value("default_folder", "") or "")
        self.warn_rev_unchanged = setting_bool(self.settings.value("warn_rev_unchanged", True), True)
        self.auto_rev_increment = setting_bool(self.settings.value("auto_rev_increment", False), False)
        self.autocomplete = setting_bool(self.settings.value("autocomplete", True), True)
        self.decl_comment_help = setting_bool(self.settings.value("decl_comment_help", True), True)
        self.auto_spaces = setting_bool(self.settings.value("auto_spaces", False), False)
        self.check_enabled = setting_bool(self.settings.value("check_enabled", True), True)
        self.check_exclusions = str(self.settings.value("check_exclusions", "") or "")
        self.check_unused = setting_bool(self.settings.value("check_unused", True), True)
        self.warn_problems_on_save = setting_bool(self.settings.value("warn_problems_on_save", False), False)
        self.workspace_wanted = setting_bool(self.settings.value("workspace_visible", True), True)
        self.diff_align = setting_bool(self.settings.value("diff_align", True), True)
        self.toolbar_labels = setting_bool(self.settings.value("toolbar_labels", False), False)
        self.toasts = setting_bool(self.settings.value("toasts", True), True)
        import toast
        toast.ENABLED = self.toasts
        self.diff_only_changes = False
        self._align_key = [None, None, None]
        self._filter_key = [None, None, None]
        self.v30_send_enabled = setting_bool(self.settings.value("v30_send_enabled", True), True)
        self.line_sync = setting_bool(self.settings.value("line_sync", True), True)
        self.watch_dblclick = setting_bool(self.settings.value("watch_dblclick", True), True)
        self.open_by_number = setting_bool(self.settings.value("open_by_number", True), True)
        self.mtc_roots = str(self.settings.value("mtc_roots", "") or DEFAULT_SETTINGS["mtc_roots"])
        self.schematics_root = str(self.settings.value("schematics_root", "") or DEFAULT_SETTINGS["schematics_root"])

        self.archive_mode = str(self.settings.value("archive_mode", "ask"))
        if self.archive_mode not in ARCHIVE_MODES:
            self.archive_mode = "ask"
        
        # Stockage des éditeurs de chaque onglet (vue haute et vue basse)
        self.editors_top = []
        self.editors_bottom = []
        self.containers_bottom = []
        self.lexers = []

        # Calcul différé des zones modifiées (évite de recalculer à chaque frappe)
        # Repère DECLARATIONS ajouté ou supprimé : onglets redécoupés sans attendre l'enregistrement
        self._resplitting = False
        self.resplit_timer = QTimer(self)
        self.resplit_timer.setSingleShot(True)
        self.resplit_timer.setInterval(500)
        self.resplit_timer.timeout.connect(lambda: self.resplit_decl_tabs())
        self.diff_timer = QTimer(self)
        self.diff_timer.setSingleShot(True)
        self.diff_timer.setInterval(250)
        self.diff_timer.timeout.connect(self.refresh_diff)
        
        # Widget central et Layout principal
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout(main_widget)
        layout.setContentsMargins(5, 5, 5, 5)

        # Séparation verticale : code en cours (gauche) | original (droite, masqué par défaut)
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(self.main_splitter)
        
        # Système d'onglets du code en cours (Historique, Déclarations, Programme)
        self.tabs = QTabWidget()
        self.main_splitter.addWidget(self.tabs)
        
        self.tab_historique = self.create_split_editor_tab()
        self.tab_declarations = self.create_split_editor_tab()
        self.tab_programme = self.create_split_editor_tab()
        
        self.tabs.addTab(self.tab_historique, tab_names()[0])
        self.tabs.addTab(self.tab_declarations, tab_names()[1])
        self.tabs.addTab(self.tab_programme, tab_names()[2])

        # Onglets de l'original : mêmes trois onglets, en lecture seule
        self.original_tabs = QTabWidget()
        for name in original_tab_names():
            self.original_tabs.addTab(self.create_original_tab(), name)
        self.main_splitter.addWidget(self.original_tabs)
        self.main_splitter.setCollapsible(0, False)
        self.original_tabs.setVisible(False)

        # Petites croix : fermer le fichier (sans quitter), fermer le second fichier en comparaison
        self.btn_close_file = self.make_close_button(tr("close.cross_tip"), self.close_file)
        self.tabs.setCornerWidget(self.btn_close_file, Qt.Corner.TopRightCorner)
        self.btn_close_file.setVisible(False)
        self.btn_close_compare = self.make_close_button(tr("cmp.cross_tip"), self.reset_comparison)
        corner = QWidget()
        clay = QHBoxLayout(corner)
        clay.setContentsMargins(0, 0, 0, 0)
        clay.setSpacing(2)
        for text, tip, direction in (("▲", tr("cmp.prev_change"), -1), ("▼", tr("cmp.next_change"), 1)):
            nav = QToolButton()
            nav.setText(text)
            nav.setAutoRaise(True)
            nav.setFixedSize(22, 22)
            nav.setToolTip(tip)
            nav.setStyleSheet("QToolButton { color: #E65100; font-weight: bold; border: none; }"
                              "QToolButton:hover { background: #FFE0B2; border-radius: 3px; }")
            nav.clicked.connect(lambda _c=False, d=direction: self.goto_change(d, original=True))
            clay.addWidget(nav)
        self.btn_only_changes = QToolButton()
        self.btn_only_changes.setText("≠")
        self.btn_only_changes.setCheckable(True)
        self.btn_only_changes.setAutoRaise(True)
        self.btn_only_changes.setFixedSize(22, 22)
        self.btn_only_changes.setToolTip(tr("cmp.only_changes"))
        self.btn_only_changes.setStyleSheet("QToolButton { color: #E65100; font-weight: bold; border: none; }"
                                            "QToolButton:hover { background: #FFE0B2; border-radius: 3px; }"
                                            "QToolButton:checked { background: #FFCC80; border-radius: 3px; }")
        self.btn_only_changes.toggled.connect(self.toggle_only_changes)
        self.lbl_change_count = QLabel("0")
        self.lbl_change_count.setToolTip(tr("cmp.counter_tip"))
        self.lbl_change_count.setStyleSheet("color: #606060; padding: 0 4px;")
        clay.insertWidget(0, self.lbl_change_count)
        clay.insertWidget(1, self.btn_only_changes)
        clay.addWidget(self.btn_close_compare)
        self.original_tabs.setCornerWidget(corner, Qt.Corner.TopRightCorner)
        self.btn_close_compare.setVisible(False)

        # Onglets liés des deux côtés + défilement synchronisé
        self.tabs.currentChanged.connect(self.on_main_tab_changed)
        self.original_tabs.currentChanged.connect(self.on_original_tab_changed)
        for left, right in zip(self.editors_top, self.original_editors):
            left.verticalScrollBar().valueChanged.connect(
                lambda v, target=right: self.sync_scroll_to(target, v))
            right.verticalScrollBar().valueChanged.connect(
                lambda v, target=left: self.sync_scroll_to(target, v))
            # 1.17.8 : touches, occurrence suivante, aller à la ligne… (pas de valueChanged pour ces défilements)
            left.SCN_UPDATEUI.connect(lambda u, src=left, target=right: self.sync_scroll_from(src, target, u))
            right.SCN_UPDATEUI.connect(lambda u, src=right, target=left: self.sync_scroll_from(src, target, u))

        self.create_menus()
        self.create_toolbar()
        self.create_status_bar()
        self.create_occurrences_dock()
        self.create_workspace_dock()
        self.create_problems_dock()
        self.create_outline_dock()
        self.create_notes_dock()
        QApplication.instance().focusChanged.connect(self.track_editor_focus)
        self.apply_modes()
        self.apply_font(save=False)
        self.update_watermark()

        try:
            import file_assoc
            file_assoc.refresh_if_stale()      # association .mtc dont l'exécutable a disparu (dossier déplacé)
        except Exception:
            pass

        if self.check_updates_startup:
            QTimer.singleShot(1500, lambda: self.check_updates(manual=False))

        # Copie de secours toutes les minutes ; proposition de restauration au démarrage
        self._recovery_busy = False
        self._recovery_timer = QTimer(self)
        self._recovery_timer.timeout.connect(self.autosave_recovery)
        self._recovery_timer.start(60000)
        QTimer.singleShot(1200, self.offer_recovery)

    def create_menus(self):
        menubar = self.menuBar()
        
        file_menu = menubar.addMenu(tr("menu.file"))
        self.action_open = QAction(tr("act.open"), self)
        self.action_open.setShortcut(QKeySequence.StandardKey.Open)
        self.action_open.triggered.connect(self.open_file)
        file_menu.addAction(self.action_open)
        
        self.action_save = QAction(tr("act.save"), self)
        self.action_save.setShortcut(QKeySequence.StandardKey.Save)
        self.action_save.setEnabled(False)
        self.action_save.triggered.connect(self.save_file)
        file_menu.addAction(self.action_save)

        # 1.17.6 : Enregistrer sous (copie de travail d'un programme du réseau, nouveau nom…)
        self.action_save_as = QAction(tr("act.save_as"), self)
        self.action_save_as.setShortcut(QKeySequence.StandardKey.SaveAs)
        self.action_save_as.setToolTip(tr("tip.save_as"))
        self.action_save_as.setEnabled(False)
        self.action_save_as.triggered.connect(self.save_file_as)
        file_menu.addAction(self.action_save_as)

        self.action_close_file = QAction(tr("act.close_file"), self)
        self.action_close_file.setShortcut("Ctrl+W")
        self.action_close_file.setToolTip(tr("tip.close_file"))
        self.action_close_file.triggered.connect(self.close_file)
        file_menu.addAction(self.action_close_file)

        self.action_open_new = QAction(tr("act.open_new"), self)
        self.action_open_new.setToolTip(tr("tip.open_new"))
        self.action_open_new.triggered.connect(self.open_in_new_window)
        file_menu.addAction(self.action_open_new)

        self.recent_menu = file_menu.addMenu(tr("menu.recent"))
        self.recent_menu.setToolTipsVisible(True)          # bulle : chemin complet du fichier
        self.update_recent_menu()
        # encodage : n'est plus affiché dans la barre d'état
        self.encoding_menu = file_menu.addMenu(tr("menu.encoding"))
        self.encoding_menu.aboutToShow.connect(lambda: self.fill_encoding_menu(self.encoding_menu))

        file_menu.addSeparator()
        self.action_print = QAction(tr("act.print"), self)
        self.action_print.setShortcut(QKeySequence.StandardKey.Print)
        self.action_print.setToolTip(tr("tip.print"))
        self.action_print.triggered.connect(lambda: printing.print_program(self))
        file_menu.addAction(self.action_print)
        self.action_export_pdf = QAction(tr("act.export_pdf"), self)
        self.action_export_pdf.setToolTip(tr("tip.export_pdf"))
        self.action_export_pdf.triggered.connect(lambda: printing.export_pdf(self))
        file_menu.addAction(self.action_export_pdf)

        self.action_dossier = QAction(tr("act.dossier"), self)
        self.action_dossier.setToolTip(tr("tip.dossier"))
        self.action_dossier.triggered.connect(lambda: dossier.export_dossier(self))
        file_menu.addAction(self.action_dossier)
        self.action_schematics = QAction(make_icon("schema"), tr("act.schematics"), self)
        self.action_schematics.setToolTip(tr("tip.schematics"))
        self.action_schematics.triggered.connect(self.open_schematics)
        file_menu.addAction(self.action_schematics)

        file_menu.addSeparator()
        self.action_quit = QAction(tr("act.quit"), self)
        self.action_quit.setShortcut(QKeySequence.StandardKey.Quit)
        self.action_quit.triggered.connect(self.close)
        file_menu.addAction(self.action_quit)
        
        edit_menu = menubar.addMenu(tr("menu.edit"))
        self.action_search = QAction(tr("act.search"), self)
        self.action_search.setShortcut(QKeySequence.StandardKey.Find)
        self.action_search.triggered.connect(self.show_search_panel)
        edit_menu.addAction(self.action_search)

        self.action_replace = QAction(tr("act.replace"), self)
        self.action_replace.setShortcut("Ctrl+H")
        self.action_replace.setToolTip(tr("tip.replace"))
        self.action_replace.triggered.connect(self.show_replace)
        edit_menu.addAction(self.action_replace)
        edit_menu.addSeparator()
        
        self.action_copy = QAction(tr("act.copy"), self)
        self.action_copy.setShortcut(QKeySequence.StandardKey.Copy)
        self.action_copy.triggered.connect(self.copy_selection)
        edit_menu.addAction(self.action_copy)

        edit_menu.addSeparator()
        self.action_undo = QAction(make_icon("undo"), tr("act.undo"), self)
        self.action_undo.setToolTip(tr("tip.undo"))
        self.action_undo.triggered.connect(lambda: self.editor_command("undo"))
        edit_menu.addAction(self.action_undo)
        self.action_redo = QAction(make_icon("redo"), tr("act.redo"), self)
        self.action_redo.setToolTip(tr("tip.redo"))
        self.action_redo.triggered.connect(lambda: self.editor_command("redo"))
        edit_menu.addAction(self.action_redo)

        edit_menu.addSeparator()
        self.action_bookmark = QAction(tr("act.bookmark"), self)
        self.action_bookmark.setShortcut("Ctrl+F2")
        self.action_bookmark.triggered.connect(lambda: self.toggle_bookmark())
        edit_menu.addAction(self.action_bookmark)
        self.action_bookmark_next = QAction(tr("act.bookmark_next"), self)
        self.action_bookmark_next.setShortcut("F2")
        self.action_bookmark_next.triggered.connect(lambda: self.goto_bookmark(True))
        edit_menu.addAction(self.action_bookmark_next)
        self.action_bookmark_prev = QAction(tr("act.bookmark_prev"), self)
        self.action_bookmark_prev.setShortcut("Shift+F2")
        self.action_bookmark_prev.triggered.connect(lambda: self.goto_bookmark(False))
        edit_menu.addAction(self.action_bookmark_prev)
        self.action_bookmark_clear = QAction(tr("act.bookmark_clear"), self)
        self.action_bookmark_clear.triggered.connect(self.clear_bookmarks)
        edit_menu.addAction(self.action_bookmark_clear)

        edit_menu.addSeparator()
        self.action_insert_decl = QAction(make_icon("decl"), tr("act.insert_decl"), self)
        self.action_insert_decl.triggered.connect(self.insert_declarations_marker)
        edit_menu.addAction(self.action_insert_decl)


        edit_menu.addSeparator()
        self.action_settings = QAction(tr("act.settings"), self)
        self.action_settings.triggered.connect(self.open_settings)
        edit_menu.addAction(self.action_settings)
        
        view_menu = menubar.addMenu(tr("menu.view"))
        view_anchor = view_menu.addSeparator()        # les actions de la barre d'outils sont insérées avant (voir plus bas)
        self.action_toggle_edit = QAction(make_icon("pencil"), tr("act.edit_mode"), self, checkable=True)
        self.action_toggle_edit.setChecked(False)
        self.action_toggle_edit.setShortcut("Ctrl+E")
        self.action_toggle_edit.setToolTip(tr("tip.edit_mode"))
        self.action_toggle_edit.triggered.connect(self.on_toggle_edit_triggered)

        self.action_toggle_split = QAction(make_icon("split"), tr("act.split"), self, checkable=True)
        self.action_toggle_split.setToolTip(tr("act.split"))
        self.action_toggle_split.setChecked(False)
        self.action_toggle_split.triggered.connect(self.on_toggle_split_triggered)

        self.action_workspace = QAction(tr("act.workspace"), self, checkable=True)
        self.action_workspace.triggered.connect(self.toggle_workspace)
        self.addAction(self.action_workspace)           # réglage : Édition > Paramètres > Fichiers

        self.action_toggle_original = QAction(make_icon("original"), tr("act.original"), self, checkable=True)
        self.action_toggle_original.setToolTip(tr("act.original"))
        self.action_toggle_original.setChecked(False)
        self.action_toggle_original.triggered.connect(self.toggle_original)

        self.action_compare_file = QAction(tr("act.compare_file"), self)
        self.action_compare_file.setShortcut("Ctrl+Shift+D")
        self.action_compare_file.setToolTip(tr("tip.compare_file"))
        self.action_compare_file.triggered.connect(lambda *_: self.compare_with_file())
        view_menu.addAction(self.action_compare_file)
        self.action_compare_reset = QAction(tr("act.compare_reset"), self)
        self.action_compare_reset.setEnabled(False)
        self.action_compare_reset.triggered.connect(self.reset_comparison)
        view_menu.addAction(self.action_compare_reset)
        self.action_change_report = QAction(tr("act.change_report"), self)
        self.action_change_report.setToolTip(tr("tip.change_report"))
        self.action_change_report.triggered.connect(lambda: show_change_report(self))
        view_menu.addAction(self.action_change_report)
        self.action_report_tb = QAction(make_icon("report"), tr("act.change_report").rstrip("."), self)
        self.action_report_tb.setToolTip(tr("tip.change_report"))
        self.action_report_tb.triggered.connect(lambda: show_change_report(self))
        self.action_bm_next_tb = QAction(make_icon("bm_next"), tr("act.bookmark_next"), self)
        self.action_bm_next_tb.setToolTip(tr("act.bookmark_next") + " (F2)")
        self.action_bm_next_tb.triggered.connect(lambda: self.goto_bookmark(True))
        self.action_bm_prev_tb = QAction(make_icon("bm_prev"), tr("act.bookmark_prev"), self)
        self.action_bm_prev_tb.setToolTip(tr("act.bookmark_prev") + " (Maj+F2)")
        self.action_bm_prev_tb.triggered.connect(lambda: self.goto_bookmark(False))

        self.action_sync_scroll = QAction(tr("act.sync"), self, checkable=True)
        self.action_sync_scroll.setChecked(self.sync_scroll_enabled)
        self.action_sync_scroll.triggered.connect(self.toggle_sync_scroll)
        view_menu.addAction(self.action_sync_scroll)

        view_menu.addSeparator()
        self.action_problems = QAction(tr("act.problems"), self)
        self.action_problems.setShortcut("F8")
        self.action_problems.triggered.connect(self.show_problems_panel)
        view_menu.addAction(self.action_problems)

        self.action_grafcets = QAction(make_icon("grafcet"), tr("act.grafcets"), self)
        self.action_grafcets.setShortcut("F9")
        self.action_grafcets.setToolTip(tr("tip.grafcets"))
        self.action_grafcets.triggered.connect(self.show_grafcets)

        self.action_mnemonics = QAction(make_icon("table"), tr("act.mnemonics"), self)
        self.action_mnemonics.setShortcut("Ctrl+Shift+M")
        self.action_mnemonics.setToolTip(tr("tip.mnemonics"))
        self.action_mnemonics.triggered.connect(self.show_mnemonics)

        self.action_readings = QAction(make_icon("readings"), tr("act.readings"), self)
        self.action_readings.setShortcut("Ctrl+Shift+R")
        self.action_readings.setToolTip(tr("tip.readings"))
        self.action_readings.triggered.connect(self.show_readings)

        self.action_exec_menu = QAction(tr("act.exec_menu"), self)
        self.action_exec_menu.setToolTip(tr("tip.exec_menu"))
        self.action_exec_menu.setStatusTip(tr("tip.exec_menu"))
        self.action_exec_menu.triggered.connect(lambda *_: self.open_exec_screens())

        self.action_outline = QAction(make_icon("outline"), tr("act.outline"), self, checkable=True)
        self.action_outline.setShortcut("Ctrl+Shift+O")
        self.action_outline.setToolTip(tr("tip.outline"))
        self.action_outline.triggered.connect(self.toggle_outline)

        self.action_notes = QAction(make_icon("note"), tr("act.notes"), self, checkable=True)
        self.action_notes.setToolTip(tr("tip.notes"))
        self.action_notes.triggered.connect(self.toggle_notes)
        view_menu.addAction(self.action_notes)

        self.action_outline_mark = QAction(make_icon("mark"), tr("act.outline_mark"), self)
        self.action_outline_mark.setShortcut("Ctrl+Shift+B")
        self.action_outline_mark.setToolTip(tr("tip.outline_mark"))
        self.action_outline_mark.triggered.connect(lambda: self.format_outline_marker(1))
        edit_menu.insertAction(self.action_insert_decl, self.action_outline_mark)

        self.action_outline_mark2 = QAction(make_icon("mark2"), tr("act.outline_mark2"), self)
        self.action_outline_mark2.setShortcut("Ctrl+Alt+B")
        self.action_outline_mark2.setToolTip(tr("tip.outline_mark2"))
        self.action_outline_mark2.triggered.connect(lambda: self.format_outline_marker(2))
        edit_menu.insertAction(self.action_insert_decl, self.action_outline_mark2)

        self.action_recheck = QAction(
            self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload), tr("act.recheck"), self)
        self.action_recheck.setShortcut("F5")
        self.action_recheck.setToolTip(tr("tip.recheck"))
        self.action_recheck.triggered.connect(self.refresh_check)
        view_menu.addAction(self.action_recheck)

        self.action_next_change = QAction(tr("act.next_change"), self)
        self.action_next_change.setShortcut("F7")
        self.action_next_change.triggered.connect(lambda: self.goto_change(1))
        view_menu.addAction(self.action_next_change)

        self.action_prev_change = QAction(tr("act.prev_change"), self)
        self.action_prev_change.setShortcut("Shift+F7")
        self.action_prev_change.triggered.connect(lambda: self.goto_change(-1))
        view_menu.addAction(self.action_prev_change)
        view_menu.addSeparator()

        self.action_toggle_whitespace = QAction(tr("act.whitespace"), self, checkable=True)
        self.action_toggle_whitespace.setChecked(self.show_whitespace)
        self.action_toggle_whitespace.setShortcut("Ctrl+Shift+W")
        self.action_toggle_whitespace.triggered.connect(self.toggle_whitespace)
        self.addAction(self.action_toggle_whitespace)   # réglage : Édition > Paramètres > Affichage (raccourci conservé)
        
        view_menu.addSeparator()
        self.action_font = QAction(tr("act.font"), self)
        self.action_font.triggered.connect(self.choose_font)
        view_menu.addAction(self.action_font)

        self.action_zoom_in = QAction(tr("act.zoom_in"), self)
        self.action_zoom_in.setShortcuts([
            QKeySequence(QKeySequence.StandardKey.ZoomIn),
            QKeySequence("Ctrl+="),
        ])
        self.action_zoom_in.triggered.connect(lambda: self.change_font_size(1))
        view_menu.addAction(self.action_zoom_in)

        self.action_zoom_out = QAction(tr("act.zoom_out"), self)
        self.action_zoom_out.setShortcuts([
            QKeySequence(QKeySequence.StandardKey.ZoomOut),
            QKeySequence("Ctrl+-"),
        ])
        self.action_zoom_out.triggered.connect(lambda: self.change_font_size(-1))
        view_menu.addAction(self.action_zoom_out)

        self.action_zoom_reset = QAction(tr("act.zoom_reset"), self)
        self.action_zoom_reset.setShortcut("Ctrl+0")
        self.action_zoom_reset.triggered.connect(self.reset_font)
        view_menu.addAction(self.action_zoom_reset)

        view_menu.addSeparator()
        self.action_clear_watch = QAction(tr("act.clear_watch"), self)
        self.action_clear_watch.setToolTip(tr("tip.clear_watch"))
        self.action_clear_watch.setEnabled(False)
        self.action_clear_watch.triggered.connect(self.clear_watch)
        view_menu.addAction(self.action_clear_watch)

        # Regroupement en tête du menu : tout ce qui figure dans la barre d'outils, dans le même ordre
        for act in (self.action_toggle_edit, self.action_outline, self.action_grafcets, self.action_mnemonics,
                    self.action_readings, self.action_exec_menu, self.action_toggle_split,
                    self.action_toggle_original):
            view_menu.insertAction(view_anchor, act)
        # 1.14.0 : aperçu des menus de l'écran de l'automate, juste après les mnémoniques
        self.action_operator_menus = QAction(tr("act.operator_menus"), self)
        self.action_operator_menus.setToolTip(tr("tip.operator_menus"))
        self.action_operator_menus.triggered.connect(self.show_operator_menus)
        view_menu.insertAction(self.action_readings, self.action_operator_menus)
        
        self.create_compile_menu(menubar)          # menu Compilation (ui_compile.py)

        about_menu = menubar.addMenu(tr("menu.about"))
        self.action_help = QAction(tr("act.help"), self)
        self.action_help.setShortcut(QKeySequence.StandardKey.HelpContents)
        self.action_help.triggered.connect(lambda *_: self.show_help())
        about_menu.addAction(self.action_help)
        self.action_help_mtc90 = QAction(tr("act.help_mtc90"), self)
        self.action_help_mtc90.triggered.connect(lambda *_: self.show_help("mtc90"))
        about_menu.addAction(self.action_help_mtc90)
        self.action_help_mtc8086 = QAction(tr("act.help_mtc8086"), self)
        self.action_help_mtc8086.triggered.connect(lambda *_: self.show_help("mtc8086"))
        about_menu.insertAction(self.action_help_mtc90, self.action_help_mtc8086)
        about_menu.addSeparator()

        self.action_about = QAction(tr("act.about", app=APP_NAME), self)
        self.action_about.triggered.connect(self.show_about_dialog)
        about_menu.addAction(self.action_about)

        self.action_changelog = QAction(tr("act.changelog"), self)
        self.action_changelog.triggered.connect(self.show_changelog)
        about_menu.addAction(self.action_changelog)

        about_menu.addSeparator()
        self.action_check_update = QAction(tr("act.check_update"), self)
        self.action_check_update.triggered.connect(lambda: self.check_updates(manual=True))
        about_menu.addAction(self.action_check_update)

    def make_close_button(self, tip, slot):
        """Petite croix discrète (coin des onglets)."""
        btn = QToolButton()
        btn.setText("✕")
        btn.setAutoRaise(True)
        btn.setFixedSize(22, 22)
        btn.setToolTip(tip)
        btn.setStyleSheet("QToolButton { color: #707070; font-weight: bold; border: none; }"
                          "QToolButton:hover { color: #FFFFFF; background: #C62828; border-radius: 3px; }")
        btn.clicked.connect(slot)
        return btn

    def create_toolbar(self):
        """Barre d'outils sous le menu : crayon (mode édition) et repères DECLARATIONS / INITIALIZATION."""
        self.toolbar = QToolBar(tr("toolbar.title"), self)
        self.toolbar.setMovable(False)
        self.toolbar.setIconSize(QSize(28, 28))
        self.toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.toolbar.addAction(self.action_toggle_edit)
        self.toolbar.addAction(self.action_undo)
        self.toolbar.addAction(self.action_redo)
        self.toolbar.addSeparator()
        self.toolbar.addAction(self.action_insert_decl)
        self.toolbar.addAction(self.action_outline_mark)
        self.toolbar.addAction(self.action_outline_mark2)
        self.toolbar.addSeparator()
        self.toolbar.addAction(self.action_grafcets)
        self.toolbar.addAction(self.action_mnemonics)
        self.toolbar.addAction(self.action_readings)
        self.toolbar.addAction(self.action_notes)
        self.toolbar.addAction(self.action_schematics)
        self.toolbar.addSeparator()
        self.toolbar.addAction(self.action_toggle_split)
        self.toolbar.addAction(self.action_toggle_original)
        self.toolbar.addAction(self.action_report_tb)
        self.toolbar.addSeparator()
        self.toolbar.addAction(self.action_exec_screens)   # visible quand un programme est ouvert
        self.toolbar.addAction(self.action_p86)            # visible si le dossier contient des .P86
        self.act_bm_sep = self.toolbar.addSeparator()
        self.toolbar.addAction(self.action_bm_prev_tb)
        self.toolbar.addAction(self.action_bm_next_tb)
        self.action_report_tb.setVisible(False)
        for act in (self.act_bm_sep, self.action_bm_prev_tb, self.action_bm_next_tb):
            act.setVisible(False)

        # Bouton « V30_root » à l'extrême droite : ouvre le dossier dans l'explorateur
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.toolbar.addWidget(spacer)
        self.btn_v30 = QToolButton()
        self.btn_v30.setText(" " + V30_ROOT_LABEL)
        self.btn_v30.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon))
        self.btn_v30.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_v30.setToolTip(tr("tip.v30_folder", path=V30_ROOT))
        self.btn_v30.clicked.connect(self.open_v30_root)
        self.btn_v30_send = QToolButton()
        self.btn_v30_send.setText(" " + tr("v30.send_button"))
        self.btn_v30_send.setIcon(self.tinted_folder_icon("#EF6C00"))
        self.btn_v30_send.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.btn_v30_send.clicked.connect(self.send_to_v30)
        self.act_v30_send = self.toolbar.addWidget(self.btn_v30_send)
        self.act_v30_send.setVisible(False)
        self.toolbar.addWidget(self.btn_v30)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.toolbar)
        self.apply_toolbar_style()

    def create_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        self.lbl_cursor = QLabel(tr("status.cursor", line=1, total=1))
        self.status_bar.addWidget(self.lbl_cursor)
        # 1.17.7 : barre de chargement d'un programme (étape en cours), cachée en dehors d'un chargement
        from PyQt6.QtWidgets import QProgressBar
        self.load_bar = QProgressBar()
        self.load_bar.setFixedWidth(260)
        self.load_bar.setTextVisible(True)
        self.load_bar.setVisible(False)
        self.status_bar.addWidget(self.load_bar)
        self.status_bar.addPermanentWidget(QLabel("|"))
        
        self.lbl_font = QLabel(tr("status.font", family=self.font_family, size=self.font_size))
        self.status_bar.addPermanentWidget(self.lbl_font)
        self.lbl_font.setVisible(False)            # police et encodage : plus affichés (Paramètres, menu Fichier)
        
        self.lbl_encoding = QLabel(tr("status.encoding", enc="-"))
        self.lbl_encoding.setToolTip(tr("enc.tip"))
        self.lbl_encoding.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.lbl_encoding.customContextMenuRequested.connect(
            lambda pos: self.show_encoding_menu(self.lbl_encoding.mapToGlobal(pos)))
        self.status_bar.addPermanentWidget(self.lbl_encoding)
        self.lbl_encoding.setVisible(False)
        
        # EPROM à programmer (MTC série 80 et 86) : type, adresse de début, remplissage (update_eprom_label)
        self.lbl_eprom = QLabel("")
        self.lbl_eprom.setVisible(False)
        self.status_bar.addPermanentWidget(self.lbl_eprom)
        self.sep_eprom = QLabel("|")
        self.sep_eprom.setVisible(False)
        self.status_bar.addPermanentWidget(self.sep_eprom)

        self.lbl_revision = ClickLabel(" R255 : N/A ")
        self.lbl_revision.doubleClicked.connect(self.goto_revision_line)
        self.status_bar.addPermanentWidget(self.lbl_revision)
        self.status_bar.addPermanentWidget(QLabel("|"))

        self.btn_problems = QPushButton("")
        self.btn_problems.setFlat(True)
        self.btn_problems.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_problems.clicked.connect(self.show_problems_panel)
        self.status_bar.addPermanentWidget(self.btn_problems)
        self.status_bar.addPermanentWidget(QLabel("|"))
        
        self.btn_watch = QPushButton("")
        self.btn_watch.setFlat(True)
        self.btn_watch.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_watch.setToolTip(tr("watch.tip"))
        self.btn_watch.clicked.connect(self.clear_watch)
        self.btn_watch.setVisible(False)
        self.status_bar.addPermanentWidget(self.btn_watch)

        self.lbl_mode = QLabel(tr("status.mode_view"))
        self.status_bar.addPermanentWidget(self.lbl_mode)
        self.status_bar.addPermanentWidget(QLabel("|"))

        self.lbl_version = QLabel(f" v{__version__} ")
        self.lbl_version.setToolTip(f"{APP_NAME} - version {__version__} ({BUILD_DATE})")
        self.status_bar.addPermanentWidget(self.lbl_version)
