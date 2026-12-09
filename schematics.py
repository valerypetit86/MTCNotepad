"""Bouton « Schémas électriques » : ouvre le dossier DAO du MTC ouvert.

Racine (Paramètres) : J:\\DGBB\\Methodes\\Automatismes\\Program\\DAO\\Dossiers ; un dossier par série (MTC80, MTC86,
MTC90, MTC2000) ; dans la série, le sous-dossier du MTC (nom contenant son numéro) s'il existe, sinon la série."""
import os
import re

DEFAULT_ROOT = r"J:\DGBB\Methodes\Automatismes\Program\DAO\Dossiers"
SERIES_FOLDERS = ("MTC80", "MTC86", "MTC90", "MTC2000")


def series_of(mtc_path):
    """« MTC86 » pour …\\V30_root\\mtc86\\appli\\MTC409\\MTC409.MTC ; None si la série n'apparaît pas dans le chemin."""
    for part in reversed(re.split(r"[\\/]", os.path.abspath(mtc_path or "").upper())):
        if part in SERIES_FOLDERS:
            return part
    return None


def mtc_number(mtc_path):
    """« 409 » pour MTC409 (dossier MTCxxx prioritaire, sinon le nom du fichier) ; « 46 » pour MTC046."""
    folder = os.path.basename(os.path.dirname(os.path.abspath(mtc_path or "")))
    for name in (folder, os.path.splitext(os.path.basename(mtc_path or ""))[0]):
        m = re.match(r"MTC\s*0*(\d+)", name, re.I)
        if m:
            return m.group(1)
    return ""


def schematics_folder(mtc_path, root=DEFAULT_ROOT):
    """(dossier à ouvrir, dossier du MTC trouvé ou non). Le sous-dossier du MTC est celui dont le nom contient son
    numéro (« MTC409 », « 409 - … », « MTC0409 ») ; sinon le dossier de la série ; sinon la racine."""
    root = root or DEFAULT_ROOT
    series = series_of(mtc_path)
    base = os.path.join(root, series) if series else root
    if series and not os.path.isdir(base):
        for n in (os.listdir(root) if os.path.isdir(root) else []):
            if n.upper() == series:
                base = os.path.join(root, n)
    num = mtc_number(mtc_path)
    if num and os.path.isdir(base):
        pat = re.compile(r"(?<!\d)0*" + re.escape(num) + r"(?!\d)")
        hits = sorted(n for n in os.listdir(base) if os.path.isdir(os.path.join(base, n)) and pat.search(n))
        hits.sort(key=lambda n: (not re.match(r"MTC\s*0*" + re.escape(num) + r"\b", n, re.I), len(n)))
        if hits:
            return os.path.join(base, hits[0]), True
    return (base if os.path.isdir(base) else root), False
