"""Fichiers : ouverture, enregistrement, archives R255, récupération, titre, fermeture, modes d'édition."""
from ui_common import *
from ui_widgets import *


class FileMixin:
    def open_dropped_urls(self, urls):
        """Ouvre le premier fichier local déposé sur la fenêtre."""
        for url in urls:
            if url.isLocalFile():
                path = url.toLocalFile()
                if os.path.isfile(path) and path.upper().endswith(".P86") and hasattr(self, "open_p86"):
                    self.open_p86(path)                  # source PL/M : éditeur .P86 (fenêtre séparée)
                    return
                if os.path.isfile(path):
                    if self.confirm_discard_changes():
                        self.load_file(path)
                    return

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.show_drop_hint(event.mimeData().urls())

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.show_drop_hint(event.mimeData().urls())

    def dragLeaveEvent(self, event):
        self.hide_drop_hint()

    # --- bulle « Ouvrir » / « Comparer » pendant un glisser-déposer, en mode comparaison --------------------------
    def drop_hint_text(self, urls, global_pos):
        """Texte de la bulle : « Comparer » au-dessus du volet de droite (fichier comparé), « Ouvrir » ailleurs.
        Rien hors du mode comparaison, ni pour un objet qui n'est pas un fichier local."""
        orig = getattr(self, "original_tabs", None)
        if orig is None or not orig.isVisibleTo(self):          # volet Original affiché (indépendant de l'état de la
            return ""                                            # fenêtre : réduite, test sans écran…)
        path = next((u.toLocalFile() for u in urls if u.isLocalFile() and os.path.isfile(u.toLocalFile())), "")
        if not path:
            return ""
        over_right = orig.rect().contains(orig.mapFromGlobal(global_pos))
        if over_right and self.current_file_path and not path.upper().endswith(".P86"):
            return tr("drop.compare")
        return tr("drop.open")

    def show_drop_hint(self, urls, global_pos=None):
        from PyQt6.QtGui import QCursor
        from PyQt6.QtCore import QPoint
        pos = global_pos if global_pos is not None else QCursor.pos()
        text = self.drop_hint_text(urls, pos)
        if not text:
            self.hide_drop_hint()
            return
        lbl = getattr(self, "_drop_hint", None)
        if lbl is None:
            lbl = QLabel(self)
            lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
            lbl.setStyleSheet("QLabel { background: #FFFFE1; color: #202020; border: 1px solid #8C8C8C;"
                              " border-radius: 3px; padding: 2px 7px; }")
            self._drop_hint = lbl
        if lbl.text() != text:
            lbl.setText(text)
            lbl.adjustSize()
        p = self.mapFromGlobal(pos) + QPoint(18, 18)
        p.setX(max(0, min(p.x(), self.width() - lbl.width() - 2)))
        p.setY(max(0, min(p.y(), self.height() - lbl.height() - 2)))
        lbl.move(p)
        lbl.raise_()
        lbl.show()

    def hide_drop_hint(self):
        lbl = getattr(self, "_drop_hint", None)
        if lbl is not None:
            lbl.hide()

    def dropEvent(self, event):
        self.hide_drop_hint()
        event.acceptProposedAction()
        urls = event.mimeData().urls()
        # programme déposé sur le volet Original (affiché) : comparaison avec ce fichier, à droite
        orig = getattr(self, "original_tabs", None)
        if orig is not None and orig.isVisible():
            pos = orig.mapFrom(self, event.position().toPoint())
            if orig.rect().contains(pos) and self.compare_dropped(urls):
                return
        self.open_dropped_urls(urls)

    def compare_dropped(self, urls):
        """Fichier déposé sur le volet Original : comparaison (True si traité)."""
        if not self.current_file_path or not self.original_tabs.isVisible():
            return False
        for url in urls:
            path = url.toLocalFile() if url.isLocalFile() else ""
            if os.path.isfile(path) and not path.upper().endswith(".P86"):
                self.compare_with_file(path)
                return True
        return False

    def has_unsaved_changes(self):
        return any(ed.isModified() for ed in self.editors_top)

    def update_window_title(self):
        title = APP_TITLE
        if self.current_file_path:
            full = os.path.abspath(self.current_file_path)
            # « dossier 1/dossier 2/dossier 3/fichier.mtc » : les trois dossiers qui contiennent le fichier
            parts = [x for x in re.split(r"[\\/]+", os.path.splitdrive(full)[1]) if x]
            if len(parts) < 2 and os.path.splitdrive(full)[0]:
                parts = [os.path.splitdrive(full)[0]] + parts          # fichier à la racine : on garde le lecteur
            # dans V30_root : un dossier de plus (« V30_root/mtc86/appli/MTC492/MTC492.MTC »)
            depth = 5 if any(x.upper() == "V30_ROOT" for x in parts[:-1]) else 4
            title += " - " + "/".join(parts[-depth:])
        if self.has_unsaved_changes():
            title += tr("title.modified")
        self.setWindowTitle(title)
        self.update_v30_button()
        self.update_report_button()
        self.update_watermark()
        if hasattr(self, "btn_close_file"):
            self.btn_close_file.setVisible(bool(self.current_file_path))
        self.update_save_action()

    def update_save_action(self):
        """Enregistrer : actif en mode Édition, et aussi en mode Visualisation tant que des modifications ne sont pas
        enregistrées (on peut quitter le mode Édition puis enregistrer)."""
        if hasattr(self, "action_save"):
            self.action_save.setEnabled(bool(self.is_edit_mode or self.has_unsaved_changes()))
        if hasattr(self, "action_save_as"):
            self.action_save_as.setEnabled(bool(self.current_file_path))

    def confirm_discard_changes(self):
        """Retourne True si on peut continuer (rien à perdre, enregistré ou abandonné)."""
        if not self.has_unsaved_changes():
            return True

        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle(tr("dlg.unsaved_title"))
        box.setText(tr("dlg.unsaved_text"))
        btn_save = box.addButton(tr("btn.save"), QMessageBox.ButtonRole.AcceptRole)
        btn_discard = box.addButton(tr("btn.discard"), QMessageBox.ButtonRole.DestructiveRole)
        btn_cancel = box.addButton(tr("btn.cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(btn_save)
        box.setEscapeButton(btn_cancel)
        box.exec()

        clicked = box.clickedButton()
        if clicked == btn_save:
            return self.save_file()
        if clicked == btn_discard:
            return True
        return False

    def save_window_state(self):
        """Mémorise taille/position de la fenêtre (QSettings)."""
        try:
            self.settings.setValue("window/geometry", self.saveGeometry())
            self.settings.setValue("window/maximized", self.isMaximized())
        except Exception:
            pass

    def restore_window_state(self):
        """Restaure la taille/position mémorisées ; ignore une géométrie hors écran."""
        try:
            geo = self.settings.value("window/geometry")
            if geo:
                self.restoreGeometry(geo)
                # sécurité : si l'écran a changé et que la fenêtre est hors zone visible, on recentre
                from PyQt6.QtGui import QGuiApplication
                visible = any(sc.availableGeometry().intersects(self.frameGeometry())
                              for sc in QGuiApplication.screens())
                if not visible:
                    self.resize(1200, 800)
                    self.move(QGuiApplication.primaryScreen().availableGeometry().topLeft())
            if str(self.settings.value("window/maximized", "false")).lower() == "true":
                # 1.17.7 : état mémorisé sans afficher la fenêtre (showMaximized l'affichait, encore vide et
                # blanche, au début de sa construction) ; elle s'ouvre agrandie au window.show() de main.py
                self.setWindowState(self.windowState() | Qt.WindowState.WindowMaximized)
        except Exception:
            pass

    def closeEvent(self, event):
        if hasattr(self, "save_current_note"):
            self.save_current_note()                   # bloc-notes : jamais perdu
        if self.confirm_discard_changes():
            for w in list(getattr(self, "_p86_windows", [])) + list(getattr(self, "_text_windows", [])):
                # éditeurs .P86 et visionneuses texte : chacun propose d'enregistrer
                try:
                    if not w.close():
                        event.ignore()
                        return
                except RuntimeError:
                    pass
            worker = self._update_worker
            if worker is not None and worker.isRunning():
                if not worker.wait(1500):
                    worker.terminate()
                    worker.wait(500)
            for name in ("_grafcet_dlg", "_mnemonics_dlg", "_readings_dlg", "_help_dlg", "_replace_dlg",
                         "_exec_menu_dlg"):
                dlg = getattr(self, name, None)
                if dlg is not None:
                    dlg.close()
            self.save_window_state()
            self.settings.setValue("outline_visible2", self.outline_dock.isVisible())
            self.save_outline_height()
            self._closing = True                     # les panneaux masqués par la fermeture ne sont pas mémorisés
            self.clear_recovery()
            event.accept()
        else:
            event.ignore()

    def revision_reg(self):
        """Registre de révision du programme ouvert : R255, ou sur un GME celui que désigne son commentaire
        (« date dernière compilation » R199…) : voir mtc_parser.revision_register."""
        return getattr(self, "current_rev_reg", None) or "R255"

    def goto_revision_line(self):
        """Double-clic sur R255 (barre d'état) : va à la ligne qui contient la révision."""
        rx = re.compile(r"\b" + re.escape(self.revision_reg()) + r"\s*[=–\-]", re.IGNORECASE)
        for tab, ed in enumerate(self.editors_top):
            for n, raw in enumerate(LINE_SPLIT.split(ed.text())):
                if rx.search(raw):
                    self.goto_position(tab, n)
                    return

    def check_and_update_revision(self):
        full_text = self.get_full_text()

        import mtc_gme
        reg = revision_register(full_text, mtc_gme.is_gme(self.current_file_path, full_text))
        self.current_rev_reg = reg
        rev_text, val_num = extract_revision(full_text, reg)
        self.current_revision = rev_text
        self.current_rev_value = val_num
        if rev_text == "N/A":
            self.lbl_revision.setText(f" {reg} : N/A ")
        else:
            self.lbl_revision.setText(f" {rev_text} ")

        rev_ok = self.current_revision != "N/A" and RE_REV_FORMAT.fullmatch(val_num) is not None
        self.lbl_revision.setToolTip((tr("rev.tip_ok") if rev_ok else tr("rev.tip_bad")) + "\n" + tr("rev.goto_tip", reg=reg))

        if rev_ok:
            self.lbl_revision.setStyleSheet("background-color: #d4edda; color: #155724; font-weight: bold; border-radius: 3px; padding: 2px;")
        else:
            self.lbl_revision.setStyleSheet("background-color: #f8d7da; color: #721c24; font-weight: bold; border-radius: 3px; padding: 2px;")

        self.update_marker_actions(full_text)

    # ------------------------------------------------------------------
    # Repères DECLARATIONS / INITIALIZATION
    # ------------------------------------------------------------------
    def update_marker_actions(self, full_text=None):
        """Active le bouton d'insertion du repère DECLARATIONS en mode Édition, si le repère est absent."""
        if not hasattr(self, "action_insert_decl"):
            return
        if full_text is None:
            full_text = self.get_full_text()

        has_decl = RE_MARK_DECL.search(full_text) is not None
        can_edit = self.is_edit_mode and self.current_file_path is not None

        self.action_insert_decl.setEnabled(can_edit and not has_decl)
        self.action_outline_mark.setEnabled(can_edit)
        self.action_outline_mark2.setEnabled(can_edit)

        def tip(marker, present, how):
            if present:
                return tr("marker.present", marker=marker)
            if not can_edit:
                return tr("marker.need_edit", marker=marker)
            return tr("marker.tip", marker=marker, how=how)

        self.action_insert_decl.setToolTip(tip(DECL_MARKER, has_decl, tr("marker.how_decl")))

    def insert_declarations_marker(self):
        """Insère '/ ***** DECLARATIONS *****' avant la ligne du curseur (onglet Historique)."""
        if not self.is_edit_mode or not self.current_file_path:
            return
        if RE_MARK_DECL.search(self.get_full_text()):
            QMessageBox.information(self, tr("decl.present_title"), tr("decl.present"))
            return

        if self.tabs.currentIndex() != 0:
            QMessageBox.warning(self, tr("common.insert_impossible"), tr("decl.wrong_tab"))
            return

        editor = self.editors_top[0]
        line, _ = editor.getCursorPosition()
        eol = self.parse_meta.get('eol', "\r\n")
        editor.beginUndoAction()
        editor.insertAt(DECL_MARKER + eol, line, 0)
        editor.endUndoAction()
        editor.setCursorPosition(line, 0)
        self.resplit_decl_tabs(focus_marker=True)        # affichage mis à jour tout de suite, sans enregistrer

    # ------------------------------------------------------------------
    # Redécoupage Historique / Déclarations sans enregistrer
    # ------------------------------------------------------------------
    _LINE_RE = re.compile(r'[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+$')

    def schedule_resplit(self, editor=None):
        if self._resplitting or not self.is_edit_mode or len(self.editors_top) < 2:
            return
        if editor is not None and editor not in self.editors_top[:2]:
            return
        self.resplit_timer.start()

    def resplit_decl_tabs(self, focus_marker=False):
        """Repère DECLARATIONS ajouté ou supprimé : redistribue les lignes entre les onglets Historique et
        Déclarations (et le volet Original) sans enregistrer. Retourne True si les onglets ont changé."""
        from mtc_parser import RE_DECL
        if self._resplitting or len(self.editors_top) < 2:
            return False
        ed_h, ed_d = self.editors_top[0], self.editors_top[1]
        h, d = ed_h.text(), ed_d.text()
        hd = h + d
        m = RE_DECL.search(hd)
        nh, nd = (hd[:m.start()], hd[m.start():]) if m else (hd, "")
        if (nh, nd) == (h, d):
            return False
        lines_of = lambda t: len(self._LINE_RE.findall(t))      # noqa: E731
        # position du curseur, en ligne absolue sur Historique + Déclarations
        focus = None
        for k, ed in enumerate((ed_h, ed_d)):
            if ed.hasFocus() or (focus is None and self.tabs.currentIndex() == k):
                line, index = ed.getCursorPosition()
                focus = (line + (lines_of(h) if k == 1 else 0), index)
        self._resplitting = True
        try:
            if nh != h:
                ed_h.setText(nh)
            if nd != d:
                ed_d.setText(nd)
            if self.baseline is not None:          # référence : même redécoupage (repères de modification justes)
                parts = self._LINE_RE.findall(self.baseline[0] + self.baseline[1])
                k = lines_of(nh)
                bh = "".join(parts[:k]) if nd else "".join(parts)
                bd = "".join(parts[k:]) if nd else ""
                if (bh, bd) != (self.baseline[0], self.baseline[1]):
                    self.set_baseline([bh, bd, self.baseline[2]])
        finally:
            self._resplitting = False
        n_h = lines_of(nh)
        if focus_marker and nd:
            tab, line, index = 1, 0, 0
        elif focus is not None:
            tab, line, index = (0, focus[0], focus[1]) if focus[0] < n_h or not nd else (1, focus[0] - n_h, focus[1])
        else:
            tab, line, index = self.tabs.currentIndex(), 0, 0
        if tab in (0, 1):
            self.tabs.setCurrentIndex(tab)
            ed = self.pane_editor(tab) if hasattr(self, "pane_editor") else self.editors_top[tab]
            ed.setCursorPosition(line, index)
            ed.ensureLineVisible(line)
            ed.setFocus()
        self.invalidate_declaration_index()
        self.refresh_outline() if hasattr(self, "refresh_outline") else None
        self.status_bar.showMessage(tr("decl.resplit_done"), 6000)
        return True

    def on_toggle_edit_triggered(self, checked):
        if checked and getattr(self, "_network_file", False):       # fichier verrouillé : on informe, sans passer en édition
            self.action_toggle_edit.setChecked(False)
            notify(self, tr("net.locked"), title=tr("net.locked_title"))
            return
        self.is_edit_mode = checked
        self.apply_modes()

    def on_toggle_split_triggered(self, checked):
        self.is_split_visible = checked
        self.apply_modes()

    def update_edit_availability(self):
        """Fichier sur le réseau (intranet) : crayon gris, le programme reste en lecture seule."""
        network = is_network_path(self.current_file_path)
        self._network_file = network
        self.action_toggle_edit.setVisible(True)                     # toujours affiché ; verrouillé = message au clic
        self.action_toggle_edit.setEnabled(True)
        self.action_toggle_edit.setToolTip(tr("net.locked") if network else tr("tip.edit_mode"))
        # crayon gris : fichier non modifiable (réseau) ; un clic explique pourquoi
        from icons import make_icon, LOCKED_GREY
        self.action_toggle_edit.setIcon(make_icon("pencil", color=LOCKED_GREY) if network else make_icon("pencil"))
        if network and self.is_edit_mode:
            self.is_edit_mode = False
            self.apply_modes()
        if network:
            self.status_bar.showMessage(tr("net.readonly"), 8000)

    def apply_modes(self):
        # Les éditeurs de travail suivent le mode ; le volet Original reste en lecture seule
        for editor in self.editors_top + self.editors_bottom:
            editor.setReadOnly(not self.is_edit_mode)
            # Fond crème en mode Édition, blanc en visualisation
            self.apply_editor_theme(editor)
            
        self.update_save_action()

        if self.action_toggle_edit.isChecked() != self.is_edit_mode:
            self.action_toggle_edit.setChecked(self.is_edit_mode)
            
        if self.is_edit_mode:
            self.lbl_mode.setText(tr("status.mode_edit"))
        else:
            self.lbl_mode.setText(tr("status.mode_view"))
        dlg = getattr(self, "_mnemonics_dlg", None)       # table des mnémoniques : cellules modifiables ou non
        if dlg is not None and dlg.isVisible():
            QTimer.singleShot(0, dlg.refresh)

        for i in range(len(self.editors_top)):
            splitter = self.tabs.widget(i)
            if isinstance(splitter, QSplitter):
                bottom = self.containers_bottom[i]
                if self.is_split_visible:
                    was_hidden = bottom.isHidden()
                    bottom.setVisible(True)
                    if was_hidden:            # ne pas écraser le réglage de l'utilisateur
                        splitter.setSizes([400, 400])
                else:
                    bottom.setVisible(False)

        self.update_marker_actions()
        self.update_undo_actions()
        dlg = getattr(self, "_replace_dlg", None)
        if dlg is not None and dlg.isVisible():
            dlg.refresh_mode()

    def open_file(self):
        if not self.confirm_discard_changes():
            return

        start = self.default_folder if os.path.isdir(self.default_folder) else ""
        if not getattr(self, "open_by_number", True):
            self.open_file_dialog(start)
            return
        from open_dialog import OpenDialog
        dlg = OpenDialog(start, self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        if dlg.path:
            self.load_file(dlg.path)
        elif dlg.number:
            self.open_by_number_search(dlg.number)

    def open_by_number_search(self, number):
        """Cherche MTC<numéro>\\MTC<numéro>.mtc dans les dossiers racines des paramètres et ouvre le fichier trouvé."""
        roots = split_roots(getattr(self, "mtc_roots", "")) or list(DEFAULT_MTC_ROOTS)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            found, unreachable = find_project(number, roots)
        finally:
            QApplication.restoreOverrideCursor()
        if not found:
            if len(unreachable) == len(roots):
                QMessageBox.warning(self, tr("common.warning"), tr("open.unreachable", paths="\n".join(roots)))
            else:
                QMessageBox.information(self, tr("open.title"), tr("open.not_found", number=number,
                                                                    paths="\n".join(r for r in roots if r not in unreachable)))
            return
        path = found[0]
        if len(found) > 1:
            path, ok = QInputDialog.getItem(self, tr("open.title"), tr("open.several", number=number), found, 0, False)
            if not ok:
                return
        self.load_file(path)

    def open_in_new_window(self):
        """Fichier > Ouvrir dans une nouvelle fenêtre : lance une autre instance du programme sur le fichier choisi."""
        start = os.path.dirname(os.path.abspath(self.current_file_path)) if self.current_file_path else (
            self.default_folder if os.path.isdir(self.default_folder) else "")
        path, _f = QFileDialog.getOpenFileName(self, tr("file.open_new_title"), start, tr("file.filter"))
        if not path:
            return
        if getattr(sys, "frozen", False):
            program, args = sys.executable, ["--new-window", path]
        else:
            main_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
            program, args = sys.executable, [main_py, "--new-window", path]
        if not QProcess.startDetached(program, args):
            QMessageBox.warning(self, tr("common.warning"), tr("file.open_new_error"))

    def open_file_dialog(self, start_dir):
        """Boîte « Ouvrir » démarrant dans start_dir (vide : emplacement par défaut du système)."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, tr("file.open_title"), start_dir, tr("file.filter")
        )
        if not file_path:
            return

        self.load_file(file_path)

    def open_v30_root(self):
        """Bouton « V30_root » : ouvre le dossier C:\\V30_root dans une nouvelle fenêtre de l'explorateur."""
        if not os.path.isdir(V30_ROOT):
            QMessageBox.warning(self, tr("common.warning"), tr("v30.missing", path=V30_ROOT))
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(V30_ROOT))

    def update_watermark(self):
        """Filigrane « SKF » en relief dans les éditeurs tant qu'aucun fichier n'est ouvert."""
        if not self.editors_top:
            return
        if not hasattr(self, "_watermarks"):
            self._watermarks = [Watermark(ed) for ed in self.editors_top]
        for wm in self._watermarks:
            wm.setVisible(not self.current_file_path)
            wm.raise_()

    @staticmethod
    def _recent_key(path):
        """Même fichier quelle que soit l'écriture du chemin (casse, / ou \\, lecteur réseau résolu)."""
        try:
            path = os.path.realpath(path)
        except (OSError, ValueError):
            pass
        return os.path.normcase(os.path.normpath(path))

    def recent_files(self):
        raw = str(self.settings.value("recent_files", "") or "")
        out, seen = [], set()
        for p in raw.split("|"):
            key = self._recent_key(p) if p else None
            if p and key not in seen:                 # un même fichier une seule fois (listes d'anciennes versions)
                seen.add(key)
                out.append(p)
        return out

    def save_recent(self, items):
        self.settings.setValue("recent_files", "|".join(items))
        self.settings.sync()
        self.update_recent_menu()

    def add_recent_file(self, path):
        path = os.path.abspath(path)
        key = self._recent_key(path)
        items = [p for p in self.recent_files() if self._recent_key(p) != key]
        items.insert(0, path)
        self.save_recent(items[:MAX_RECENT])

    def update_recent_menu(self):
        self.recent_menu.clear()
        items = self.recent_files()
        self.recent_menu.setEnabled(bool(items))
        for n, path in enumerate(items, start=1):
            folder = os.path.basename(os.path.dirname(path))
            name = os.path.basename(path)
            label = (f"{folder}/{name}" if folder else name).replace("&", "&&")
            act = QAction((f"&{n}  " if n < 10 else f"{n}  ") + label, self)
            act.setToolTip(path)
            act.setStatusTip(path)
            act.triggered.connect(lambda checked=False, p=path: self.open_recent(p))
            self.recent_menu.addAction(act)
        if items:
            self.recent_menu.addSeparator()
            clear = QAction(tr("act.clear_recent"), self)
            clear.triggered.connect(lambda: self.save_recent([]))
            self.recent_menu.addAction(clear)

    def open_recent(self, path):
        if not os.path.isfile(path):
            QMessageBox.warning(self, tr("common.warning"), tr("recent.missing", path=path))
            self.save_recent([p for p in self.recent_files() if self._recent_key(p) != self._recent_key(path)])
            return
        if self.confirm_discard_changes():
            self.load_file(path)

    def close_file(self):
        """Ferme le fichier en cours (le programme reste ouvert, avec des onglets vides)."""
        if not self.current_file_path:
            self.status_bar.showMessage(tr("close.none"), 4000)
            return
        if not self.confirm_discard_changes():
            return
        try:
            for name in ("_grafcet_dlg", "_mnemonics_dlg", "_readings_dlg"):
                dlg = getattr(self, name, None)
                if dlg is not None:
                    dlg.close()
            for ed in self.editors_top:
                ed.setText("")
                ed.SendScintilla(QsciScintilla.SCI_EMPTYUNDOBUFFER)
                ed.setModified(False)
            for ed in self.editors_bottom:
                ed.setModified(False)
            self.clear_bookmarks()
            self.reset_search()                      # recherche réinitialisée à la fermeture du projet
            self.current_file_path = None
            self.parse_meta = {}
            self.loaded_mtime = None
            self.compare_path = None
            self.set_disk_baseline(["", "", ""])
            self.baseline_full = ""
            self.invalidate_declaration_index()
            self.check_and_update_revision()
            self.loaded_revision = "N/A"
            self.loaded_rev_value = ""
            self.problems = []
            self.run_check()
            self.lbl_encoding.setText(tr("status.encoding", enc="-"))
            self.update_window_title()
            self.update_undo_actions()
            self.update_workspace()
            self.update_edit_availability()
            self.clear_recovery()
            self.refresh_outline()
            self.status_bar.showMessage(tr("close.done"), 5000)
        except Exception:
            import traceback
            QMessageBox.critical(self, tr("common.error"), traceback.format_exc())

    ENCODINGS = (("utf-8", "enc.utf8"), ("cp1252", "enc.cp1252"), ("cp850", "enc.cp850"), ("cp437", "enc.cp437"),
                 ("latin-1", "enc.latin1"))

    def show_encoding_menu(self, global_pos):
        """Clic droit sur l'encodage (barre d'état) : relire le fichier avec un autre encodage, ou changer
        l'encodage d'enregistrement."""
        menu = QMenu(self)
        self.fill_encoding_menu(menu)
        menu.exec(global_pos)

    def fill_encoding_menu(self, menu):
        """Menu Fichier > Encodage (et clic droit) : encodage actuel, relire avec un autre, convertir."""
        menu.clear()
        if not self.current_file_path:
            a = menu.addAction(tr("reopen.none"))
            a.setEnabled(False)
            return
        cur = a = menu.addAction(tr("status.encoding", enc=self.parse_meta.get("encoding") or "-"))
        cur.setEnabled(False)
        current = (self.parse_meta.get("encoding") or "").lower()
        sub_read = menu.addMenu(tr("enc.reopen"))
        sub_save = menu.addMenu(tr("enc.save_as"))
        for enc, key in self.ENCODINGS:
            a = sub_read.addAction(tr(key))
            a.setCheckable(True)
            a.setChecked(enc == current)
            a.triggered.connect(lambda _c=False, e=enc: self.reopen_with_encoding(e))
            b = sub_save.addAction(tr(key))
            b.setCheckable(True)
            b.setChecked(enc == current)
            b.triggered.connect(lambda _c=False, e=enc: self.change_save_encoding(e))
        sub_read.setToolTipsVisible(True)
        sub_read.setToolTip(tr("enc.reopen_tip"))
        sub_save.setToolTip(tr("enc.save_tip"))

    def change_save_encoding(self, encoding):
        """Le prochain enregistrement convertit le fichier dans `encoding` (le texte affiché ne change pas)."""
        if not self.current_file_path:
            return
        current = (self.parse_meta.get("encoding") or "").lower()
        if encoding == current:
            return
        text = self.get_full_text()
        try:
            text.encode(encoding)
        except UnicodeEncodeError as e:
            bad = text[e.start:e.end]
            QMessageBox.warning(self, tr("enc.title"), tr("enc.cannot", enc=encoding, chars=bad))
            return
        if QMessageBox.question(self, tr("enc.title"), tr("enc.confirm", old=current or "?", new=encoding),
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        self.parse_meta["encoding"] = encoding
        if encoding.startswith("utf") is False:
            self.parse_meta["bom"] = False
        self.lbl_encoding.setText(tr("status.encoding", enc=encoding + " *"))
        for ed in self.editors_top:              # marque le fichier modifié : à enregistrer pour convertir
            ed.setModified(True)
        self.update_window_title()
        self.status_bar.showMessage(tr("enc.pending", enc=encoding), 10000)

    def reopen_with_encoding(self, encoding):
        """Recharge le fichier courant en imposant un encodage."""
        if not self.current_file_path:
            QMessageBox.warning(self, tr("common.warning"), tr("reopen.none"))
            return
        if not self.confirm_discard_changes():
            return
        self.load_file(self.current_file_path, encoding)

    LOAD_STEPS = 6

    def load_progress(self, step, key=None):
        """1.17.7 : barre de chargement (barre d'état) : étape `step` sur LOAD_STEPS, texte `key` ; None : cachée.
        Seule la barre d'état est redessinée entre les étapes : aucun événement n'est traité pendant le chargement
        (minuteries de vérification, de récupération… : pas d'exécution au milieu du chargement)."""
        bar = getattr(self, "load_bar", None)
        if bar is None:
            return
        if step is None:
            bar.setVisible(False)
            return
        bar.setRange(0, self.LOAD_STEPS)
        bar.setValue(step)
        bar.setFormat(tr(key) if key else "%p %")
        bar.setVisible(True)
        from PyQt6.QtCore import QCoreApplication, QEvent
        QCoreApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest.value)   # place la barre, rien d'autre
        self.status_bar.repaint()

    def load_file(self, file_path, forced_encoding=None, quiet=False):
        try:
            self._load_file(file_path, forced_encoding, quiet)
        finally:
            self.load_progress(None)

    def _load_file(self, file_path, forced_encoding=None, quiet=False):
        try:
            # La lecture est faite AVANT de toucher à l'état courant :
            # en cas d'erreur, le fichier précédemment ouvert reste intact.
            self.load_progress(0, "load.step_read")
            parsed_data = parse_mtc_file(file_path, forced_encoding)
        except Exception as e:
            QMessageBox.critical(self, tr("common.error"), str(e))
            return

        try:
            prev = self.current_file_path
            if prev and os.path.normcase(os.path.dirname(os.path.abspath(prev))) != \
                    os.path.normcase(os.path.dirname(os.path.abspath(file_path))):
                self.reset_search()                  # autre projet : la recherche du précédent est effacée
            self.current_file_path = file_path
            try:
                self.loaded_mtime = os.path.getmtime(file_path)
            except OSError:
                self.loaded_mtime = None
            self.parse_meta = {
                'order': parsed_data['order'],
                'bom': parsed_data['bom'],
                'eol': parsed_data['eol'],
                'encoding': parsed_data['encoding'],
            }

            eol_modes = {
                "\r\n": QsciScintilla.EolMode.EolWindows,
                "\n": QsciScintilla.EolMode.EolUnix,
                "\r": QsciScintilla.EolMode.EolMac,
            }
            eol_mode = eol_modes.get(parsed_data['eol'], QsciScintilla.EolMode.EolWindows)

            contents = [parsed_data['history'], parsed_data['declarations'], parsed_data['programme']]
            if len(self.editors_top) >= 3:
                for i, content in enumerate(contents):
                    self.load_progress(1 + i, ("load.step_history", "load.step_decl", "load.step_prog")[i])
                    self.editors_top[i].setText(content)
                    self.editors_top[i].setEolMode(eol_mode)
                    self.editors_bottom[i].setEolMode(eol_mode)
                    # Empêche d'annuler (Ctrl+Z) le chargement initial
                    self.editors_top[i].SendScintilla(QsciScintilla.SCI_EMPTYUNDOBUFFER)
                    self.editors_top[i].setModified(False)
                    self.editors_bottom[i].setModified(False)

            # Version de référence = contenu lu sur le disque (volet Original + zones vertes)
            self.compare_path = None           # un nouveau fichier : retour à la comparaison avec le disque
            self.load_progress(4, "load.step_compare")
            self.set_disk_baseline(contents)
            self.load_progress(5, "load.step_finish")

            self.invalidate_declaration_index()
            self.check_and_update_revision()
            self.loaded_revision = self.current_revision
            self.loaded_rev_value = self.current_rev_value
            self.lbl_encoding.setText(tr("status.encoding", enc=parsed_data['encoding']))
            self.update_window_title()
            self.update_undo_actions()
            self.update_workspace()
            if hasattr(self, "workspace_dock") and not self.workspace_dock.isVisible():
                self.toggle_workspace(True)     # l'ouverture d'un programme affiche ses fichiers
            self.add_recent_file(file_path)
            self.update_edit_availability()

            if self.show_load_message and not quiet:
                message = tr("load.ok", path=file_path)
                if parsed_data['encoding'] != 'utf-8':
                    message += tr("load.enc_note", enc=parsed_data['encoding'])
                notify(self, message, file_path, ms=5000)
            else:
                self.status_bar.showMessage(
                    tr("load.status", path=file_path, enc=parsed_data['encoding']), 6000
                )
        except Exception as e:
            QMessageBox.critical(self, tr("common.error"), str(e))

    @staticmethod
    def _sanitize_for_filename(text):
        """Retire les caractères interdits dans un nom de fichier Windows."""
        cleaned = text.replace(" ", "").replace("=", "-")
        cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '', cleaned)
        return cleaned or "ancienne-version"

    @staticmethod
    def _unique_path(path):
        """Évite d'écraser une archive existante en ajoutant _1, _2, ..."""
        if not os.path.exists(path):
            return path
        base, ext = os.path.splitext(path)
        counter = 1
        while os.path.exists(f"{base}_{counter}{ext}"):
            counter += 1
        return f"{base}_{counter}{ext}"

    @staticmethod
    def _archive_path(folder, name_only, rev_value, ext):
        """Nom de l'archive de l'ancienne version.
        - R255 = JJMMAA.NNN : la valeur de R255 fait foi -> NomOriginal_JJMMAA.NNN.ext (pas de compteur en plus) ;
        - R255 = JJMMAA (ou absent) : NomOriginal_JJMMAA.000.ext, le compteur 000 s'incrémente tant que le fichier existe."""
        rev = FileMixin._sanitize_for_filename(rev_value) if rev_value else "sansR255"
        if RE_REV_FULL.fullmatch(rev):
            return os.path.join(folder, f"{name_only}_{rev}{ext}")
        for n in range(1000):
            path = os.path.join(folder, f"{name_only}_{rev}.{n:03d}{ext}")
            if not os.path.exists(path):
                return path
        return FileMixin._unique_path(os.path.join(folder, f"{name_only}_{rev}.999{ext}"))

    def resplit_after_save(self):
        """Recharge le fichier enregistré pour que les onglets reflètent le nouveau découpage."""
        tab = self.tabs.currentIndex()
        self.load_file(self.current_file_path, self.parse_meta.get("encoding"), quiet=True)
        self.tabs.setCurrentIndex(tab)
        self.status_bar.showMessage(tr("save.resplit"), 8000)

    def file_changed_on_disk(self):
        """True si le fichier a été modifié par quelqu'un d'autre depuis son ouverture."""
        if self.loaded_mtime is None or not self.current_file_path:
            return False
        try:
            return abs(os.path.getmtime(self.current_file_path) - self.loaded_mtime) > 1e-6
        except OSError:
            return False

    @staticmethod
    def next_revision(value, today=None):
        """« 011126 » ou « 011126.004 » daté du jour -> « 011126.001 » / « 011126.005 » ; None si R255 n'est pas
        au format JJMMAA[.xxx] ou n'est pas daté du jour."""
        import datetime as _dt
        m = re.fullmatch(r"(\d{6})(?:\.(\d{3}))?", str(value or "").strip())
        today = today or _dt.date.today()
        if not m or m.group(1) != today.strftime("%d%m%y"):
            return None
        n = int(m.group(2) or 0) + 1
        return f"{m.group(1)}.{min(n, 999):03d}"

    def apply_next_revision(self):
        """Remplace la valeur de R255 dans l'éditeur par la suivante (voir next_revision). True si fait."""
        new = self.next_revision(self.current_rev_value)
        if not new:
            return False
        rx = re.compile(r"\b" + re.escape(self.revision_reg()) + r"\s*[=–\-]\s*(" + re.escape(self.current_rev_value)
                        + r")(?![\d.])", re.I)
        for editor in self.editors_top:
            for line in range(editor.lines()):
                text = editor.text(line)
                m = rx.search(text)
                if m:
                    editor.setSelection(line, m.start(1), line, m.end(1))
                    editor.replaceSelectedText(new)
                    self.check_and_update_revision()
                    self.status_bar.showMessage(tr("rev.auto_incremented", rev=new, reg=self.revision_reg()), 8000)
                    return True
        return False

    def save_file(self):
        """Enregistre le fichier. Retourne True si l'enregistrement a abouti."""
        if not self.current_file_path:
            QMessageBox.warning(self, tr("common.warning"), tr("save.no_file"))
            return False

        try:
            history_content = self.editors_top[0].text() if len(self.editors_top) > 0 else ""
            declarations_content = self.editors_top[1].text() if len(self.editors_top) > 1 else ""
            programme_content = self.editors_top[2].text() if len(self.editors_top) > 2 else ""

            dir_name = os.path.dirname(self.current_file_path)
            file_name = os.path.basename(self.current_file_path)
            name_only, ext = os.path.splitext(file_name)

            if self.file_changed_on_disk():
                if not ask_yes_no(self, tr("save.conflict_title"),
                                  tr("save.conflict", file=file_name), default_yes=False):
                    return False

            # R255 inchangé et daté du jour : complément incrémenté automatiquement (option)
            if (getattr(self, "auto_rev_increment", False) and self.loaded_rev_value
                    and self.current_rev_value == self.loaded_rev_value
                    and (history_content + declarations_content + programme_content) != self.baseline_full):
                if self.apply_next_revision():
                    history_content = self.editors_top[0].text()
                    declarations_content = self.editors_top[1].text()
                    programme_content = self.editors_top[2].text()

            if (self.warn_rev_unchanged and self.loaded_rev_value
                    and self.current_rev_value == self.loaded_rev_value
                    and (history_content + declarations_content + programme_content)
                    != self.baseline_full):
                if not ask_yes_no(self, tr("save.rev_title", reg=self.revision_reg()),
                                  tr("save.rev_unchanged", rev=self.current_revision),
                                  default_yes=False):
                    return False

            if self.warn_problems_on_save and self.check_enabled:
                self.run_check()
                serious = [p for p in self.problems if p["sev"] != "info"]
                if serious:
                    errors = sum(1 for p in serious if p["sev"] == "error")
                    if not ask_yes_no(self, tr("save.problems_title"),
                                      tr("save.problems", errors=errors,
                                         warnings=len(serious) - errors),
                                      default_yes=False):
                        self.show_problems_panel()
                        return False

            # L'archive porte la révision de l'ANCIENNE version (celle lue à l'ouverture)
            archive_path = self._archive_path(dir_name, name_only, self.loaded_rev_value, ext)
            archive_name = os.path.basename(archive_path)

            # Archivage selon le paramètre : demander / toujours / jamais
            do_archive = False
            if self.archive_mode == "always":
                do_archive = True
            elif self.archive_mode == "ask":
                msg_box = QMessageBox(self)
                msg_box.setWindowTitle(tr("save.title"))
                msg_box.setIcon(QMessageBox.Icon.Question)
                msg_box.setText(tr("save.ask"))
                msg_box.setInformativeText(tr("save.ask_info", archive=archive_name, file=file_name))
                
                btn_yes = msg_box.addButton(tr("btn.yes"), QMessageBox.ButtonRole.YesRole)
                msg_box.addButton(tr("btn.no"), QMessageBox.ButtonRole.NoRole)
                btn_cancel = msg_box.addButton(tr("btn.cancel"), QMessageBox.ButtonRole.RejectRole)
                msg_box.setDefaultButton(btn_yes)

                msg_box.exec()

                clicked = msg_box.clickedButton()

                if clicked == btn_cancel or clicked is None:
                    return False
                do_archive = (clicked == btn_yes)

            # R255 déjà numérotée (JJMMAA.NNN) : le nom d'archive est imposé -> prévenir s'il existe déjà
            if do_archive and os.path.exists(archive_path):
                box = QMessageBox(self)
                box.setIcon(QMessageBox.Icon.Warning)
                box.setWindowTitle(tr("save.exists_title"))
                box.setText(tr("save.exists", archive=archive_name, reg=self.revision_reg()))
                btn_replace = box.addButton(tr("save.exists_replace"), QMessageBox.ButtonRole.DestructiveRole)
                btn_skip = box.addButton(tr("save.exists_skip"), QMessageBox.ButtonRole.AcceptRole)
                btn_cancel2 = box.addButton(tr("btn.cancel"), QMessageBox.ButtonRole.RejectRole)
                box.setDefaultButton(btn_cancel2)
                box.setEscapeButton(btn_cancel2)
                box.exec()
                clicked = box.clickedButton()
                if clicked == btn_skip:
                    do_archive = False
                elif clicked != btn_replace:
                    return False

            archive_created = False
            archive_replaced = do_archive and os.path.exists(archive_path)
            if do_archive and os.path.exists(self.current_file_path):
                shutil.copy2(self.current_file_path, archive_path)
                archive_created = True

            try:
                save_mtc_file(
                    self.current_file_path,
                    history_content,
                    declarations_content,
                    programme_content,
                    self.parse_meta,
                )
            except Exception:
                # Échec : on ne laisse pas une archive orpheline (sauf si elle en remplaçait une existante)
                if archive_created and not archive_replaced:
                    try:
                        os.remove(archive_path)
                    except OSError:
                        pass
                raise
            try:
                self.loaded_mtime = os.path.getmtime(self.current_file_path)
            except OSError:
                self.loaded_mtime = None

            # Le fichier sur disque correspond maintenant à l'éditeur
            for editor in self.editors_top + self.editors_bottom:
                editor.setModified(False)
            self.loaded_revision = self.current_revision
            self.loaded_rev_value = self.current_rev_value

            # Nouvelle version de référence : plus de zones vertes, volet Original à jour
            self.set_disk_baseline([history_content, declarations_content, programme_content])
            self._v30_saved_path = self.current_file_path       # le bouton « Envoyer vers V30_root » peut apparaître
            self.lbl_encoding.setText(tr("status.encoding", enc=self.parse_meta.get("encoding") or "-"))
            self.update_window_title()
            self.clear_recovery()

            if do_archive:
                text = tr("save.done_archive", archive=archive_name, file=file_name)
            else:
                text = tr("save.done_plain", file=file_name)

            if self.show_save_message:
                notify(self, text, self.current_file_path, ms=8000)
            else:
                self.status_bar.showMessage(" ".join(text.split()), 8000)

            # Repère DECLARATIONS encore dans l'onglet Historique : on recharge pour redécouper
            if RE_MARK_DECL.search(history_content):
                self.resplit_after_save()
            return True

        except Exception as e:
            QMessageBox.critical(self, tr("save.error_title"), str(e))
            return False

    def save_file_as(self):
        """1.17.6 : Enregistrer sous : écrit le programme (même encodage, mêmes fins de ligne) sous un autre nom
        puis l'ouvre à la place de l'original, qui n'est pas modifié. Comme Enregistrer : avertissements « révision
        inchangée » et « anomalies » (selon les paramètres). Ni archive, ni incrément automatique de la révision.
        Jamais sur un lecteur réseau. Retourne True si la copie a été écrite."""
        if not self.current_file_path or len(self.editors_top) < 3:
            QMessageBox.warning(self, tr("common.warning"), tr("save.no_file"))
            return False
        src = self.current_file_path
        start = os.path.dirname(os.path.abspath(src))
        if is_network_path(src):                         # copie de travail : proposée dans le dossier local
            start = self.default_folder if self.default_folder and os.path.isdir(self.default_folder) else ""
        target, _f = QFileDialog.getSaveFileName(self, tr("file.save_as_title"),
                                                 os.path.join(start, os.path.basename(src)), tr("file.filter"))
        if not target:
            return False
        if os.path.normcase(os.path.abspath(target)) == os.path.normcase(os.path.abspath(src)):
            return self.save_file()                      # même fichier : enregistrement ordinaire (archive…)
        if is_network_path(target):
            QMessageBox.warning(self, tr("common.warning"), tr("save_as.network", file=target))
            return False

        texts = [ed.text() for ed in self.editors_top[:3]]
        changed = "".join(texts) != self.baseline_full
        if (self.warn_rev_unchanged and self.loaded_rev_value and changed
                and self.current_rev_value == self.loaded_rev_value):
            if not ask_yes_no(self, tr("save.rev_title", reg=self.revision_reg()),
                              tr("save.rev_unchanged", rev=self.current_revision), default_yes=False):
                return False
        if self.warn_problems_on_save and self.check_enabled:
            self.run_check()
            serious = [p for p in self.problems if p["sev"] != "info"]
            if serious:
                errors = sum(1 for p in serious if p["sev"] == "error")
                if not ask_yes_no(self, tr("save.problems_title"),
                                  tr("save.problems", errors=errors, warnings=len(serious) - errors),
                                  default_yes=False):
                    self.show_problems_panel()
                    return False
        try:
            save_mtc_file(target, texts[0], texts[1], texts[2], self.parse_meta)
        except Exception as e:
            QMessageBox.critical(self, tr("save.error_title"), str(e))
            return False
        self.clear_recovery()
        # la copie devient le fichier ouvert (mode Édition conservé ; encodage d'origine imposé à la relecture)
        self.load_file(target, forced_encoding=self.parse_meta.get("encoding"), quiet=True)
        text = tr("save_as.done", file=target, src=os.path.basename(src))
        if self.show_save_message:
            notify(self, text, target, ms=8000)
        else:
            self.status_bar.showMessage(" ".join(text.split()), 8000)
        return True

    # ------------------------------------------------------------------
    # Récupération après un arrêt brutal
    # ------------------------------------------------------------------
    def recovery_file(self):
        """Copie de secours de CETTE fenêtre : un fichier par processus, dans le dossier de l'utilisateur."""
        return os.path.join(user_dir(), f"mtc_notepad_recovery_{self.machine_tag()}_{os.getpid()}.json")

    @staticmethod
    def machine_tag():
        """Nom du poste, sans caractère interdit dans un nom de fichier."""
        import socket
        return re.sub(r"[^A-Za-z0-9-]", "-", socket.gethostname())[:40] or "pc"

    @staticmethod
    def pid_alive(pid):
        """True si un processus portant ce numéro existe encore."""
        if pid <= 0:
            return False
        if os.name == "nt":
            try:
                import ctypes
                k32 = ctypes.windll.kernel32
                handle = k32.OpenProcess(0x1000, False, pid)         # PROCESS_QUERY_LIMITED_INFORMATION
                if not handle:
                    return False
                code = ctypes.c_ulong()
                ok = k32.GetExitCodeProcess(handle, ctypes.byref(code))
                k32.CloseHandle(handle)
                return bool(ok) and code.value == 259                # STILL_ACTIVE
            except Exception:
                return True
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except OSError:
            return True
        return True

    def orphan_recoveries(self):
        """Copies de secours laissées par une fenêtre qui n'existe plus (arrêt brutal), les plus récentes d'abord.
        Une copie dont le processus tourne encore n'est jamais proposée, sauf si elle n'a pas été mise à jour depuis
        plus de 10 minutes (numéro de processus réutilisé)."""
        import glob
        import time
        found = []
        for path in glob.glob(os.path.join(user_dir(), f"mtc_notepad_recovery_{self.machine_tag()}_*.json")):
            m = re.search(r"_(\d+)\.json$", path)
            if not m or int(m.group(1)) == os.getpid():
                continue
            try:
                age = time.time() - os.path.getmtime(path)
            except OSError:
                continue
            if self.pid_alive(int(m.group(1))) and age < 600:
                continue
            found.append((os.path.getmtime(path), path))
        return [p for _t, p in sorted(found, reverse=True)]

    def clear_recovery(self):
        try:
            os.remove(self.recovery_file())
        except OSError:
            pass

    def autosave_recovery(self):
        """Copie de secours des onglets modifiés (toutes les minutes) ; supprimée dès qu'il n'y a plus de modification."""
        if self._recovery_busy or len(self.editors_top) < 3:
            return
        try:
            if not (self.current_file_path and self.has_unsaved_changes()):
                self.clear_recovery()
                return
            data = {"path": self.current_file_path, "time": datetime.datetime.now().isoformat(timespec="seconds"),
                    "texts": [ed.text() for ed in self.editors_top]}
            tmp = self.recovery_file() + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(tmp, self.recovery_file())
        except Exception:
            pass                                    # la copie de secours ne doit jamais gêner le travail

    def offer_recovery(self):
        """Au démarrage : propose de restaurer le travail non enregistré d'une session interrompue."""
        if self.secondary:
            return
        for path in self.orphan_recoveries():
            if self.has_unsaved_changes():
                return
            if not self.offer_recovery_file(path):
                return

    def offer_recovery_file(self, path):
        """Propose la restauration d'une copie ; retourne False si l'utilisateur a restauré (on s'arrête là)."""
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            texts = data["texts"]
            source = data.get("path") or ""
            assert len(texts) == 3 and all(isinstance(t, str) for t in texts)
        except Exception:
            self.discard_file(path)
            return True
        self._recovery_busy = True
        try:
            if not (source and os.path.isfile(source)):
                QMessageBox.warning(self, tr("rec.title"), tr("rec.missing", path=source, copy=path))
                return True
            when = str(data.get("time", "")).replace("T", " ")
            answer = QMessageBox.question(self, tr("rec.title"), tr("rec.ask", file=os.path.basename(source), time=when),
                                          QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                self.discard_file(path)
                return True
            self.discard_file(path)
            self.load_file(source, quiet=True)
            for editor, text in zip(self.editors_top, texts):
                if editor.text() != text:
                    editor.setText(text)
                    editor.setModified(True)
            self.update_window_title()
            self.status_bar.showMessage(tr("rec.done"), 8000)
            return False
        finally:
            self._recovery_busy = False

    @staticmethod
    def discard_file(path):
        try:
            os.remove(path)
        except OSError:
            pass
