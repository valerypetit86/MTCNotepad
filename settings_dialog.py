import os

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget, QFormLayout,
    QFontComboBox, QSpinBox, QCheckBox, QComboBox, QLineEdit, QPushButton,
    QDialogButtonBox, QLabel, QFileDialog, QGroupBox, QToolButton
)

from version import __version__
from translations import tr, available_languages, current_language
from icons import make_icon


def archive_choices():
    return [
        (tr("archive.ask"), "ask"),
        (tr("archive.always"), "always"),
        (tr("archive.never"), "never"),
    ]


PREVIEW_TEXT = "SQ1  R100=1.5  \\SA1:0 & (SMA1 # \\L0)  / commentaire"


class SettingsDialog(QDialog):
    """
    Fenêtre des paramètres. Ne modifie rien par elle-même : l'application
    récupère les valeurs avec values() après validation (OK).
    """
    applied = pyqtSignal(dict)          # bouton « Appliquer » : valeurs à appliquer sans fermer la fenêtre

    def __init__(self, values, defaults, check_callback, min_size, max_size, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("set.title"))
        self.setMinimumWidth(540)
        self._defaults = dict(defaults)
        self._check_callback = check_callback

        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_display_tab(min_size, max_size), tr("set.tab_display"))
        self.tabs.addTab(self._build_compare_tab(), tr("set.tab_cmp"))
        self.tabs.addTab(self._build_grafcet_tab(), tr("set.tab_grafcets"))
        self.tabs.addTab(self._build_files_tab(), tr("set.tab_files"))
        self.tabs.addTab(self._build_check_tab(), tr("set.tab_check"))
        self.tabs.addTab(self._build_update_tab(), tr("set.tab_update"))
        layout.addWidget(self.tabs)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Apply
            | QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.RestoreDefaults
        )
        buttons.button(QDialogButtonBox.StandardButton.Apply).setText(tr("btn.apply"))
        buttons.button(QDialogButtonBox.StandardButton.Apply).clicked.connect(lambda: self.applied.emit(self.values()))
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr("btn.ok"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("btn.cancel"))
        buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).setText(tr("set.defaults"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).clicked.connect(self.restore_defaults)
        layout.addWidget(buttons)

        self.set_values(values)

    # ------------------------------------------------------------------
    def _build_display_tab(self, min_size, max_size):
        tab = QWidget()
        lay = QVBoxLayout(tab)

        group_lang = QGroupBox(tr("set.group_lang"))
        lang_lay = QVBoxLayout(group_lang)
        lang_form = QFormLayout()
        self.combo_language = QComboBox()
        for code, name in available_languages():
            self.combo_language.addItem(name, code)
        lang_form.addRow(tr("set.lang"), self.combo_language)
        lang_lay.addLayout(lang_form)
        lang_lay.addWidget(QLabel(tr("set.lang_note")))
        lay.addWidget(group_lang)

        group_font = QGroupBox(tr("set.group_font"))
        form = QFormLayout(group_font)

        self.font_combo = QFontComboBox()
        self.font_combo.setFontFilters(QFontComboBox.FontFilter.MonospacedFonts)
        self.font_combo.currentFontChanged.connect(lambda _f: self.update_preview())
        form.addRow(tr("set.font"), self.font_combo)

        self.size_spin = QSpinBox()
        self.size_spin.setRange(min_size, max_size)
        self.size_spin.valueChanged.connect(lambda _v: self.update_preview())
        form.addRow(tr("set.size"), self.size_spin)

        self.lbl_preview = QLabel(PREVIEW_TEXT)
        self.lbl_preview.setMinimumHeight(54)
        self.lbl_preview.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self.lbl_preview.setStyleSheet(
            "background-color: #FFFFFF; color: #333333; border: 1px solid #B0B0B0; padding: 4px;"
        )
        form.addRow(tr("set.preview"), self.lbl_preview)
        lay.addWidget(group_font)

        group_view = QGroupBox(tr("set.group_editor"))
        vlay = QVBoxLayout(group_view)
        self.chk_whitespace = QCheckBox(tr("set.chk_ws"))
        self.chk_wrap = QCheckBox(tr("set.chk_wrap"))
        self.chk_minimap = QCheckBox(tr("set.chk_minimap"))
        self.chk_caret_line = QCheckBox(tr("set.chk_caret"))
        self.chk_autocomplete = QCheckBox(tr("set.chk_autocomplete"))
        self.chk_decl_comment = QCheckBox(tr("set.chk_decl_comment"))
        self.chk_decl_comment.setToolTip(tr("set.tip_decl_comment"))
        self.chk_auto_spaces = QCheckBox(tr("set.chk_auto_spaces"))
        self.chk_auto_spaces.setToolTip(tr("set.tip_auto_spaces"))
        for chk in (self.chk_whitespace, self.chk_wrap, self.chk_minimap, self.chk_caret_line, self.chk_autocomplete,
                    self.chk_decl_comment, self.chk_auto_spaces):
            vlay.addWidget(chk)
        lay.addWidget(group_view)

        group_tb = QGroupBox(tr("set.group_toolbar"))
        tlay = QVBoxLayout(group_tb)
        self.chk_tblabels = QCheckBox(tr("set.chk_tblabels"))
        self.chk_tblabels.setToolTip(tr("set.tip_tblabels"))
        self.chk_tblabels.toggled.connect(lambda _c: self._update_tb_preview())
        tlay.addWidget(self.chk_tblabels)
        prow = QHBoxLayout()
        prow.addWidget(QLabel(tr("set.preview_tb")))
        self._tb_buttons = []
        for kind, label in (("pencil", tr("act.edit_mode")), ("save", tr("set.tb_sample"))):
            btn = QToolButton()
            btn.setIcon(make_icon(kind))
            btn.setIconSize(QSize(24, 24))
            btn.setAutoRaise(True)
            btn.setEnabled(False)
            self._tb_buttons.append((btn, label.replace("&", "").split(" (")[0]))
            prow.addWidget(btn)
        prow.addStretch(1)
        tlay.addLayout(prow)
        lay.addWidget(group_tb)

        lay.addStretch(1)
        return tab

    def _update_tb_preview(self):
        style = (Qt.ToolButtonStyle.ToolButtonTextUnderIcon if self.chk_tblabels.isChecked()
                 else Qt.ToolButtonStyle.ToolButtonIconOnly)
        for btn, label in self._tb_buttons:
            btn.setText(label)
            btn.setToolButtonStyle(style)

    def _build_compare_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)

        group_cmp = QGroupBox(tr("set.group_cmpview"))
        clay = QVBoxLayout(group_cmp)
        self.chk_sync = QCheckBox(tr("set.chk_sync"))
        self.chk_linesync = QCheckBox(tr("set.chk_linesync"))
        self.chk_align = QCheckBox(tr("set.chk_align"))
        self.chk_sync.setToolTip(tr("set.tip_sync"))
        self.chk_linesync.setToolTip(tr("set.tip_linesync"))
        self.chk_align.setToolTip(tr("set.tip_align"))
        for chk in (self.chk_sync, self.chk_linesync, self.chk_align):
            clay.addWidget(chk)
        lay.addWidget(group_cmp)

        from ui_common import WATCH_COLORS        # import tardif : ui_common importe ce module
        group_watch = QGroupBox(tr("set.group_watch"))
        wlay = QVBoxLayout(group_watch)
        self.chk_watch_dbl = QCheckBox(tr("set.chk_watch_dbl"))
        self.chk_watch_dbl.setToolTip(tr("set.tip_watch_dbl"))
        wlay.addWidget(self.chk_watch_dbl)
        wlay.addWidget(QLabel(tr("set.watch_colors")))
        row = QHBoxLayout()
        for i, color in enumerate(WATCH_COLORS):
            sw = QLabel(str(i + 1))
            sw.setAlignment(Qt.AlignmentFlag.AlignCenter)
            sw.setFixedSize(28, 22)
            sw.setStyleSheet(f"background-color: {color}; color: #222222; border: 1px solid #888888; font-size: 10px;")
            row.addWidget(sw)
        row.addStretch(1)
        wlay.addLayout(row)
        lay.addWidget(group_watch)

        lay.addStretch(1)
        return tab

    def _build_grafcet_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)

        group = QGroupBox(tr("set.group_grafcets"))
        glay = QVBoxLayout(group)
        self.chk_gconds = QCheckBox(tr("set.chk_gconds"))
        self.chk_oneline = QCheckBox(tr("set.chk_oneline"))
        self.chk_gconds.setToolTip(tr("set.tip_gconds"))
        self.chk_oneline.setToolTip(tr("set.tip_oneline"))
        self.chk_gconds.toggled.connect(lambda _c: self._update_cond_preview())
        self.chk_oneline.toggled.connect(lambda _c: self._update_cond_preview())
        self.chk_gcolors = QCheckBox(tr("set.chk_gcolors"))
        self.chk_gcolors.setToolTip(tr("set.tip_gcolors"))
        glay.addWidget(self.chk_gconds)
        glay.addWidget(self.chk_oneline)
        glay.addWidget(self.chk_gcolors)
        glay.addWidget(QLabel(tr("set.preview_cond")))
        self.lbl_cond = QLabel()
        self.lbl_cond.setMinimumHeight(64)
        self.lbl_cond.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.lbl_cond.setStyleSheet(
            "background-color: #FFFFFF; color: #1B3A6B; border: 1px solid #B0B0B0; padding: 4px; font-family: Consolas, monospace;"
        )
        glay.addWidget(self.lbl_cond)
        lay.addWidget(group)

        lay.addStretch(1)
        return tab

    def _update_cond_preview(self):
        text = "1T3&(SA1:0# SA1:2)&\\L105&(R100<>R185)&((R400=2)#(R400=6))"
        if not self.chk_gconds.isChecked():
            self.lbl_cond.setText(tr("set.cond_off"))
        elif self.chk_oneline.isChecked():
            self.lbl_cond.setText(text)
        else:
            self.lbl_cond.setText(text.replace("&", "&\n", 2))

    def _build_files_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)

        group_save = QGroupBox(tr("set.group_save"))
        form = QFormLayout(group_save)
        self.combo_archive = QComboBox()
        for label, data in archive_choices():
            self.combo_archive.addItem(label, data)
        form.addRow(tr("set.archive"), self.combo_archive)
        self.chk_warn_rev = QCheckBox(tr("set.chk_warn_rev"))
        form.addRow(self.chk_warn_rev)
        self.chk_auto_rev = QCheckBox(tr("set.chk_auto_rev"))
        self.chk_auto_rev.setToolTip(tr("set.chk_auto_rev_tip"))
        form.addRow(self.chk_auto_rev)
        lay.addWidget(group_save)

        group_folder = QGroupBox(tr("set.group_folder"))
        flay = QVBoxLayout(group_folder)
        flay.addWidget(QLabel(tr("set.default_folder_help")))
        frow = QHBoxLayout()
        self.edit_folder = QLineEdit()
        self.edit_folder.setPlaceholderText(r"C:\V30_root")
        btn_folder = QPushButton(tr("set.browse"))
        btn_folder.clicked.connect(self.browse_default_folder)
        frow.addWidget(self.edit_folder, 1)
        frow.addWidget(btn_folder)
        flay.addLayout(frow)
        self.chk_toasts = QCheckBox(tr("set.chk_toasts"))
        self.chk_toasts.setToolTip(tr("set.tip_toasts"))
        flay.addWidget(self.chk_toasts)
        self.chk_workspace = QCheckBox(tr("act.workspace"))
        self.chk_workspace.setToolTip(tr("set.tip_workspace"))
        flay.addWidget(self.chk_workspace)
        self.chk_v30 = QCheckBox(tr("set.chk_v30"))
        self.chk_v30.setToolTip(tr("set.tip_v30"))
        flay.addWidget(self.chk_v30)
        lay.addWidget(group_folder)

        group_open = QGroupBox(tr("set.group_open"))
        olay = QVBoxLayout(group_open)
        self.chk_open_number = QCheckBox(tr("set.chk_open_number"))
        self.chk_open_number.setToolTip(tr("set.tip_open_number"))
        olay.addWidget(self.chk_open_number)
        olay.addWidget(QLabel(tr("set.mtc_roots")))
        self.edit_roots = QLineEdit()
        self.edit_roots.setToolTip(tr("set.mtc_roots_tip"))
        olay.addWidget(self.edit_roots)
        olay.addWidget(QLabel(tr("set.schematics_root")))
        self.edit_schem = QLineEdit()
        self.edit_schem.setToolTip(tr("set.schematics_tip"))
        olay.addWidget(self.edit_schem)
        lay.addWidget(group_open)

        group_assoc = QGroupBox(tr("set.group_assoc"))
        alay = QVBoxLayout(group_assoc)
        self.lbl_assoc = QLabel()
        self.lbl_assoc.setWordWrap(True)
        alay.addWidget(self.lbl_assoc)
        arow = QHBoxLayout()
        self.btn_assoc = QPushButton(tr("set.assoc_do"))
        self.btn_assoc.clicked.connect(self.associate_files)
        self.btn_unassoc = QPushButton(tr("set.assoc_undo"))
        self.btn_unassoc.clicked.connect(self.dissociate_files)
        arow.addWidget(self.btn_assoc)
        arow.addWidget(self.btn_unassoc)
        arow.addStretch(1)
        alay.addLayout(arow)
        import file_assoc
        group_assoc.setVisible(file_assoc.available())
        self.refresh_assoc()
        lay.addWidget(group_assoc)

        group_msg = QGroupBox(tr("set.group_msg"))
        vlay = QVBoxLayout(group_msg)
        self.chk_load_msg = QCheckBox(tr("set.chk_load_msg"))
        self.chk_save_msg = QCheckBox(tr("set.chk_save_msg"))
        vlay.addWidget(self.chk_load_msg)
        vlay.addWidget(self.chk_save_msg)
        vlay.addWidget(QLabel(tr("set.msg_note")))
        lay.addWidget(group_msg)

        lay.addStretch(1)
        return tab

    def refresh_assoc(self):
        import file_assoc
        st = file_assoc.status()
        self.lbl_assoc.setText(tr("set.assoc_" + st) if st != "unsupported" else "")
        self.btn_assoc.setEnabled(st in ("none", "other", "overridden", "ok"))
        self.btn_assoc.setText(tr("set.assoc_do") if st in ("none", "other") else tr("set.assoc_redo"))
        self.btn_unassoc.setEnabled(st != "none")

    def associate_files(self):
        import file_assoc
        from PyQt6.QtWidgets import QMessageBox
        ok, err = file_assoc.register()
        if not ok:
            QMessageBox.warning(self, tr("set.group_assoc"), tr("set.assoc_error").format(err=err))
        elif file_assoc.status() == "overridden":
            QMessageBox.information(self, tr("set.group_assoc"), tr("set.assoc_override_help"))
            try:
                os.startfile("ms-settings:defaultapps")
            except Exception:
                pass
        self.refresh_assoc()

    def dissociate_files(self):
        import file_assoc
        from PyQt6.QtWidgets import QMessageBox
        ok, err = file_assoc.unregister()
        if not ok:
            QMessageBox.warning(self, tr("set.group_assoc"), tr("set.assoc_error").format(err=err))
        self.refresh_assoc()

    def _build_check_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)

        group = QGroupBox(tr("set.group_checker"))
        glay = QVBoxLayout(group)
        self.chk_checker = QCheckBox(tr("set.chk_checker"))
        self.chk_warn_problems = QCheckBox(tr("set.chk_warn_problems"))
        glay.addWidget(self.chk_checker)
        glay.addWidget(self.chk_warn_problems)
        self.chk_unused = QCheckBox(tr("set.chk_unused"))
        glay.addWidget(self.chk_unused)
        glay.addWidget(QLabel(tr("set.exclusions")))
        self.edit_exclusions = QLineEdit()
        self.edit_exclusions.setPlaceholderText("L0 R255")
        glay.addWidget(self.edit_exclusions)
        lbl_help = QLabel(tr("set.exclusions_help"))
        lbl_help.setWordWrap(True)
        glay.addWidget(lbl_help)
        lay.addWidget(group)

        lay.addStretch(1)
        return tab

    def _build_update_tab(self):
        tab = QWidget()
        lay = QVBoxLayout(tab)

        group = QGroupBox(tr("set.group_source"))
        glay = QVBoxLayout(group)
        glay.addWidget(QLabel(tr("set.source_help")))
        row = QHBoxLayout()
        self.edit_source = QLineEdit()
        self.edit_source.setPlaceholderText(r"J:\DGBB\Methodes\Automatismes\Program\BDAutom\MTCNotepad")
        btn_browse = QPushButton(tr("set.browse"))
        btn_browse.clicked.connect(self.browse_source)
        row.addWidget(self.edit_source, 1)
        row.addWidget(btn_browse)
        glay.addLayout(row)
        lay.addWidget(group)

        group_opt = QGroupBox(tr("set.group_check"))
        olay = QVBoxLayout(group_opt)
        self.chk_startup = QCheckBox(tr("set.chk_startup"))
        olay.addWidget(self.chk_startup)
        row2 = QHBoxLayout()
        btn_check = QPushButton(tr("set.check_now"))
        btn_check.clicked.connect(self.check_now)
        row2.addWidget(btn_check)
        row2.addStretch(1)
        olay.addLayout(row2)
        olay.addWidget(QLabel(tr("set.installed", version=__version__)))
        lay.addWidget(group_opt)

        lay.addStretch(1)
        return tab

    # ------------------------------------------------------------------
    def browse_source(self):
        folder = QFileDialog.getExistingDirectory(
            self, tr("set.pick_folder"), self.edit_source.text().strip()
        )
        if folder:
            self.edit_source.setText(folder)

    def browse_default_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self, tr("set.pick_default"), self.edit_folder.text().strip()
        )
        if folder:
            self.edit_folder.setText(folder)

    def check_now(self):
        self._check_callback(self.edit_source.text().strip(), self)

    def update_preview(self):
        font = QFont(self.font_combo.currentFont().family())
        font.setPointSize(self.size_spin.value())
        self.lbl_preview.setFont(font)

    def restore_defaults(self):
        values = dict(self._defaults)
        # La source de mise à jour est propre au poste : on la conserve
        values["update_source"] = self.edit_source.text()
        # La langue est un choix de l'utilisateur, pas un « réglage d'affichage » : on la conserve
        values["language"] = self.combo_language.currentData()
        values["check_exclusions"] = self.edit_exclusions.text()
        # Le dossier de travail est propre au poste : on le conserve aussi
        values["default_folder"] = self.edit_folder.text()
        self.set_values(values)

    # ------------------------------------------------------------------
    def set_values(self, v):
        self.font_combo.setCurrentFont(QFont(v["font_family"]))
        self.size_spin.setValue(int(v["font_size"]))
        self.chk_whitespace.setChecked(bool(v["show_whitespace"]))
        self.chk_wrap.setChecked(bool(v["wrap_lines"]))
        self.chk_minimap.setChecked(bool(v["show_minimap"]))
        self.chk_caret_line.setChecked(bool(v["highlight_caret_line"]))
        self.chk_sync.setChecked(bool(v["sync_scroll"]))
        idx = self.combo_archive.findData(v["archive_mode"])
        self.combo_archive.setCurrentIndex(max(0, idx))
        self.chk_load_msg.setChecked(bool(v["show_load_message"]))
        self.chk_save_msg.setChecked(bool(v["show_save_message"]))
        self.edit_source.setText(str(v["update_source"]))
        self.chk_startup.setChecked(bool(v["check_updates_startup"]))
        self.edit_folder.setText(str(v.get("default_folder", "")))
        self.chk_autocomplete.setChecked(bool(v.get("autocomplete", True)))
        self.chk_decl_comment.setChecked(bool(v.get("decl_comment_help", True)))
        self.chk_auto_spaces.setChecked(bool(v.get("auto_spaces", False)))
        self.chk_warn_rev.setChecked(bool(v.get("warn_rev_unchanged", True)))
        self.chk_auto_rev.setChecked(bool(v.get("auto_rev_increment", False)))
        self.chk_checker.setChecked(bool(v.get("check_enabled", True)))
        self.chk_warn_problems.setChecked(bool(v.get("warn_problems_on_save", False)))
        self.chk_unused.setChecked(bool(v.get("check_unused", True)))
        self.edit_exclusions.setText(str(v.get("check_exclusions", "")))
        idx = self.combo_language.findData(v.get("language", current_language()))
        self.combo_language.setCurrentIndex(max(0, idx))
        self.chk_workspace.setChecked(bool(v.get("workspace_visible", False)))
        self.chk_align.setChecked(bool(v.get("diff_align", True)))
        self.chk_toasts.setChecked(bool(v.get("toasts", True)))
        self.chk_tblabels.setChecked(bool(v.get("toolbar_labels", False)))
        self.chk_v30.setChecked(bool(v.get("v30_send_enabled", True)))
        self.chk_linesync.setChecked(bool(v.get("line_sync", True)))
        self.chk_open_number.setChecked(bool(v.get("open_by_number", True)))
        self.edit_roots.setText(str(v.get("mtc_roots", "")))
        self.edit_schem.setText(str(v.get("schematics_root", "")))
        self.chk_watch_dbl.setChecked(bool(v.get("watch_dblclick", True)))
        self.chk_gconds.setChecked(bool(v.get("grafcet_conditions", True)))
        self.chk_oneline.setChecked(bool(v.get("grafcet_oneline", False)))
        self.chk_gcolors.setChecked(bool(v.get("grafcet_colors", False)))
        self.update_preview()
        self._update_tb_preview()
        self._update_cond_preview()

    def values(self):
        return {
            "font_family": self.font_combo.currentFont().family(),
            "font_size": self.size_spin.value(),
            "show_whitespace": self.chk_whitespace.isChecked(),
            "wrap_lines": self.chk_wrap.isChecked(),
            "show_minimap": self.chk_minimap.isChecked(),
            "highlight_caret_line": self.chk_caret_line.isChecked(),
            "sync_scroll": self.chk_sync.isChecked(),
            "archive_mode": self.combo_archive.currentData(),
            "show_load_message": self.chk_load_msg.isChecked(),
            "show_save_message": self.chk_save_msg.isChecked(),
            "update_source": self.edit_source.text().strip(),
            "check_updates_startup": self.chk_startup.isChecked(),
            "language": self.combo_language.currentData(),
            "default_folder": self.edit_folder.text().strip(),
            "warn_rev_unchanged": self.chk_warn_rev.isChecked(),
            "auto_rev_increment": self.chk_auto_rev.isChecked(),
            "autocomplete": self.chk_autocomplete.isChecked(),
            "decl_comment_help": self.chk_decl_comment.isChecked(),
            "auto_spaces": self.chk_auto_spaces.isChecked(),
            "check_enabled": self.chk_checker.isChecked(),
            "check_exclusions": self.edit_exclusions.text().strip(),
            "warn_problems_on_save": self.chk_warn_problems.isChecked(),
            "check_unused": self.chk_unused.isChecked(),
            "workspace_visible": self.chk_workspace.isChecked(),
            "diff_align": self.chk_align.isChecked(),
            "toasts": self.chk_toasts.isChecked(),
            "toolbar_labels": self.chk_tblabels.isChecked(),
            "v30_send_enabled": self.chk_v30.isChecked(),
            "line_sync": self.chk_linesync.isChecked(),
            "open_by_number": self.chk_open_number.isChecked(),
            "mtc_roots": self.edit_roots.text().strip(),
            "schematics_root": self.edit_schem.text().strip(),
            "watch_dblclick": self.chk_watch_dbl.isChecked(),
            "grafcet_conditions": self.chk_gconds.isChecked(),
            "grafcet_oneline": self.chk_oneline.isChecked(),
            "grafcet_colors": self.chk_gcolors.isChecked(),
        }
