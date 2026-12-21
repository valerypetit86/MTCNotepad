import os
import sys
import shutil
import re
import html
import difflib
import json
import datetime
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QTabWidget, 
    QSplitter, QLabel, QStatusBar, QMessageBox, QFileDialog,
    QDockWidget, QLineEdit, QListWidget, QListWidgetItem, QPushButton, QHBoxLayout,
    QToolTip, QFontDialog, QToolBar, QCheckBox, QDialog, QInputDialog, QTextBrowser,
    QDialogButtonBox, QTreeView, QTreeWidget, QTreeWidgetItem, QToolButton, QStyle, QSizePolicy, QComboBox, QMenu, QApplication
)
from PyQt6.QtCore import (
    Qt, QSettings, QSize, QPointF, QRect, QRectF, QTimer, QThread, pyqtSignal, QUrl, QProcess
)
from PyQt6.QtGui import (
    QAction, QKeySequence, QMouseEvent, QFont, QColor, QIcon,
    QPixmap, QPainter, QPen, QPolygonF, QDesktopServices, QFileSystemModel, QBrush
)
from PyQt6.Qsci import QsciScintilla, QsciDocument, QsciAPIs

from mtc_parser import parse_mtc_file, extract_r255_revision, extract_revision, revision_register, save_mtc_file  # noqa: F401
from mtc_lexer import MTCLexer
from mtc_checker import check_mtc, declared_names, parse_declaration, cited_variables
from help_view import HelpDialog
from replace_dialog import ReplaceDialog
import printing
import dossier
from change_report_dialog import show_change_report
from icons import make_icon
from mtc_grafcet import parse_step
from grafcet_view import GrafcetDialog
import v30_send
from toast import notify
from line_map import build_line_map, alignment_pads, unchanged_ranges, change_blocks
from mtc_tools import Usage, RE_BANNER, flow_problems, logic_problems, outline as build_outline
from mtc_grafcet import extract_grafcets
from tools_view import MnemonicsDialog, OutlinePanel, ReadingDialog
from updater import check_for_update
from translations import tr, tr_in, current_language
from settings_dialog import SettingsDialog
from version import (
    APP_NAME, __version__, BUILD_DATE, COMPANY, DEPARTMENT, AUTHOR, CREDITS,
    app_dir, user_dir, resource_path
)

APP_TITLE = APP_NAME
from mtc_locate import DEFAULT_MTC_ROOTS, parse_number, split_roots, find_project

# Emplacement de mise à jour par défaut (dossier contenant latest.txt) ; modifiable dans Paramètres > Mise à jour
DEFAULT_UPDATE_SOURCE = r"J:\DGBB\Methodes\Automatismes\Program\BDAutom\MTCNotepad"
_OLD_UPDATE_SOURCES = (r"J:\DGBB\Methodes\Automatismes\Program\BDAutom\MTCNotpad",)     # ancienne adresse (faute de frappe) : remplacée


def saved_update_source(value):
    """Adresse enregistrée, ou celle par défaut si elle est vide ou si c'est l'ancienne adresse erronée."""
    v = str(value or "").strip()
    return DEFAULT_UPDATE_SOURCE if (not v or v in _OLD_UPDATE_SOURCES) else v

# Formats acceptés pour la valeur R255 : JJMMAA (ex. 181026) ou JJMMAA.NNN (ex. 181026.001)
RE_REV_FORMAT = re.compile(r'\d{6}(?:\.\d{3})?')
RE_REV_FULL = re.compile(r'\d{6}\.\d{3}')       # révision déjà numérotée : elle fait foi pour le nom de l'archive
LINE_SPLIT = re.compile(r'\r\n|\r|\n')   # même découpage que Scintilla
RE_WORD = re.compile(r'[^\W]+(?::\d+)?')       # mot / variable entière (SA1:0 = un seul mot)

DEFAULT_FONT_FAMILY = "Consolas"
DEFAULT_FONT_SIZE = 10
MIN_FONT_SIZE = 6
MAX_FONT_SIZE = 40

# Valeurs par défaut de tous les paramètres (fenêtre Édition > Paramètres)
DEFAULT_SETTINGS = {
    "font_family": DEFAULT_FONT_FAMILY,
    "font_size": DEFAULT_FONT_SIZE,
    "show_whitespace": True,
    "wrap_lines": True,
    "show_minimap": True,
    "highlight_caret_line": True,
    "sync_scroll": True,
    "archive_mode": "ask",            # ask | always | never
    "show_load_message": True,
    "show_save_message": True,
    "update_source": DEFAULT_UPDATE_SOURCE,
    "check_updates_startup": True,
    "language": "fr",                 # code de langue (voir translations.csv)
    "default_folder": "",             # dossier de départ de Fichier > Ouvrir
    "warn_rev_unchanged": True,       # prévenir si R255 inchangé à l'enregistrement
    "auto_rev_increment": False,      # R255 inchangé et daté du jour : JJMMAA.xxx incrémenté à l'enregistrement
    "autocomplete": True,             # autocomplétion des variables déclarées
    "decl_comment_help": True,        # action d'une variable déclarée : Entrée ajoute « tabulation + commentaire »
    "auto_spaces": False,             # condition : espaces ajoutés autour de & et # pendant la frappe
    "check_enabled": True,            # vérification continue du code
    "check_exclusions": "",           # mots jamais signalés (séparés par espaces / virgules)
    "check_unused": True,             # signaler les variables déclarées mais jamais utilisées
    "warn_problems_on_save": False,   # prévenir à l'enregistrement s'il reste des problèmes
    "workspace_visible": True,        # utiliser le dossier du fichier comme espace de travail
    "grafcet_oneline": False,         # grafcets : conditions de passage sur une seule ligne
    "grafcet_conditions": True,       # grafcets : afficher les conditions de passage
    "grafcet_colors": False,          # grafcets : actions en couleur (vert / rouge / bleu) ; noir sinon
    "line_sync": True,                # surligner la ligne correspondante (original / comparaison)
    "watch_dblclick": True,           # double-clic sur une variable = surveillance
    "v30_send_enabled": True,         # proposer « Envoyer vers V30_root »
    "open_by_number": True,           # Fichier > Ouvrir : fenêtre avec saisie du numéro de projet MTC
    "schematics_root": r"J:\DGBB\Methodes\Automatismes\Program\DAO\Dossiers",   # schémas électriques (DAO)
    "mtc_roots": ";".join(DEFAULT_MTC_ROOTS),   # dossiers où chercher MTC<numéro>
    "diff_align": True,               # comparaison : lignes de remplissage pour aligner les deux volets
    "toolbar_labels": False,          # texte sous les icônes de la barre d'outils
    "toasts": True,                   # notifications discrètes au lieu de boîtes de dialogue
}
MAX_RECENT = 10
ARCHIVE_MODES = ("ask", "always", "never")

# Dossier ouvert par le bouton « V30_root » de la barre d'outils
V30_ROOT = r"C:\V30_root"
WORKSPACE_FILTERS = ["*.mtc"]                 # zone haute : seulement les programmes MTC
V30_ROOT_LABEL = "V30_root"

# Couleurs de l'éditeur (mode clair)
EDITOR_BG_COLOR = "#FFFFFF"      # visualisation
EDIT_BG_COLOR = "#FFF8DC"        # mode Édition : crème
ORIGINAL_BG_COLOR = "#F0F4F8"    # volet Original : gris-bleu pâle
EDITOR_FG_COLOR = "#333333"
CARET_LINE_COLOR = "#FFE4EA"     # ligne courante : rose pâle
MARGIN_BG_COLOR = "#E6E6E6"      # numéros de ligne : gris pâle
MARGIN_FG_COLOR = "#707070"
WHITESPACE_COLOR = "#FFB347"     # espaces et tabulations : orange clair

# Zones modifiées
MARKER_CHANGED = 8               # numéro de marqueur Scintilla (fond de ligne)
MARKER_BOOKMARK = 10             # signet (cercle bleu dans la marge)
MARKER_SYNC = 11                # ligne correspondante dans l'autre volet (original / code en cours)
ALIGN_STYLE = 250               # style des lignes de remplissage (annotations) qui alignent les deux volets
ALIGN_BG = 0xE4E4E4             # leur fond : gris clair (BGR)
MARKER_INSERTED = 9              # original : trait sous la ligne après laquelle des lignes ont été ajoutées
MODIFIED_COLOR = "#C8F0C8"       # lignes modifiées/ajoutées : vert
MODIFIED_MARK_COLOR = "#2E9E4F"  # minimap : vert
REMOVED_COLOR = "#FFD0D0"        # volet Original : lignes modifiées/supprimées
REMOVED_MARK_COLOR = "#D9534F"

# Vérification du code : indicateurs de soulignement (numéros Scintilla)
IND_WARNING = 10
IND_ERROR = 11
COLOR_WARNING = "#E0A000"
COLOR_ERROR = "#D32F2F"
IND_INFO = 12
COLOR_INFO = "#3A78C2"
# Surveillance de variables (double-clic) : 3 indicateurs, 3 couleurs
IND_WATCH = tuple(range(16, 26))
WATCH_COLORS = ("#FFC400", "#00B8D4", "#E040FB", "#76FF03", "#FF5252", "#448AFF", "#FF9100", "#1DE9B6", "#B388FF", "#A1887F")

MINIMAP_WIDTH = 90
MINIMAP_MAX_LINE_PX = 3.0

def tab_names():
    return [tr("tab.history"), tr("tab.decl"), tr("tab.program")]

def original_tab_names():
    return [tr("tab.orig_history"), tr("tab.orig_decl"), tr("tab.orig_program")]

DECL_MARKER = "/ ***** DECLARATIONS *****"
RE_MARK_DECL = re.compile(r'^/[ \t]*\*+[ \t]*DECLARATIONS[ \t]*\*+', re.MULTILINE | re.IGNORECASE)

def ask_yes_no(parent, title, text, default_yes=True):
    """Question Oui / Non dans la langue de l'application. Retourne True pour « Oui »."""
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Question)
    box.setWindowTitle(title)
    box.setText(text)
    btn_yes = box.addButton(tr("btn.yes"), QMessageBox.ButtonRole.YesRole)
    btn_no = box.addButton(tr("btn.no"), QMessageBox.ButtonRole.NoRole)
    box.setDefaultButton(btn_yes if default_yes else btn_no)
    box.setEscapeButton(btn_no)
    box.exec()
    return box.clickedButton() == btn_yes

def get_settings():
    """Réglages dans le dossier de l'utilisateur (%APPDATA%\\MTCNotepad\\mtc_notepad.ini). Au premier lancement, le
    .ini d'une ancienne version placé à côté du programme est repris."""
    path = os.path.join(user_dir(), "mtc_notepad.ini")
    if not os.path.exists(path):
        legacy = os.path.join(app_dir(), "mtc_notepad.ini")
        try:
            if os.path.isfile(legacy):
                shutil.copyfile(legacy, path)
        except OSError:
            pass
    return QSettings(path, QSettings.Format.IniFormat)

def setting_bool(value, default=False):
    if value is None:
        return default
    return str(value).lower() not in ("false", "0", "no", "")

def no_wrap_html(text):
    """Échappe le texte et remplace espaces/tabulations par des espaces insécables."""
    return html.escape(text).replace("\t", " ").replace(" ", "&nbsp;")

def load_logo():
    """
    Logo affiché dans « À propos » : logo.png placé à côté de l'exe (prioritaire)
    ou embarqué dans l'application. Retourne None si aucun logo n'est fourni.
    """
    for path in (os.path.join(app_dir(), "logo.png"), resource_path("logo.png")):
        if os.path.exists(path):
            pm = QPixmap(path)
            if not pm.isNull():
                return pm
    return None

def compute_line_diff(old_text, new_text):
    """
    Compare deux textes ligne à ligne.
    Retourne (lignes_modifiées_dans_new, lignes_modifiées_ou_supprimées_dans_old,
              points_d_insertion_dans_old), numérotées à partir de 0.
    Un point d'insertion est l'indice de la ligne de l'ancien texte AVANT laquelle
    des lignes ont été ajoutées sans remplacer aucune ligne existante.
    """
    a = LINE_SPLIT.split(old_text)
    b = LINE_SPLIT.split(new_text)
    # Les lignes identiques en tête et en queue sont écartées avant difflib
    # (évite un calcul quadratique sur les gros fichiers)
    n = min(len(a), len(b))
    pre = 0
    while pre < n and a[pre] == b[pre]:
        pre += 1
    suf = 0
    while suf < n - pre and a[len(a) - 1 - suf] == b[len(b) - 1 - suf]:
        suf += 1
    a_mid = a[pre:len(a) - suf]
    b_mid = b[pre:len(b) - suf]
    matcher = difflib.SequenceMatcher(None, a_mid, b_mid, autojunk=False)
    new_changed = set()
    old_changed = set()
    insert_points = set()
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        i1 += pre
        i2 += pre
        j1 += pre
        j2 += pre
        if tag in ("replace", "insert"):
            new_changed.update(range(j1, j2))
        if tag in ("replace", "delete"):
            old_changed.update(range(i1, i2))
        if tag == "insert":
            insert_points.add(i1)
    return new_changed, old_changed, insert_points

def is_network_path(path):
    """True si le fichier est sur un lecteur réseau (UNC ou lecteur mappé, ex. J:) — pas C: ni une clé USB."""
    if os.name != "nt" or not path:
        return False
    try:
        p = os.path.abspath(path)
        if p.upper().startswith("\\\\?\\UNC\\"):
            return True
        if p.startswith("\\\\?\\"):
            p = p[4:]
        if p.startswith("\\\\"):
            return True
        drive = os.path.splitdrive(p)[0]
        if not drive:
            return False
        import ctypes
        return ctypes.windll.kernel32.GetDriveTypeW(drive + "\\") == 4      # DRIVE_REMOTE
    except Exception:
        return False


KIND_COLORS = {"decl": "#1B5E20", "read": "#202020", "write": "#B71C1C", "expr": "#0D47A1", "comment": "#808080"}


