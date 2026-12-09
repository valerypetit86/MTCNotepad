"""Historique des compilations réussies (1.14.2) : les 10 dernières faites sur ce poste, tous programmes confondus.

Fichier %LOCALAPPDATA%\\MTCNotepad\\compile_history.json (propre à chaque utilisateur et à chaque PC). Une entrée :
{date, program, path, series, hex, eprom} ; eprom = {type, count, start, used, capacity, pct, fits} pour un MTC
série 80 / 86, None pour un MTC90 (injection par câble) ou si le .HEX n'est pas lisible. Logique pure, sans Qt.
"""
import datetime
import json
import os

import eprom

MAX_ENTRIES = 10
FILE_NAME = "compile_history.json"


def history_path(base=None):
    if base is None:
        from version import user_dir
        base = user_dir()
    return os.path.join(base, FILE_NAME)


def load(base=None):
    """Entrées, la plus récente en premier ; [] si le fichier est absent ou illisible."""
    try:
        with open(history_path(base), "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    return [e for e in data if isinstance(e, dict)][:MAX_ENTRIES] if isinstance(data, list) else []


def find_hex(mtc_path, outputs=()):
    """.HEX du programme : celui qui porte son nom dans le dossier, sinon le premier .HEX produit."""
    import mtc_inject
    hexp = mtc_inject.hex_path_for(mtc_path)
    if hexp:
        return hexp
    return next((p for p in outputs if str(p).upper().endswith(".HEX")), None)


def make_entry(mtc_path, series, hex_path, when=None):
    info = eprom.eprom_info(mtc_path, hex_path, series) if hex_path and series in ("80", "86") else None
    ep = None
    if info:
        ep = {k: info[k] for k in ("type", "count", "start", "end", "used", "capacity", "pct", "fits")}
    return {
        "date": (when or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M:%S"),
        "program": os.path.splitext(os.path.basename(mtc_path))[0].upper(),
        "path": os.path.abspath(mtc_path),
        "series": series,
        "hex": os.path.basename(hex_path) if hex_path else "",
        "eprom": ep,
    }


def add(entry, base=None):
    """Ajoute une compilation réussie en tête ; garde les MAX_ENTRIES dernières. Retourne False si l'écriture échoue."""
    entries = [entry] + load(base)
    path = history_path(base)
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(entries[:MAX_ENTRIES], f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except OSError:
        return False
    return True
