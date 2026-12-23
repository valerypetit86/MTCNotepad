"""
Outils d'analyse du programme (sans interface) : table des mnémoniques, références croisées
et plan du programme.  Les textes sont ceux des onglets [Historique, Déclarations, Programme].
"""
import csv
import io
import re


from mtc_checker import (exclusion_matcher, BUILTIN_NAMES, LINE_SPLIT, RE_VAR, RE_USER_DECL, RE_SYSTEM_FLAG, _problem,
                         parse_declaration, parse_statements)

PROGRAM_TAB = 2
RE_ACTION_TARGET = re.compile(r'\\?')
RE_BANNER = re.compile(r'^/\s*([*=#-]{3,})\s*(.*?)\s*(?:[*=#-]{3,})?\s*$')


# ----------------------------------------------------------------------
# Table des mnémoniques
# ----------------------------------------------------------------------
def natural_key(text):
    """Tri naturel : les nombres sont comparés par valeur (DT3/LT3 avant DT25/LT25, R9 avant R10)."""
    return re.sub(r'\d+', lambda m: m.group(0).lstrip("0").rjust(10, "0"), str(text or "").upper())


def address_key(addr, name=""):
    """Clé de tri : 32/BI/09 -> (0, 32, 'BI', 9) ; sans adresse : à la fin, par nom (tri naturel)."""
    m = re.match(r'^(\d+)/([A-Za-z]+)/(\d+)', addr or "")
    if m:
        return (0, int(m.group(1)), m.group(2).upper(), int(m.group(3)), natural_key(name))
    if addr:
        return (1, 0, natural_key(addr), 0, natural_key(name))
    return (2, 0, "", 0, natural_key(name))


def _implicit_type(name):
    m = re.match(r'^(\d+T|[A-Za-z]+)', name)
    return m.group(1).upper().lstrip("0123456789") or "T" if m else ""


def declaration_texts(texts):
    """Onglets contenant les déclarations : Déclarations, sinon Historique (fichier sans repère)."""
    if len(texts) > 1 and texts[1].strip():
        return [(1, texts[1])]
    return [(0, texts[0])] if texts else []


def io_cards(texts):
    """Entrées/sorties par carte : [{module, kind, rows:[{bit, addr, name, comment, free}]}], triées par carte.
    Les bits non déclarés situés entre deux bits déclarés sont signalés libres."""
    rows = [r for r in variable_table(texts, with_free=True) if RE_IO_ADDR.match(r["addr"])]
    cards = {}
    for r in rows:
        m = RE_IO_ADDR.match(r["addr"])
        key = (int(m.group(1)), m.group(2).upper())
        cards.setdefault(key, []).append({"bit": int(m.group(3)), "addr": r["addr"], "name": r["name"],
                                          "comment": r["comment"], "free": bool(r.get("free"))})
    out = []
    for (module, kind), items in sorted(cards.items()):
        items.sort(key=lambda x: (x["bit"], x["name"]))
        out.append({"module": module, "kind": kind, "rows": items})
    return out


def machine_sheets(texts, labels, info, problems=None):
    """Feuilles du dossier machine. `labels` : dict de libellés traduits ; `info` : (automate, révision, date) ;
    `problems` : [[gravité, onglet, ligne, message]] pour la feuille des anomalies (absente si None)."""
    plc, rev, today = info
    hdr = "&L" + plc.replace("&", "&&") + "&R" + today
    sheets = [{"name": labels["sheet_info"], "headers": [labels["col_item"], labels["col_value"]],
               "rows": [[labels["plc"], plc], [labels["rev"], rev], [labels["date"], today]],
               "widths": (28, 40), "center": ()}]
    io_rows = []
    for card in io_cards(texts):
        for r in card["rows"]:
            io_rows.append([f'{card["module"]}/{card["kind"]}', r["addr"], r["name"],
                            labels["free"] if r["free"] else r["comment"],
                            labels["yes"] if r["free"] else ""])
    sheets.append({"name": labels["sheet_io"],
                   "headers": [labels["col_card"], labels["col_addr"], labels["col_var"], labels["col_comment"],
                               labels["col_free"]],
                   "rows": io_rows, "widths": (12, 14, 16, 60, 8), "center": (0, 1, 4),
                   "header_text": hdr + "&C" + labels["sheet_io"].replace("&", "&&"), "footer_text": "&C&P / &N"})
    counts = Usage(texts).counts() if len(texts) > PROGRAM_TAB else {}
    mn = []
    for r in variable_table(texts):
        rd, wr = counts.get(r["name"].upper(), (0, 0))
        mn.append([r["addr"], r["name"], r["type"], r["restr"], r["comment"], rd, wr])
    sheets.append({"name": labels["sheet_mnemo"],
                   "headers": [labels["col_addr"], labels["col_var"], labels["col_type"], labels["col_restr"],
                               labels["col_comment"], labels["col_read"], labels["col_write"]],
                   "rows": mn, "widths": (14, 16, 8, 14, 60, 8, 8), "center": (0, 1, 2, 5, 6),
                   "header_text": hdr + "&C" + labels["sheet_mnemo"].replace("&", "&&"), "footer_text": "&C&P / &N"})
    rd = [[r["name"], r["comment"]] for r in reading_list(texts)]
    sheets.append({"name": labels["sheet_read"], "headers": [labels["col_var"], labels["col_comment"]],
                   "rows": rd, "widths": (14, 70), "center": (0,),
                   "header_text": hdr + "&C" + labels["sheet_read"].replace("&", "&&"), "footer_text": "&C&P / &N"})
    if problems is not None:
        sheets.append({"name": labels["sheet_anom"],
                       "headers": [labels["col_sev"], labels["col_tab"], labels["col_line"], labels["col_msg"]],
                       "rows": [list(p) for p in problems] or [["", "", "", labels["no_anom"]]],
                       "widths": (14, 16, 8, 90), "center": (0, 2),
                       "header_text": hdr + "&C" + labels["sheet_anom"].replace("&", "&&"), "footer_text": "&C&P / &N"})
    return sheets


RE_IO_ADDR = re.compile(r'^(\d+)/(BI|BO)/(\d+)$', re.IGNORECASE)


def card_last_bit(module, kind, top, series=None):
    """Dernier bit d'une carte d'E/S : MTC80/86, toujours 32 E/S -> /31 ; MTC90, cartes connues (24 E/S) -> /23 ;
    sinon (série inconnue) fin du groupe de 8 entamé par le dernier bit déclaré (/11 -> /15, /05 -> /07)."""
    if series in ("80", "86"):
        return max(31, top)
    if series == "90":
        from mtc_series import MTC90_IO
        last = MTC90_IO.get((str(module), kind))
        if last is not None:
            return max(last, top)
    return top // 8 * 8 + 7


def free_addresses(rows, full_card=False, series=None):
    """Adresses BI / BO non déclarées situées entre deux bits déclarés d'un même module :
    [{name:'', addr, type, free:True, ...}]. Ex. 32/BI/05 et 32/BI/08 déclarés -> 32/BI/06 et 32/BI/07.
    `full_card` (table des mnémoniques) : de /00 à la fin de la carte (card_last_bit)."""
    groups = {}
    for r in rows:
        m = RE_IO_ADDR.match(r["addr"])
        if m:
            g = groups.setdefault((int(m.group(1)), m.group(2).upper()), {"bits": set(), "width": 0})
            g["bits"].add(int(m.group(3)))
            g["width"] = max(g["width"], len(m.group(3)))
    free = []
    for (module, kind), g in groups.items():
        if full_card:
            first, last, width = 0, card_last_bit(module, kind, max(g["bits"]), series), max(g["width"], 2)
        else:
            first, last, width = min(g["bits"]), max(g["bits"]), g["width"]
        for bit in range(first, last + 1):
            if bit not in g["bits"]:
                free.append({"name": "", "names": [], "addr": f"{module}/{kind}/{bit:0{width}d}",
                             "type": kind, "restr": "", "comment": "", "tab": None, "line": None, "free": True})
    return free


def variable_table(texts, with_free=False, full_card=False, series=None):
    """Toutes les variables déclarées, triées par adresse :
    [{name, names, addr, type, restr, comment, tab, line}] (+ adresses libres BI / BO si with_free ;
    avec full_card, de /00 à la fin de chaque carte)."""
    rows = []
    for tab, text in declaration_texts(texts):
        for n, raw in enumerate(LINE_SPLIT.split(text)):
            d = None if raw[:5].upper() == "USER:" else parse_declaration(raw)
            if not d:
                continue
            for name in d["names"]:
                m = re.match(r'^\d+/([A-Za-z]+)/\d+', d["addr"])
                rows.append({"name": name, "names": d["names"], "addr": d["addr"],
                             "type": m.group(1).upper() if m else _implicit_type(name),
                             "restr": ",".join(d["restr"]), "comment": d["comment"],
                             "tab": tab, "line": n})
    if with_free:
        rows += free_addresses(rows, full_card, series)
    rows.sort(key=lambda r: address_key(r["addr"], r["name"]))
    return rows


def table_to_csv(rows, counts=None):
    out = io.StringIO()
    w = csv.writer(out, delimiter=";", lineterminator="\n")
    head = ["Adresse", "Nom", "Type", "Restricteurs", "Commentaire"]
    if counts is not None:
        head += ["Lue", "Écrite"]
    w.writerow(head)
    for r in rows:
        line = [r["addr"], r["name"], r["type"], r["restr"], "(libre)" if r.get("free") else r["comment"]]
        if counts is not None:
            c = ("", "") if r.get("free") else counts.get(r["name"].upper(), (0, 0))
            line += [c[0], c[1]]
        w.writerow(line)
    return out.getvalue()


def flow_problems(texts, exclusions=()):
    """Contrôles de cohérence « flux » (information seulement ; les flags E ne sont jamais signalés) :
    - flag L écrit mais jamais lu / lu mais jamais écrit ;
    - sortie BO ou flag L mis à 1 mais jamais remis à 0 ;
    (la temporisation chargée mais jamais testée est un avertissement permanent : voir logic_problems)."""
    patterns = {str(w).strip().upper() for w in exclusions if str(w).strip()} | set(BUILTIN_NAMES)

    match = exclusion_matcher(patterns)

    def excluded(name):
        return match(name.upper())

    rows = [r for r in variable_table(texts) if r["tab"] is not None]
    if len(texts) <= PROGRAM_TAB:
        return []
    usage = usage_for(texts)
    counts = usage.counts()
    sets, resets = set(), set()
    for st in parse_statements(usage.lines[PROGRAM_TAB]):
        for _line, field, _off in st["actions"]:
            f = field.strip()
            if not f or "=" in f or "(" in f:
                continue
            name = f.lstrip("\\").strip().upper()
            (resets if f.startswith("\\") else sets).add(name)

    out, seen = [], set()
    for r in rows:
        name = r["name"].upper()
        if name in seen or excluded(name) or RE_SYSTEM_FLAG.match(name):
            continue
        seen.add(name)
        rd, wr = counts.get(name, (0, 0))
        where = (r["tab"], r["line"], 0, len(name))
        if r["type"] == "L" and re.fullmatch(r"L\d+", name):
            if wr and not rd and name not in sets:
                # seulement remis à 0 (« \\L226 »), jamais mis à 1 ni lu : déclaré mais pas réellement utilisé
                out.append(_problem("info", *where, "chk.flag_only_reset", name=name))
            elif wr and not rd:
                out.append(_problem("info", *where, "chk.flag_never_read", name=name))
            elif rd and not wr:
                out.append(_problem("info", *where, "chk.flag_never_written", name=name))
            if name in sets and name not in resets:
                out.append(_problem("info", *where, "chk.flag_never_reset", name=name))
        elif r["type"] == "BO" and name in sets and name not in resets:
            out.append(_problem("info", *where, "chk.output_never_reset", name=name))
    return out


def _strip_parens(t):
    """« ((A & B)) » -> « A & B » (parenthèses englobant tout le texte seulement)."""
    t = t.strip()
    while t.startswith("(") and t.endswith(")"):
        depth = 0
        for i, ch in enumerate(t):
            depth += ch in "(["
            depth -= ch in ")]"
            if depth == 0 and i < len(t) - 1:
                return t
        t = t[1:-1].strip()
    return t


def _steps_required_together(cond):
    """Étapes d'une même séquence exigées en même temps (« 1T3 & 1T5 & SQ1 ») : [(1T3, 1T5)].
    Une séquence n'a qu'une étape active à la fois : une telle condition n'est jamais vraie."""
    from mtc_checker import _split_top
    out = []
    for alt in _split_top(_strip_parens(cond), "#"):
        seen = {}
        for term in _split_top(_strip_parens(alt), "&"):
            m = re.fullmatch(r"(\d+)T(\d+)", _strip_parens(term), re.I)
            if not m:
                continue
            k, n = int(m.group(1)), int(m.group(2))
            if k in seen and seen[k] != n:
                out.append((f"{k}T{seen[k]}", f"{k}T{n}"))
            seen.setdefault(k, n)
    return out


def logic_problems(texts, exclusions=(), gem_names=()):
    """Contrôles de logique, toujours actifs (avertissements) :
    - temporisation chargée (DTn=...) dont ni LTn ni DTn ne sont jamais lus ;
    - LTn testé alors que DTn n'est jamais chargé ;
    - condition qui exige deux étapes d'une même séquence en même temps (jamais vraie) ;
    - bloc qui active deux étapes d'une même séquence (seule la dernière reste active) ;
    - étape sans transition de sortie dans une séquence qu'aucun forçage ne relance (séquence bloquée)."""
    if len(texts) <= PROGRAM_TAB:
        return []
    patterns = {str(w).strip().upper() for w in exclusions if str(w).strip()} | set(BUILTIN_NAMES)
    gem = {str(n).upper() for n in gem_names}

    match = exclusion_matcher(patterns)

    def excluded(name):
        return name.upper() in gem or match(name.upper())
    usage = usage_for(texts)
    counts = usage.counts()
    lines = usage.lines[PROGRAM_TAB]
    out = []
    first_write, first_read = {}, {}
    for st in parse_statements(lines):
        segs = st["segments"]
        if not segs:
            continue
        line0 = segs[0][0]
        cond = " ".join(" ".join(t for _l, t in segs).split())
        for m in RE_VAR.finditer(cond):
            first_read.setdefault(m.group(0).upper(), line0)
        for a, b in _steps_required_together(cond):
            col = lines[line0].upper().find(b.upper())
            out.append(_problem("warning", PROGRAM_TAB, line0, max(col, 0), len(b) if col >= 0 else 1,
                                "chk.steps_together", a=a, b=b))
        seq_targets = {}
        for line, field, off in st["actions"]:
            f = field.strip()
            m = re.match(r"^([A-Za-z0-9_$]+)\s*=", f)
            if m:
                first_write.setdefault(m.group(1).upper(), (line, off, len(m.group(1))))
            m = re.fullmatch(r"(\d+)T(\d+)", f, re.I)
            if m:
                k = int(m.group(1))
                if k in seq_targets and seq_targets[k][0] != f.upper():
                    out.append(_problem("warning", PROGRAM_TAB, line, off, len(f), "chk.two_steps_block",
                                        a=seq_targets[k][0], b=f.upper()))
                seq_targets.setdefault(k, (f.upper(), line))
    for name, (rd, wr) in sorted(counts.items()):
        m = re.fullmatch(r"DT(\d+)", name)
        if m and name in first_write and not rd and not counts.get(f"LT{m.group(1)}", (0, 0))[0] \
                and not excluded(name) and not excluded(f"LT{m.group(1)}"):
            line, off, length = first_write[name]
            out.append(_problem("warning", PROGRAM_TAB, line, off, length, "chk.timer_not_tested",
                                name=name, flag=f"LT{m.group(1)}"))
        m = re.fullmatch(r"LT(\d+)", name)
        if m and rd and f"DT{m.group(1)}" not in first_write and not excluded(name) \
                and not excluded(f"DT{m.group(1)}") and name in first_read:
            line = first_read[name]
            col = lines[line].upper().find(name)
            out.append(_problem("warning", PROGRAM_TAB, line, max(col, 0), len(name), "chk.timer_never_loaded",
                                name=name, timer=f"DT{m.group(1)}"))
    try:
        decl = texts[1] if len(texts) > 1 else ""
        for seq, g in grafcets_for(texts[PROGRAM_TAB], [decl]).items():
            if g.forcings:
                continue                               # un forçage peut relancer la séquence
            for n in sorted(g.dead_ends()):
                inf = g.steps[n]
                if inf["activated"] and inf["line"] is not None:
                    name = f"{seq}T{n}"
                    col = lines[inf["line"]].upper().find(name.upper())
                    out.append(_problem("warning", PROGRAM_TAB, inf["line"], max(col, 0), len(name),
                                        "chk.step_blocked", name=name))
    except Exception:
        pass
    return out


# ----------------------------------------------------------------------
# Références croisées
# ----------------------------------------------------------------------
RE_CALL_START = re.compile(r'(CALL|USER:)', re.I)


# Calculs réutilisés par plusieurs contrôles d'une même vérification (1.17.5) : dernier résultat gardé, refait
# dès que le texte change.
_LAST = {}


def _last(kind, key, make):
    hit = _LAST.get(kind)
    if hit is not None and hit[0] == key:
        return hit[1]
    value = make()
    _LAST[kind] = (key, value)
    return value


def usage_for(texts):
    """Usage(texts), partagé entre les contrôles d'une même vérification (texte inchangé)."""
    return _last("usage", tuple(texts), lambda: Usage(texts))


def grafcets_for(programme, declarations=()):
    """extract_grafcets, partagé entre les contrôles et le plan d'une même vérification (texte inchangé).
    Le résultat est lu, jamais modifié, par ses utilisateurs (la fenêtre des grafcets garde le sien)."""
    from mtc_grafcet import extract_grafcets
    return _last("grafcets", (programme, tuple(declarations)), lambda: extract_grafcets(programme, declarations))


class Usage:
    """Type d'usage (déclaration, condition, action...) de chaque position du programme."""

    def __init__(self, texts):
        self.lines = [LINE_SPLIT.split(t) for t in texts]
        self.spans = {}                               # (tab, ligne) -> [(début, fin, 'cond'|'action')]
        if len(texts) > PROGRAM_TAB:
            for st in parse_statements(self.lines[PROGRAM_TAB]):
                for n, seg in st["segments"]:
                    self.spans.setdefault((PROGRAM_TAB, n), []).append((0, len(seg), "cond"))
                for n, field, off in st["actions"]:
                    self.spans.setdefault((PROGRAM_TAB, n), []).append((off, off + len(field.strip()), "action"))

    def kind_at(self, tab, line, col):
        """'decl' | 'read' | 'write' | 'expr' | 'comment' pour le caractère (tab, line, col)."""
        text = self.lines[tab][line]
        if text.lstrip().startswith("/"):
            return "comment"
        if tab != PROGRAM_TAB:
            d = parse_declaration(text)
            if d and col < len(text.split(None, 1)[0]):
                return "decl"
            return "comment"
        for start, end, what in self.spans.get((tab, line), ()):
            if start <= col < end:
                if what == "cond":
                    return "read"
                lead = RE_ACTION_TARGET.match(text, start).end()
                if col == lead and not RE_CALL_START.match(text[start:end]):
                    return "write"
                return "expr"
        return "comment"

    def counts(self):
        """{NOM: [nb lectures, nb écritures]} sur le programme (une expression compte en lecture).
        Calculé une fois par Usage ; chaque appel reçoit sa copie."""
        if getattr(self, "_counts", None) is None:
            self._counts = self._count()
        return {k: list(v) for k, v in self._counts.items()}

    def _count(self):
        out = {}
        for (tab, n), spans in self.spans.items():
            text = self.lines[tab][n]
            for start, end, what in spans:
                for m in RE_VAR.finditer(text, start, end):
                    word = m.group(0)
                    if not any(c.isalpha() for c in word):
                        continue
                    kind = self.kind_at(tab, n, m.start())
                    c = out.setdefault(word.upper(), [0, 0])
                    c[1 if kind == "write" else 0] += 1
        return out


def cross_references(texts, name, usage=None):
    """Occurrences entières de `name` : [{tab, line, col, length, kind, text}], dans l'ordre du fichier."""
    usage = usage or Usage(texts)
    regex = re.compile(r'(?<![A-Za-z0-9_$])' + re.escape(name) + r'(?![A-Za-z0-9_$])(?!:\d)', re.I)   # SA1 ≠ SA1:0
    out = []
    for tab, lines in enumerate(usage.lines):
        for n, text in enumerate(lines):
            for m in regex.finditer(text):
                out.append({"tab": tab, "line": n, "col": m.start(), "length": m.end() - m.start(),
                            "kind": usage.kind_at(tab, n, m.start()), "text": text.strip()})
    return out


# ----------------------------------------------------------------------
# Plan du programme
# ----------------------------------------------------------------------
def outline(texts, grafcets=None):
    """{'sequences': [...], 'routines': [...], 'sections': [...]} ; chaque élément = (libellé, détail, tab, ligne).
    Pour une section, le détail vaut « 2 » pour un sous-titre (repère « ----- »)."""
    seqs, routines, sections = [], [], []
    for seq, g in sorted((grafcets or {}).items()):
        lines = [v["line"] for v in g.steps.values() if v.get("line") is not None]
        label = f"{seq}T" + (f" – {g.name}" if g.name else "")
        seqs.append((label, f"{len(g.steps)}", PROGRAM_TAB, min(lines) if lines else 0))
    for tab, text in declaration_texts(texts):
        for n, raw in enumerate(LINE_SPLIT.split(text)):
            m = RE_USER_DECL.match(raw.split("\t")[0]) if raw.upper().lstrip().startswith("USER:") else None
            if m:
                routines.append((m.group(2), raw.split("\t")[0].strip(), tab, n))
    if len(texts) > PROGRAM_TAB:
        for n, raw in enumerate(LINE_SPLIT.split(texts[PROGRAM_TAB])):
            m = RE_BANNER.match(raw.strip())
            if m and re.search(r'[A-Za-z0-9]', m.group(2)):
                level = "2" if m.group(1)[0] == "-" else ""      # « ----- titre ----- » : sous-titre ; « ***** » : titre
                sections.append((m.group(2), level, PROGRAM_TAB, n))
    return {"sequences": seqs, "routines": routines, "sections": sections}


# ----------------------------------------------------------------------
# Relevé des valeurs (SA / R) et export Excel
# ----------------------------------------------------------------------
RE_READING = re.compile(r'^(SA|R)(\d+)$', re.IGNORECASE)


def reading_list(texts, kinds=("SA", "R")):
    """Variables SA / R déclarées : [{kind, name, comment}], SA puis R, par numéro croissant."""
    seen, rows = set(), []
    for r in variable_table(texts):
        m = RE_READING.match(r["name"])
        if not m or m.group(1).upper() not in kinds or r["name"].upper() in seen:
            continue
        seen.add(r["name"].upper())
        rows.append({"kind": m.group(1).upper(), "num": int(m.group(2)), "name": r["name"].upper(),
                     "comment": r["comment"]})
    rows.sort(key=lambda r: (kinds.index(r["kind"]), r["num"]))
    return rows


def _col(n):
    return "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[n]


def _safe_sheet_name(name, used):
    """Nom de feuille valide (31 caractères max, sans []:*?/\\), unique."""
    base = re.sub(r"[\[\]:*?/\\]", "-", str(name)).strip()[:31] or "Feuille"
    out, k = base, 2
    while out.lower() in used:
        suffix = f" ({k})"
        out = base[:31 - len(suffix)] + suffix
        k += 1
    used.add(out.lower())
    return out


def write_xlsx(path, sheet, headers, rows, widths, center=(), header_text="", footer_text=""):
    """Classeur .xlsx d'une seule feuille (voir write_workbook)."""
    write_workbook(path, [{"name": sheet, "headers": headers, "rows": rows, "widths": widths,
                           "center": center, "header_text": header_text, "footer_text": footer_text}])


def write_workbook(path, sheets):
    """Écrit un classeur .xlsx de plusieurs feuilles (sans dépendance externe).
    sheets = [{name, headers, rows, widths, center, header_text, footer_text, landscape}] ;
    `center` : indices des colonnes centrées ; A4, en-têtes répétés à l'impression.
    Une ligne {"title": texte} est une ligne de séparation : texte en gras sur fond gris, cellules fusionnées."""
    import zipfile
    from xml.sax.saxutils import escape

    def cell(ref, text, style):
        if text is None or text == "":
            return f'<c r="{ref}" s="{style}"/>'
        return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{escape(str(text))}</t></is></c>'

    used, names, parts, defined = set(), [], [], []
    for idx, sh in enumerate(sheets):
        headers, rows, widths = sh["headers"], sh["rows"], sh["widths"]
        center = sh.get("center", ())
        name = _safe_sheet_name(sh["name"], used)
        names.append(name)
        n = len(headers)
        sheet_rows = ['<row r="1" ht="24" customHeight="1">' +
                      "".join(cell(f"{_col(i)}1", h, 1) for i, h in enumerate(headers)) + "</row>"]
        merges = []
        for k, row in enumerate(rows, start=2):
            if isinstance(row, dict):                   # séparation : titre sur toute la largeur
                cells = cell(f"A{k}", row.get("title", ""), 4) + "".join(cell(f"{_col(i)}{k}", "", 4)
                                                                         for i in range(1, n))
                if n > 1:
                    merges.append(f'<mergeCell ref="A{k}:{_col(n - 1)}{k}"/>')
            else:
                cells = "".join(cell(f"{_col(i)}{k}", v, 3 if i in center else 2) for i, v in enumerate(row))
            sheet_rows.append(f'<row r="{k}" ht="21" customHeight="1">{cells}</row>')
        merge_xml = f'<mergeCells count="{len(merges)}">{"".join(merges)}</mergeCells>' if merges else ""
        last_col = _col(n - 1)
        last = f"{last_col}{len(rows) + 1}"
        cols = "".join(f'<col min="{i + 1}" max="{i + 1}" width="{w}" customWidth="1"/>' for i, w in enumerate(widths))
        hf = ""
        if sh.get("header_text") or sh.get("footer_text"):
            hf = ("<headerFooter><oddHeader>" + escape(sh.get("header_text", "")) + "</oddHeader><oddFooter>"
                  + escape(sh.get("footer_text", "")) + "</oddFooter></headerFooter>")
        orient = "landscape" if sh.get("landscape") else "portrait"
        parts.append(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>'
            f'<dimension ref="A1:{last}"/>'
            '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>'
            '<selection pane="bottomLeft" activeCell="A2" sqref="A2"/></sheetView></sheetViews>'
            '<sheetFormatPr defaultRowHeight="15"/>'
            f'<cols>{cols}</cols><sheetData>{"".join(sheet_rows)}</sheetData>'
            f'<autoFilter ref="A1:{last}"/>{merge_xml}'
            '<pageMargins left="0.5" right="0.5" top="0.8" bottom="0.8" header="0.3" footer="0.3"/>'
            f'<pageSetup paperSize="9" orientation="{orient}" fitToWidth="1" fitToHeight="0"/>'
            f'{hf}</worksheet>')
        q = "'" + escape(name).replace("'", "''") + "'"
        defined.append(f'<definedName name="_xlnm._FilterDatabase" localSheetId="{idx}" hidden="1">{q}!$A$1:${last_col}${len(rows) + 1}</definedName>')
        defined.append(f'<definedName name="_xlnm.Print_Titles" localSheetId="{idx}">{q}!$1:$1</definedName>')

    styles = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="4"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFD9E2F3"/><bgColor indexed="64"/></patternFill></fill>'
        '<fill><patternFill patternType="solid"><fgColor rgb="FFE4E8EE"/><bgColor indexed="64"/></patternFill></fill></fills>'
        '<borders count="2"><border><left/><right/><top/><bottom/><diagonal/></border>'
        '<border><left style="thin"><color auto="1"/></left><right style="thin"><color auto="1"/></right>'
        '<top style="thin"><color auto="1"/></top><bottom style="thin"><color auto="1"/></bottom><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="5"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">'
        '<alignment horizontal="center" vertical="center" wrapText="1"/></xf>'
        '<xf numFmtId="49" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1" applyNumberFormat="1">'
        '<alignment horizontal="left" vertical="center"/></xf>'
        '<xf numFmtId="49" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1" applyNumberFormat="1">'
        '<alignment horizontal="center" vertical="center"/></xf>'
        '<xf numFmtId="49" fontId="1" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" '
        'applyAlignment="1" applyNumberFormat="1"><alignment horizontal="left" vertical="center"/></xf></cellXfs>'
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
    sheet_tags = "".join(f'<sheet name="{escape(nm)}" sheetId="{i + 1}" r:id="rId{i + 1}"/>' for i, nm in enumerate(names))
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets>{sheet_tags}</sheets><definedNames>{"".join(defined)}</definedNames></workbook>')
    ct_sheets = "".join(f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                        for i in range(len(parts)))
    rels = "".join(f'<Relationship Id="rId{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i + 1}.xml"/>'
                   for i in range(len(parts)))
    rels += (f'<Relationship Id="rId{len(parts) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   + ct_sheets +
                   '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                   '</Types>')
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                   '</Relationships>')
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + rels + '</Relationships>')
        z.writestr("xl/styles.xml", styles)
        for i, part in enumerate(parts):
            z.writestr(f"xl/worksheets/sheet{i + 1}.xml", part)


def equations(program_lines):
    """Équations du programme : {ligne: équation} pour chaque ligne qui en fait partie.
    Une équation = {"first", "last", "lines": [n...], "summary": "conditions ⇒ actions"} ; les lignes vides et les
    commentaires compris entre la première et la dernière ligne de l'équation en font partie (affichage fidèle)."""
    out = {}
    for st in parse_statements(program_lines):
        nums = [n for n, _s in st["segments"]] + [n for n, _f, _o in st["actions"]]
        if not nums:
            continue
        first, last = min(nums), max(nums)
        lines = [n for n in range(first, last + 1) if program_lines[n].strip()]
        cond = " ".join(s.strip() for _n, s in st["segments"])
        acts = " ; ".join(f.strip() for _n, f, _o in st["actions"] if f.strip())
        eq = {"first": first, "last": last, "lines": lines,
              "summary": (cond + "  ⇒  " + acts) if cond and acts else (cond or ("⇒  " + acts))}
        for n in lines:
            out.setdefault(n, eq)
    return out


_OPS_RE = re.compile(r"\s*(<>|<=|>=|&|#|\+|\*|=|<|>|-)\s*")


def _space_ops(part):
    """« SQ1&\\SQ2#R10=R10+1 » -> « SQ1 & \\SQ2 # R10 = R10 + 1 » ; « - » unaire (après un opérateur, « ( » ou en
    tête) laissé collé à son nombre."""
    out, pos = [], 0
    for m in _OPS_RE.finditer(part):
        op = m.group(1)
        before = part[:m.start()].rstrip()
        if op == "-" and (not before or before[-1] in "&#+*=<>(-,"):
            continue                                   # moins unaire : « R10 = -1 »
        out.append(part[pos:m.start()])
        out.append(f" {op} " if before else f"{op} ")
        pos = m.end()
    out.append(part[pos:])
    return "".join(out)


def spaced_line(line):
    """Ligne de programme pour l'affichage : un espace autour des opérateurs de la condition et de l'action
    (le commentaire, après la seconde tabulation, est laissé tel quel ; les retraits sont conservés)."""
    if not line.strip() or line.lstrip().startswith(("/", ".")):
        return line
    lead = line[:len(line) - len(line.lstrip(" \t"))]
    body = line[len(lead):]
    parts = body.split("\t")

    def code(p):                                       # « ' » : début d'un commentaire, laissé tel quel
        c, q, rest = p.partition("'")
        return _space_ops(c) + q + rest
    parts[0] = code(parts[0])
    if len(parts) > 1 and parts[1].strip():
        parts[1] = code(parts[1])
    return lead + "\t".join(parts)


# ----------------------------------------------------------------------
# Recherche d'occurrences (1.17.2)
# ----------------------------------------------------------------------
RE_SEQ_QUERY = re.compile(r"^\d+T$", re.IGNORECASE)


def occurrence_regex(query, whole_word=True, case=False):
    """(regex, par_étape) de la recherche d'occurrences. 1.17.2 : une séquence (« 0T ») trouve aussi toutes ses
    étapes (0T1, 0T2, \\0T3…), et les résultats sont alors classés par étape (par_étape True)."""
    pattern = re.escape(query)
    by_step = bool(RE_SEQ_QUERY.match(query))
    if by_step:
        pattern += r"(?P<step>\d+)?"
    if whole_word:
        # « SMA1 » ne doit pas trouver « SMA11 »
        pattern = r'(?<![A-Za-z0-9_])' + pattern + r'(?![A-Za-z0-9_])(?!:\d)'      # SA1 ≠ SA1:0
    return re.compile(pattern, 0 if case else re.IGNORECASE), by_step


def occurrence_hits(lines, regex, by_step=False):
    """[(étape, ligne, correspondance)] des lignes qui contiennent la recherche, dans l'ordre des lignes.
    Recherche d'une séquence (by_step) : la séquence elle-même (0T, étape -1) puis chaque étape (0T1, 0T2…) ; une
    ligne qui cite plusieurs étapes revient sous chacune."""
    hits = []
    for line_idx, line_text in enumerate(lines):
        if not by_step:
            match = regex.search(line_text)
            if match:
                hits.append((None, line_idx, match))
            continue
        seen = set()
        for match in regex.finditer(line_text):
            step = int(match.group("step")) if match.group("step") is not None else -1
            if step not in seen:
                seen.add(step)
                hits.append((step, line_idx, match))
    if by_step:
        hits.sort(key=lambda h: (h[0], h[1]))
    return hits
