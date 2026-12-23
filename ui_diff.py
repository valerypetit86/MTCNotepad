"""Comparaison avec la version d'origine ou un autre fichier : volet Original, zones modifiées."""
from ui_common import *
from ui_widgets import *


# Clé « état inconnu » : le prochain passage nettoie (lignes réaffichées, remplissage effacé) même si le mode est
# désactivé. Corrige des lignes restées masquées dans le volet de gauche (numéros de ligne non consécutifs).
DIRTY = object()
SCI_GETALLLINESVISIBLE = 2236


class DiffMixin:
    # ------------------------------------------------------------------
    # Volet « original » (comparaison)
    # ------------------------------------------------------------------
    def toggle_original(self, checked):
        """Affiche ou masque l'original à droite du code en cours (affichage seulement)."""
        self.original_tabs.setVisible(checked)
        if not checked:
            self.clear_line_sync()
            self.apply_alignment()
            self.apply_filter()
        if checked:
            self.original_tabs.setCurrentIndex(self.tabs.currentIndex())
            total = self.main_splitter.width()
            if total > 0:
                self.main_splitter.setSizes([total // 2, total - total // 2])
            self.refresh_diff()
            if not getattr(self, "_compare_hint_shown", False):      # une seule fois par session (fenêtre)
                self._compare_hint_shown = True
                QTimer.singleShot(0, self.show_compare_hint)
        else:
            self.hide_compare_hint()

    # --- bulles « Glisser ici un projet pour ouvrir / comparer » (1.15.0) ------------------------------------------
    COMPARE_HINT_MS = 1500

    def _make_hint(self, key):
        lbl = QLabel(self)
        lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("QLabel { background: #FFFFE1; color: #202020; border: 1px solid #8C8C8C;"
                          " border-radius: 8px; padding: 14px 26px; font-size: 15pt; }")
        lbl.setText(tr(key))
        lbl.adjustSize()
        return lbl

    def _center_hint(self, lbl, pane):
        """Bulle centrée sur le volet (coordonnées de la fenêtre)."""
        center = pane.mapTo(self, pane.rect().center())
        x = max(0, min(center.x() - lbl.width() // 2, self.width() - lbl.width()))
        y = max(0, min(center.y() - lbl.height() // 2, self.height() - lbl.height()))
        lbl.move(x, y)
        lbl.raise_()
        lbl.show()

    def show_compare_hint(self):
        """Deux bulles affichées brièvement à l'ouverture de la comparaison : « ouvrir » au centre du volet de
        gauche, « comparer » au centre du volet de droite."""
        if not self.original_tabs.isVisibleTo(self):
            return
        if getattr(self, "_compare_hint", None) is None:
            self._open_hint = self._make_hint("diff.drop_hint_open")
            self._compare_hint = self._make_hint("diff.drop_hint")
            self._compare_hint_timer = QTimer(self)
            self._compare_hint_timer.setSingleShot(True)
            self._compare_hint_timer.timeout.connect(self.hide_compare_hint)
        self._center_hint(self._open_hint, self.tabs)
        self._center_hint(self._compare_hint, self.original_tabs)
        self._compare_hint_timer.start(self.COMPARE_HINT_MS)

    def hide_compare_hint(self):
        for name in ("_open_hint", "_compare_hint"):
            lbl = getattr(self, name, None)
            if lbl is not None:
                lbl.hide()

    def goto_change(self, direction, original=False):
        """F7 / Maj+F7 : saute au bloc modifié suivant / précédent de l'onglet courant.
        original=True : parcourt les modifications dans le volet Original (boutons à droite des onglets) ;
        le volet de gauche suit (surlignage de la ligne correspondante)."""
        if original:
            if not self.original_tabs.isVisible():
                return
            ed = self.original_editors[self.original_tabs.currentIndex()]
            mask = (1 << MARKER_CHANGED) | (1 << MARKER_INSERTED)
        else:
            ed = self.get_active_editor()
            mask = 1 << MARKER_CHANGED
        if ed is None:
            return
        total = ed.lines()

        def marked(n):
            return 0 <= n < total and bool(ed.markersAtLine(n) & mask)

        line, _ = ed.getCursorPosition()
        if direction > 0:
            n = line
            while marked(n):
                n += 1
            target = ed.markerFindNext(n, mask) if n < total else -1
            if target < 0:
                target = ed.markerFindNext(0, mask)
        else:
            n = line
            while marked(n):
                n -= 1
            target = ed.markerFindPrevious(n, mask) if n >= 0 else -1
            if target < 0:
                target = ed.markerFindPrevious(total - 1, mask)
            while target > 0 and marked(target - 1):
                target -= 1
        if target >= 0:
            ed.setCursorPosition(target, 0)
            ed.ensureLineVisible(target)
            ed.setFocus()

    # ------------------------------------------------------------------
    # Alignement des deux volets (lignes de remplissage), compteur et filtre « lignes modifiées »
    # ------------------------------------------------------------------
    def apply_alignment(self):
        """Ajoute, du côté qui a le moins de lignes, des lignes vides grisées (annotations : elles ne font pas partie
        du texte) pour que les lignes identiques soient à la même hauteur dans les deux volets."""
        if self.baseline is None or len(self.editors_top) < 3:
            return
        active = self.original_tabs.isVisible() and self.diff_align
        for i in range(3):
            left, right = self.editors_top[i], self.original_editors[i]
            if not active:
                if self._align_key[i] is not None:
                    left.clearAnnotations()
                    right.clearAnnotations()
                    self._align_key[i] = None
                continue
            current, base = left.text(), self.baseline[i]
            key = (len(current), hash(current), len(base), hash(base))
            if self._align_key[i] == key:
                continue
            self._align_key[i] = key
            pads_old, pads_new = alignment_pads(base, current)
            for ed, pads in ((right, pads_old), (left, pads_new)):
                ed.setAnnotationDisplay(QsciScintilla.AnnotationDisplay.AnnotationStandard)
                ed.SendScintilla(QsciScintilla.SCI_STYLESETBACK, ALIGN_STYLE, ALIGN_BG)
                ed.clearAnnotations()
                for line, n in pads.items():
                    if line < ed.lines():
                        ed.annotate(line, "\n".join([" "] * n), ALIGN_STYLE)

    def toggle_only_changes(self, checked):
        self.diff_only_changes = checked
        self._filter_key = [DIRTY, DIRTY, DIRTY]      # état réel inconnu : nettoyage forcé
        self.apply_filter()

    def apply_filter(self):
        """« Lignes modifiées seulement » : masque les zones identiques (2 lignes de contexte), dans les deux volets."""
        if self.baseline is None or len(self.editors_top) < 3:
            return
        active = self.original_tabs.isVisible() and self.diff_only_changes
        for i in range(3):
            left, right = self.editors_top[i], self.original_editors[i]
            if not active:
                if self._filter_key[i] is not None or not left.SendScintilla(SCI_GETALLLINESVISIBLE) \
                        or not right.SendScintilla(SCI_GETALLLINESVISIBLE):
                    for ed in (left, right):
                        ed.SendScintilla(QsciScintilla.SCI_SHOWLINES, 0, max(0, ed.lines() - 1))
                    self._filter_key[i] = None
                continue
            current, base = left.text(), self.baseline[i]
            key = (len(current), hash(current), len(base), hash(base), left.getCursorPosition()[0])
            if self._filter_key[i] == key:
                continue
            self._filter_key[i] = key
            for ed in (left, right):
                ed.SendScintilla(QsciScintilla.SCI_SHOWLINES, 0, max(0, ed.lines() - 1))
            caret = left.getCursorPosition()[0]
            for a1, a2, b1, b2 in unchanged_ranges(base, current):
                pieces = [(a1, a2, b1, b2)]
                if b1 <= caret <= b2:                               # la ligne du curseur reste visible
                    pieces = [(a1, a1 + caret - b1 - 1, b1, caret - 1), (a1 + caret - b1 + 1, a2, caret + 1, b2)]
                for p1, p2, q1, q2 in pieces:
                    if p2 >= p1:
                        right.SendScintilla(QsciScintilla.SCI_HIDELINES, p1, p2)
                        left.SendScintilla(QsciScintilla.SCI_HIDELINES, q1, q2)

    def update_change_counter(self):
        """Compteur « modification 3 / 12 » de l'onglet affiché (d'après la ligne du curseur de l'original)."""
        lbl = getattr(self, "lbl_change_count", None)
        if lbl is None or self.baseline is None or len(self.editors_top) < 3:
            return
        tab = self.original_tabs.currentIndex()
        if tab < 0:
            return
        current = self.editors_top[tab].text()
        key = (tab, len(current), hash(current), len(self.baseline[tab]), hash(self.baseline[tab]))
        if getattr(self, "_chg_key", None) != key:
            self._chg_key = key
            self._chg_list = change_blocks(self.baseline[tab], current)
        blocks = self._chg_list
        if not blocks:
            lbl.setText("0")
            return
        line = self.original_editors[tab].getCursorPosition()[0]
        idx = sum(1 for b in blocks if b[0] <= line)
        lbl.setText(f"{idx} / {len(blocks)}")

    def toggle_sync_scroll(self, checked):
        self.sync_scroll_enabled = checked
        self.settings.setValue("sync_scroll", checked)
        self.settings.sync()

    def on_main_tab_changed(self, index):
        self.update_cursor_position()
        if self.original_tabs.currentIndex() != index:
            self.original_tabs.setCurrentIndex(index)

    def on_original_tab_changed(self, index):
        if self.tabs.currentIndex() != index:
            self.tabs.setCurrentIndex(index)

    def line_maps(self, tab):
        """Correspondance de lignes (original -> code en cours, code en cours -> original), mise en cache."""
        current = self.editors_top[tab].text()
        key = (len(current), hash(current), len(self.baseline[tab]), hash(self.baseline[tab]))
        cache = getattr(self, "_line_map_cache", None)
        if cache is None:
            cache = self._line_map_cache = {}
        if cache.get(tab, (None,))[0] != key:
            cache[tab] = (key, build_line_map(self.baseline[tab], current))
        return cache[tab][1]

    def clear_line_sync(self):
        for ed in list(self.editors_top) + list(self.original_editors):
            ed.markerDeleteAll(MARKER_SYNC)

    def on_cursor_line_changed(self, editor, line):
        """Original affiché ou comparaison en cours : un clic sur une ligne surligne la ligne correspondante de
        l'autre volet (jaune) et la rend visible."""
        if self.baseline is not None and editor in self.original_editors:
            self.update_change_counter()
        if (self.baseline is None or not self.original_tabs.isVisible() or len(self.editors_top) < 3
                or not getattr(self, "line_sync", True)):
            return
        if editor in self.editors_top:
            tab, from_current = self.editors_top.index(editor), True
        elif editor in self.editors_bottom:
            tab, from_current = self.editors_bottom.index(editor), True
        elif editor in self.original_editors:
            tab, from_current = self.original_editors.index(editor), False
        else:
            return
        if tab != self.tabs.currentIndex():
            return
        try:
            old_to_new, new_to_old = self.line_maps(tab)
            table = new_to_old if from_current else old_to_new
            if not (0 <= line < len(table)):
                return
            target = self.original_editors[tab] if from_current else self.editors_top[tab]
            mapped = max(0, min(table[line], target.lines() - 1))
            self.clear_line_sync()
            target.markerAdd(mapped, MARKER_SYNC)
            target.ensureLineVisible(mapped)
        except Exception:
            pass                                  # accessoire : ne jamais gêner la saisie

    def sync_scroll_from(self, source, target, updated):
        """1.17.8 : défilement de l'éditeur actif sans valueChanged (touches, sauts du logiciel) : reporté sur
        l'autre volet. Seul l'éditeur qui a le focus entraîne l'autre (pas d'aller-retour entre les deux volets)."""
        if not updated & 0x4:                     # SC_UPDATE_V_SCROLL
            return
        if not (source.hasFocus() or source.viewport().hasFocus()):
            return
        value = source.verticalScrollBar().value()
        if target.verticalScrollBar().value() != value:
            self.sync_scroll_to(target, value)

    def sync_scroll_to(self, target, value):
        """Reporte le défilement d'un volet sur l'autre (si activé)."""
        if (self._syncing_scroll or not self.sync_scroll_enabled
                or not self.original_tabs.isVisible()):
            return
        self._syncing_scroll = True
        try:
            target.verticalScrollBar().setValue(value)
        finally:
            self._syncing_scroll = False

    # ------------------------------------------------------------------
    # Zones modifiées (comparaison avec la version du disque)
    # ------------------------------------------------------------------
    def schedule_diff(self):
        self.diff_timer.start()

    def set_baseline(self, sections):
        """Définit la version de référence (celle du disque) et met à jour le volet Original."""
        self.baseline = list(sections)
        self.baseline_full = "".join(sections)
        self._diff_cache = [None, None, None]
        # Volet de gauche : le texte reste, avec ses lignes masquées et ses lignes de remplissage ; la remise à
        # zéro doit donc forcer le nettoyage (None = « rien d'appliqué » laisserait des lignes cachées).
        self._align_key = [DIRTY, DIRTY, DIRTY]
        self._filter_key = [DIRTY, DIRTY, DIRTY]

        eol_modes = {
            "\r\n": QsciScintilla.EolMode.EolWindows,
            "\n": QsciScintilla.EolMode.EolUnix,
            "\r": QsciScintilla.EolMode.EolMac,
        }
        eol_mode = eol_modes.get(self.parse_meta.get('eol', "\r\n"), QsciScintilla.EolMode.EolWindows)

        for i, editor in enumerate(self.original_editors):
            editor.setText(self.baseline[i])
            editor.SendScintilla(QsciScintilla.SCI_EMPTYUNDOBUFFER)
            editor.setEolMode(eol_mode)
        self.refresh_diff()
        self.refresh_watch()

    def set_disk_baseline(self, sections):
        """Mémorise le contenu du disque ; il sert de référence sauf si on compare avec un autre fichier."""
        self.disk_sections = list(sections)
        if self.compare_path is None:
            self.set_baseline(sections)
            self.update_original_tab_titles()

    def update_original_tab_titles(self):
        names = original_tab_names()
        if self.compare_path:
            base = os.path.basename(self.compare_path)
            base = base if len(base) <= 24 else base[:21] + "..."
            names = [f"{base} - {n.split(' (')[0]}" for n in names]
        for i, name in enumerate(names):
            self.original_tabs.setTabText(i, name)
        if hasattr(self, "btn_close_compare"):
            self.btn_close_compare.setVisible(self.compare_path is not None)
        if hasattr(self, "action_compare_reset"):
            self.action_compare_reset.setEnabled(self.compare_path is not None)
        self.update_report_button()

    def update_report_button(self):
        """Bouton « Rapport de modifications » : visible si une modification est en cours ou si une autre version
        du projet est ouverte en comparaison."""
        act = getattr(self, "action_report_tb", None)
        if act is None:
            return
        act.setVisible(bool(self.current_file_path) and (self.compare_path is not None or any(self.diff_counts)))

    def compare_with_file(self, path=None):
        """Compare le programme affiché avec un autre fichier .MTC (affiché dans le volet Original).
        `path` : fichier déposé sur le volet Original ; sinon il est demandé."""
        if not self.current_file_path or len(self.editors_top) < 3:
            QMessageBox.information(self, tr("common.warning"), tr("cmp.no_file"))
            return
        if not path:
            start = os.path.dirname(os.path.abspath(self.compare_path or self.current_file_path))
            path, _f = QFileDialog.getOpenFileName(self, tr("cmp.dialog_title"), start, tr("file.filter"))
        if not path:
            return
        if os.path.normcase(os.path.abspath(path)) == os.path.normcase(os.path.abspath(self.current_file_path)):
            QMessageBox.information(self, tr("common.warning"), tr("cmp.same_file"))
            return
        try:
            data = parse_mtc_file(path, None)
        except Exception as e:
            QMessageBox.critical(self, tr("common.error"), str(e))
            return
        self.compare_path = path
        self.set_baseline([data["history"], data["declarations"], data["programme"]])
        self.update_original_tab_titles()
        if not self.original_tabs.isVisible():
            self.action_toggle_original.setChecked(True)
            self.toggle_original(True)
        self.refresh_diff()
        self.report_comparison()

    def reset_comparison(self):
        """Revient à la comparaison avec la version du disque."""
        if self.compare_path is None or self.disk_sections is None:
            return
        self.compare_path = None
        self.set_baseline(self.disk_sections)
        self.update_original_tab_titles()
        self.status_bar.showMessage(tr("cmp.reset"), 6000)

    def report_comparison(self):
        names = tab_names()
        same = not any(self.diff_counts)
        if same:
            msg = tr("cmp.identical", file=os.path.basename(self.compare_path))
        else:
            detail = ", ".join(f"{names[i]} : {self.diff_counts[i]}" for i in range(3))
            msg = tr("cmp.result", file=os.path.basename(self.compare_path), detail=detail)
        self.status_bar.showMessage(msg, 15000)

    def apply_marks(self, editor, marks):
        editor.markerDeleteAll(MARKER_CHANGED)
        for line in sorted(marks):
            editor.markerAdd(line, MARKER_CHANGED)

    def insertion_lines(self, editor, insert_points):
        """
        Lignes de l'original à souligner : celle située juste avant le point
        d'insertion (ou la première ligne si l'ajout est tout en haut).
        """
        last = max(0, editor.lines() - 1)
        return {min(last, max(0, p - 1)) for p in insert_points}

    def apply_insert_marks(self, editor, lines):
        editor.markerDeleteAll(MARKER_INSERTED)
        for line in sorted(lines):
            editor.markerAdd(line, MARKER_INSERTED)

    def refresh_diff(self):
        """Recalcule et affiche les zones modifiées (code en cours + volet Original)."""
        self.diff_timer.stop()
        if self.baseline is None or len(self.editors_top) < 3:
            return

        current_texts = [ed.text() for ed in self.editors_top]

        for i in range(3):
            if self._diff_cache[i] == current_texts[i]:
                continue                      # onglet inchangé depuis le dernier calcul
            self._diff_cache[i] = current_texts[i]
            if current_texts[i] == self.baseline[i]:
                new_marks, old_marks, insert_points = set(), set(), set()
            else:
                new_marks, old_marks, insert_points = compute_line_diff(
                    self.baseline[i], current_texts[i])

            self.diff_counts[i] = len(new_marks | old_marks)

            # Code en cours : lignes ajoutées / modifiées en vert
            self.apply_marks(self.editors_top[i], new_marks)
            self.editors_top[i].minimap.set_marks(new_marks)
            self.editors_bottom[i].minimap.set_marks(new_marks)

            # Original : lignes modifiées / supprimées en rouge pâle,
            # et trait vert sous la ligne qui précède un ajout de lignes
            original = self.original_editors[i]
            ins_lines = self.insertion_lines(original, insert_points)
            self.apply_marks(original, old_marks)
            self.apply_insert_marks(original, ins_lines)
            original.minimap.set_marks(old_marks | ins_lines)

            label = tab_names()[i] + (" ●" if new_marks else "")
            if self.tabs.tabText(i) != label:
                self.tabs.setTabText(i, label)
        self.update_report_button()
        self.apply_alignment()
        self.apply_filter()
        self.update_change_counter()
