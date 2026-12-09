"""
inject_dialog.py - Fenêtre « Injecter dans le MTC90 » de MTC Notepad.

Remplace Tera Term (Fichier > Envoyer un fichier) : le PC parle au moniteur du MTC90 par le câble série USB,
fait la procédure du service pas à pas (arrêt, chargement en mémoire flash, effacement, envoi du .HEX) et montre
tout l'échange dans un terminal. Le dialogue est dans mtc_inject.py (partie logique, testée sans port).
"""
import datetime
import os
import time

from PyQt6.QtCore import Qt, QTimer, QIODevice
from PyQt6.QtGui import QFont, QTextCursor
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QPushButton, QPlainTextEdit, QLineEdit,
    QListWidget, QListWidgetItem, QProgressBar, QMessageBox, QGroupBox, QFormLayout, QFileDialog, QWidget
)

import mtc_inject as mi
from translations import tr

TERM_FONT = "Consolas"
CHUNK = 64                     # octets écrits à la fois (le reste attend que le port se vide)
QUEUE_MAX = 256                # octets en attente dans le port au plus : la barre de progression reste juste


def serial_available():
    """(True, "") si le module port série de Qt est présent, sinon (False, raison)."""
    try:
        from PyQt6.QtSerialPort import QSerialPort, QSerialPortInfo  # noqa: F401
        return True, ""
    except Exception as e:     # module absent de l'installation ou de l'exe
        return False, str(e)


def list_ports():
    """[(nom, description)] des ports série du PC (COM4, « USB Serial Port (COM4) - FTDI »)."""
    from PyQt6.QtSerialPort import QSerialPortInfo
    out = []
    for p in QSerialPortInfo.availablePorts():
        desc = " - ".join(x for x in (p.description(), p.manufacturer()) if x)
        out.append((p.portName(), desc))
    out.sort(key=lambda t: (len(t[0]), t[0]))
    return out


class InjectDialog(QDialog):
    def __init__(self, main_window, mtc_path, settings, modified=False):
        super().__init__(main_window)
        from PyQt6.QtSerialPort import QSerialPort
        self.main = main_window
        self.settings = settings
        self.mtc_path = os.path.abspath(mtc_path)
        self.hex_path = mi.hex_path_for(self.mtc_path)
        self.modified = modified
        self.port = QSerialPort(self)
        self.port.readyRead.connect(self.on_ready_read)
        self.port.errorOccurred.connect(self.on_port_error)
        self.injector = None
        self._fail_done = False
        self.data = b""
        self.pos = 0
        self.t0 = 0.0
        self.send_t0 = 0.0
        self.timer = QTimer(self)
        self.timer.setInterval(50)
        self.timer.timeout.connect(self.on_timer)
        self.check = self._check(self.hex_path)

        name = os.path.splitext(os.path.basename(self.mtc_path))[0].upper()
        self.setWindowTitle(tr("inj.title", mtc=name))
        self.resize(820, 640)
        lay = QVBoxLayout(self)

        # programme et fichier .HEX
        box = QGroupBox(tr("inj.file_box"))
        form = QFormLayout(box)
        # adresse du .HEX : celui du programme par défaut, modifiable (saisie ou Parcourir…)
        path_row = QWidget()
        prow = QHBoxLayout(path_row)
        prow.setContentsMargins(0, 0, 0, 0)
        self.edit_hex = QLineEdit(self.hex_path or "")
        self.edit_hex.setPlaceholderText(tr("inj.hex_path_ph"))
        self.edit_hex.setToolTip(tr("inj.hex_path_tip"))
        self.edit_hex.editingFinished.connect(lambda: self.set_hex_path(self.edit_hex.text()))
        prow.addWidget(self.edit_hex, 1)
        self.btn_browse = QPushButton(tr("inj.browse"))
        self.btn_browse.clicked.connect(self.browse_hex)
        prow.addWidget(self.btn_browse)
        form.addRow(tr("inj.hex_path"), path_row)
        self.lbl_hex = QLabel()
        self.lbl_hex.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.lbl_check = QLabel()
        self.lbl_check.setWordWrap(True)
        form.addRow(tr("inj.hex"), self.lbl_hex)
        form.addRow(tr("inj.check"), self.lbl_check)
        lay.addWidget(box)

        # liaison
        row = QHBoxLayout()
        row.addWidget(QLabel(tr("inj.port")))
        self.cmb_port = QComboBox()
        self.cmb_port.setMinimumWidth(320)
        row.addWidget(self.cmb_port, 1)
        self.btn_refresh = QPushButton(tr("inj.refresh"))
        self.btn_refresh.clicked.connect(self.fill_ports)
        row.addWidget(self.btn_refresh)
        lay.addLayout(row)
        lay.addWidget(QLabel(tr("inj.serial", text=mi.SERIAL_TEXT)))

        # étapes et terminal
        mid = QHBoxLayout()
        self.steps = QListWidget()
        self.steps.setMaximumWidth(260)
        for sid in mi.STEP_IDS:
            it = QListWidgetItem("○  " + tr("inj.step_" + sid))
            it.setData(Qt.ItemDataRole.UserRole, sid)
            self.steps.addItem(it)
        mid.addWidget(self.steps)
        self.term = QPlainTextEdit()
        self.term.setReadOnly(True)
        self.term.setFont(QFont(TERM_FONT, 10))
        self.term.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.term.setStyleSheet("QPlainTextEdit { background:#1E1E1E; color:#D4D4D4; }")
        self.term.setMaximumBlockCount(5000)
        mid.addWidget(self.term, 1)
        lay.addLayout(mid, 1)

        # saisie manuelle (comme dans Tera Term), hors injection automatique
        man = QHBoxLayout()
        man.addWidget(QLabel(tr("inj.manual")))
        self.edit_manual = QLineEdit()
        self.edit_manual.setPlaceholderText(tr("inj.manual_ph"))
        self.edit_manual.returnPressed.connect(self.send_manual)
        man.addWidget(self.edit_manual, 1)
        self.btn_manual = QPushButton(tr("inj.manual_send"))
        self.btn_manual.clicked.connect(self.send_manual)
        man.addWidget(self.btn_manual)
        lay.addLayout(man)

        self.progress = QProgressBar()
        self.progress.setRange(0, 1000)
        self.progress.setValue(0)
        self.progress.setFormat("")
        lay.addWidget(self.progress)
        self.banner = QLabel()
        self.banner.setWordWrap(True)
        lay.addWidget(self.banner)

        btns = QHBoxLayout()
        self.btn_connect = QPushButton(tr("inj.connect"))
        self.btn_connect.clicked.connect(self.toggle_connect)
        btns.addWidget(self.btn_connect)
        btns.addStretch(1)
        self.btn_start = QPushButton(tr("inj.start"))
        self.btn_start.setDefault(True)
        self.btn_start.clicked.connect(self.start)
        btns.addWidget(self.btn_start)
        self.btn_stop = QPushButton(tr("inj.stop"))
        self.btn_stop.clicked.connect(self.stop)
        btns.addWidget(self.btn_stop)
        self.btn_close = QPushButton(tr("btn.close"))
        self.btn_close.clicked.connect(self.close)
        btns.addWidget(self.btn_close)
        lay.addLayout(btns)

        self.fill_file_info()
        self.fill_ports()
        self.update_buttons()

    # ------------------------------------------------------------------ informations
    @staticmethod
    def _check(path):
        """Format Intel HEX, puis place en mémoire : le .HEX doit tenir dans la FLASH du MTC90 (sinon : refusé)."""
        if not path:
            return None
        c = mi.check_hex(path)
        if c["ok"]:
            err = mi.check_mtc90_memory(path)
            if err:
                c["ok"] = False
                c["errors"].append((0, err))
                c["memory"] = True
        return c

    def set_hex_path(self, path):
        """Nouveau fichier .HEX à injecter (adresse saisie ou choisie) : contrôle refait."""
        path = os.path.abspath(path.strip().strip('"')) if path and path.strip() else ""
        if path and os.path.normcase(path) == os.path.normcase(self.hex_path or ""):
            return
        self.hex_path = path if path and os.path.isfile(path) else None
        self.check = self._check(self.hex_path)
        if path and not self.hex_path:
            self.lbl_hex.setText(tr("inj.hex_missing", path=path))
            self.lbl_check.setText("")
        else:
            self.fill_file_info()
        self.update_buttons()

    def browse_hex(self):
        start = self.hex_path or os.path.dirname(self.mtc_path)
        path, _f = QFileDialog.getOpenFileName(self, tr("inj.browse_title"), start,
                                               tr("inj.browse_filter") + ";;*")
        if path:
            self.edit_hex.setText(os.path.normpath(path))
            self.set_hex_path(path)

    def fill_file_info(self):
        if not self.hex_path:
            self.lbl_hex.setText(tr("inj.no_hex"))
            self.lbl_check.setText("")
            return
        when = datetime.datetime.fromtimestamp(os.path.getmtime(self.hex_path))
        size = os.path.getsize(self.hex_path)
        self.lbl_hex.setText(tr("inj.hex_info", name=os.path.basename(self.hex_path),
                                date=when.strftime("%d/%m/%Y %H:%M"), kb=f"{size / 1024:.0f}",
                                mn=f"{mi.transfer_seconds(size) / 60:.1f}"))
        c = self.check
        if c["ok"]:
            self.lbl_check.setText("✔ " + tr("inj.check_ok", records=c["records"], bytes=c["data_bytes"]))
            self.lbl_check.setStyleSheet("color:#2E7D32;")
        else:
            lines = [(f"ligne {n} : " if n else "") + msg for n, msg in c["errors"][:5]]
            head = tr("inj.check_memory") if c.get("memory") else tr("inj.check_bad")
            self.lbl_check.setText("✖ " + head + "\n" + "\n".join(lines))
            self.lbl_check.setStyleSheet("color:#C62828;")

    def fill_ports(self):
        keep = self.cmb_port.currentData() or str(self.settings.value("inject/port", "") or "")
        self.cmb_port.clear()
        ports = list_ports()
        for name, desc in ports:
            self.cmb_port.addItem(f"{name}  {desc}".strip(), name)
        idx = self.cmb_port.findData(keep)
        if idx < 0:                                     # sinon : le premier câble USB (FTDI) trouvé
            idx = next((i for i, (_n, d) in enumerate(ports) if "USB" in d.upper() or "FTDI" in d.upper()), 0)
        if ports:
            self.cmb_port.setCurrentIndex(idx)
        else:
            self.cmb_port.addItem(tr("inj.no_port"), "")
        self.update_buttons()

    def running(self):
        return self.injector is not None and self.injector.state == "run"

    def update_buttons(self):
        run = self.running()
        has_port = bool(self.cmb_port.currentData())
        self.btn_start.setEnabled(not run and has_port and bool(self.check and self.check["ok"]))
        self.btn_stop.setEnabled(run)
        self.cmb_port.setEnabled(not run and not self.port.isOpen())
        self.edit_hex.setEnabled(not run)
        self.btn_browse.setEnabled(not run)
        self.btn_refresh.setEnabled(not run and not self.port.isOpen())
        self.btn_connect.setEnabled(not run and has_port)
        self.btn_connect.setText(tr("inj.disconnect") if self.port.isOpen() else tr("inj.connect"))
        self.edit_manual.setEnabled(self.port.isOpen() and not run)
        self.btn_manual.setEnabled(self.port.isOpen() and not run)

    def set_banner(self, kind, text):
        colors = {"info": "#0D47A1", "ok": "#2E7D32", "error": "#C62828", "warn": "#B35C00"}
        self.banner.setStyleSheet(f"color:{colors.get(kind, '#000')}; font-weight:bold;")
        self.banner.setText(text)

    def set_step(self, sid, mark):
        for i in range(self.steps.count()):
            it = self.steps.item(i)
            if it.data(Qt.ItemDataRole.UserRole) == sid:
                it.setText(f"{mark}  " + tr("inj.step_" + sid))
                self.steps.scrollToItem(it)

    # ------------------------------------------------------------------ port série
    def open_port(self):
        from PyQt6.QtSerialPort import QSerialPort
        if self.port.isOpen():
            return True
        self._rx_total = self._rx_bad = 0
        self._rx_warned = False
        self._version = None
        name = self.cmb_port.currentData()
        if not name:
            return False
        self.port.setPortName(name)
        self.port.setBaudRate(mi.BAUD)
        self.port.setDataBits(QSerialPort.DataBits.Data8)
        self.port.setParity(QSerialPort.Parity.NoParity)
        self.port.setStopBits(QSerialPort.StopBits.OneStop)
        self.port.setFlowControl(QSerialPort.FlowControl.NoFlowControl)
        if not self.port.open(QIODevice.OpenModeFlag.ReadWrite):
            self.set_banner("error", tr("inj.open_fail", port=name, err=self.port.errorString()))
            return False
        self.port.setDataTerminalReady(True)            # comme Tera Term : DTR et RTS actifs
        self.port.setRequestToSend(True)
        self.settings.setValue("inject/port", name)
        self.term_append(f"\n--- {name} ouvert ({mi.SERIAL_TEXT}) ---\n", local=True)
        self.update_buttons()
        return True

    def close_port(self):
        if self.port.isOpen():
            self.port.close()
            self.term_append("\n--- port fermé ---\n", local=True)
        self.update_buttons()

    def toggle_connect(self):
        if self.port.isOpen():
            self.close_port()
        else:
            self.open_port()

    def on_port_error(self, err):
        from PyQt6.QtSerialPort import QSerialPort
        if err == QSerialPort.SerialPortError.NoError:
            return
        if err == QSerialPort.SerialPortError.ResourceError:    # câble débranché pendant l'échange
            self.fail(tr("inj.cable_lost"))
            self.close_port()

    def term_append(self, text, local=False):
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        cur = self.term.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End)
        self.term.setTextCursor(cur)
        self.term.insertPlainText(text)
        self.term.ensureCursorVisible()

    def on_ready_read(self):
        raw = bytes(self.port.readAll().data())
        text = raw.decode("latin-1", "replace")
        self.term_append(text)
        # le moniteur du MTC n'envoie que du texte ASCII : des octets ≥ 128 (« ÍoN? » au lieu de « MON> »)
        # trahissent une liaison perturbée (câble, connecteur, adaptateur USB) ou une vitesse différente
        # version du moniteur (« MTC System monitor Version 2.3a ») : comparée à celle de la dernière injection notée
        if not getattr(self, "_version", None):
            v = mi.monitor_version(self.term.toPlainText()[-600:])
            if v:
                self._version = v
                prev = mi.last_version(self.mtc_path)
                if prev and prev != v:
                    self.set_banner("warn", tr("inj.version_diff", v=v, prev=prev))
        self._rx_total = getattr(self, "_rx_total", 0) + len(raw)
        self._rx_bad = getattr(self, "_rx_bad", 0) + sum(1 for b in raw if b >= 0x80)
        if self._rx_total >= 12 and self._rx_bad * 10 >= self._rx_total and not getattr(self, "_rx_warned", False):
            self._rx_warned = True
            self.set_banner("warn", tr("inj.garbled"))
        if self.injector is not None:
            self.do(self.injector.feed(text, time.monotonic()))

    def send_manual(self):
        if not self.port.isOpen() or self.running():
            return
        text = self.edit_manual.text()
        self.port.write((text + "\r").encode("latin-1", "replace"))
        self.edit_manual.clear()

    # ------------------------------------------------------------------ injection
    def confirm(self):
        name = os.path.splitext(os.path.basename(self.mtc_path))[0].upper()
        when = datetime.datetime.fromtimestamp(os.path.getmtime(self.hex_path))
        warn = []
        try:
            if os.path.getmtime(self.hex_path) < os.path.getmtime(self.mtc_path) - 2:
                warn.append(tr("inj.warn_older"))
        except OSError:
            pass
        if self.modified:
            warn.append(tr("inj.warn_modified"))
        last = mi.last_injection(self.mtc_path)
        text = tr("inj.confirm", mtc=name, hex=os.path.basename(self.hex_path), date=when.strftime("%d/%m/%Y %H:%M"),
                  port=self.cmb_port.currentData())
        if last:
            text += "\n\n" + tr("inj.last", date=last["date"], poste=last["poste"],
                                  version=last["version"] or tr("inj.version_unknown"))
        if warn:
            text += "\n\n⚠ " + "\n⚠ ".join(warn)
        box = QMessageBox(QMessageBox.Icon.Warning if warn else QMessageBox.Icon.Question, tr("inj.title_short"),
                          text, parent=self)
        ok = box.addButton(tr("inj.start"), QMessageBox.ButtonRole.AcceptRole)
        no = box.addButton(tr("inj.cancel"), QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(no)
        box.setEscapeButton(no)
        box.exec()
        return box.clickedButton() is ok

    def start(self):
        if self.running() or not (self.check and self.check["ok"]):
            return
        if not self.confirm():
            return
        if not self.open_port():
            return
        with open(self.hex_path, "rb") as f:
            self.data = f.read()
        self.pos = 0
        self.port.clear()
        for sid in mi.STEP_IDS:
            self.set_step(sid, "○")
        self.progress.setValue(0)
        self.progress.setFormat("")
        self.injector = mi.Injector(len(self.data))
        self._fail_done = False
        self.t0 = time.monotonic()
        self.set_banner("info", tr("inj.running"))
        self.timer.start()
        self.do(self.injector.start(self.t0))
        self.update_buttons()

    def do(self, actions):
        for a in actions:
            if a[0] == "send":
                self.port.write(a[1])
            elif a[0] == "step":
                for i in range(self.steps.count()):        # étapes précédentes : faites
                    it = self.steps.item(i)
                    sid = it.data(Qt.ItemDataRole.UserRole)
                    if sid == a[1]:
                        break
                    if it.text().startswith(("○", "▶")):
                        it.setText("✔  " + tr("inj.step_" + sid))
                self.set_step(a[1], "▶")
            elif a[0] == "send_file":
                self.send_t0 = time.monotonic()
                self.progress.setFormat("%p %")
            elif a[0] == "done":
                self.finish_ok()
            elif a[0] == "fail":
                self.fail(tr("inj.fail_step", step=tr("inj.step_" + a[1])))
        self.update_buttons()

    def on_timer(self):
        now = time.monotonic()
        if self.injector is None:
            return
        if self.injector.sending and self.port.isOpen():
            while self.pos < len(self.data) and self.port.bytesToWrite() < QUEUE_MAX:
                self.port.write(self.data[self.pos:self.pos + CHUNK])
                self.pos += CHUNK
            sent = max(0, min(len(self.data), self.pos) - self.port.bytesToWrite())
            self.progress.setValue(int(1000 * sent / max(1, len(self.data))))
            left = mi.transfer_seconds(len(self.data) - sent)
            self.progress.setFormat(tr("inj.progress", pct="%p", left=f"{int(left // 60)} min {int(left % 60):02d} s"))
            if self.pos >= len(self.data) and self.port.bytesToWrite() == 0:
                self.progress.setValue(1000)
                self.do(self.injector.file_sent(now))
        self.do(self.injector.tick(now))
        if not self.running():
            self.timer.stop()
            self.update_buttons()

    def finish_ok(self):
        """« Download finished » : le port reste ouvert 2,5 s pour lire « nnnnn bytes received » du moniteur."""
        self.timer.stop()
        for sid in mi.STEP_IDS:
            self.set_step(sid, "✔")
        self.set_banner("info", tr("inj.reading_count"))
        QTimer.singleShot(2500, self._finish_ok2)

    def _finish_ok2(self):
        secs = time.monotonic() - self.t0
        received = mi.bytes_received(self.term.toPlainText()[-400:])
        expected = (self.check or {}).get("data_bytes")
        result, note = "OK", ""
        if received is not None and expected:
            if received == expected:
                note = tr("inj.count_ok", n=received)
            else:
                # à confirmer sur le terrain : ce que le moniteur compte (octets de programme ou du fichier)
                note = tr("inj.count_bad", n=received, expected=expected)
                result = f"OK ({received} octets reçus, {expected} dans le fichier)"
        log = mi.log_injection(self.mtc_path, self.hex_path, self.cmb_port.currentData(), result, secs,
                               version=getattr(self, "_version", None))
        self.set_banner("ok", tr("inj.done") + ("\n" + note if note else ""))
        self.close_port()
        QMessageBox.information(self, tr("inj.title_short"), tr("inj.done") + ("\n\n" + note if note else "") + (
            "\n\n" + tr("inj.logged", path=log) if log else ""))

    def fail(self, why):
        if self.injector is None or self._fail_done:
            return
        self._fail_done = True
        was_sending = self.injector.sending or (0 < self.pos < len(self.data))
        self.injector.abort()
        self.injector.sending = False
        self.timer.stop()
        try:
            self.port.clear()
        except Exception:
            pass
        secs = time.monotonic() - self.t0
        mi.log_injection(self.mtc_path, self.hex_path, self.cmb_port.currentData(), "ÉCHEC : " + why, secs,
                         version=getattr(self, "_version", None))
        msg = why + ("\n" + tr("inj.partial") if was_sending else "") + "\n" + tr("inj.fail_hint")
        if getattr(self, "_rx_warned", False):
            msg += "\n" + tr("inj.garbled")
        self.set_banner("error", msg)
        self.update_buttons()

    def stop(self):
        if not self.running():
            return
        if self.injector.sending or 0 < self.pos < len(self.data):
            box = QMessageBox(QMessageBox.Icon.Warning, tr("inj.title_short"), tr("inj.stop_confirm"), parent=self)
            yes = box.addButton(tr("inj.stop"), QMessageBox.ButtonRole.AcceptRole)
            box.addButton(tr("inj.continue"), QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is not yes:
                return
        self.fail(tr("inj.stopped"))

    def closeEvent(self, event):
        if self.running():
            self.stop()
            if self.running():
                event.ignore()
                return
        self.timer.stop()
        self.close_port()
        super().closeEvent(event)
