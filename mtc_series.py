"""Vérifications propres à la série de l'automate (1.14.0) : MTC80, MTC86 ou MTC90, d'après le dossier du programme.

Sources : « How to write PL/MTC programs » (SKF / LMT), formation MTC de Saint-Cyr (tableau des limites MTC80 / MTC86),
manuel utilisateur MTC90 (entrées / sorties). But : prévenir, quand on modifie un programme existant, d'une écriture
que l'automate n'accepte pas ou d'un dépassement de ses capacités.

check_series(texts, series) -> problèmes au format de mtc_checker (dict sev, tab, line, col, length, key, args).
"""
import os
import re

from mtc_checker import _problem, parse_statements, LINE_SPLIT

PROGRAM_TAB, DECL_TAB = 2, 1

# Limites (avertissements) : formation MTC, « MTC System Specification ». Pour MTC86 / MTC90, certains maxima ont été
# relevés par les versions récentes de l'exécuteur (registres R0-R999, temporisations DT0-DT255) : on ne garde que ce
# qui est sûr.
LIMITS = {
    "80": {"decl": 750, "seqs": 30, "steps": 800, "sa": 100, "r": 256,
           "e": 256, "l": 256, "d": 256, "bi": 256, "bo": 256, "boards": 20},
    "86": {"decl": 1500, "seqs": 100, "steps": 1500, "sa": 100, "e": 512,
           "l": 768, "bi": 256, "bo": 256, "boards": 20},
}
LIMITS["90"] = dict(LIMITS["86"])

# MTC90 : jusqu'à 24 E/S par carte (index 0-23) : carte de base (entrées carte 1, sorties carte 0) et carte SIO
# (entrées carte 7, sorties carte 6). Le manuel annonce 16 sorties SIO, mais des machines en déclarent 24 (MTC515).
MTC90_IO = {("1", "BI"): 23, ("0", "BO"): 23, ("7", "BI"): 23, ("6", "BO"): 23}

RE_STEP = re.compile(r'(?<![A-Za-z0-9_$])(\d+)[Tt](\d+)(?![A-Za-z0-9_$])')
RE_ADDR = re.compile(r'^(\d+)/([A-Za-z]+)/(\d+)')


def series_of(path):
    """« 80 », « 86 » ou « 90 » d'après un dossier du chemin (…\\V30_root\\mtc86\\appli\\…), sinon None."""
    parts = re.split(r"[\\/]", os.path.abspath(path or "").upper())[:-1]
    for s in ("80", "86", "90"):
        if "MTC" + s in parts:
            return s
    return None


def _declarations(text, tab=DECL_TAB):
    """[(ligne, nom complet, adresse, onglet)] des déclarations (lignes qui ne sont ni vides ni commentaires).
    Certains fichiers ont leurs déclarations dans l'onglet Historique (comme pour la vérification générale)."""
    out = []
    for n, line in enumerate(LINE_SPLIT.split(text)):
        if not line.strip() or line[0] in " \t./":
            continue
        parts = line.split("\t")
        name = parts[0].strip()
        addr = next((p.strip() for p in parts[1:] if p.strip()), "")
        if not RE_ADDR.match(addr):
            addr = ""
        if name:
            out.append((n, name, addr, tab))
    return out


def _names(full):
    """« DT1/LT1 » -> ["DT1", "LT1"] ; « L100/AUTO » -> ["L100", "AUTO"]."""
    return [p for p in full.upper().split("/") if p]


def check_series(texts, series):
    if series not in LIMITS:
        return []
    probs = []
    prog_lines = LINE_SPLIT.split(texts[2]) if len(texts) > 2 else []
    decls = (_declarations(texts[1]) if len(texts) > 1 else []) + _declarations(texts[0], 0)
    stmts = parse_statements(prog_lines)
    if series == "80":
        probs += _mtc80_syntax(decls, stmts, prog_lines)
    probs += _limits(series, decls, stmts)
    if series == "90":
        probs += _mtc90_io(decls)
    return probs


# ----------------------------------------------------------------------------------------------- MTC80 : écritures
def _mtc80_syntax(decls, stmts, prog_lines):
    probs = []

    def add(line, col, length, key, **args):
        probs.append(_problem("error", PROGRAM_TAB, line, col, length, key, **args))

    for st in stmts:
        for line, text in st["segments"]:
            src = prog_lines[line] if line < len(prog_lines) else text
            shift = max(src.find(text), 0)
            cond = text
            for m in re.finditer(r'\\\s*\d+[Tt]\d+', cond):
                add(line, shift + m.start(), m.end() - m.start(), "chk80.not_step", text=m.group(0).replace(" ", ""))
            for m in re.finditer(r'\\\s*[(\[]', cond):
                add(line, shift + m.start(), m.end() - m.start(), "chk80.not_paren")
            for m in re.finditer(r'<>|<=|>=|=<|=>|[<>=]', cond):
                add(line, shift + m.start(), m.end() - m.start(), "chk80.compare", op=m.group(0))
                break
            for m in re.finditer(r'(?<![A-Za-z0-9_$])\d+\.\d+', cond):
                add(line, shift + m.start(), m.end() - m.start(), "chk80.decimal", value=m.group(0))
        for line, field, off in st["actions"]:
            f = field.rstrip()
            m = re.match(r'^\s*CALL[IA]_', f, re.I)
            if m:
                add(line, off, len(f), "chk80.call")
                continue
            if "=" in f:
                rhs_at = f.index("=") + 1
                for m in re.finditer(r'[*/]', f[rhs_at:]):
                    add(line, off + rhs_at + m.start(), 1, "chk80.muldiv", op=m.group(0))
                    break
                for m in re.finditer(r'(?<![A-Za-z0-9_$])\d+\.\d+', f[rhs_at:]):
                    add(line, off + rhs_at + m.start(), len(m.group(0)), "chk80.decimal", value=m.group(0))
    for n, full, _addr, tab in decls:
        parts = _names(full)
        if len(parts) == 2 and re.fullmatch(r'L\d+', parts[0]) and not re.fullmatch(r'L[A-Z]?\d+', parts[1]):
            probs.append(_problem("error", tab, n, 0, len(full), "chk80.literal", name=full))
    return probs


# --------------------------------------------------------------------------------------------------- limites
# Non retenus, faute de savoir compter comme le compilateur : références de variables / d'étapes, termes par
# condition (des programmes MTC86 compilés en ont 35, une parenthèse comptant comme plusieurs équations).
_WHAT = {"decl": "lim.decl", "seqs": "lim.seqs", "steps": "lim.steps", "sa": "lim.sa", "r": "lim.r", "e": "lim.e", "l": "lim.l", "d": "lim.d",
         "bi": "lim.bi", "bo": "lim.bo", "boards": "lim.boards"}


def counts(decls, stmts):
    """Comptes utilisés pour les limites (exposé pour les tests)."""
    c = dict.fromkeys(_WHAT, 0)
    boards = set()
    for _n, full, addr, _tab in decls:
        parts = _names(full)
        first = parts[0]
        c["decl"] += 1
        if re.fullmatch(r'SA\d+(:\d+)?', first):
            c["sa"] += 1
            if not addr:
                c["l"] += 1                    # SA sans carte : flag logique attribué par le compilateur
        elif re.fullmatch(r'R\d+', first):
            c["r"] += 1
        elif re.fullmatch(r'E\d+', first):
            c["e"] += 1
        elif re.fullmatch(r'L\d+', first):
            c["l"] += 1
        elif re.fullmatch(r'EN[A-Z]?\d+', first):
            c["l"] += 1
        elif first.startswith("D") and not re.fullmatch(r'\d+T', first):
            c["d"] += 1
        for p in parts[1:]:
            if re.fullmatch(r'L[A-Z]{1,2}\d+', p):
                c["l"] += 1                    # flag associé : LT, LR, LP, LV, LB, LQ
        m = RE_ADDR.match(addr)
        if m:
            kind = m.group(2).upper()
            if kind in ("BI", "MI"):
                c["bi"] += 1
            elif kind in ("BO", "MO"):
                c["bo"] += 1
            boards.add((m.group(1), kind))
    c["boards"] = len(boards)
    steps, seqs = set(), set()
    for st in stmts:
        cond = " ".join(t for _l, t in st["segments"])
        for m in RE_STEP.finditer(cond):
            steps.add((int(m.group(1)), int(m.group(2))))
        for _l, field, _o in st["actions"]:
            m = re.fullmatch(r'\s*(\d+)[Tt](\d+)\s*', field)
            if m:
                steps.add((int(m.group(1)), int(m.group(2))))
    seqs = {k for k, _j in steps}
    c["steps"] = len(steps)
    c["seqs"] = len(seqs)
    return c


def _limits(series, decls, stmts):
    lim = LIMITS[series]
    probs = []
    c = counts(decls, stmts)
    name = "MTC" + series
    for key, wkey in _WHAT.items():
        if key in lim and c[key] > lim[key]:
            from translations import tr
            probs.append(_problem("warning", 0, 0, 0, 0, "chk.limit", what=tr(wkey), n=c[key], max=lim[key],
                                  model=name))
    # étapes au-delà de 99
    for st in stmts:
        for line, text in st["segments"]:
            for m in RE_STEP.finditer(text):
                if int(m.group(2)) > 99:
                    probs.append(_problem("error", PROGRAM_TAB, line, 0, 0, "chk.step_99", step=m.group(0)))
        for line, field, off in st["actions"]:
            m = re.fullmatch(r'\s*(\d+[Tt](\d+))\s*', field)
            if m and int(m.group(2)) > 99:
                probs.append(_problem("error", PROGRAM_TAB, line, off, len(field.strip()), "chk.step_99",
                                      step=m.group(1)))
    return probs


# ------------------------------------------------------------------------------------------- MTC90 : E/S
def _mtc90_io(decls):
    probs = []
    for n, full, addr, tab in decls:
        m = RE_ADDR.match(addr)
        if not m:
            continue
        board, kind, idx = m.group(1), m.group(2).upper(), int(m.group(3))
        if kind not in ("BI", "BO"):
            continue
        top = MTC90_IO.get((board, kind))
        if top is None:
            probs.append(_problem("error", tab, n, 0, len(full), "chk90.board", name=full, addr=addr))
        elif idx > top:
            probs.append(_problem("error", tab, n, 0, len(full), "chk90.index", name=full, addr=addr,
                                  max=top))
    return probs


def wiring(series, addr):
    """Où se raccorde une entrée / sortie (table des mnémoniques) : bornier et borne du MTC90 (manuel MTC90 §2.5-2.6),
    carte et index pour MTC80 / MTC86, avec la zone de 8 entrées réglée en « switch » ou NAMUR. Texte vide sinon."""
    from translations import tr
    m = RE_ADDR.match(addr or "")
    if not m or series not in ("80", "86", "90"):
        return ""
    board, kind, idx = m.group(1), m.group(2).upper(), int(m.group(3))
    if kind not in ("BI", "BO"):
        return ""
    if series == "90":
        grp, pin = idx // 8, idx % 8 + 2
        if (board, kind) == ("1", "BI") and idx <= 23:
            return tr("wire.x", x=f"X{1 + grp}", pin=pin)
        if (board, kind) == ("0", "BO") and idx <= 23:
            return tr("wire.x", x=f"X{5 + grp}", pin=pin)
        if (board, kind) in (("7", "BI"), ("6", "BO")) and idx <= MTC90_IO[(board, kind)]:
            return tr("wire.sio_in" if kind == "BI" else "wire.sio_out", grp=grp + 1, pin=pin)
        return ""
    if kind == "BI":
        zone = "0–7" if idx <= 7 else "8–15" if idx <= 15 else "16–31"
        return tr("wire.bi", board=board, idx=idx, zone=zone)
    return tr("wire.bo", board=board, idx=idx)
