"""Recherche d'un projet MTC par son numéro (« 415 » -> ...\\MTC415\\MTC415.mtc) dans des dossiers racines. Sans Qt."""
import os
import re

DEFAULT_MTC_ROOTS = (
    r"J:\DGBB\Methodes\Automatismes\Program\Autom\MTC\MTC80",
    r"J:\DGBB\Methodes\Automatismes\Program\Autom\MTC\MTC86",
    r"J:\DGBB\Methodes\Automatismes\Program\Autom\MTC\MTC90",
)
RE_NUMBER = re.compile(r"[0-9A-Z]{1,8}")


def parse_number(text):
    """« 415 », « mtc415 » ou « MTC 415 » -> « 415 » ; None si la saisie n'est pas un numéro valide."""
    t = re.sub(r"\s+", "", str(text or "")).upper()
    if t.startswith("MTC"):
        t = t[3:]
    return t if RE_NUMBER.fullmatch(t) else None


def split_roots(text):
    """Dossiers racines saisis dans les paramètres (séparés par « ; » ou par des retours à la ligne)."""
    return [p.strip().strip('"') for p in re.split(r"[;\r\n]+", str(text or "")) if p.strip()]


def _entries(folder):
    try:
        return os.listdir(folder)
    except OSError:
        return []


_BACKUP_RE = re.compile(r"_\d{6}\.\d{3}$")          # archives datées (MTC352_221026.000.MTC)


def project_key(name):
    """Clé de comparaison d'un dossier ou d'un programme : « MTC034 », « mtc34.mtc », « 34 » -> « 34 ».
    Les zéros de tête sont ignorés (le dossier MTC034 contient souvent MTC34.MTC) ; casse ignorée."""
    t = os.path.splitext(str(name or ""))[0] if str(name or "").upper().endswith(".MTC") else str(name or "")
    t = re.sub(r"\s+", "", t).upper()
    if t.startswith("MTC"):
        t = t[3:]
    return (t.lstrip("0") or "0") if t.isdigit() else t


def programs_in(folder, key=None):
    """Programmes .MTC d'un dossier, le plus probable en premier : même numéro que `key` (ou que le dossier,
    zéros de tête ignorés), puis ceux dont le nom commence par ce numéro, puis les autres. Archives datées exclues."""
    key = key if key is not None else project_key(os.path.basename(os.path.normpath(folder)))
    files = [f for f in _entries(folder) if f.upper().endswith(".MTC") and os.path.isfile(os.path.join(folder, f))
             and not _BACKUP_RE.search(os.path.splitext(f)[0])]

    def rank(f):
        k = project_key(f)
        return (0 if k == key else 1 if k.startswith(key) else 2, f.upper())
    return [os.path.join(folder, f) for f in sorted(files, key=rank)]


def find_project(number, roots):
    """Cherche le dossier MTC<number> dans chaque racine (MTC34 et MTC034 sont le même projet), puis les
    programmes .MTC qu'il contient : celui qui porte le même numéro, sinon tous (le nom du fichier peut différer
    de celui du dossier). Retourne (fichiers trouvés, racines inaccessibles) ; les comparaisons ignorent la casse."""
    key = project_key(number)
    found, unreachable = [], []
    for root in roots:
        if not os.path.isdir(root):
            unreachable.append(root)
            continue
        folders = [e for e in _entries(root) if e.upper().startswith("MTC") and project_key(e) == key
                   and os.path.isdir(os.path.join(root, e))]
        for folder in sorted(folders, key=str.upper):
            progs = programs_in(os.path.join(root, folder), key)
            same = [p for p in progs if project_key(os.path.basename(p)) == key]
            found.extend(same or progs)
    return found, unreachable
