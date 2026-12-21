"""Programmes MTC des GME (GME II « GME2 » et GME II+ « GME2+ », SKF-QTC Steyr) : 1.17.0.

Ces programmes sont écrits dans le langage MTC et compilés sur la machine elle-même (menu 4.4, F6) par MTCW.EXE
(« MTC2000 Compiler »). MTC Notepad les ouvre, les modifie et les vérifie ; il ne les compile pas.

Ce qui les distingue des programmes MTC80 / MTC86 / MTC90, relevé dans GME021B.MTC et SAMPLE.MTC (GME2+),
MGIL7.MTC (GME2) et le document « SOS GME II » :
  * séparateurs « // » suivis d'un commentaire : « //<TAB><TAB><TAB> / DECLARATIONS » ;
  * déclarations dans un fichier à part, appelé par « $include NOM.EXT » (extension quelconque : .DEC, .FRA) ;
  * routines USER:Nom(...) appelées sans préfixe : « ASSIGNMEASJOB('MJobA',0;L45) », avec des libellés entre
    apostrophes ; le compilateur accepte aussi la virgule à la place du point-virgule (MGIL7, 0 erreur) ;
  * fonctions ABS et SIN dans les calculs (GME021B compilé sans erreur, SAMPLE.MTC fourni avec le GME II).
"""
import os
import re

# Séparateur suivi d'un commentaire (GME2) : « //<TAB><TAB><TAB> / DECLARATIONS »
RE_SEPARATOR_GME = re.compile(r'^//[ \t]+/[^\r\n]*\r?$', re.MULTILINE)
RE_INCLUDE = re.compile(r'^\$include[ \t]+(\S+)', re.IGNORECASE | re.MULTILINE)
RE_HEADER_GME = re.compile(r'\bGME', re.IGNORECASE)
# Marques propres aux GME : cartes GIO (entrées / sorties) et MP (mesure) dans les adresses, ou directive $include
RE_GME_MARK = re.compile(r'^[^/\r\n][^\r\n]*?\t\d+/(?:GIO|MP)/\d+|^\$include[ \t]', re.IGNORECASE | re.MULTILINE)

# Fonctions des calculs connues du compilateur GME (relevées dans des programmes compilés)
FUNCTIONS = {"ABS", "SIN"}

HEADER_LINES = 30


def _folders(path):
    return [p for p in re.split(r"[\\/]", os.path.abspath(path or ""))[:-1] if p]


def is_gme(path, text=None):
    """True pour un programme de GME : dossier dont le nom commence par GME (D:\\GME2, …\\GME2+\\GME021), sinon
    « GME » cité dans le commentaire d'en-tête ET une marque propre aux GME (adresse n/GIO/n ou n/MP/n, $include) :
    un programme MTC qui cite seulement un GME dans son historique n'en est pas un. Un programme rangé dans un dossier
    mtc80 / mtc86 / mtc90 n'en est jamais un."""
    folders = [f.upper() for f in _folders(path)] if path else []
    if any(f in ("MTC80", "MTC86", "MTC90") for f in folders):
        return False
    if any(f.startswith("GME") for f in folders):
        return True
    if not text or not RE_GME_MARK.search(text):
        return False
    for n, line in enumerate(text.splitlines()):
        if n >= HEADER_LINES:
            break
        stripped = line.strip()
        if not stripped or stripped.startswith("//"):
            continue
        if not stripped.startswith("/"):
            break                      # fin du commentaire d'en-tête
        if RE_HEADER_GME.search(stripped):
            return True
    return False


def is_separator(line):
    """Ligne séparateur d'un programme GME : « // » seul ou suivi d'un commentaire « / … »."""
    return bool(re.match(r'^//(?:[ \t]*|[ \t]+/.*)$', line.rstrip("\r\n")))


def separators(content):
    """Positions des séparateurs d'un programme GME (« // » seul ou suivi d'un commentaire)."""
    found = {m.start() for m in re.finditer(r'^//[ \t]*\r?$', content, re.MULTILINE)}
    found |= {m.start() for m in RE_SEPARATOR_GME.finditer(content)}
    return sorted(found)


def includes(texts):
    """Noms des fichiers appelés par « $include » (dans l'ordre, sans doublon)."""
    out = []
    for text in texts:
        for m in RE_INCLUDE.finditer(text or ""):
            if m.group(1) not in out:
                out.append(m.group(1))
    return out


def find_include(program_path, name):
    """Chemin du fichier $include, cherché dans le dossier du programme (sans tenir compte de la casse), ou None."""
    if not program_path or not name:
        return None
    folder = os.path.dirname(os.path.abspath(program_path))
    direct = os.path.join(folder, name)
    if os.path.isfile(direct):
        return direct
    try:
        for entry in os.listdir(folder):
            if entry.upper() == os.path.basename(name).upper() and os.path.isfile(os.path.join(folder, entry)):
                return os.path.join(folder, entry)
    except OSError:
        pass
    return None


def read_includes(program_path, texts):
    """[(nom, texte ou None)] des fichiers $include du programme ; None : fichier introuvable ou illisible."""
    from mtc_parser import decode_content
    out = []
    for name in includes(texts):
        path = find_include(program_path, name)
        text = None
        if path:
            try:
                with open(path, "rb") as f:
                    text = decode_content(f.read())[0]
            except (OSError, IOError):
                text = None
        out.append((name, text))
    return out


def is_declaration_file(path, text):
    """Fichier de déclarations d'un GME ouvert seul (appelé par $include : GME021B.DEC, MMQ992_5.FRA) : programme
    GME dont l'extension n'est pas .MTC et qui n'a aucun séparateur « // »."""
    if not path or os.path.splitext(path)[1].upper() == ".MTC":
        return False
    return not separators(text or "")
