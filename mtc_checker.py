"""
Vérification statique d'un programme MTC (aucune dépendance à l'interface).

check_mtc(textes, exclusions, motif_r255) -> liste de problèmes (dict) :
    sev    : 'error' | 'warning' | 'info'
    tab    : 0 historique, 1 déclarations, 2 programme
    line   : numéro de ligne (à partir de 0) ; col / length : position à souligner
    key    : clé de traduction du message ; args : paramètres du message
    ranges : [(ligne, colonne, longueur)] à souligner dans l'éditeur (tab)

Les règles reprennent le manuel PL/MTC (v1.0) :
  - fichier = 3 lignes « // » (début, entre déclarations et programme, fin) ;
  - un commentaire est une ligne commençant par « / » ou « . » ; ailleurs, « / » est une division ;
  - déclaration : Dénomination ⇥ Adresse ⇥ Commentaire (les noms sont convertis en MAJUSCULES) ;
  - bloc du programme : CONDITION (colonne 0) ⇥ ACTION ⇥ commentaire ; une condition peut être coupée
    avant ou après un opérateur ou une parenthèse ; chaque action suivante est sur une ligne
    commençant par une tabulation ;
  - condition : « \\ » NON, & ET, # OU, comparaisons (= <> < > <= >= =< =>), calculs (+ - * /),
    groupes ( ) et [ ] (crochets = partie passivée), « entrée(délai) » pour une entrée temporisée ;
  - action : « X » met à 1, « \\X » met à 0 (mémorisé, interdit pour une étape), « X=expression »,
    « 1T5 » (étape), « CALLI_xxx(...) » ; fonctions utilisateur « F(entrées;sorties) » dans les expressions ;
  - variables passives (n'entraînent pas l'évaluation) : calculs et comparaisons, parties entre crochets,
    sorties logiques, E-flags et étapes niés ; une condition doit contenir au moins une variable active.
"""
import re
from fnmatch import translate

from mtc_parser import extract_revision, revision_register

LINE_SPLIT = re.compile(r'\r\n|\r|\n')
RE_IDENT = re.compile(r'[A-Za-z0-9_$]+')
# Variable entière : « SA1:0 », « SM8:1 » = position d'un commutateur (le nom ne s'arrête pas au « : »)
RE_VAR = re.compile(r'[A-Za-z0-9_$]+(?::\d+)?')
RE_POSITION = re.compile(r'[A-Za-z_$][A-Za-z0-9_$]*:\d+')      # SA1:0, SM8:1
RE_ATTR = re.compile(r'\[[^\]]*\]')           # restricteurs de déclaration : [DB=40], [1]
RE_STEP = re.compile(r'^(\d+)T(\d+)$', re.IGNORECASE)
RE_R255_LINE = re.compile(r'\bR255\s*[=–\-]', re.IGNORECASE)
RE_ADDR = re.compile(r'^\d+/[A-Za-z]{2,3}/\d+$')            # adresse : 32/BI/00, 0/PIO/00
RE_SPARE = re.compile(r'LIBRE|RESERV|DISPONIBLE|SPARE|NON UTILIS|UNUSED', re.IGNORECASE)
RE_SYSTEM_FLAG = re.compile(r'^L(?:\d|1\d|2[0-5])$', re.IGNORECASE)   # drapeaux système L0..L25
RE_SEPARATOR = re.compile(r'^//[ \t]*$')
RE_IMPLICIT = re.compile(r'^(?:\d+T|L\d+|DT\d+|E\d+|R\d+|SA\d+)$', re.IGNORECASE)   # type déduit du nom
RE_EFLAG = re.compile(r'^E\d+$', re.IGNORECASE)
RE_REGISTER = re.compile(r'^R\d+$', re.IGNORECASE)
RE_SAFLAG = re.compile(r'^SA\d+$', re.IGNORECASE)
RE_ASSOC_BASE = re.compile(r'^(DT|DP|DV|DB|DQ|AL|R)(\d+[A-Za-z]*)$', re.IGNORECASE)
RE_ASSOC_FLAG = re.compile(r'^(L[A-Za-z])(\d+[A-Za-z]*)$', re.IGNORECASE)
ASSOC_FLAGS = {"DT": "LT", "DP": "LP", "DV": "LV", "DB": "LB", "DQ": "LQ", "AL": "LL", "R": "LR"}

RE_COND_TOKEN = re.compile(r'''
    (?P<ws>[ \t]+)
  | (?P<num>\d+\.\d+)
  | (?P<name>[A-Za-z0-9_$]+(?::[A-Za-z0-9]+)?)
  | (?P<not>\\)
  | (?P<lpar>[(\[])
  | (?P<rpar>[)\]])
  | (?P<cmp>[<>]=|=[<>]|<>|[<>=])
  | (?P<op>[&\#])
  | (?P<arith>[+\-*/])
  | (?P<other>.)
''', re.X)

RE_EXPR_TOKEN = re.compile(r'''
    (?P<ws>[ \t]+)
  | (?P<operand>\d+(?:\.\d+)?|[A-Za-z_$][A-Za-z0-9_$]*)
  | (?P<lpar>\()
  | (?P<rpar>\))
  | (?P<op>[+\-*/])
  | (?P<other>.)
''', re.X)

RE_CALL = re.compile(r'^(CALL[IA]\w*|USER:\w+)\s*\(', re.IGNORECASE)
RE_ACTION = re.compile(r'^\\?([A-Za-z0-9_$]+)(?::[A-Za-z0-9]+)?')
RE_NAME = re.compile(r'[A-Za-z_$][A-Za-z0-9_$]*')

# Noms connus du compilateur (jamais déclarés) : variables système (manuel, chapitre 11).
# Les routines CALLI_xxx sont contrôlées par rapport à leur déclaration USER:xxx(...).
BUILTIN_NAMES = (
    {"CALLI", "CALLA", "USER",
     "R0", "R1", "R10", "R17", "R18", "R19", "R20", "R253"}
    | {f"L{i}" for i in range(26)}            # drapeaux système L0..L25
    | {f"E{i}" for i in range(27)}            # erreurs système E0..E26
)

# Routines utilisateur (manuel, chapitre 6) : USER:[N=]Nom(entrées ; sorties)
RE_USER_DECL = re.compile(r'^\s*USER:\s*(?:([A-Za-z])\s*=\s*)?([A-Za-z0-9_$]+)\s*(?:\(([^)]*)\))?', re.IGNORECASE)
# Invocation : CALLI_Nom(entrées ; sorties) ou CALLA_Nom (le signe après l'opérateur est un caractère quelconque)
RE_INVOKE = re.compile(r'^CALL([IA])[^\s]([A-Za-z0-9_$]+)\s*(?:\((.*)\))?\s*$', re.IGNORECASE)
# Routines fournies avec l'exécutif (manuel 6.4) : signatures (entrées, sorties)
_N, _NN, _NNN = ["N"], ["N", "N"], ["N", "N", "N"]
STD_ROUTINES = {
    "MEXMSG": (_N, []), "SHCLR": (_NN, []), "SHSET": (_NN, []), "SHCLRI": (_NN, []), "SHSETI": (_NN, []),
    "SHIFT": (_NN, []), "SHROT": (_NN, []), "SHTEST": (_NN, ["L"]), "DACMD": (_NN, []), "DAINIT": (_N, ["L"]),
    "ADSBX": (_NN, ["R", "E", "L"]), "TOMENU": (_NN, []), "RAMCLR": ([], []), "MWQ": (_NNN, []),
    "OFORCE": (_N, []), "BOSET": (_NNN, []), "DOS": ([], []),
    "SQR": (_N, ["R", "E"]), "SIN": (_N, ["R", "E"]), "COS": (_N, ["R", "E"]), "TAN": (_N, ["R", "E"]),
    "ARCSIN": (_N, ["R", "E"]), "ARCCOS": (_N, ["R", "E"]), "ARCTAN": (_N, ["R", "E"]),
}
# Plages d'indices des variables internes (manuel, chapitre 5)
RE_INDEXED = re.compile(r'^(R|L|SA|E|DT)(\d+)$', re.IGNORECASE)
INDEX_MAX = {"R": 999, "L": 999, "SA": 99, "E": 999, "DT": 255}

# Restricteurs (manuel, chapitres 3 et 5)
RESTR_FLAGS = {"S", "MS", "R", "P", "N", "TTL", "DI", "D", "U"}
RESTR_VALUES = {"DB": 32767, "DY1": 32767, "DY2": 32767, "DY3": 32767, "H": 5000, "SDP": 999999}
RESTR_REGISTER = {"S", "MS", "R", "P"}          # + .n  <v  >v

MAX_PROBLEMS = 1000
MAX_RANGES = 300


def declared_names(first_token):
    """'SQ1' -> ['SQ1'] ; 'SA1:1' -> ['SA1:1'] (variable entière : position d'un commutateur) ;
    'DT1/LT1' -> ['DT1', 'LT1'] ; 'SM30[DB=40]' -> ['SM30']"""
    names = []
    token = RE_ATTR.sub("", first_token)
    for candidate in token.lstrip('/').split('/'):
        whole = RE_VAR.match(candidate)
        if whole and whole.group(0) == candidate:
            names.append(candidate)
            continue
        m = RE_IDENT.match(candidate)
        if m and m.group(0) == candidate.split(':')[0]:
            names.append(m.group(0))
    return names


def parse_declaration(line):
    """
    Ligne de déclaration « Nom TAB Adresse TAB Commentaire » ->
    {"names": [...], "addr": "32/BI/09", "restr": ["S", "P"], "comment": "..."} ou None.
    Les lignes vides, indentées ou commençant par « / » ou « . » ne sont pas des déclarations.
    """
    if not line.strip() or line[0] in " \t./":
        return None
    parts = line.rstrip("\r\n").split(None, 1)
    if not parts:
        return None
    names = declared_names(parts[0])
    if not names:
        return None
    rest = parts[1].strip() if len(parts) > 1 else ""
    fields = [x.strip() for x in re.split(r"\t+", rest, maxsplit=1)] if "\t" in rest else rest.split(None, 1)
    addr = fields[0] if fields else ""
    comment = fields[1].lstrip("' ").strip() if len(fields) > 1 else ""
    # 1.17.1 : entrées / sorties des GME (0/GIO/01)
    if addr and not re.match(r"^[0-9A-Za-z:_$-]+/[A-Za-z]{2}/\d+|^\d+/[A-Za-z]{2}/\d+|^\d+/GIO/\d+|^(REGISTER|LOGICAL)\b",
                             addr, re.I):
        comment = rest.lstrip("' ").strip()          # pas d'adresse : tout le reste est le commentaire
        addr = ""
    restr = [x.strip() for m in re.finditer(r"\[([^\]]*)\]", parts[0]) for x in m.group(1).split(",") if x.strip()]
    return {"names": names, "addr": addr, "restr": restr, "comment": comment}


def cited_variables(comment, known, exclude=(), limit=6):
    """Noms déclarés (ensemble `known`, en majuscules) cités dans un commentaire, dans l'ordre."""
    out, seen = [], {x.upper() for x in exclude}
    for word in re.findall(r"[A-Za-z][A-Za-z0-9_]*(?::\d+)?", comment or ""):
        up = word.upper()
        if up in known and up not in seen and len(up) > 1:
            seen.add(up)
            out.append(up)
            if len(out) >= limit:
                break
    return out


RE_DOUBLE_SPACE = re.compile(r'(?<=\S) {2,}(?=\S)')
RE_QUOTED = re.compile(r"'[^']*'?|\"[^\"]*\"?")


def _double_spaces(text, tab, line, col0):
    """Avertissements pour les espaces multiples entre deux éléments du code (texte entre apostrophes ou
    guillemets exclu : libellé). mco les accepte, mais ce n'est pas l'écriture attendue."""
    masked = RE_QUOTED.sub(lambda m: "x" * len(m.group(0)), text)
    return [_problem("warning", tab, line, col0 + m.start(), len(m.group(0)), "chk.double_space")
            for m in RE_DOUBLE_SPACE.finditer(masked)]


def _problem(sev, tab, line, col, length, key, **args):
    return {"sev": sev, "tab": tab, "line": line, "col": col, "length": length,
            "key": key, "args": args, "ranges": [(line, col, length)]}


def _fields(line):
    """[(texte, colonne)] des champs non vides d'une ligne découpée par tabulations."""
    out, pos = [], 0
    for part in line.split("\t"):
        if part.strip():
            out.append((part.strip(), pos + len(part) - len(part.lstrip())))
        pos += len(part) + 1
    return out


def _first_field(text):
    """(champ, colonne) : premier champ non vide d'un texte découpé par tabulations."""
    pos = 0
    for part in text.split("\t"):
        if part.strip():
            return part, pos + (len(part) - len(part.lstrip()))
        pos += len(part) + 1
    return "", 0


def _split_top(text, sep):
    """Découpe text selon sep, hors parenthèses et hors chaînes entre apostrophes."""
    parts, depth, quote, cur = [], 0, False, []
    for ch in text:
        if ch == "'":
            quote = not quote
        elif not quote:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            elif ch == sep and depth == 0:
                parts.append("".join(cur))
                cur = []
                continue
        cur.append(ch)
    parts.append("".join(cur))
    return parts


def _args(text):
    """'a,b ; c' -> (['a','b'], ['c'])"""
    if text is None or not text.strip():
        return [], []
    top = _split_top(text, ";")
    ins = [x.strip() for x in _split_top(top[0], ",")] if top[0].strip() else []
    outs = [x.strip() for x in _split_top(top[1], ",")] if len(top) > 1 and top[1].strip() else []
    return ins, outs


def _sig(ins, outs):
    return ",".join(ins) + (";" + ",".join(outs) if outs else "")


def _check_call(call, routines):
    """Vérifie un appel (CALLI/CALLA ou fonction) par rapport à la déclaration USER:."""
    ident, args_text, kind, line, col = call
    length = len(ident)
    probs = []
    decl = routines.get(ident.upper())
    if decl is None:
        std = STD_ROUTINES.get(ident.upper())
        if std is None:
            return [_problem("warning", 2, line, col, length, "chk.routine_unknown", name=ident)]
        probs.append(_problem("warning", 2, line, col, length, "chk.routine_undeclared", name=ident))
        decl = {"ret": "", "in": std[0], "out": std[1], "sig": _sig(*std)}
    if kind == "func" and not decl["ret"]:
        probs.append(_problem("error", 2, line, col, length, "chk.routine_not_function", name=ident))
    ins, outs = _args(args_text)
    if len(ins) != len(decl["in"]) or len(outs) != len(decl["out"]):
        probs.append(_problem("error", 2, line, col, length, "chk.routine_args", name=ident,
                              got=_sig(ins, outs) or "()", sig=decl["sig"] or "()"))
        return probs
    for arg, typ in zip(outs, decl["out"]):
        up = arg.upper()
        actual = "R" if RE_REGISTER.match(up) else "E" if RE_EFLAG.match(up) else "L" if re.match(r"^L\d+$", up) else None
        if actual and actual != typ:
            probs.append(_problem("error", 2, line, col, length, "chk.routine_argtype",
                                  name=ident, arg=arg, expected=typ))
    return probs


# ----------------------------------------------------------------------
# Restricteurs d'une déclaration : R100[.2,>0,<10,S]
# ----------------------------------------------------------------------
def _check_restrictors(content, first_name, tab, line, col, length):
    probs = []
    if not content.strip():
        return [_problem("warning", tab, line, col, length, "chk.restr_empty", name=first_name)]
    up = first_name.upper()
    is_e, is_sa, is_reg = bool(RE_EFLAG.match(up)), bool(RE_SAFLAG.match(up)), bool(RE_REGISTER.match(up))
    low = high = None
    for raw in content.split(","):
        item = raw.strip()
        ok = False
        if re.fullmatch(r"\.\d+", item):
            ok = int(item[1:]) <= 3 and is_reg
        elif re.fullmatch(r"[<>]-?\d+(?:\.\d+)?", item):
            ok = is_reg or not (is_e or is_sa)
            value = float(item[1:])
            if item[0] == ">":
                low = value
            else:
                high = value
        elif item.upper() in RESTR_FLAGS:
            if is_sa:
                ok = item.upper() in ("S", "P")
            elif is_reg:
                ok = item.upper() in RESTR_REGISTER
            else:
                ok = not is_e
        elif re.fullmatch(r"[A-Za-z0-9]+\s*=\s*\d+", item):
            key, val = [x.strip() for x in item.split("=")]
            ok = key.upper() in RESTR_VALUES and int(val) <= RESTR_VALUES[key.upper()] and not (is_e or is_sa or is_reg)
        elif re.fullmatch(r"\d+", item):
            ok = is_e and 1 <= int(item) <= 3
        if not ok:
            probs.append(_problem("error", tab, line, col, length, "chk.restrictor", name=first_name, item=item))
    if low is not None and high is not None and low >= high:
        probs.append(_problem("error", tab, line, col, length, "chk.restrictor",
                              name=first_name, item=f">{low:g},<{high:g}"))
    return probs


# ----------------------------------------------------------------------
# Condition
# ----------------------------------------------------------------------
def _scan_condition(segments, types):
    """
    segments : [(ligne, texte)] ; types : {NOM: type de carte}. Retourne (problèmes, opérandes, info) :
    opérandes = [(nom, ligne, col)] ; info = {named, active, first}. S'arrête à la première erreur de structure.
    """
    probs, operands = [], []
    toks = []
    for line, text in segments:
        for m in RE_COND_TOKEN.finditer(text):
            if m.lastgroup != "ws":
                toks.append((m.lastgroup, m.group(), line, m.start()))
    info = {"named": 0, "active": 0, "first": None}
    if toks:
        info["first"] = (toks[0][2], toks[0][3], len(toks[0][1]))

    expect = True              # un opérande est attendu
    stack = []                 # groupes ouverts : (caractère, ligne, col, genre)
    negated = False
    delays = 0
    prev = None

    def err(key, line, col, length, **args):
        probs.append(_problem("error", 2, line, col, length, key, **args))
        return probs, operands, info

    for i, (kind, tok, line, col) in enumerate(toks):
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        if kind == "not":
            if not expect:
                return err("chk.op_missing", line, col, 1, token="\\")
            if prev is not None and prev[0] == "not":
                probs.append(_problem("warning", 2, line, col, 1, "chk.double_not"))
            negated = not negated
        elif kind in ("name", "num"):
            if not expect:
                return err("chk.op_missing", line, col, len(tok), token=tok)
            expect = False
            if kind == "name":
                operands.append((tok, line, col))
                if not tok.isdigit():
                    base = tok.split(":")[0].upper()
                    whole = tok.upper()
                    numeric = (prev is not None and prev[0] in ("cmp", "arith")) or \
                              (nxt is not None and nxt[0] in ("cmp", "arith"))
                    passive = (any(e[3] in ("bracket", "delay") for e in stack) or numeric
                               or types.get(whole, types.get(base)) == "BO"
                               or (negated and (RE_EFLAG.match(base) or RE_STEP.match(base))))
                    info["named"] += 1
                    if not passive:
                        info["active"] += 1
            negated = False
        elif kind == "lpar":
            delayed = (tok == "(" and not expect and prev is not None and prev[0] == "name"
                       and prev[2] == line and prev[3] + len(prev[1]) == col and not prev[1].isdigit())
            if delayed:                                   # entrée temporisée : SQ1(1.5)
                delays += 1
                if delays > 1:
                    return err("chk.delay_multi", line, col, 1)
                stack.append((tok, line, col, "delay"))
                expect = True
            else:
                if not expect:
                    return err("chk.op_missing", line, col, 1, token=tok)
                stack.append((tok, line, col, "bracket" if tok == "[" else "group"))
            negated = False
        elif kind == "rpar":
            if expect:
                return err("chk.operand_missing", line, col, 1, token=tok)
            if not stack:
                return err("chk.paren_extra" if tok == ")" else "chk.bracket_extra", line, col, 1)
            opener = stack.pop()
            if (opener[0] == "(") != (tok == ")"):
                return err("chk.mismatch", line, col, 1)
        elif kind in ("op", "cmp"):
            if expect:
                return err("chk.operand_missing", line, col, len(tok), token=tok)
            expect = True
            negated = False
        elif kind == "arith":
            if expect:
                if tok in "+-":
                    prev = (kind, tok, line, col)
                    continue                  # signe unaire
                return err("chk.operand_missing", line, col, 1, token=tok)
            expect = True
        else:
            probs.append(_problem("warning", 2, line, col, 1, "chk.bad_char", char=tok))
        prev = (kind, tok, line, col)
    if toks:
        kind, tok, line, col = toks[-1]
        if expect:
            return err("chk.cond_end_op", line, col, len(tok))
        if stack:
            opener = stack[0]
            probs.append(_problem("error", 2, opener[1], opener[2], 1,
                                  "chk.paren_open" if opener[0] == "(" else "chk.bracket_open"))
    return probs, operands, info


# ----------------------------------------------------------------------
# Action
# ----------------------------------------------------------------------
def _scan_expression(text, line, col0):
    """Expression arithmétique (partie droite d'une affectation). Retourne (problèmes, noms)."""
    probs, names, calls = [], [], []
    toks = [m for m in RE_EXPR_TOKEN.finditer(text) if m.lastgroup != "ws"]
    expect = True
    stack = []
    last = None
    i = 0
    while i < len(toks):
        m = toks[i]
        kind, tok, col = m.lastgroup, m.group(), m.start() + col0
        last = (line, col, len(tok))
        if kind == "operand":
            if not expect:
                if not stack and not any(ch.isdigit() for ch in tok):
                    # expression complète suivie d'un mot sans chiffre : commentaire collé sans tabulation
                    probs.append(_problem("warning", 2, line, col, len(tok), "chk.trailing_text", token=tok))
                else:
                    probs.append(_problem("error", 2, line, col, len(tok), "chk.op_missing", token=tok))
                return probs, names, calls
            expect = False
            if not tok[0].isdigit():
                nxt = toks[i + 1] if i + 1 < len(toks) else None
                if nxt is not None and nxt.lastgroup == "lpar" and nxt.start() == m.end():
                    # fonction utilisateur : NOM(entrées ; sorties)
                    depth, j = 0, i + 1
                    while j < len(toks):
                        if toks[j].lastgroup == "lpar":
                            depth += 1
                        elif toks[j].lastgroup == "rpar":
                            depth -= 1
                            if depth == 0:
                                break
                        j += 1
                    if depth != 0:
                        probs.append(_problem("error", 2, line, nxt.start() + col0, 1, "chk.paren_open"))
                        return probs, names, calls
                    inner = text[nxt.end():toks[j].start()]
                    calls.append((tok, inner, "func", line, col))
                    for im in RE_NAME.finditer(inner):
                        names.append((im.group(0), line, nxt.end() + im.start() + col0))
                    last = (line, toks[j].start() + col0, 1)
                    i = j + 1
                    continue
                names.append((tok, line, col))
        elif kind == "lpar":
            if not expect:
                if not stack and m.start() > 0 and text[m.start() - 1].isspace():
                    probs.append(_problem("warning", 2, line, col, 1, "chk.trailing_text", token="("))
                else:
                    probs.append(_problem("error", 2, line, col, 1, "chk.op_missing", token="("))
                return probs, names, calls
            stack.append((line, col))
        elif kind == "rpar":
            if expect:
                probs.append(_problem("error", 2, line, col, 1, "chk.operand_missing", token=")"))
                return probs, names, calls
            if not stack:
                probs.append(_problem("error", 2, line, col, 1, "chk.paren_extra"))
                return probs, names, calls
            stack.pop()
        elif kind == "op":
            if expect and tok in "+-":
                i += 1
                continue                      # signe unaire
            if expect:
                probs.append(_problem("error", 2, line, col, 1, "chk.operand_missing", token=tok))
                return probs, names, calls
            expect = True
        elif kind == "other":
            # « R10=&5 » : opérateur logique ou de comparaison dans un calcul
            probs.append(_problem("error", 2, line, col, 1, "chk.expr_bad_char", char=tok))
            return probs, names, calls
        i += 1
    if last is not None:
        if expect:
            probs.append(_problem("error", 2, *last, "chk.cond_end_op"))
        elif stack:
            probs.append(_problem("error", 2, stack[0][0], stack[0][1], 1, "chk.paren_open"))
    return probs, names, calls


def _scan_action(text, line, col):
    """
    text : premier champ (avant tabulation) d'une action, col = sa colonne.
    Retourne (problèmes, noms, étape_activée|None, étape_remise_à_zéro|None, appels) ;
    appels = [(routine, texte des arguments|None, genre, ligne, col)].
    """
    probs, names, calls = [], [], []
    stripped = text.rstrip()
    if not stripped:
        return probs, names, None, None, calls

    inv = RE_INVOKE.match(stripped)
    if inv:                                    # CALLI_Nom(entrées ; sorties) / CALLA_Nom / CALLI_Nom
        calls.append((inv.group(2), inv.group(3), "CALL" + inv.group(1).upper(), line, col + inv.start(2)))
        if inv.group(3):
            start = stripped.index("(", inv.start(2))
            for m in re.finditer(r'(?<![A-Za-z0-9_$])[A-Za-z_$][A-Za-z0-9_$]*[0-9][A-Za-z0-9_$]*', stripped[start:]):
                names.append((m.group(0), line, col + start + m.start()))
        return probs, names, None, None, calls

    if RE_CALL.match(stripped):                # appel mal formé (parenthèses)
        depth = 0
        for ch in stripped:
            depth += (ch == "(") - (ch == ")")
        if depth != 0:
            probs.append(_problem("error", 2, line, col, len(stripped), "chk.paren_open" if depth > 0 else "chk.paren_extra"))
        start = stripped.index("(")
        for m in re.finditer(r'(?<![A-Za-z0-9_$])[A-Za-z_$][A-Za-z0-9_$]*[0-9][A-Za-z0-9_$]*', stripped[start:]):
            names.append((m.group(0), line, col + start + m.start()))
        return probs, names, None, None, calls

    if "=" in stripped:
        lhs, rhs = stripped.split("=", 1)
        target = lhs.strip()
        if RE_IDENT.fullmatch(target):
            names.append((target, line, col + lhs.index(target)))
        p, n, fc = _scan_expression(rhs, line, col + len(lhs) + 1)
        return probs + p, names + n, None, None, calls + fc

    reset = stripped.startswith("\\")
    m = RE_ACTION.match(stripped)
    if m:
        name = m.group(1)
        pos = col + stripped.index(name)
        step = RE_STEP.match(name)
        if step:
            return probs, names + [(name, line, pos)], None if reset else name, name if reset else None, calls
        names.append((name, line, pos))
    return probs, names, None, None, calls


# ----------------------------------------------------------------------
# Programme : découpage en blocs
# ----------------------------------------------------------------------
OPERATOR_CHARS = ("&", "#", "<", ">", "=", "+", "-", "*")


def _incomplete(statement):
    """True si la condition en cours n'est pas terminée (opérateur final ou parenthèse ouverte)."""
    segs = statement["segments"]
    depth = sum(t.count("(") + t.count("[") - t.count(")") - t.count("]") for _l, t in segs)
    return depth > 0 or segs[-1][1].rstrip()[-1:] in OPERATOR_CHARS


def _parse_statements(lines):
    """Retourne la liste des blocs {segments, actions, closed, orphan}."""
    statements = []
    current = None
    for n, raw in enumerate(lines):
        if not raw.strip():
            continue
        if raw.lstrip()[0] in "/.":
            continue                                  # commentaire ou reliquat « .L .B .P »
        open_cond = current is not None and not current["closed"]

        # Ligne d'action : indentée par une tabulation (ou par des espaces hors continuation)
        if raw[0] == "\t" or (raw[0] == " " and not (open_cond and _incomplete(current))):
            if raw.startswith("\t\t"):
                continue          # 2 tabulations : suite d'un commentaire de la ligne précédente
            field, off = _first_field(raw)
            if current is None:
                current = {"segments": [], "actions": [], "closed": True, "orphan": n}
                statements.append(current)
            current["actions"].append((n, field, off))
            current["closed"] = True
            continue

        cond, sep, rest = raw.partition("\t")
        starts_op = cond.lstrip()[:1] in OPERATOR_CHARS + (")", "]")
        if open_cond and (_incomplete(current) or starts_op):
            current["segments"].append((n, cond))
        else:
            current = {"segments": [(n, cond)], "actions": [], "closed": False, "orphan": None}
            statements.append(current)
        # Après la tabulation : action si la condition est terminée, sinon commentaire
        if sep and not _incomplete(current) and not rest.startswith("\t"):    # « cond TAB TAB texte » : commentaire
            field, off = _first_field(rest)
            if field.strip():
                current["actions"].append((n, field, len(cond) + 1 + off))
                current["closed"] = True
    return statements


_statements_cache = [None, None]              # dernières lignes analysées et leur résultat


def parse_statements(lines):
    """Instructions du programme (accès public). La vérification, les grafcets, la table des mnémoniques et les
    contrôles par série analysent les mêmes lignes à la suite : le dernier résultat est gardé. Les appelants ne
    modifient pas les instructions retournées."""
    if _statements_cache[0] != lines:
        _statements_cache[1] = _parse_statements(lines)
        _statements_cache[0] = list(lines)
    return _statements_cache[1]


# ----------------------------------------------------------------------
def _gme_functions():
    import mtc_gme
    return mtc_gme.FUNCTIONS


# Programme de GME (1.17.0) : routine USER appelée sans préfixe, « NOM(entrées ; sorties) » ou « NOM(a, b, c) »
RE_ADDR_GME = re.compile(r'^\d+/[A-Za-z]+/\d+$')       # GME : 2/MP/16, 4/CUSEQ/00
RE_BARE_CALL = re.compile(r'^([A-Za-z_$][A-Za-z0-9_$]*)\s*\((.*)\)\s*$')


def _bare_call_args(args_text, decl):
    """Arguments d'un appel GME : sans « ; », le compilateur accepte la virgule entre entrées et sorties
    (MGIL7.MTC : ASSIGNMEASJOB('Jeu', 0, L50)). Retourne le texte à vérifier, avec « ; » si besoin."""
    if args_text is None or ";" in args_text or not decl["out"]:
        return args_text
    parts = _split_top(args_text, ",")
    if len(parts) == len(decl["in"]) + len(decl["out"]):
        cut = len(decl["in"])
        return ",".join(parts[:cut]) + ";" + ",".join(parts[cut:])
    return args_text


def _include_declarations(text, declared, routines, types):
    """Déclarations d'un fichier $include (GME) : noms, routines USER et types, sans contrôle de leurs lignes
    (le fichier n'est pas ouvert dans l'éditeur)."""
    for line in LINE_SPLIT.split(text):
        if not line.strip() or line[0] in " \t./$":
            continue
        mu = RE_USER_DECL.match(line.split("\t")[0])
        if mu:
            ins, outs = _args(mu.group(3))
            ins, outs = [x.upper() for x in ins], [x.upper() for x in outs]
            routines.setdefault(mu.group(2).upper(), {"ret": (mu.group(1) or "").upper(), "in": ins, "out": outs,
                                                      "sig": _sig(ins, outs), "line": -1})
            continue
        names = declared_names(line.split(None, 1)[0])
        ups = [x.upper() for x in names]
        declared.update(ups)
        for text_f, _col in _fields(line)[1:3]:
            if RE_ADDR_GME.match(text_f):
                for nm in ups:
                    types.setdefault(nm, text_f.split("/")[1].upper())
                break


def exclusion_matcher(patterns):
    """Fonction nom -> True si le nom (en majuscules) correspond à l'un des motifs (jokers * ? [] de fnmatch).
    1.17.5 : motifs compilés une fois en une seule expression (même résultat que fnmatchcase motif par motif)."""
    plain = {p for p in patterns if not any(c in p for c in "*?[")}
    wild = [p for p in patterns if p not in plain]
    rx = re.compile("|".join(f"(?:{translate(p)})" for p in wild)) if wild else None
    return lambda name: (name in plain) or (rx is not None and rx.match(name) is not None)


def check_mtc(texts, exclusions=(), rev_pattern=None, check_unused=True, gme=False, include_texts=(),
              decl_only=False):
    """gme : programme de GME (mtc_gme) ; include_texts : [(nom, texte ou None)] des fichiers $include ;
    decl_only : fichier de déclarations d'un GME (appelé par $include) ouvert seul : ni séparateurs, ni R255, ni
    variables inutilisées (elles le sont dans le programme)."""
    re_addr = RE_ADDR_GME if gme else RE_ADDR
    lines = [LINE_SPLIT.split(t) for t in texts]
    patterns = {str(w).strip().upper() for w in exclusions if str(w).strip()} | BUILTIN_NAMES
    match = exclusion_matcher(patterns)

    def is_excluded(name):
        """Nom exclu par l'utilisateur ; les jokers * et ? sont acceptés (ex. R2*)."""
        up = name.upper()
        return match(up)
    problems = []

    # --- Séparateurs « // » : début, entre déclarations et programme, fin ---
    if gme:
        import mtc_gme
        seps = sum(1 for t in range(3) for l in lines[t] if mtc_gme.is_separator(l))
    else:
        seps = sum(1 for t in range(3) for l in lines[t] if RE_SEPARATOR.match(l))
    if decl_only:
        pass
    elif seps == 0:
        problems.append(_problem("error", 0, 0, 0, 0, "chk.sep_missing"))
    elif seps != 3:
        problems.append(_problem("warning", 0, 0, 0, 0, "chk.sep_count", count=seps))

    # --- Déclarations (onglet Déclarations ; onglet Historique hors commentaires) ---
    declared = set()
    first_seen = {}
    routines = {}                     # NOM -> {ret, in, out, sig, line} (déclarations USER:)
    types = {}                        # NOM -> type de carte (BI, BO, NM...)
    records = []                      # déclarations retenues (pour adresses et variables inutilisées)
    if gme:                           # déclarations des fichiers $include (GME)
        for _name, inc_text in include_texts:
            if inc_text is not None:
                _include_declarations(inc_text, declared, routines, types)
    missing = {name.upper() for name, inc_text in include_texts if inc_text is None}
    for tab in (1, 0):
        for n, line in enumerate(lines[tab]):
            if not line.strip() or line[0] in " \t./":
                continue              # vide, suite de description (indentée), directive « . » ou commentaire « / »
            if gme and line[0] == "$":    # directive du compilateur GME : « $include NOM.DEC »
                mi = re.match(r'\$include[ \t]+(\S+)', line, re.IGNORECASE)
                if mi and mi.group(1).upper() in missing:
                    problems.append(_problem("warning", tab, n, mi.start(1), len(mi.group(1)),
                                             "chk.gme_include_missing", name=mi.group(1)))
                continue
            problems += _double_spaces(line.split("\t")[0], tab, n, 0)
            mu = RE_USER_DECL.match(line.split("\t")[0])
            if mu:                                    # USER:[N=]Nom(entrées ; sorties)
                rname = mu.group(2).upper()
                ins, outs = _args(mu.group(3))
                ins, outs = [x.upper() for x in ins], [x.upper() for x in outs]
                length = len(mu.group(0).rstrip())
                if rname in routines:
                    problems.append(_problem("error", tab, n, 0, length, "chk.dup",
                                             name="USER:" + mu.group(2), first=routines[rname]["line"] + 1))
                    continue
                routines[rname] = {"ret": (mu.group(1) or "").upper(), "in": ins, "out": outs,
                                   "sig": _sig(ins, outs), "line": n}
                std = STD_ROUTINES.get(rname)
                if std and not mu.group(1) and (ins, outs) != (std[0], std[1]):
                    problems.append(_problem("warning", tab, n, 0, length, "chk.user_std",
                                             name=mu.group(2), sig=_sig(ins, outs) or "()", std=_sig(*std) or "()"))
                continue
            parts = line.split(None, 1)
            raw_token = parts[0]
            token = RE_ATTR.sub("", raw_token)
            names = declared_names(raw_token)
            if not names:
                continue
            col_tok = max(0, line.find(raw_token))
            ups = [x.upper() for x in names]
            declared.update(ups)
            if token.upper() in first_seen:
                problems.append(_problem("error", tab, n, col_tok, len(raw_token),
                                         "chk.dup", name=token, first=first_seen[token.upper()][1] + 1))
                continue
            first_seen[token.upper()] = (tab, n)

            fields = _fields(line)
            addr = col_addr = None
            for text, col in fields[1:3]:
                if re_addr.match(text):
                    addr, col_addr = text, col
                    break
            if addr:
                for nm in ups:
                    types.setdefault(nm, addr.split("/")[1].upper())
            desc = parts[1].replace(addr, "", 1).strip() if len(parts) > 1 and addr else (parts[1].strip() if len(parts) > 1 else "")
            records.append({"tab": tab, "line": n, "names": tuple(ups), "disp": "/".join(names),
                            "col": col_tok, "len": len(raw_token),
                            "addr": addr, "col_addr": col_addr, "desc": desc})

            # restricteurs
            for m in re.finditer(r"\[([^\]]*)\]", raw_token):
                content = m.group(1)
                if gme:                   # réglages propres au GME : [baud=9600], [par=0] (liaison série)
                    content = ",".join(x for x in content.split(",") if not (
                        re.fullmatch(r"\s*[A-Za-z]+\s*=\s*\d+\s*", x) and x.split("=")[0].strip().upper() not in RESTR_VALUES))
                    if not content.strip():
                        continue
                problems += _check_restrictors(content, names[0], tab, n, col_tok + m.start(), len(m.group(0)))
            # flag associé : DT1/LT1, R100/LR100, DP1/LP1...
            if token.count("/") == 1:
                a, b = token.lstrip("/").split("/")
                ma, mb = RE_ASSOC_BASE.match(a), RE_ASSOC_FLAG.match(b)
                if ma and mb and mb.group(1).upper() != ASSOC_FLAGS[ma.group(1).upper()]:
                    problems.append(_problem("error", tab, n, col_tok, len(raw_token), "chk.assoc_flag",
                                             name=a, flag=b, expected=ASSOC_FLAGS[ma.group(1).upper()]))
            # type de variable : adresse, ou déduit du nom (nT, L, DT, E, R, SA), ou type explicite
            if not addr and not token.upper().startswith("USER:") and not RE_IMPLICIT.match(names[0]):
                explicit = len(fields) > 1 and fields[1][0].upper() in ("REGISTER", "LOGICAL")
                if not explicit:
                    problems.append(_problem("warning", tab, n, col_tok, len(raw_token), "chk.no_type", name=names[0]))

    # --- Indices hors plage des variables internes (R0-R999, L0-L999, SA0-SA99, E0-E999, DT0-DT255) ---
    range_seen = set()

    def index_problem(name, tab, line, col, length):
        up = name.upper()
        m = RE_INDEXED.match(up)
        if m and up not in types and up not in range_seen and int(m.group(2)) > INDEX_MAX[m.group(1).upper()]:
            range_seen.add(up)
            return [_problem("error", tab, line, col, length, "chk.index_range", name=name,
                             max=INDEX_MAX[m.group(1).upper()])]
        return []

    for rec in records:
        for nm in rec["disp"].split("/"):
            problems += index_problem(nm.split(":")[0], rec["tab"], rec["line"], rec["col"], rec["len"])

    # --- Deux variables différentes à la même adresse (ex. 132/BI/01) ---
    addr_seen = {}
    for rec in records:
        if not rec["addr"]:
            continue
        g, kind, bit = rec["addr"].split("/")
        if kind.upper() not in ("BI", "BO", "PIO"):
            continue                  # NM, TM, KD, WD : plusieurs noms possibles pour une même adresse
        key = (int(g), kind.upper(), int(bit))
        first = addr_seen.setdefault(key, rec)
        if first is not rec and first["names"] != rec["names"]:
            problems.append(_problem("error", rec["tab"], rec["line"], rec["col_addr"], len(rec["addr"]),
                                     "chk.dup_addr", addr=rec["addr"], first=first["disp"],
                                     first_line=first["line"] + 1))

    # --- Programme ---
    undeclared = {}
    bad_seq = {}
    steps_set, steps_used = set(), {}
    used = set()

    def note_name(tok, line, col):
        base = tok.split(":")[0]
        if not base or base.isdigit():
            return
        whole = tok.upper() if RE_POSITION.fullmatch(tok) else base.upper()     # SA1:0 = variable entière
        step = RE_STEP.match(base)
        used.add(f"{step.group(1)}T".upper() if step else base.upper())
        used.add(whole)
        problems.extend(index_problem(base, 2, line, col, len(base)))
        if step:
            seq = f"{step.group(1)}T"
            if int(step.group(1)) > 99 or int(step.group(2)) > 99:
                problems.append(_problem("error", 2, line, col, len(base), "chk.step_big", name=base))
            elif declared and seq.upper() not in declared and not is_excluded(seq):
                bad_seq.setdefault(seq, []).append((line, col, len(base)))
            return
        if declared and whole not in declared and base.upper() not in declared and not is_excluded(base) \
                and not is_excluded(whole):
            undeclared.setdefault(whole, []).append((line, col, len(tok) if whole != base.upper() else len(base)))

    for st in parse_statements(lines[2]):
        for line, text in st["segments"]:             # hors commentaires : condition et première zone d'action
            problems += _double_spaces(text, 2, line, 0)
        for line, text, col in st["actions"]:
            problems += _double_spaces(text, 2, line, col)
        if st["segments"]:
            p, operands, info = _scan_condition(st["segments"], types)
            problems += p
            for name, line, col in operands:
                note_name(name, line, col)
                if RE_STEP.match(name.split(":")[0]):
                    steps_used.setdefault(name.upper(), (line, col, len(name)))
            if not st["actions"]:
                line, text = st["segments"][-1]
                stripped = text.rstrip()
                problems.append(_problem("error", 2, line, max(0, len(stripped) - 1), 1 if stripped else 0, "chk.no_action"))
            elif not any(x["sev"] == "error" for x in p) and info["named"] and not info["active"]:
                problems.append(_problem("warning", 2, *info["first"], "chk.no_active"))
        elif st["orphan"] is not None:
            problems.append(_problem("warning", 2, st["orphan"], 0, 0, "chk.action_orphan"))

        for line, field, off in st["actions"]:
            bare = RE_BARE_CALL.match(field.strip()) if gme else None
            if bare and bare.group(1).upper() in routines:        # GME : routine USER appelée sans préfixe
                decl = routines[bare.group(1).upper()]
                col_name = off + (len(field) - len(field.lstrip()))
                args_text = _bare_call_args(bare.group(2), decl)
                if not is_excluded(bare.group(1)):
                    problems += _check_call((bare.group(1), args_text, "USER", line, col_name), routines)
                start = field.index("(")
                masked = RE_QUOTED.sub(lambda q: " " * len(q.group(0)), field[start:])   # libellés 'MJobA'
                for m in re.finditer(r'(?<![A-Za-z0-9_$])[A-Za-z_$][A-Za-z0-9_$]*[0-9][A-Za-z0-9_$]*', masked):
                    note_name(m.group(0), line, off + start + m.start())
                continue
            p, names, step_on, step_off, calls = _scan_action(field, line, off)
            problems += p
            for call in calls:
                if gme and call[2] == "func" and call[0].upper() in _gme_functions():
                    continue                                      # ABS, SIN : fonctions du compilateur GME
                if not is_excluded(call[0]):                      # routine fournie par le système : exclue par l'utilisateur
                    problems += _check_call(call, routines)
            for name, nline, ncol in names:
                note_name(name, nline, ncol)
                if step_off and name == step_off:                 # les étapes ne se remettent pas à zéro
                    problems.append(_problem("error", 2, nline, ncol, len(name), "chk.step_reset", name=name))
            simple = "=" not in field and not RE_CALL.match(field.strip())
            if simple and names and types.get(names[0][0].upper(), types.get(names[0][0].split(":")[0].upper())) == "BI":
                problems.append(_problem("error", 2, names[0][1], names[0][2], len(names[0][0]),
                                         "chk.set_input", name=names[0][0]))
            if step_on:
                steps_set.add(step_on.upper())

    for word, occ in undeclared.items():
        line, col, length = occ[0]
        pb = _problem("warning", 2, line, col, length, "chk.undeclared", name=word, count=len(occ))
        pb["ranges"] = occ[:MAX_RANGES]
        problems.append(pb)
    for seq, occ in bad_seq.items():
        line, col, length = occ[0]
        pb = _problem("warning", 2, line, col, length, "chk.seq_undeclared", name=seq)
        pb["ranges"] = occ[:MAX_RANGES]
        problems.append(pb)
    for name, (line, col, length) in steps_used.items():
        base = name.split(":")[0]
        step = RE_STEP.match(base)
        if step and step.group(2) != "0" and base.upper() not in steps_set:
            problems.append(_problem("warning", 2, line, col, length, "chk.step_never", name=base))

    # --- Variables déclarées mais jamais utilisées (information) ---
    if check_unused and not decl_only:
        commented = set()             # mots des lignes de commentaire du programme (code mis en commentaire)
        for line in lines[2]:
            if line.lstrip().startswith("/"):
                commented.update(w.upper() for w in RE_VAR.findall(line))
        for rec in records:
            names = rec["names"]
            if any(nm in used for nm in names):
                continue
            if all(is_excluded(nm) or RE_SYSTEM_FLAG.match(nm) or RE_EFLAG.match(nm) for nm in names):
                continue                  # les flags E (messages d'erreur) ne sont jamais signalés
            if not rec["desc"] or RE_SPARE.search(rec["desc"]):
                continue              # réserve : « LIBRE », « RESERVE », sans description
            key = "chk.unused_commented" if any(nm in commented for nm in names) else "chk.unused"
            problems.append(_problem("info", rec["tab"], rec["line"], rec["col"], rec["len"],
                                     key, name=rec["disp"]))

    # --- R255 (sur un GME : registre de révision trouvé par son commentaire, voir revision_register) ---
    full = "\n".join(texts)
    reg = revision_register(full, gme)
    rev_text, val = extract_revision(full, reg)
    rx_rev = RE_R255_LINE if reg == "R255" else re.compile(r'\b' + re.escape(reg) + r'\s*[=–\-]', re.IGNORECASE)
    if decl_only:
        pass
    elif rev_text == "N/A":
        problems.append(_problem("warning", 0, 0, 0, 0, "chk.no_r255", reg=reg))
    elif rev_pattern is not None and rev_pattern.fullmatch(val) is None:
        tab, n, col, length = 0, 0, 0, 0
        for t in range(3):
            hit = next(((i, m) for i, l in enumerate(lines[t]) for m in [rx_rev.search(l)] if m), None)
            if hit:
                tab, n, col, length = t, hit[0], hit[1].start(), hit[1].end() - hit[1].start()
                break
        problems.append(_problem("warning", tab, n, col, length, "chk.bad_r255", value=val, reg=reg))

    rank = {"error": 0, "warning": 1, "info": 2}
    problems.sort(key=lambda p: (rank[p["sev"]], p["tab"], p["line"], p["col"]))
    return problems[:MAX_PROBLEMS]
