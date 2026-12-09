"""Rechercher / remplacer : fonctions pures (sans Qt), testables."""
import re

_EOL = re.compile(r"\r\n|\r|\n")


def build_regex(query, case_sensitive=False, whole=True):
    """Expression de recherche. « Variable entière » : SMA1 ne trouve pas SMA11, SA1 ne trouve pas SA1:0."""
    pattern = re.escape(query)
    if whole:
        pattern = r"(?<![A-Za-z0-9_$])" + pattern + r"(?![A-Za-z0-9_$])(?!:\d)"
    return re.compile(pattern, 0 if case_sensitive else re.IGNORECASE)


def line_starts(text):
    """Décalage du début de chaque ligne (même découpage que Scintilla)."""
    starts = [0]
    for m in _EOL.finditer(text):
        starts.append(m.end())
    return starts


def offset_to_line_index(starts, offset):
    """(ligne, colonne) d'un décalage dans le texte."""
    lo, hi = 0, len(starts) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if starts[mid] <= offset:
            lo = mid
        else:
            hi = mid - 1
    return lo, offset - starts[lo]


def line_index_to_offset(starts, line, index):
    return starts[min(max(line, 0), len(starts) - 1)] + index


def is_comment_at(text, starts, offset):
    """True si le décalage est sur une ligne de commentaire (« / » en première position non blanche)."""
    line, _ = offset_to_line_index(starts, offset)
    end = starts[line + 1] if line + 1 < len(starts) else len(text)
    return text[starts[line]:end].lstrip().startswith("/")


def find_matches(text, regex, code_only=False):
    """[(début, fin)] de toutes les occurrences (hors lignes de commentaire si code_only)."""
    starts = line_starts(text) if code_only else None
    out = []
    for m in regex.finditer(text):
        if m.end() == m.start():
            continue
        if code_only and is_comment_at(text, starts, m.start()):
            continue
        out.append((m.start(), m.end()))
    return out


def find_next(text, regex, from_offset, code_only=False, wrap=True):
    """Première occurrence à partir de `from_offset` (puis depuis le début si wrap), ou None."""
    matches = find_matches(text, regex, code_only)
    for start, end in matches:
        if start >= from_offset:
            return start, end
    return matches[0] if (wrap and matches) else None


def replace_all(text, regex, replacement, code_only=False):
    """(nouveau texte, nombre de remplacements) ; le remplacement est littéral (pas de \\1)."""
    matches = find_matches(text, regex, code_only)
    if not matches:
        return text, 0
    out, pos = [], 0
    for start, end in matches:
        out.append(text[pos:start])
        out.append(replacement)
        pos = end
    out.append(text[pos:])
    return "".join(out), len(matches)
