"""Outils et fenêtres annexes : espace de travail, mnémoniques, relevés, grafcets, plan, aide, mises à jour."""
from ui_common import *
from version import __version__
from ui_widgets import *


def app_icon():
    """Icône de l'application (celle de la fenêtre, sinon icon.png)."""
    icon = QApplication.windowIcon()
    if icon.isNull():
        path = resource_path("icon.png")
        if os.path.exists(path):
            icon = QIcon(path)
    return icon


def _mtc_icon_provider():
    """Fournisseur d'icônes de l'arborescence : les programmes .MTC prennent l'icône de MTC Notepad."""
    from PyQt6.QtWidgets import QFileIconProvider

    class MtcIconProvider(QFileIconProvider):
        def icon(self, info):
            if isinstance(info, QFileIconProvider.IconType):
                return super().icon(info)
            try:
                if info.isFile() and info.suffix().upper() == "MTC":
                    ic = app_icon()
                    if not ic.isNull():
                        return ic
            except Exception:
                pass
            return super().icon(info)

    return MtcIconProvider()


from PyQt6.QtWidgets import QHeaderView, QStyledItemDelegate


TITLE_PAD = " " * 9          # titre R : espaces de part et d'autre du texte


class _DateOnlyDelegate(QStyledItemDelegate):
    """Colonne « date » de l'arborescence : la date seule (jj/mm/aaaa), en gris, pour les fichiers."""

    def displayText(self, value, locale):
        try:
            return value.toString("dd/MM/yyyy")
        except Exception:
            text = str(value or "")
            return text.split(" ")[0]

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.palette.setColor(option.palette.ColorRole.Text, QColor("#777777"))
        try:
            if index.model().isDir(index.siblingAtColumn(0)):
                option.text = ""                     # dossiers : pas de date
        except Exception:
            pass


class ToolsMixin:
    # ------------------------------------------------------------------
    # Espace de travail : arborescence du dossier du fichier ouvert
    # ------------------------------------------------------------------
    def create_workspace_dock(self):
        self.workspace_dock = QDockWidget(tr("dock.workspace"), self)
        self.workspace_dock.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)

        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(4, 4, 4, 4)

        self.lbl_workspace = QLabel("")
        self.lbl_workspace.setWordWrap(True)
        lay.addWidget(self.lbl_workspace)

        self.fs_model = QFileSystemModel(self)
        self._mtc_icons = _mtc_icon_provider()           # gardé en vie : le modèle ne le possède pas
        self.fs_model.setIconProvider(self._mtc_icons)
        self.fs_model.setNameFilters(WORKSPACE_FILTERS)
        self.fs_model.setNameFilterDisables(False)   # masque les fichiers non MTC (dossiers conservés)

        self.workspace_tree = QTreeView()
        self.workspace_tree.setModel(self.fs_model)
        for col in (1, 2):                           # taille, type ; la date des fichiers reste affichée
            self.workspace_tree.hideColumn(col)
        self.workspace_tree.setHeaderHidden(True)
        self.workspace_tree.header().setStretchLastSection(False)
        self.workspace_tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.workspace_tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.workspace_tree.setItemDelegateForColumn(3, _DateOnlyDelegate(self.workspace_tree))
        self.workspace_tree.doubleClicked.connect(self.on_workspace_double_click)
        self.workspace_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.workspace_tree.customContextMenuRequested.connect(self.on_workspace_menu)

        # Fichiers du dossier du programme, rangés par rôle (project_files.py)
        files_box = QWidget()
        fl = QVBoxLayout(files_box)
        fl.setContentsMargins(0, 0, 0, 0)
        head = QHBoxLayout()
        self.lbl_project_files = QLabel("")
        self.lbl_project_files.setWordWrap(True)
        head.addWidget(self.lbl_project_files, 1)
        btn_refresh = QToolButton()
        btn_refresh.setText("⟳")
        btn_refresh.setToolTip(tr("pf.refresh"))
        btn_refresh.clicked.connect(self.update_project_files)
        head.addWidget(btn_refresh)
        fl.addLayout(head)
        self.project_files = QTreeWidget()
        self.project_files.setColumnCount(2)
        self.project_files.setHeaderHidden(True)
        self.project_files.setRootIsDecorated(True)
        self.project_files.itemActivated.connect(self.on_project_file)
        self.project_files.itemDoubleClicked.connect(self.on_project_file)
        self.project_files.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.project_files.customContextMenuRequested.connect(self.on_project_files_menu)
        fl.addWidget(self.project_files, 1)
        self.lbl_hidden_files = QLabel("")
        self.lbl_hidden_files.setStyleSheet("color:#777777;")
        self.lbl_hidden_files.setWordWrap(True)
        fl.addWidget(self.lbl_hidden_files)

        ws_split = QSplitter(Qt.Orientation.Vertical)
        ws_split.addWidget(self.workspace_tree)
        ws_split.addWidget(files_box)
        ws_split.setSizes([260, 420])
        lay.addWidget(ws_split, 1)
        self.ws_split = ws_split

        # rien d'ouvert : espace de travail vide, avec un bouton pour ouvrir un programme
        self.btn_ws_open = QPushButton(tr("ws.open"))
        self.btn_ws_open.setToolTip(tr("ws.open_tip"))
        self.btn_ws_open.clicked.connect(lambda *_: self.open_file())
        lay.addWidget(self.btn_ws_open)
        lay.addStretch(0)
        self._text_windows = []

        self.workspace_dock.setWidget(container)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.workspace_dock)

        # La case du menu suit l'affichage du panneau (y compris la croix de fermeture)
        self.workspace_dock.visibilityChanged.connect(self.on_workspace_visibility)
        self.workspace_dock.setVisible(self.workspace_wanted)
        self.action_workspace.setChecked(self.workspace_wanted)
        self.update_workspace()

    def workspace_root(self):
        """Dossier du fichier ouvert, sinon dossier de travail par défaut, sinon dossier personnel."""
        if self.current_file_path:
            folder = os.path.dirname(os.path.abspath(self.current_file_path))
            current = self._workspace_root
            if current:
                # Fichier situé dans la racine actuelle : on garde la racine
                # (sinon on ne pourrait plus remonter dans l'arborescence)
                try:
                    if os.path.normcase(os.path.commonpath([current, folder])) == os.path.normcase(current):
                        return current
                except ValueError:
                    pass
            return folder
        if self.default_folder and os.path.isdir(self.default_folder):
            return self.default_folder
        return os.path.expanduser("~")

    def update_workspace(self):
        if hasattr(self, "update_note"):
            self.update_note()                      # bloc-notes du numéro de MTC ouvert
        if not hasattr(self, "workspace_tree"):
            return
        has_file = bool(self.current_file_path)
        self.ws_split.setVisible(has_file)
        self.btn_ws_open.setVisible(not has_file)
        if not has_file:
            self.lbl_workspace.setText(tr("ws.empty"))
            if hasattr(self, "project_files"):
                self.project_files.clear()
            return
        root = self.workspace_root()
        root_changed = os.path.normcase(root) != os.path.normcase(getattr(self, "_ws_fitted_root", "") or "")
        self._workspace_root = root
        self.fs_model.setRootPath(root)
        self.workspace_tree.setRootIndex(self.fs_model.index(root))
        self.lbl_workspace.setText(f"<b>{html.escape(os.path.basename(root) or root)}</b><br><small>{html.escape(root)}</small>")
        if self.current_file_path:
            idx = self.fs_model.index(os.path.abspath(self.current_file_path))
            if idx.isValid():
                self.workspace_tree.setCurrentIndex(idx)
                self.workspace_tree.scrollTo(idx)
        self.update_project_files()
        if root_changed:
            self._ws_fitted_root = root
            QTimer.singleShot(0, lambda r=root: self.fit_workspace_top(r))

    def fit_workspace_top(self, root):
        """Hauteur de la zone haute ajustée au nombre de fichiers .MTC (et de dossiers) affichés."""
        try:
            names = os.listdir(root)
        except OSError:
            return
        n = sum(1 for x in names if x.upper().endswith(".MTC") or os.path.isdir(os.path.join(root, x)))
        row = self.workspace_tree.sizeHintForRow(0)
        if row <= 0:
            row = self.workspace_tree.fontMetrics().height() + 6
        total = sum(self.ws_split.sizes()) or self.ws_split.height()
        if total <= 0:
            return
        top = int(min(max(n, 1) * row + 12, total * 0.5))
        self.ws_split.setSizes([top, max(80, total - top)])

    # --- fichiers du programme, par rôle ---
    def update_project_files(self):
        import project_files as pf
        if not hasattr(self, "project_files"):
            return
        tree = self.project_files
        if not hasattr(self, "_pf_open"):
            self._pf_open = {}
            tree.itemExpanded.connect(lambda it: self._pf_open.__setitem__(it.data(0, Qt.ItemDataRole.UserRole + 1), True))
            tree.itemCollapsed.connect(lambda it: self._pf_open.__setitem__(it.data(0, Qt.ItemDataRole.UserRole + 1), False))
        tree.clear()
        folder = self.program_folder() if self.current_file_path else ""
        if not folder:
            self.lbl_project_files.setText(tr("pf.none"))
            self.lbl_hidden_files.setText("")
            return
        groups, hidden = pf.scan_folder(folder)
        self.lbl_project_files.setText(tr("pf.header", folder=html.escape(os.path.basename(folder) or folder)))
        current = os.path.normcase(os.path.abspath(self.current_file_path))
        bold = QFont()
        bold.setBold(True)
        grey = QBrush(QColor("#777777"))
        for key in pf.CATEGORY_KEYS:
            if key == "prog":                  # les programmes .MTC sont déjà dans l'arborescence du haut
                continue
            rows = groups.get(key) or []
            if not rows:
                continue
            top = QTreeWidgetItem([f"{tr('pf.' + key)} ({len(rows)})", ""])
            top.setFont(0, bold)
            top.setToolTip(0, tr("pf.tip_" + key))
            top.setFlags(top.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            top.setData(0, Qt.ItemDataRole.UserRole + 1, key)
            tree.addTopLevelItem(top)
            top.setFirstColumnSpanned(True)        # le titre de rubrique n'élargit pas la colonne des noms
            for name, path, size, mtime in rows:
                date = datetime.datetime.fromtimestamp(mtime).strftime("%d/%m/%Y") if mtime else ""
                it = QTreeWidgetItem([name, date])
                it.setData(0, Qt.ItemDataRole.UserRole, (path, key))
                it.setForeground(1, grey)
                it.setToolTip(0, tr("pf.tip_file", path=html.escape(path), size=f"{size:,}".replace(",", " "),
                                    date=date, kind=tr("pf." + key),
                                    action=tr("pf.open_" + pf.open_mode(key, name))))
                if key == "prog" and name.upper().endswith(".MTC"):
                    it.setIcon(0, app_icon())
                if os.path.normcase(path) == current:
                    it.setFont(0, bold)
                top.addChild(it)
            top.setExpanded(self._pf_open.get(key, False))   # groupes fermés par défaut ; état conservé
        # colonne des noms ajustée aux noms de fichiers seuls : la date suit de près le nom
        from PyQt6.QtGui import QFontMetrics
        fm_b, fm = QFontMetrics(bold), tree.fontMetrics()
        width = 0
        for i in range(tree.topLevelItemCount()):
            top = tree.topLevelItem(i)
            for j in range(top.childCount()):
                it = top.child(j)
                f = fm_b if it.font(0).bold() else fm
                width = max(width, f.horizontalAdvance(it.text(0)))
        if width:
            tree.setColumnWidth(0, width + tree.indentation() + tree.iconSize().width() + 24)
        self.lbl_hidden_files.setText(tr("pf.hidden", n=hidden) if hidden else "")

    def on_project_file(self, item, _col=0):
        import project_files as pf
        data = item.data(0, Qt.ItemDataRole.UserRole) if item is not None else None
        if not data:
            return
        path, key = data
        mode = pf.open_mode(key, os.path.basename(path))
        if mode == "main":
            if os.path.normcase(os.path.abspath(path)) == os.path.normcase(os.path.abspath(self.current_file_path or "")):
                return
            if self.confirm_discard_changes():
                self.load_file(path)
        elif mode == "plm":
            self.open_p86(path)
        else:
            self.open_text_file(path)

    def open_text_file(self, path):
        from text_window import TextWindow
        path = os.path.abspath(path)
        for w in list(self._text_windows):
            try:
                if os.path.normcase(w.path) == os.path.normcase(path):
                    w.show()
                    w.raise_()
                    w.activateWindow()
                    return w
            except RuntimeError:
                self._text_windows.remove(w)
        try:
            w = TextWindow(self, path)
        except Exception as e:
            QMessageBox.critical(self, tr("common.error"), str(e))
            return None
        self._text_windows.append(w)
        w.show()
        return w

    def toggle_workspace(self, checked):
        self.workspace_wanted = checked
        self.workspace_dock.setVisible(checked)
        self.settings.setValue("workspace_visible", checked)
        self.settings.sync()

    def on_workspace_visibility(self, visible):
        if not self.isVisible() or getattr(self, "_closing", False):   # fermeture : ne pas mémoriser « masqué »
            return
        if self.action_workspace.isChecked() != visible:
            self.action_workspace.setChecked(visible)
            self.workspace_wanted = visible
            self.settings.setValue("workspace_visible", visible)
            self.settings.sync()

    # --- schémas électriques (dossier DAO du MTC ouvert) ---
    def open_schematics(self):
        import schematics
        root = getattr(self, "schematics_root", "") or schematics.DEFAULT_ROOT
        if not os.path.isdir(root):
            QMessageBox.warning(self, tr("act.schematics"), tr("schem.no_root", root=root))
            return
        folder, found = schematics.schematics_folder(self.current_file_path or "", root)
        if self.current_file_path and not found:
            self.status_bar.showMessage(tr("schem.not_found", num=schematics.mtc_number(self.current_file_path),
                                           folder=folder), 8000)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    # --- clic droit dans l'espace de travail : ouvrir le dossier dans l'explorateur ---
    @staticmethod
    def reveal_in_explorer(path):
        """Ouvre le dossier dans l'explorateur ; pour un fichier, l'explorateur le sélectionne (Windows)."""
        path = os.path.abspath(path)
        if os.path.isfile(path) and sys.platform == "win32":
            try:
                import subprocess
                subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
                return
            except OSError:
                pass
        folder = path if os.path.isdir(path) else os.path.dirname(path)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    def _workspace_menu(self, global_pos, path):
        menu = QMenu(self)
        if path and os.path.isfile(path) and path.upper().endswith((".MTC", ".NEW", ".OLD")) \
                and self.current_file_path \
                and os.path.normcase(os.path.abspath(path)) != os.path.normcase(os.path.abspath(self.current_file_path)):
            # un autre programme est ouvert : comparaison, le fichier choisi à droite (volet Original)
            a = menu.addAction(tr("ws.compare_with", name=os.path.basename(path)))
            a.triggered.connect(lambda: self.compare_with_file(path))
            menu.addSeparator()
        folder = path if path and os.path.isdir(path) else (os.path.dirname(path) if path else self._workspace_root)
        if folder:
            b = menu.addAction(tr("ws.open_folder"))
            b.setToolTip(folder)
            b.triggered.connect(lambda: self.reveal_in_explorer(folder))
        root = getattr(self, "_workspace_root", "")
        if root and os.path.normcase(root) != os.path.normcase(folder or ""):
            c = menu.addAction(tr("ws.open_root"))
            c.triggered.connect(lambda: self.reveal_in_explorer(root))
        if not menu.isEmpty():
            menu.exec(global_pos)

    def on_workspace_menu(self, pos):
        idx = self.workspace_tree.indexAt(pos)
        path = self.fs_model.filePath(idx) if idx.isValid() else ""
        self._workspace_menu(self.workspace_tree.viewport().mapToGlobal(pos), path)

    def on_project_files_menu(self, pos):
        item = self.project_files.itemAt(pos)
        data = item.data(0, Qt.ItemDataRole.UserRole) if item is not None else None
        path = data[0] if data else (self.program_folder() if self.current_file_path else "")
        self._workspace_menu(self.project_files.viewport().mapToGlobal(pos), path)

    def on_workspace_double_click(self, index):
        path = self.fs_model.filePath(index)
        if os.path.isfile(path):
            if self.confirm_discard_changes():
                self.load_file(path)

    # ------------------------------------------------------------------
    # À propos, historique des versions, mise à jour
    # ------------------------------------------------------------------
    def show_about_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle(tr("act.about", app=APP_NAME))
        lay = QVBoxLayout(dlg)

        top = QHBoxLayout()
        pm = load_logo()
        if pm is None:
            icon_path = resource_path("icon.png")
            if os.path.exists(icon_path):
                pm = QPixmap(icon_path)
        if pm is not None and not pm.isNull():
            lbl_logo = QLabel()
            lbl_logo.setPixmap(pm.scaledToHeight(72, Qt.TransformationMode.SmoothTransformation))
            top.addWidget(lbl_logo)

        lbl_text = QLabel(
            f"<b style='font-size:14pt'>{html.escape(APP_TITLE)}</b><br>"
            + tr("about.version", version=html.escape(__version__), build=html.escape(BUILD_DATE)) + "<br><br>"
            f"{html.escape(COMPANY)} &ndash; {html.escape(DEPARTMENT)}<br>"
            f"{html.escape(AUTHOR)}, {html.escape(CREDITS)}<br><br>"
            + tr("about.desc") + "<br>"
            "Python / PyQt6 / QScintilla."
        )
        lbl_text.setTextFormat(Qt.TextFormat.RichText)
        top.addWidget(lbl_text, 1)
        lay.addLayout(top)

        lbl_hint = QLabel(tr("about.logo_hint"))
        lbl_hint.setTextFormat(Qt.TextFormat.RichText)
        lay.addWidget(lbl_hint)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(tr("btn.close"))
        buttons.rejected.connect(dlg.reject)
        lay.addWidget(buttons)
        dlg.exec()

    # ------------------------------------------------------------------
    # Grafcets
    # ------------------------------------------------------------------
    def grafcet_texts(self):
        """(texte du programme, [textes des déclarations]) pour l'extraction des grafcets."""
        if len(self.editors_top) < 3:
            return "", []
        decl = [self.editors_top[1].text()]
        if not decl[0].strip():
            decl.append(self.editors_top[0].text())     # fichier sans repère DECLARATIONS
        return self.editors_top[2].text(), decl

    def goto_program_line(self, line):
        """Sélectionne une ligne de l'onglet Programme (double-clic dans le grafcet)."""
        if len(self.editors_top) < 3 or line is None:
            return
        self.tabs.setCurrentIndex(2)
        editor = self.editors_top[2]
        line = max(0, min(int(line), editor.lines() - 1))
        editor.setSelection(line, 0, line, len(editor.text(line).rstrip("\r\n")))
        editor.ensureLineVisible(line)
        editor.setFocus()

    def set_step_comment(self, seq, n, text, comment_line=None, step_line=None):
        """Commentaire d'étape depuis le grafcet (1.15.0) : ligne « / 3T20 : texte » du programme. Remplace la ligne
        existante (supprimée si le texte est vide) ; sinon l'insère juste avant la première instruction dont la
        condition cite l'étape (à défaut, avant la ligne de l'étape : `step_line`). En mode Édition seulement ; annulable par Ctrl+Z. Retourne True si le programme change."""
        if not self.is_edit_mode or len(self.editors_top) < 3:
            return False
        import mtc_checker
        editor = self.editors_top[2]
        count = editor.lines()
        lines = [editor.text(i).rstrip("\r\n") for i in range(count)]
        eol = "\r\n" if any(editor.text(i).endswith("\r\n") for i in range(min(count, 50))) else "\n"
        new_line = f"/ {seq}T{n} : {text}"
        if comment_line is not None and 0 <= comment_line < count:
            body = lines[comment_line]
            if text:
                editor.setSelection(comment_line, 0, comment_line, len(body))
                editor.replaceSelectedText(new_line)
            else:                                        # suppression de la ligne entière
                if comment_line + 1 < count:
                    editor.setSelection(comment_line, 0, comment_line + 1, 0)
                else:
                    editor.setSelection(comment_line - 1, len(lines[comment_line - 1]), comment_line, len(body))
                editor.removeSelectedText()
            return True
        if not text:
            return False
        step_re = re.compile(rf"(?<![A-Za-z0-9_$]){seq}[Tt]{n}(?![A-Za-z0-9_$])")
        target = None
        for st in mtc_checker.parse_statements(lines):
            segs = st.get("segments") or []
            if segs and any(step_re.search(t) for _l, t in segs):
                target = segs[0][0]
                break
        if target is None:                               # étape jamais testée : avant la ligne qui l'active
            target = step_line if step_line is not None and 0 <= step_line < count else None
        if target is None:
            return False
        editor.insertAt(new_line + eol, target, 0)
        editor.setCursorPosition(min(target, editor.lines() - 1), 0)
        editor.ensureLineVisible(min(target, editor.lines() - 1))
        return True

    def edit_declaration_field(self, tab, line, field, old, new):
        """Modifie une déclaration depuis la table des mnémoniques : `field` = "name", "addr" ou "comment".
        La ligne est remplacée dans l'éditeur (annulable par Ctrl+Z). Retourne True si la modification est faite."""
        if not self.is_edit_mode or tab is None or not (0 <= tab < len(self.editors_top)):
            return False
        editor = self.editors_top[tab]
        text = editor.text(line)
        body = text.rstrip("\r\n")
        head = body.split(None, 1)[0] if body.strip() else ""
        if field == "name":
            if not old or not head.startswith(old):
                return False
            new_body = new + body[len(old):]
        elif field == "addr":
            pos = body.find(old, len(head)) if old else -1
            if pos < 0:
                return False
            new_body = body[:pos] + new + body[pos + len(old):]
        elif field == "comment":
            if old:
                pos = body.rfind(old)
                if pos < 0:
                    return False
                new_body = body[:pos] + new + body[pos + len(old):]
            else:
                new_body = body.rstrip() + "\t'" + new
        else:
            return False
        if new_body == body:
            return True
        editor.setSelection(line, 0, line, len(body))
        editor.replaceSelectedText(new_body)
        self.invalidate_declaration_index()
        return True

    def show_operator_menus(self):
        """Aperçu des menus de l'écran de l'automate (déclarations)."""
        if not self.current_file_path:
            return
        from tools_view import OperatorMenusDialog
        dlg = getattr(self, "_menus_dlg", None)
        if dlg is None:
            dlg = OperatorMenusDialog(self, self.program_texts, self.goto_position, lambda: self.current_file_path)
            self._menus_dlg = dlg
        else:
            dlg.refresh()
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def show_mnemonics(self):
        try:
            dlg = getattr(self, "_mnemonics_dlg", None)
            if dlg is None:
                dlg = MnemonicsDialog(self, self.program_texts, self.goto_position, self.show_references, self.settings,
                                      edit_field=self.edit_declaration_field, can_edit=lambda: bool(self.is_edit_mode),
                                      get_path=lambda: self.current_file_path)
                self._mnemonics_dlg = dlg
            else:
                dlg.refresh()
            dlg.show()
            dlg.raise_()
            dlg.activateWindow()
        except Exception:
            import traceback
            self._mnemonics_dlg = None
            QMessageBox.critical(self, tr("mnem.title"), traceback.format_exc())

    def show_readings(self):
        """Relevé des valeurs SA / R à noter avant d'intervenir sur la machine (export Excel)."""
        try:
            dlg = getattr(self, "_readings_dlg", None)
            if dlg is None:
                dlg = ReadingDialog(self, self.program_texts, lambda: self.current_file_path)
                self._readings_dlg = dlg
            else:
                dlg.refresh()
            dlg.show()
            dlg.raise_()
            dlg.activateWindow()
        except Exception:
            import traceback
            self._readings_dlg = None
            QMessageBox.critical(self, tr("read.title"), traceback.format_exc())

    def show_references(self, name):
        """Références croisées d'une variable : ouvre le panneau d'occurrences (mot entier, sans casse)."""
        self.show_occurrences_dock()
        self.search_input.setText(name)
        self.chk_word.setChecked(True)
        self.chk_case.setChecked(False)
        self.cmb_kind.setCurrentIndex(0)
        self.perform_occurrence_search()

    def create_outline_dock(self):
        self.outline_dock = QDockWidget(tr("dock.outline"), self)
        self.outline_dock.setAllowedAreas(Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea)
        self.outline_panel = OutlinePanel(self.goto_position)
        self.outline_dock.setWidget(self.outline_panel)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.outline_dock)
        self.outline_dock.visibilityChanged.connect(self.on_outline_visibility)
        # plan du programme ouvert par défaut (puis l'état laissé à la fermeture), sous l'espace de travail, sur un
        # tiers de la hauteur (puis la hauteur laissée par l'utilisateur)
        self.outline_dock.setVisible(setting_bool(self.settings.value("outline_visible2", True), True))
        QTimer.singleShot(400, self.place_outline_dock)

    def place_outline_dock(self):
        try:
            if not (self.outline_dock.isVisible() and self.workspace_dock.isVisible()):
                return
            total = max(300, self.height() - 160)
            try:
                h = int(self.settings.value("outline_height", 0) or 0)
            except (TypeError, ValueError):
                h = 0
            if not 80 <= h <= total - 80:
                h = total // 3
            self.resizeDocks([self.workspace_dock, self.outline_dock], [total - h, h], Qt.Orientation.Vertical)
        except Exception:
            pass

    def save_outline_height(self):
        try:
            if self.outline_dock.isVisible() and self.workspace_dock.isVisible():
                self.settings.setValue("outline_height", int(self.outline_dock.height()))
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Groupes /' ... /'' du menu de l'exec (onglet Déclarations)
    # ------------------------------------------------------------------
    def exec_line_tip(self, editor, line):
        """Infobulle d'une ligne /' : place du groupe dans le menu de l'exec."""
        tab = self.editor_tab(editor)
        if tab is None:
            return ""
        if not self.exec_screens_available():          # afficheur deux lignes : pas de menu de l'exec
            import html as _html
            return "<b>/'</b> " + _html.escape(tr("xm.tip_no_video"))
        import exec_menu
        return exec_menu.describe_line(self.program_texts(), tab, line, self.exec_lang(),
                                        exec_menu.has_system_entry(self.exec_terminal()))

    def open_exec_menu_at(self, editor, line):
        tab = self.editor_tab(editor)
        if tab is None or not self.exec_screens_available():    # pas d'écrans de l'exec sans terminal vidéo
            return False
        import exec_menu
        idx = exec_menu.group_at(self.program_texts(), tab, line, self.exec_lang(),
                                 exec_menu.has_system_entry(self.exec_terminal()))
        self.open_exec_screens(idx)
        return True

    def editor_tab(self, editor):
        for eds in (self.editors_top, self.editors_bottom):
            if editor in eds:
                return eds.index(editor)
        return None

    def format_outline_marker(self, level=1):
        """Met en forme un commentaire en repère de section du plan.
        level 1 (bouton R) : titre « / ***** TITRE ***** » ; level 2 (bouton r) : sous-titre « / ----- Titre ----- ».
        - la ligne du curseur (ou du début de la sélection) est un commentaire : il est mis en forme (un repère de
          l'autre niveau est converti) ;
        - sinon : un repère à compléter est inséré au-dessus de la ligne."""
        if not self.current_file_path:
            return
        if not self.is_edit_mode:
            self.status_bar.showMessage(tr("outline.need_edit"), 6000)
            return
        if self.tabs.currentIndex() != 2:
            QMessageBox.warning(self, tr("common.insert_impossible"), tr("outline.wrong_tab"))
            return
        bar = "*****" if level == 1 else "-----"
        # titre R : « /*****         TITRE         ***** » ; sous-titre r : « / ----- Titre ----- »
        # (les anciens « / ***** TITRE ***** » restent lus comme des titres)
        prefix, suffix = (("/" + bar + TITLE_PAD, TITLE_PAD + bar) if level == 1 else ("/ " + bar + " ", " " + bar))
        editor = self.editors_top[2]
        sel = editor.getSelection()
        line = sel[0] if sel[0] >= 0 else editor.getCursorPosition()[0]
        raw = editor.text(line).rstrip("\r\n")
        stripped = raw.strip()
        eol = self.parse_meta.get('eol', "\r\n")
        is_comment = stripped.startswith("/") and not stripped.startswith("//")
        if stripped.startswith("/'"):              # titre de groupe du menu de l'exec : ne pas le transformer
            QMessageBox.information(self, tr("outline.exec_title"), tr("outline.exec_protected"))
            return
        editor.beginUndoAction()
        try:
            if is_comment:
                m = RE_BANNER.match(stripped)
                if m and re.search(r'[A-Za-z0-9]', m.group(2)):
                    current = 2 if m.group(1)[0] == "-" else 1
                    if current == level and stripped == prefix + m.group(2).strip() + suffix:
                        self.status_bar.showMessage(tr("outline.already"), 5000)
                        return                        # déjà au bon format ; un ancien format est réécrit
                body = re.sub(r'^[\s/*=#-]+|[\s*=#-]+$', '', stripped) or tr("outline.new_section")
                new = prefix + body + suffix
                editor.setSelection(line, 0, line, len(raw))
                editor.replaceSelectedText(new)
                editor.setCursorPosition(line, 0)
                self.status_bar.showMessage(tr("outline.done", text=body), 5000)
            else:
                placeholder = tr("outline.new_section")
                editor.insertAt(prefix + placeholder + suffix + eol, line, 0)
                editor.setSelection(line, len(prefix), line, len(prefix) + len(placeholder))
                self.status_bar.showMessage(tr("outline.inserted"), 6000)
        finally:
            editor.endUndoAction()
        editor.ensureLineVisible(line)
        editor.setFocus()
        self.refresh_outline()
        if not self.outline_dock.isVisible():
            self.outline_dock.show()

    # ------------------------------------------------------------------
    # Envoi vers C:\V30_root\mtcNN\appli\<projet>
    # ------------------------------------------------------------------
    TOOLBAR_LABELS = (
        ("action_toggle_edit", "tb.edit"), ("action_undo", "tb.undo"), ("action_redo", "tb.redo"),
        ("action_insert_decl", "tb.decl"), ("action_outline_mark", "tb.mark1"), ("action_outline_mark2", "tb.mark2"),
        ("action_outline", "tb.outline"), ("action_grafcets", "tb.grafcets"), ("action_mnemonics", "tb.mnemonics"),
        ("action_readings", "tb.readings"), ("action_notes", "tb.notes"), ("action_schematics", "tb.schematics"), ("action_toggle_split", "tb.split"), ("action_toggle_original", "tb.original"),
        ("action_report_tb", "tb.report"), ("action_bm_prev_tb", "tb.bm_prev"), ("action_bm_next_tb", "tb.bm_next"),
        ("action_compile", "tb.compile"), ("action_exec_screens", "tb.exec"), ("action_p86", "tb.p86"),
    )

    def apply_toolbar_style(self):
        """Texte court sous les icônes de la barre d'outils (option), sinon icônes seules."""
        if not hasattr(self, "toolbar"):
            return
        for attr, key in self.TOOLBAR_LABELS:
            act = getattr(self, attr, None)
            if act is not None:
                act.setIconText(tr(key))
        self.toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon if self.toolbar_labels
                                        else Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.toolbar.setIconSize(QSize(24, 24) if self.toolbar_labels else QSize(28, 28))
        if hasattr(self, "btn_v30"):
            style = (Qt.ToolButtonStyle.ToolButtonTextUnderIcon if self.toolbar_labels
                     else Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            self.btn_v30.setToolButtonStyle(style)
            self.btn_v30_send.setToolButtonStyle(style)

    def tinted_folder_icon(self, color):
        """Icône de dossier standard recolorée (même forme que « Ouvrir V30_root », autre couleur)."""
        base = self.style().standardIcon(QStyle.StandardPixmap.SP_DirOpenIcon)
        icon = QIcon()
        for size in (16, 24, 32):
            pm = base.pixmap(size, size)
            if pm.isNull():
                continue
            painter = QPainter(pm)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
            painter.fillRect(pm.rect(), QColor(color))
            painter.end()
            icon.addPixmap(pm)
        return icon

    def update_v30_button(self):
        """Le bouton apparaît tant que le programme correspond à la version du disque (avant modification ou après
        enregistrement), si un dossier de ce projet existe
        dans V30_root et que l'on ne travaille pas déjà depuis ce dossier."""
        if not hasattr(self, "act_v30_send"):
            return
        self._v30_targets = []
        path = self.current_file_path
        if path and self.v30_send_enabled and not self.has_unsaved_changes():
            self._v30_targets = v30_send.find_project_folders(path, V30_ROOT)
        self.act_v30_send.setVisible(bool(self._v30_targets))
        if self._v30_targets:
            self.btn_v30_send.setToolTip(tr("v30.send_tip", folders="\n".join(self._v30_targets)))
        if hasattr(self, "update_p86_button"):
            self.update_p86_button()
        if hasattr(self, "update_eprom_label"):
            self.update_eprom_label()
        # sans programme ouvert : Grafcets, Relevé, Notes et Schémas grisés
        has_prog = bool(self.current_file_path)
        for name in ("action_grafcets", "action_readings", "action_notes", "action_schematics", "action_operator_menus"):
            act = getattr(self, name, None)
            if act is not None:
                act.setEnabled(has_prog)

    def send_to_v30(self):
        """Remplace le fichier .mtc du dossier du projet dans V30_root par le fichier en cours (déjà enregistré)."""
        self.update_v30_button()
        source = self.current_file_path
        if not source or not self._v30_targets:
            return
        folder = self._v30_targets[0]
        if len(self._v30_targets) > 1:
            choice, ok = QInputDialog.getItem(self, tr("v30.send_title"), tr("v30.choose_folder"),
                                              self._v30_targets, 0, False)
            if not ok:
                return
            folder = choice
        dest = v30_send.default_destination(source, folder)
        if dest is None:
            files = v30_send.mtc_files(folder)
            names = [os.path.basename(f) for f in files]
            choice, ok = QInputDialog.getItem(self, tr("v30.send_title"), tr("v30.choose_file", folder=folder),
                                              names, 0, False)
            if not ok:
                return
            dest = os.path.join(folder, choice)

        def stamp(path):
            try:
                return datetime.datetime.fromtimestamp(os.path.getmtime(path)).strftime("%d/%m/%Y %H:%M")
            except OSError:
                return "-"
        exists = os.path.exists(dest)
        text = tr("v30.confirm_replace" if exists else "v30.confirm_new", dest=dest, src=source,
                  old=stamp(dest), new=stamp(source))
        if QMessageBox.question(self, tr("v30.send_title"), text,
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        try:
            v30_send.send_file(source, dest)
        except OSError as exc:
            QMessageBox.critical(self, tr("v30.send_title"), tr("v30.send_error", dest=dest, error=str(exc)))
            return
        self.status_bar.showMessage(tr("v30.sent", dest=dest), 10000)

    def toggle_outline(self, checked):
        self.outline_dock.setVisible(bool(checked))
        if checked:
            self.redock_outline()
            QTimer.singleShot(0, self.place_outline_dock)        # hauteur mémorisée (un tiers par défaut)

    def redock_outline(self):
        """Plan remis sous l'espace de travail s'il a été glissé en onglet ou détaché (sinon il resterait caché
        derrière l'onglet de l'espace de travail)."""
        try:
            if not self.workspace_dock.isHidden() and (self.outline_dock.isFloating()
                                                    or self.tabifiedDockWidgets(self.outline_dock)):
                # retiré puis remis : splitDockWidget seul ne sort pas un volet d'un groupe d'onglets
                self.removeDockWidget(self.outline_dock)
                self.outline_dock.setFloating(False)
                self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.outline_dock)
                self.splitDockWidget(self.workspace_dock, self.outline_dock, Qt.Orientation.Vertical)
                self.outline_dock.show()
        except Exception:
            pass

    def on_outline_visibility(self, visible):
        self.action_outline.setChecked(bool(visible))
        if self.isVisible() and not self.isMinimized() and not getattr(self, "_closing", False):
            self.settings.setValue("outline_visible2", bool(visible))
        if visible:
            self.refresh_outline()

    def refresh_outline(self):
        """Reconstruit le plan (seulement s'il est visible)."""
        if not self.outline_dock.isVisible() or len(self.editors_top) < 3:
            return
        try:
            texts = self.program_texts()
            from mtc_tools import grafcets_for          # 1.17.5 : partagé avec la vérification
            grafcets = grafcets_for(texts[2], [texts[1]] if texts[1].strip() else [texts[0]])
            data = build_outline(texts, grafcets)
            try:                                           # toutes les lignes /' (groupes du menu de l'exec)
                import exec_menu
                groups, _o, marks = exec_menu.analyse_cached(texts)
                rows = [("/' " + (g["title"].strip() or "…"),
                         tr("outline.exec_detail", r=len(g["regs"]), n=sum(g["kinds"].values())), g["tab"], g["line"])
                        for g in groups]
                rows += [("/' " + (title.strip() or "…") + "   " + tr("outline.exec_in_prog"),
                          tr("xm.in_program", title=title.strip()), 2, line) for line, title in marks
                         if not title.startswith("'")]          # /'' (fermeture) : pas de ligne dans le plan
                rows.sort(key=lambda r: (r[2], r[3]))
                data["execgroups"] = rows
            except Exception:
                pass
            self.outline_panel.set_outline(data)
        except Exception:
            pass                                    # le plan est accessoire : jamais bloquant

    def show_grafcets(self):
        """Ouvre (ou ré-affiche) la fenêtre des grafcets, non modale."""
        try:
            dlg = getattr(self, "_grafcet_dlg", None)
            if dlg is None:
                dlg = GrafcetDialog(self, self.grafcet_texts, self.goto_program_line, self.settings)
                self._grafcet_dlg = dlg
            else:
                dlg.refresh()
            dlg.show()
            dlg.raise_()
            dlg.activateWindow()
        except Exception:
            import traceback
            self._grafcet_dlg = None
            QMessageBox.critical(self, tr("graf.title"), traceback.format_exc())

    def show_help(self, anchor=None):
        """Aide (F1) : fenêtre non modale à pages, sommaire à gauche, recherche dans toutes les pages."""
        dlg = getattr(self, "_help_dlg", None)
        try:
            if dlg is not None:
                if anchor:
                    dlg.show_page(anchor)
                dlg.show()
                dlg.raise_()
                dlg.activateWindow()
                return
            dlg = HelpDialog(self, current_language(), tr("help.title"), anchor)
            dlg.finished.connect(lambda *_: setattr(self, "_help_dlg", None))
            self._help_dlg = dlg
            dlg.show()
        except Exception:
            import traceback
            self._help_dlg = None
            QMessageBox.critical(self, tr("help.title"), traceback.format_exc())

    def show_changelog(self):
        path = resource_path("CHANGELOG.md")
        if not os.path.exists(path):
            path = os.path.join(app_dir(), "CHANGELOG.md")
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
        except OSError:
            QMessageBox.information(self, tr("changelog.title"), tr("changelog.missing"))
            return

        dlg = QDialog(self)
        dlg.setWindowTitle(tr("changelog.title"))
        dlg.resize(620, 480)
        lay = QVBoxLayout(dlg)
        browser = QTextBrowser()
        browser.setMarkdown(content)
        lay.addWidget(browser)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(tr("btn.close"))
        buttons.rejected.connect(dlg.reject)
        lay.addWidget(buttons)
        dlg.exec()

    def check_updates(self, manual=True, source=None, parent=None):
        """
        Lance la vérification en arrière-plan (silencieuse si manual=False).
        source : emplacement à tester (sinon celui enregistré dans les paramètres).
        parent : fenêtre parente des messages (la fenêtre Paramètres si ouverte).
        """
        if source is None:
            source = saved_update_source(self.settings.value("update_source", ""))
        source = source.strip()
        dialog_parent = parent or self

        if not source:
            if manual:
                QMessageBox.information(dialog_parent, tr("upd.title"), tr("upd.none_configured"))
            return

        if self._update_worker is not None and self._update_worker.isRunning():
            if manual:
                QMessageBox.information(dialog_parent, tr("upd.title"), tr("upd.running"))
            return

        self._update_manual = manual
        self._update_source = source
        self._update_parent = dialog_parent
        worker = UpdateWorker(source, __version__, self)
        worker.result_ready.connect(self.on_update_result)
        self._update_worker = worker
        worker.start()

    def on_update_result(self, res):
        manual = self._update_manual
        parent = self._update_parent or self
        status = res.get("status")

        if status == "available":
            box = QMessageBox(parent)
            box.setWindowTitle(tr("upd.available_title"))
            box.setIcon(QMessageBox.Icon.Information)
            text = tr("upd.available", latest=res.get("latest"), current=__version__)
            if res.get("notes"):
                text += tr("upd.notes", notes=res["notes"])
            box.setText(text)
            btn_open = None
            if res.get("url"):
                btn_open = box.addButton(tr("upd.open"), QMessageBox.ButtonRole.AcceptRole)
            box.addButton(tr("upd.later"), QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if btn_open is not None and box.clickedButton() == btn_open:
                self.open_update_location(res["url"], getattr(self, "_update_source", ""))

        elif status == "uptodate":
            if manual:
                QMessageBox.information(parent, tr("upd.title"), tr("upd.uptodate", version=__version__))
        else:
            if manual:
                QMessageBox.warning(
                    parent, tr("upd.title"),
                    tr("upd.failed", message=str(res.get("message", tr("upd.unknown_error"))))
                )

    @staticmethod
    def resolve_update_path(url, source=""):
        """Chemin utilisable pour l'adresse « url= » de latest.txt : tolère « \\\\J:\\... » (une barre de trop devant
        la lettre de lecteur) et un chemin relatif (par rapport au dossier de latest.txt)."""
        url = url.strip().strip('"')
        url = re.sub(r"^[\\/]+(?=[A-Za-z]:)", "", url)               # \\J:\dossier -> J:\dossier
        if os.name == "nt" or re.match(r"^[A-Za-z]:", url):
            absolute = bool(re.match(r"^([A-Za-z]:[\\/]|\\\\)", url))
        else:
            absolute = url.startswith("/")
        if not absolute and source:
            src = source.strip().strip('"')
            base = src if os.path.isdir(src) else os.path.dirname(src)
            url = os.path.join(base, url)
        return url

    def open_update_location(self, url, source=""):
        url = url.strip().strip('"')
        if re.match(r"^https?://", url, re.IGNORECASE):
            QDesktopServices.openUrl(QUrl(url))
            return
        url = self.resolve_update_path(url, source)
        target = url
        if not os.path.isdir(target):
            target = os.path.dirname(url)           # fichier (ou fichier absent) : on ouvre son dossier
        if target and os.path.isdir(target):
            QDesktopServices.openUrl(QUrl.fromLocalFile(target))
        else:
            QMessageBox.warning(self, tr("upd.title"), tr("upd.not_found", url=url))
