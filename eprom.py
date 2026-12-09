"""EPROM à programmer pour un MTC série 80 ou 86 (barre d'état) : logique pure, sans Qt.

L'adresse de début est celle du .HEX (adresse la plus basse des données), à saisir dans le programmateur.
Le type d'EPROM se déduit de cette adresse (règle du service) :
  série 80, début 8000H   -> 2 × 27C512 (n° 1 et n° 2)
  série 86, début 80000H  -> 2 × 27C010 (paire et impaire)
  série 86, début C0000H  -> 2 × 27C512 (paire et impaire)
Le remplissage compare les octets écrits à la capacité des deux EPROM ; le code « ne tient pas » si une donnée est
au-delà de la fin des EPROM (début + capacité).
Les MTC90 se programment par câble (Outils > Injecter dans le MTC90) : pas d'EPROM.
"""
import os
import re

KB = 1024
EPROM_SIZE = {"27C512": 64 * KB, "27C010": 128 * KB}

# (série, adresse de début) -> type d'EPROM ; deux EPROM dans tous les cas
RULES = {
    ("80", 0x8000): "27C512",
    ("86", 0x80000): "27C010",
    ("86", 0xC0000): "27C512",
}
NAMES = {"80": ("n° 1", "n° 2"), "86": ("paire", "impaire")}


def series_of(path):
    """« 80 » ou « 86 » d'après un dossier du chemin (…\\V30_root\\mtc86\\appli\\…), sinon None."""
    parts = re.split(r"[\\/]", os.path.abspath(path or "").upper())[:-1]
    for s in ("80", "86"):
        if "MTC" + s in parts:
            return s
    return None


def hex_range(path):
    """(première adresse, dernière adresse, octets écrits) des données d'un fichier Intel HEX, ou None.
    Gère les enregistrements d'adresse étendue (02 : segment, 04 : linéaire)."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    base, lo, hi, count = 0, None, None, 0
    for line in raw.splitlines():
        s = line.strip()
        if not s.startswith(b":"):
            continue
        try:
            d = bytes.fromhex(s[1:].decode("ascii"))
        except (ValueError, UnicodeDecodeError):
            continue
        if len(d) < 5 or len(d) != d[0] + 5:
            continue
        n, addr, rtype = d[0], (d[1] << 8) | d[2], d[3]
        if rtype == 2 and n == 2:
            base = ((d[4] << 8) | d[5]) << 4
        elif rtype == 4 and n == 2:
            base = ((d[4] << 8) | d[5]) << 16
        elif rtype == 0 and n:
            a = base + addr
            count += n
            lo = a if lo is None else min(lo, a)
            hi = a + n - 1 if hi is None else max(hi, a + n - 1)
    return (lo, hi, count) if lo is not None else None


def eprom_info(mtc_path, hex_path, series=None):
    """{series, start, end, used, type, count, names, capacity, pct} ; type None si l'adresse de début n'est pas
    dans la règle ; None si le .HEX est absent ou vide, ou si le programme n'est pas d'un MTC série 80 ou 86.
    series : série choisie dans la fenêtre Compiler (sinon déduite du dossier du programme)."""
    series = series if series in ("80", "86") else (None if series else series_of(mtc_path))
    if series is None or not hex_path:
        return None
    rng = hex_range(hex_path)
    if rng is None:
        return None
    start, end, used = rng
    etype = RULES.get((series, start))
    capacity = 2 * EPROM_SIZE[etype] if etype else None
    return {"series": series, "start": start, "end": end, "used": used, "type": etype, "count": 2,
            "names": NAMES[series], "capacity": capacity,
            "pct": round(100.0 * used / capacity) if capacity else None,
            "fits": (end - start + 1 <= capacity) if capacity else None}


def fmt_addr(a):
    """Adresse à la façon du programmateur : 80000H, C0000H, 8000H."""
    return f"{a:X}H"


def hex_bytes(path):
    """{adresse: octet} des données d'un fichier Intel HEX (enregistrements 00, adresses étendues 02 / 04), ou None."""
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return None
    base, out = 0, {}
    for line in raw.splitlines():
        s = line.strip()
        if not s.startswith(b":"):
            continue
        try:
            d = bytes.fromhex(s[1:].decode("ascii"))
        except (ValueError, UnicodeDecodeError):
            continue
        if len(d) < 5 or len(d) != d[0] + 5:
            continue
        n, addr, rtype = d[0], (d[1] << 8) | d[2], d[3]
        if rtype == 2 and n == 2:
            base = ((d[4] << 8) | d[5]) << 4
        elif rtype == 4 and n == 2:
            base = ((d[4] << 8) | d[5]) << 16
        elif rtype == 0:
            for i in range(n):
                out[base + addr + i] = d[4 + i]
    return out


def hex_conflicts(hex_path):
    """Autres .HEX du même dossier dont des octets tombent aux mêmes adresses avec un contenu différent : le programme
    MTC a grossi jusqu'à empiéter sur les routines (GEM…) ou l'inverse. [(nom, première adresse, nombre d'octets)].
    Un .HEX regroupé qui contient les mêmes octets qu'un autre (MTC492 = 524740 + IDJOB86) n'est pas un conflit."""
    rng = hex_range(hex_path)
    if rng is None:
        return []
    lo, hi, _n = rng
    folder = os.path.dirname(os.path.abspath(hex_path))
    out, mine = [], None
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    for name in names:
        other = os.path.join(folder, name)
        if not name.upper().endswith(".HEX") or os.path.normcase(other) == os.path.normcase(os.path.abspath(hex_path)):
            continue
        r2 = hex_range(other)
        if r2 is None or r2[1] < lo or r2[0] > hi or r2[0] <= lo:
            continue                  # sans recouvrement, ou autre image complète au même début (variante, ancien .HEX)
        if mine is None:
            mine = hex_bytes(hex_path) or {}
        theirs = hex_bytes(other) or {}
        diff = [a for a, b in theirs.items() if a in mine and mine[a] != b]
        if diff:
            out.append((name, min(diff), len(diff)))
    return out
