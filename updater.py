import os
import re
from urllib.request import Request, urlopen

from translations import tr


def parse_version(text):
    """'1.2.3' -> (1, 2, 3, 0)."""
    nums = [int(n) for n in re.findall(r"\d+", str(text))[:4]]
    return tuple(nums + [0] * (4 - len(nums)))


def parse_latest(text):
    """Lit un fichier de lignes 'clé=valeur' (les lignes # sont ignorées)."""
    info = {}
    for line in text.splitlines():
        line = line.strip().lstrip("﻿")
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        info[key.strip().lower()] = value.strip()
    return info


def fetch_text(source, timeout=4):
    """Lit latest.txt depuis une adresse http(s) ou un chemin (local / réseau)."""
    s = source.strip().strip('"')
    if re.match(r"^https?://", s, re.IGNORECASE):
        req = Request(s, headers={"User-Agent": "MTCNotepad"})
        with urlopen(req, timeout=timeout) as response:
            return response.read().decode("utf-8-sig", errors="replace")
    if s.lower().startswith("file:///"):
        s = s[8:]
    if os.path.isdir(s):
        s = os.path.join(s, "latest.txt")
    with open(s, "r", encoding="utf-8-sig") as f:
        return f.read()


def check_for_update(source, current_version):
    """
    Retourne un dictionnaire :
      status : 'available' | 'uptodate' | 'error'
      latest, url, notes : informations du fichier latest.txt
      message : texte d'erreur (dans la langue de l'application)
    """
    try:
        info = parse_latest(fetch_text(source))
        latest = info.get("version", "")
        if not latest:
            return {"status": "error", "message": tr("upd.no_version_line")}
        result = {
            "latest": latest,
            "url": info.get("url", ""),
            "notes": info.get("notes", ""),
        }
        if parse_version(latest) > parse_version(current_version):
            result["status"] = "available"
        else:
            result["status"] = "uptodate"
        return result
    except Exception as e:
        return {"status": "error", "message": str(e)}
