"""Notifications discrètes (en bas à droite de la fenêtre) à la place des boîtes de dialogue « OK »."""
import os
import sys

from PyQt6.QtCore import QEvent, QObject, QProcess, QTimer, QUrl, Qt
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton, QToolButton

from translations import tr

ENABLED = True            # réglé par Édition > Paramètres


def reveal(path):
    """Ouvre le dossier du fichier (sélectionné dans l'explorateur sous Windows)."""
    if sys.platform.startswith("win") and os.path.exists(path):
        QProcess.startDetached("explorer", ["/select,", os.path.normpath(path)])
    else:
        QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(os.path.abspath(path))))


class _Follower(QObject):
    """Garde la notification en bas à droite quand la fenêtre est redimensionnée."""

    def __init__(self, toast, host):
        super().__init__(toast)
        self.toast, self.host = toast, host
        host.installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Move):
            self.toast.place()
        return False


class Toast(QFrame):
    def __init__(self, host, text, path=None, ms=6000):
        super().__init__(host)
        self.host = host
        self.setObjectName("toast")
        self.setStyleSheet("#toast { background: #263238; border-radius: 6px; } "
                           "QLabel { color: #FFFFFF; } "
                           "QPushButton { color: #FFD54F; border: none; padding: 2px 6px; font-weight: bold; } "
                           "QPushButton:hover { text-decoration: underline; } "
                           "QToolButton { color: #B0BEC5; border: none; } QToolButton:hover { color: #FFFFFF; }")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 8, 6, 8)
        label = QLabel(text)
        label.setWordWrap(True)
        label.setMaximumWidth(420)
        lay.addWidget(label, 1)
        if path:
            btn = QPushButton(tr("toast.open_folder"))
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda: (reveal(path), self.close_toast()))
            lay.addWidget(btn)
        close = QToolButton()
        close.setText("✕")
        close.clicked.connect(self.close_toast)
        lay.addWidget(close)
        self._follower = _Follower(self, host)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.close_toast)
        self._timer.start(ms)
        self.adjustSize()
        self.place()
        self.show()
        self.raise_()

    def place(self):
        self.adjustSize()
        self.move(max(8, self.host.width() - self.width() - 16), max(8, self.host.height() - self.height() - 36))

    def close_toast(self):
        self._timer.stop()
        self.hide()
        self.deleteLater()


def notify(widget, text, path=None, ms=6000, title=None):
    """Affiche une notification sur la fenêtre de `widget` ; sans notifications (réglage), boîte de dialogue classique."""
    host = widget.window() if widget is not None else None
    if not ENABLED or host is None:
        QMessageBox.information(widget, title or tr("common.success"), text)
        return
    old = getattr(host, "_toast", None)
    if old is not None:
        try:
            old.close_toast()
        except RuntimeError:
            pass
    host._toast = Toast(host, text, path, ms)
