"""Fichiers d'un dossier de programme MTC, rangés par rôle (panneau « Espace de travail »).

Un dossier de projet contient, outre le programme .MTC, des sources PL/M (écrans GEM, routines),
des scripts de compilation, des listings, des notes... et beaucoup de fichiers binaires (outils
Intel, objets, exécutifs). Ce module classe les fichiers texte par rôle ; les binaires sont comptés
mais pas affichés. Aucune dépendance Qt : testé par selftest.py.

Les dossiers contiennent souvent des reliquats d'anciennes chaînes : le classement se fait sur
l'extension et sur le contenu, sans rien supposer de l'usage réel d'un fichier.
"""
import os
import re

# (clé, extensions) dans l'ordre d'affichage. La clé sert aux traductions « pf.<clé> ».
CATEGORIES = [
    ("prog", {".MTC", ".NEW", ".OLD"}),
    # PL/M des écrans et routines, avec le code MTC des commandes manuelles (.MAN, généré avec les pupitres GEM)
    ("plm", {".P86", ".PLM", ".LIT", ".USR", ".A86", ".INC", ".EXT", ".MAN"}),
    ("asm", {".ASM", ".SRC", ".MAC"}),
    ("script", {".CSD", ".CS", ".BAT", ".SUB", ".SET", ".CMD"}),
    ("result", {".HEX", ".MAP", ".TAB", ".LST", ".PRN", ".LIS", ".M86", ".MP0", ".MP1", ".MP2",
                ".MP3", ".MP4", ".MP5", ".MP6", ".MP7", ".MP8", ".MP9"}),
    ("doc", {".TXT", ".DOC", ".MOI", ".INFO", ".LOG", ".ME", ".NOTE", ".NFO"}),
    ("other", set()),
    ("backup", set()),
]
CATEGORY_KEYS = [k for k, _e in CATEGORIES]

# Ouverture : programme dans la fenêtre principale, PL/M dans l'éditeur PL/M, le reste en visionneuse.
OPEN_WITH = {"prog": "main", "plm": "plm"}

# Coloration de la visionneuse texte selon l'extension
LEXER_OF_EXT = {
    ".CSD": "script", ".CS": "script", ".BAT": "script", ".SUB": "script", ".CMD": "script",
    ".ASM": "asm", ".SRC": "asm", ".MAC": "asm",
    ".HEX": "hex",
    ".MAN": "mtc",
}

_BINARY_EXT = {".EXE", ".COM", ".OBJ", ".LIB", ".OVL", ".OV0", ".OV1", ".OV2", ".OV3", ".OV4", ".OV5",
               ".OV6", ".OVB", ".86", ".DLL", ".ZIP", ".XLS", ".XLSX", ".XLSM", ".PDF", ".PNG", ".JPG",
               ".JPEG", ".BMP", ".GIF", ".ICO", ".PYC", ".OL1", ".MOD"}
# Fichiers de service masqués dans l'espace de travail (journal de transfert serveur, notes de modification)
HIDDEN_NAMES = {"TRANSFERT.TXT", "MODIF.TXT"}
_BACKUP_RE = re.compile(r"(\.BAK|\.TMP~|~)$", re.I)


def ext_of(name):
    """Extension en majuscules ; « LISEZ.MOI » -> .MOI, sans extension -> ''."""
    return os.path.splitext(name)[1].upper()


def is_text_file(path, sample=8192):
    """Vrai si le fichier ressemble à un texte (DOS ou Windows). Lecture limitée au début du fichier."""
    try:
        with open(path, "rb") as f:
            data = f.read(sample)
    except OSError:
        return False
    if not data:
        return True
    data = data.split(b"\x1a", 1)[0]          # fin de fichier DOS (Ctrl-Z) : la suite est du remplissage
    if b"\x00" in data:
        return False
    ctrl = sum(1 for c in data if c < 32 and c not in (9, 10, 12, 13))
    return ctrl <= max(2, len(data) // 100)


def category_of(name, path=None):
    """Clé de catégorie d'un fichier, ou None pour un fichier binaire (non affiché)."""
    if _BACKUP_RE.search(name):
        return "backup" if (path is None or is_text_file(path)) else None
    e = ext_of(name)
    if e in _BINARY_EXT:
        return None
    if path is not None and not is_text_file(path):
        return None
    for key, exts in CATEGORIES:
        if e in exts:
            return key
    if name.upper().startswith(("LISEZ", "README", "LIRE")):
        return "doc"
    return "other"


def scan_folder(folder):
    """{catégorie: [(nom, chemin, taille, date)]} et nombre de fichiers binaires non affichés."""
    groups = {k: [] for k in CATEGORY_KEYS}
    hidden = 0
    try:
        names = os.listdir(folder)
    except OSError:
        return groups, 0
    for n in sorted(names, key=str.upper):
        p = os.path.join(folder, n)
        if not os.path.isfile(p) or n.upper() in HIDDEN_NAMES:
            continue
        cat = category_of(n, p)
        if cat is None:
            hidden += 1
            continue
        try:
            st = os.stat(p)
            size, mtime = st.st_size, st.st_mtime
        except OSError:
            size, mtime = 0, 0
        groups[cat].append((n, p, size, mtime))
    return groups, hidden


def open_mode(category, name=""):
    """« main » (fenêtre principale), « plm » (éditeur PL/M) ou « text » (visionneuse)."""
    if category == "backup" or ext_of(name) == ".MAN":      # .MAN : code MTC, visionneuse colorée MTC
        return "text"
    return OPEN_WITH.get(category, "text")


def lexer_of(name):
    """Coloration de la visionneuse : script, asm, hex ou plain."""
    return LEXER_OF_EXT.get(ext_of(name), "plain")


def decode_text(raw):
    """(texte, encodage). Fichiers d'époque DOS en cp850, notes Windows en cp1252, récents en UTF-8."""
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        pass
    dos = sum(1 for c in raw if 0x80 <= c <= 0xA5)         # é è à ç ... en cp850
    win = sum(1 for c in raw if 0xC0 <= c <= 0xFF)         # é è à ç ... en cp1252
    enc = "cp1252" if win > dos else "cp850"
    return raw.decode(enc, "replace"), enc


def read_text(path):
    """(texte, encodage, fin de ligne, Ctrl-Z final) d'un fichier texte quelconque du dossier."""
    with open(path, "rb") as f:
        raw = f.read()
    eof = raw.endswith(b"\x1a")
    raw = raw.rstrip(b"\x1a") if eof else raw
    text, enc = decode_text(raw)
    eol = "\r\n" if b"\r\n" in raw else ("\n" if b"\n" in raw else "\r\n")
    return text, enc, eol, eof


def write_text(path, text, encoding, eof=False):
    data = text.encode(encoding, "replace")
    if eof:
        data += b"\x1a"
    tmp = path + ".tmp~"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
