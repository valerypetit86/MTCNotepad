"""Correspondance de lignes entre deux versions d'un texte (logique pure, sans Qt) et blocs de différences."""
import difflib
import re

LINE_SPLIT = re.compile(r'\r\n|\r|\n')


def split_lines(text):
    return LINE_SPLIT.split(text)


def _opcodes(a, b):
    """Opcodes difflib sur deux listes de lignes ; les lignes identiques en tête et en queue sont écartées avant
    le calcul (évite un calcul quadratique sur les gros fichiers)."""
    n = min(len(a), len(b))
    pre = 0
    while pre < n and a[pre] == b[pre]:
        pre += 1
    suf = 0
    while suf < n - pre and a[len(a) - 1 - suf] == b[len(b) - 1 - suf]:
        suf += 1
    ops = []
    if pre:
        ops.append(("equal", 0, pre, 0, pre))
    matcher = difflib.SequenceMatcher(None, a[pre:len(a) - suf], b[pre:len(b) - suf], autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        ops.append((tag, i1 + pre, i2 + pre, j1 + pre, j2 + pre))
    if suf:
        ops.append(("equal", len(a) - suf, len(a), len(b) - suf, len(b)))
    return ops


def build_line_map(old_text, new_text):
    """(old_to_new, new_to_old) : pour chaque ligne d'une version, l'indice de la ligne correspondante dans l'autre.
    Lignes identiques : correspondance exacte ; bloc modifié : correspondance proportionnelle ; ligne sans
    équivalent (ajoutée / supprimée) : la ligne la plus proche."""
    a, b = split_lines(old_text), split_lines(new_text)
    old_to_new, new_to_old = [0] * len(a), [0] * len(b)
    for tag, i1, i2, j1, j2 in _opcodes(a, b):
        for k in range(i1, i2):
            old_to_new[k] = min(len(b) - 1, j1 + min(k - i1, max(0, j2 - j1 - 1))) if j2 > j1 else min(len(b) - 1, j1)
        for k in range(j1, j2):
            new_to_old[k] = min(len(a) - 1, i1 + min(k - j1, max(0, i2 - i1 - 1))) if i2 > i1 else min(len(a) - 1, i1)
    return old_to_new, new_to_old


RE_SEQ_LINE = re.compile(r'^\s*(\d+)[Tt]\d+')


def diff_blocks(old_text, new_text):
    """Blocs de différences : [{kind, old_start, old, new_start, new, seq}] (numéros de ligne à partir de 1 ;
    `seq` : numéro de la séquence dont fait partie la zone modifiée, ou None)."""
    a, b = split_lines(old_text), split_lines(new_text)
    blocks = []
    for tag, i1, i2, j1, j2 in _opcodes(a, b):
        if tag == "equal":
            continue
        seq = None
        for k in range(min(j2, len(b)) - 1 if j2 > j1 else min(j1, len(b)) - 1, -1, -1):
            m = RE_SEQ_LINE.match(b[k])
            if m:
                seq = int(m.group(1))
                break
        if seq is None:
            for k in range(min(i2, len(a)) - 1 if i2 > i1 else min(i1, len(a)) - 1, -1, -1):
                m = RE_SEQ_LINE.match(a[k])
                if m:
                    seq = int(m.group(1))
                    break
        blocks.append({"kind": tag, "old_start": i1 + 1, "old": a[i1:i2], "new_start": j1 + 1, "new": b[j1:j2],
                       "seq": seq})
    return blocks


def alignment_pads(old_text, new_text):
    """Lignes de remplissage pour aligner les deux volets : ({ligne de l'original : nombre de lignes vides à ajouter
    SOUS elle}, {idem pour le code en cours}). Un bloc qui compte moins de lignes d'un côté est complété de l'autre."""
    a, b = split_lines(old_text), split_lines(new_text)
    pads_old, pads_new = {}, {}
    for tag, i1, i2, j1, j2 in _opcodes(a, b):
        n, m = i2 - i1, j2 - j1
        if n > m:
            anchor = max(0, j2 - 1 if m else j1 - 1)     # pas d'annotation au-dessus de la 1re ligne : sous celle-ci
            pads_new[anchor] = pads_new.get(anchor, 0) + n - m
        elif m > n:
            anchor = max(0, i2 - 1 if n else i1 - 1)
            pads_old[anchor] = pads_old.get(anchor, 0) + m - n
    return pads_old, pads_new


def unchanged_ranges(old_text, new_text, context=2):
    """Zones identiques à masquer pour n'afficher que les modifications (avec `context` lignes autour) :
    [(début original, fin original, début courant, fin courant)] (indices à partir de 0, fin incluse)."""
    a, b = split_lines(old_text), split_lines(new_text)
    ops = _opcodes(a, b)
    if all(op[0] == "equal" for op in ops):
        return []
    out = []
    for k, (tag, i1, i2, j1, j2) in enumerate(ops):
        if tag != "equal":
            continue
        lo = 0 if k == 0 else context
        hi = 0 if k == len(ops) - 1 else context
        if i2 - i1 - lo - hi > 0:
            out.append((i1 + lo, i2 - hi - 1, j1 + lo, j2 - hi - 1))
    return out


def change_blocks(old_text, new_text):
    """[(début original, fin original, début courant, fin courant)] des blocs modifiés (fin exclue, indices de 0)."""
    a, b = split_lines(old_text), split_lines(new_text)
    return [(i1, i2, j1, j2) for tag, i1, i2, j1, j2 in _opcodes(a, b) if tag != "equal"]


def equation_blocks(old_text, new_text):
    """Comme diff_blocks, mais chaque bloc couvre les équations complètes touchées par la modification (conditions
    et actions), des deux côtés ; les blocs qui se chevauchent sont fusionnés. Chaque bloc :
    {old_start, old, old_changed: [bool], new_start, new, new_changed: [bool], seq} (numéros à partir de 1)."""
    from mtc_tools import equations
    a, b = split_lines(old_text), split_lines(new_text)
    eq_a, eq_b = equations(a), equations(b)

    def widen(eqs, lo, hi, n_lines):
        s, e = lo, hi
        probe = list(range(lo, hi)) if hi > lo else []
        if hi == lo:                       # lignes supprimées : équation qui entoure le point d'insertion
            if lo - 1 in eqs and lo in eqs and eqs[lo - 1] is eqs[lo]:
                probe = [lo]
        for n in probe:
            eq = eqs.get(n)
            if eq is not None:
                s, e = min(s, eq["first"]), max(e, eq["last"] + 1)
        return max(0, s), min(n_lines, e)

    raw = []
    for tag, i1, i2, j1, j2 in _opcodes(a, b):
        if tag == "equal":
            continue
        oi1, oi2 = widen(eq_a, i1, i2, len(a))
        nj1, nj2 = widen(eq_b, j1, j2, len(b))
        raw.append([oi1, oi2, nj1, nj2, set(range(i1, i2)), set(range(j1, j2))])
    merged = []
    for blk in raw:
        if merged and (blk[0] <= merged[-1][1] or blk[2] <= merged[-1][3]):
            m = merged[-1]
            m[0], m[1] = min(m[0], blk[0]), max(m[1], blk[1])
            m[2], m[3] = min(m[2], blk[2]), max(m[3], blk[3])
            m[4] |= blk[4]
            m[5] |= blk[5]
        else:
            merged.append(blk)
    out = []
    for oi1, oi2, nj1, nj2, ch_a, ch_b in merged:
        seq = None
        for lines, lo, hi in ((b, nj1, nj2), (a, oi1, oi2)):
            for k in range(min(max(hi, lo + 1), len(lines)) - 1, -1, -1):
                m = RE_SEQ_LINE.match(lines[k])
                if m:
                    seq = int(m.group(1))
                    break
            if seq is not None:
                break
        out.append({"old_start": oi1 + 1, "old": a[oi1:oi2], "old_changed": [k in ch_a for k in range(oi1, oi2)],
                    "new_start": nj1 + 1, "new": b[nj1:nj2], "new_changed": [k in ch_b for k in range(nj1, nj2)],
                    "seq": seq})
    return out
