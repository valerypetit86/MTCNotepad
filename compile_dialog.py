"""
compile_dialog.py - Fenêtre « Compiler » de MTC Notepad.

Compile le programme ouvert avec les outils d'origine de V30_root (UDI.EXE,
MCO80, MCO86, MCO.EXE, OH80, OH86...) exécutés par l'émulateur intégré :
plus besoin de DOSBox. La fenêtre n'est pas modale : on peut corriger le
code pendant qu'elle reste ouverte, puis relancer.
"""
import hashlib
import html
import os

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QUrl
from PyQt6.QtGui import QFont, QColor, QBrush, QTextCursor, QDesktopServices
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QComboBox, QLineEdit,
    QPushButton, QPlainTextEdit, QListWidget, QListWidgetItem, QFileDialog,
    QSplitter, QWidget, QMessageBox, QGroupBox, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
)

import compile_history
import eprom
import mtc_compile as mc
from translations import tr

LOG_FONT = "Consolas"
MAX_LOG_CHARS = 2_000_000          # au-delà, le journal est tronqué à l'affichage


class CompileWorker(QThread):
    """Exécute la compilation hors du thread de l'interface."""
    output = pyqtSignal(str)
    done = pyqtSignal(object)

    def __init__(self, job, parent=None):
        super().__init__(parent)
        # Pile de 64 Mo : l'émulateur imbrique les programmes (UDI -> SUBMIT -> PLM86, LINK86... chacun dans un
        # processeur Unicorn lancé depuis un appel système du précédent), ce qui consomme beaucoup de pile native.
        # Un thread hérite sinon de la pile de l'exe : 2 Mo sous python.exe, 1 Mo dans l'exe PyInstaller, d'où un
        # plantage silencieux de l'exe seulement (GEN352.CSD).
        self.setStackSize(64 * 1024 * 1024)
        self.job = job
        job.echo = self.output.emit

    def run(self):
        try:
            res = self.job.run()
        except BaseException as e:       # sécurité : l'interface ne doit jamais rester bloquée
            res = mc.CompileResult(255, f"\n*** Erreur interne : {e}\n", [], [
                mc.Diagnostic("error", f"Erreur interne : {e}")], 0.0)
        self.done.emit(res)


class CompileDialog(QDialog):
    def __init__(self, main_window, mtc_path, settings, default_v30_root=""):
        super().__init__(main_window)
        self.main = main_window
        self.settings = settings
        self.mtc_path = os.path.abspath(mtc_path)
        self.folder = os.path.dirname(self.mtc_path)
        self.worker = None
        self.procedures = []
        self._custom_cache = {}
        self._log_len = 0

        self.setWindowTitle(tr("bld.title", file=os.path.basename(self.mtc_path)))
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)
        self.resize(900, 720)

        lay = QVBoxLayout(self)

        # --- Programme et environnement --------------------------------
        top = QGroupBox(tr("bld.group_target"))
        form = QFormLayout(top)
        lbl_file = QLabel(f"<b>{html.escape(os.path.basename(self.mtc_path))}</b>"
                          f"&nbsp;&nbsp;<small>{html.escape(self.folder)}</small>")
        lbl_file.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow(tr("bld.file"), lbl_file)

        row_root = QHBoxLayout()
        self.edit_root = QLineEdit()
        self.edit_root.setPlaceholderText(r"C:\V30_root")
        btn_root = QPushButton(tr("set.browse"))
        btn_root.clicked.connect(self.browse_root)
        row_root.addWidget(self.edit_root, 1)
        row_root.addWidget(btn_root)
        form.addRow(tr("bld.v30_root"), row_root)

        self.combo_series = QComboBox()
        for key in mc.SERIES_ORDER:
            self.combo_series.addItem(mc.SERIES[key]["label"], key)
        form.addRow(tr("bld.series"), self.combo_series)

        self.combo_proc = QComboBox()
        form.addRow(tr("bld.procedure"), self.combo_proc)
        lay.addWidget(top)

        # --- Commandes (modifiables) ---------------------------------------
        cmd_box = QGroupBox(tr("bld.group_commands"))
        cmd_lay = QVBoxLayout(cmd_box)
        env_row = QHBoxLayout()
        env_row.addWidget(QLabel(tr("bld.env")))
        self.combo_env = QComboBox()
        self.combo_env.addItem(tr("bld.env_udi"), mc.ENV_UDI)
        self.combo_env.addItem(tr("bld.env_dos"), mc.ENV_DOS)
        env_row.addWidget(self.combo_env)
        env_row.addStretch(1)
        self.btn_show_script = QPushButton(tr("bld.show_script"))
        self.btn_show_script.setCheckable(True)
        self.btn_show_script.toggled.connect(self.update_note_visibility)
        env_row.addWidget(self.btn_show_script)
        cmd_lay.addLayout(env_row)

        mono = QFont(LOG_FONT)
        mono.setStyleHint(QFont.StyleHint.Monospace)
        mono.setPointSize(9)
        self.edit_cmds = QPlainTextEdit()
        self.edit_cmds.setFont(mono)
        self.edit_cmds.setMaximumHeight(90)
        self.edit_cmds.setPlaceholderText(tr("bld.cmds_placeholder"))
        cmd_lay.addWidget(self.edit_cmds)
        self.lbl_note = QLabel("")
        self.lbl_note.setWordWrap(True)
        self.lbl_note.setStyleSheet("color:#555555;")
        cmd_lay.addWidget(self.lbl_note)
        self.view_script = QPlainTextEdit()
        self.view_script.setFont(mono)
        self.view_script.setReadOnly(True)
        self.view_script.setMaximumHeight(160)
        self.view_script.setVisible(False)
        cmd_lay.addWidget(self.view_script)
        lay.addWidget(cmd_box)

        # --- Résultat ------------------------------------------------------
        self.lbl_result = QLabel(tr("bld.ready"))
        self.lbl_result.setWordWrap(True)
        self.lbl_result.setTextFormat(Qt.TextFormat.RichText)
        self.set_banner("idle", tr("bld.ready"))
        lay.addWidget(self.lbl_result)

        split = QSplitter(Qt.Orientation.Vertical)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFont(mono)
        self.log.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.log.setStyleSheet("QPlainTextEdit { background:#1E1E1E; color:#D4D4D4; }")
        split.addWidget(self.log)

        diag_w = QWidget()
        diag_lay = QVBoxLayout(diag_w)
        diag_lay.setContentsMargins(0, 0, 0, 0)
        diag_lay.addWidget(QLabel(tr("bld.diagnostics")))
        self.diag_list = QListWidget()
        self.diag_list.itemDoubleClicked.connect(self.goto_diagnostic)
        diag_lay.addWidget(self.diag_list)
        split.addWidget(diag_w)
        split.setSizes([400, 120])
        lay.addWidget(split, 1)

        # --- Boutons -------------------------------------------------------
        btns = QHBoxLayout()
        self.btn_compile = QPushButton(tr("bld.run"))
        self.btn_compile.setDefault(True)
        self.btn_compile.clicked.connect(self.start)
        self.btn_stop = QPushButton(tr("bld.stop"))
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.stop)
        self.btn_history = QPushButton(tr("bld.history"))
        self.btn_history.setToolTip(tr("bld.history_tip"))
        self.btn_history.clicked.connect(self.show_history)
        self.btn_folder = QPushButton(tr("bld.open_folder"))
        self.btn_folder.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder)))
        self.btn_close = QPushButton(tr("btn.close"))
        self.btn_close.clicked.connect(self.close)
        btns.addWidget(self.btn_compile)
        btns.addWidget(self.btn_stop)
        btns.addStretch(1)
        btns.addWidget(self.btn_history)
        btns.addWidget(self.btn_folder)
        btns.addWidget(self.btn_close)
        lay.addLayout(btns)

        # --- Valeurs initiales ---------------------------------------------
        saved_root = str(self.settings.value("compile/v30_root", "") or "")
        root = mc.find_v30_root(self.mtc_path, (saved_root, default_v30_root)) or saved_root
        self.edit_root.setText(root)
        self.select_series(self.guess_series(root))
        self.reload_procedures()

        self.edit_root.editingFinished.connect(self.on_root_changed)
        self.combo_series.currentIndexChanged.connect(lambda _i: self.reload_procedures())
        self.combo_proc.currentIndexChanged.connect(self.on_proc_changed)

    # ------------------------------------------------------------------
    def folder_key(self, name):
        """Clé du .ini propre au dossier du programme (choix mémorisés par dossier)."""
        digest = hashlib.sha1(os.path.normcase(self.folder).encode("utf-8")).hexdigest()[:12]
        return f"compile/{name}_{digest}"

    def guess_series(self, root):
        series = mc.detect_series(self.mtc_path, root) if root else None
        if series is None:
            series = str(self.settings.value(self.folder_key("series"), "") or "") or None
        if series is None:
            series = str(self.settings.value("compile/last_series", "86") or "86")
        return series if series in mc.SERIES else "86"

    def select_series(self, key):
        idx = self.combo_series.findData(key)
        self.combo_series.blockSignals(True)
        self.combo_series.setCurrentIndex(max(0, idx))
        self.combo_series.blockSignals(False)

    def series(self):
        key = self.combo_series.currentData()
        return key if key in mc.SERIES else "86"

    def root(self):
        return self.edit_root.text().strip()

    def browse_root(self):
        folder = QFileDialog.getExistingDirectory(self, tr("bld.pick_root"), self.root() or self.folder)
        if folder:
            self.edit_root.setText(os.path.normpath(folder))
            self.on_root_changed()

    def on_root_changed(self):
        root = self.root()
        if root and mc.is_v30_root(root):
            series = mc.detect_series(self.mtc_path, root)
            if series:
                self.select_series(series)
        self.reload_procedures()

    def reload_procedures(self):
        self.store_custom()
        root = self.root()
        try:
            self.procedures = mc.procedures_for(self.mtc_path, root or self.folder, self.series())
        except OSError:
            self.procedures = []
        self.combo_proc.blockSignals(True)
        self.combo_proc.clear()
        for p in self.procedures:
            self.combo_proc.addItem(p.label, p.key)
        wanted = str(self.settings.value(self.folder_key("procedure"), "") or "")
        # Programme ouvert différent de celui que compile le script du dossier (archive MTC515_020926.000.MTC,
        # script qui compile MTC515.MTC) : compilation standard du programme ouvert
        forced = mc.default_procedure_key(self.procedures, self.mtc_path)
        if forced:
            wanted = forced
            other = next((mc.script_compiles_other(p, self.mtc_path) for p in self.procedures
                          if p.key.startswith("script:")), "")
            self.set_banner("idle", tr("bld.other_program", prog=f"{other}.MTC",
                                       name=os.path.basename(self.mtc_path)))
        idx = self.combo_proc.findData(wanted) if wanted else -1
        self.combo_proc.setCurrentIndex(idx if idx >= 0 else 0)
        self.combo_proc.blockSignals(False)
        self.on_proc_changed()

    def current_procedure(self):
        i = self.combo_proc.currentIndex()
        return self.procedures[i] if 0 <= i < len(self.procedures) else None

    def store_custom(self):
        """Mémorise les commandes saisies pour la procédure « personnalisée »."""
        p = getattr(self, "_shown_proc", None)
        if p is not None and p.key == "custom":
            self.settings.setValue(self.folder_key("custom"), self.edit_cmds.toPlainText())
            self.settings.setValue(self.folder_key("custom_env"), self.combo_env.currentData())

    def on_proc_changed(self, *_):
        self.store_custom()
        p = self.current_procedure()
        self._shown_proc = p
        if p is None:
            self.edit_cmds.setPlainText("")
            return
        lines = p.lines
        env = p.env
        if p.key == "custom":
            lines = str(self.settings.value(self.folder_key("custom"), "") or "").splitlines()
            env = str(self.settings.value(self.folder_key("custom_env"), env) or env)
        self.edit_cmds.setPlainText("\n".join(lines))
        idx = self.combo_env.findData(env)
        self.combo_env.setCurrentIndex(max(0, idx))
        is_script = p.key.startswith("script:")
        self.btn_show_script.setVisible(is_script)
        if is_script:
            self.view_script.setPlainText(p.note)
            self.lbl_note.setText(tr("bld.note_script"))
        elif p.key == "standard":
            self.lbl_note.setText(tr("bld.note_standard", note=p.note))
        else:
            self.lbl_note.setText(tr("bld.note_custom"))
        self.update_note_visibility()

    def update_note_visibility(self, *_):
        p = self.current_procedure()
        show = bool(p and p.key.startswith("script:") and self.btn_show_script.isChecked())
        self.view_script.setVisible(show)

    # ------------------------------------------------------------------
    def set_banner(self, state, text):
        colors = {
            "idle": ("#F0F0F0", "#333333"),
            "running": ("#FFF4CE", "#5C4400"),
            "ok": ("#D4EDDA", "#155724"),
            "error": ("#F8D7DA", "#721C24"),
        }
        bg, fg = colors.get(state, colors["idle"])
        self.lbl_result.setStyleSheet(
            f"QLabel {{ background:{bg}; color:{fg}; padding:6px; border-radius:4px; font-weight:bold; }}")
        self.lbl_result.setText(text)

    def append_log(self, text):
        text = text.replace("\x00", "")
        if not text:
            return
        self._log_len += len(text)
        if self._log_len > MAX_LOG_CHARS:
            return
        cur = self.log.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End)
        cur.insertText(text.replace("\r\n", "\n").replace("\r", ""))
        self.log.setTextCursor(cur)
        self.log.ensureCursorVisible()

    def start(self):
        if self.worker is not None:
            return
        root = self.root()
        if not root or not mc.is_v30_root(root):
            QMessageBox.warning(self, tr("bld.title_short"), tr("bld.bad_root", path=root or "-"))
            return
        lines = [l for l in self.edit_cmds.toPlainText().splitlines() if l.strip()]
        if not lines:
            QMessageBox.warning(self, tr("bld.title_short"), tr("bld.no_cmds"))
            return
        # Le fichier doit être enregistré : le compilateur lit le fichier sur le disque
        if (self.main is not None and getattr(self.main, "current_file_path", None)
                and os.path.normcase(os.path.abspath(self.main.current_file_path)) == os.path.normcase(self.mtc_path)
                and self.main.has_unsaved_changes()):
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Icon.Question)
            box.setWindowTitle(tr("bld.title_short"))
            box.setText(tr("bld.unsaved"))
            b_save = box.addButton(tr("btn.save"), QMessageBox.ButtonRole.AcceptRole)
            b_disk = box.addButton(tr("bld.use_disk"), QMessageBox.ButtonRole.DestructiveRole)
            box.addButton(tr("btn.cancel"), QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() == b_save:
                if not self.main.save_file():
                    return
            elif box.clickedButton() != b_disk:
                return

        p = self.current_procedure()
        env = self.combo_env.currentData()
        env = env if env in (mc.ENV_UDI, mc.ENV_DOS) else mc.ENV_UDI
        proc = mc.Procedure(p.key if p else "custom", p.label if p else "", env, lines)
        self.store_custom()
        self.settings.setValue("compile/v30_root", root)
        self.settings.setValue("compile/last_series", self.series())
        self.settings.setValue(self.folder_key("series"), self.series())
        self.settings.setValue(self.folder_key("procedure"), proc.key)
        self.settings.sync()

        self.log.clear()
        self._log_len = 0
        self.diag_list.clear()
        self.set_banner("running", tr("bld.running"))
        self.btn_compile.setEnabled(False)
        self.btn_stop.setEnabled(True)
        if os.environ.get("MTC_COMPILE_INPROC") == "1":          # diagnostic : ancien mode, même processus
            job = mc.CompileJob(self.mtc_path, root, self.series(), proc)
        else:                                                     # processus séparé (compile_worker.py)
            from compile_worker import ProcessJob
            job = ProcessJob(self.mtc_path, root, self.series(), proc)
        self.worker = CompileWorker(job, self)
        self.worker.output.connect(self.append_log)
        self.worker.done.connect(self.on_done)
        self.worker.start()

    def stop(self):
        if self.worker is not None:
            self.worker.job.cancel()
            self.btn_stop.setEnabled(False)

    def on_done(self, res):
        self.worker.wait(2000)
        self.worker = None
        self.btn_compile.setEnabled(True)
        self.btn_stop.setEnabled(False)

        outs = []
        for p in res.outputs:
            try:
                size = os.path.getsize(p)
            except OSError:
                size = 0
            outs.append(f"{html.escape(os.path.basename(p))} ({max(1, round(size / 1024))} Ko)")
        n_err = len(res.errors)
        n_warn = sum(1 for d in res.diagnostics if d.severity == "warning")
        if res.cancelled:
            self.set_banner("error", tr("bld.cancelled"))
        elif res.success:
            self.set_banner("ok", tr("bld.ok", files=", ".join(outs), secs=f"{res.duration:.1f}",
                                      warnings=n_warn))
            self.record_success(res)
        elif n_err:
            self.set_banner("error", tr("bld.failed", errors=n_err, warnings=n_warn))
        else:
            self.set_banner("error", tr("bld.no_output"))
        if hasattr(self.main, "update_eprom_label"):
            try:
                self.main.update_eprom_label(force=True)        # nouveau .HEX : EPROM et remplissage à jour
            except Exception:
                pass
        if res.restored and not res.success:
            names = ", ".join(os.path.basename(p) for p in res.restored)
            self.lbl_result.setText(self.lbl_result.text() + "\n" + tr("bld.restored", files=names))

        src_lines = None
        for d in res.diagnostics:
            line = d.line
            if line is None and d.source_text:
                if src_lines is None:
                    src_lines = self.read_source_lines()
                line = mc.locate_source_line(src_lines, d.source_text)
            label = d.message
            if line:
                label = tr("bld.diag_line", line=line, msg=d.message)
            item = QListWidgetItem(("✖ " if d.severity == "error" else "⚠ ") + label)
            item.setForeground(QBrush(QColor("#C62828" if d.severity == "error" else "#8A6100")))
            item.setData(Qt.ItemDataRole.UserRole, (line, d.source_text))
            if d.source_text:
                item.setToolTip(d.source_text)
            self.diag_list.addItem(item)

    # --- EPROM à utiliser et historique (1.14.2) -----------------------------------------------------------------
    def record_success(self, res):
        """Compilation réussie : rappel de l'EPROM à utiliser sous le bandeau, puis entrée dans l'historique."""
        series = self.series()
        hexp = compile_history.find_hex(self.mtc_path, getattr(res, "outputs", ()) or ())
        entry = compile_history.make_entry(self.mtc_path, series, hexp)
        _body, text, bad = eprom_text(entry)
        self.lbl_result.setText(self.lbl_result.text() + "\n" + text)
        if bad:
            self.set_banner("error", self.lbl_result.text())
        compile_history.add(entry)

    def show_history(self):
        CompileHistoryDialog(self).exec()

    def read_source_lines(self):
        try:
            with open(self.mtc_path, "rb") as f:
                data = f.read()
        except OSError:
            return []
        for enc in ("utf-8", "cp1252", "cp850"):
            try:
                return data.decode(enc).splitlines()
            except UnicodeDecodeError:
                continue
        return data.decode("latin-1").splitlines()

    def goto_diagnostic(self, item):
        line, text = item.data(Qt.ItemDataRole.UserRole) or (None, "")
        if self.main is not None and hasattr(self.main, "goto_source_line"):
            self.main.goto_source_line(line, text)

    def closeEvent(self, event):
        if self.worker is not None:
            if not QMessageBox.question(self, tr("bld.title_short"), tr("bld.confirm_stop")) \
                    == QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.worker.job.cancel()
            self.worker.wait(5000)
        self.store_custom()
        self.settings.sync()
        super().closeEvent(event)


def eprom_text(entry):
    """(EPROM à utiliser, phrase complète pour le bandeau, True si le code ne tient pas) pour une entrée de
    l'historique. Le premier texte (sans « EPROM : ») sert à la colonne de l'historique."""
    series, ep = entry.get("series"), entry.get("eprom")
    if series == "90":
        body = tr("bld.eprom_90")
        return body, body, False
    if not ep:
        body = tr("bld.eprom_none")
        return body, body, False
    start = eprom.fmt_addr(ep["start"])
    used_kb = max(1, round(ep["used"] / 1024))
    bad = False
    if not ep.get("type"):
        text = tr("eprom.unknown", start=start, used=used_kb)
    else:
        names = tr("eprom.names_" + series) if series in ("80", "86") else ""
        text = tr("eprom.text", count=ep["count"], type=ep["type"], names=names, start=start, used=used_kb,
                  cap=ep["capacity"] // 1024, pct=ep["pct"])
        bad = (ep.get("fits") is False) or (ep.get("pct") or 0) > 100
    body = text.split(":", 1)[1].strip() if ":" in text else text       # « 2 × 27C010 (paire et impaire) · … »
    if bad:
        body += "  " + tr("eprom.too_big")
    return body, tr("bld.eprom_use", eprom=body), bad


class CompileHistoryDialog(QDialog):
    """Les 10 dernières compilations réussies sur ce poste : date, programme, automate, EPROM à utiliser."""

    def __init__(self, parent=None, entries=None):
        super().__init__(parent)
        self.setWindowTitle(tr("bld.history_title"))
        self.resize(900, 360)
        lay = QVBoxLayout(self)
        entries = compile_history.load() if entries is None else entries
        self.table = QTableWidget(len(entries), 4)
        self.table.setHorizontalHeaderLabels([tr("bld.hist_date"), tr("bld.hist_program"),
                                              tr("bld.hist_series"), tr("bld.hist_eprom")])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        hdr = self.table.horizontalHeader()
        for c in range(3):
            hdr.setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        for r, e in enumerate(entries):
            date = str(e.get("date", ""))
            try:
                import datetime
                date = datetime.datetime.strptime(date, "%Y-%m-%d %H:%M:%S").strftime("%d/%m/%Y %H:%M")
            except ValueError:
                pass
            body, _full, bad = eprom_text(e)
            series = e.get("series") or ""
            cells = [date, str(e.get("program", "")),
                     mc.SERIES[series]["folder"] if series in mc.SERIES else series, body]
            for c, val in enumerate(cells):
                item = QTableWidgetItem(val)
                tip = str(e.get("path", ""))
                if e.get("hex"):
                    tip += "\n" + str(e["hex"])
                item.setToolTip(tip)
                if bad and c == 3:
                    item.setForeground(QBrush(QColor("#C62828")))
                self.table.setItem(r, c, item)
        lay.addWidget(self.table, 1)
        if not entries:
            lay.addWidget(QLabel(tr("bld.hist_empty")))
        row = QHBoxLayout()
        row.addStretch(1)
        btn = QPushButton(tr("btn.close"))
        btn.clicked.connect(self.accept)
        row.addWidget(btn)
        lay.addLayout(row)
