"""
plm_model.py - Analyse des sources PL/M-86 (.P86) des automates MTC : écrans GEM et routines utilisateur.

Module sans interface graphique (testable seul) :
  * tokenize(text)                 -> jetons (commentaires, chaînes, nombres, mots, directives, opérateurs)
  * PlmFile(text, path, v30_root)  -> modèle : constantes LIT, déclarations, chaînes, arbres GEM, routines,
                                      références aux variables MTC (REG(n) = Rn, LF(n) = Ln, EF(n) = En),
                                      problèmes détectés
  * render(model, tree, flags)     -> écran 80 x 25 estimé d'un arbre GEM (caractères + attributs couleur)

Le format des objets GEM et les couleurs viennent des fichiers PRCGEM_R.LIT et VIDRGB_R.LIT de V30_root\\MTC86\\SYS
(recopiés ci-dessous si les fichiers d'inclusion sont introuvables). Le rendu des menus est une estimation.
"""
import os
import re

SCREEN_W, SCREEN_H = 80, 25
MENU_SPACING = 1               # une ligne par entrée de menu (comme les menus de l'exec photographiés sur MTC 448)

KEYWORDS = {
    "ADDRESS", "AND", "AT", "BASED", "BY", "BYTE", "CALL", "CASE", "CAUSE$INTERRUPT", "CHARINT", "COMPACT",
    "DATA", "DECLARE", "DISABLE", "DO", "DWORD", "ELSE", "ENABLE", "END", "EOF", "EXTERNAL", "GO", "GOTO", "HALT",
    "HWORD", "IF", "INITIAL", "INTEGER", "INTERRUPT", "LABEL", "LARGE", "LITERALLY", "MEDIUM", "MINUS", "MOD", "NOT",
    "OFFSET", "OR", "PLUS", "POINTER", "PROCEDURE", "PUBLIC", "QWORD", "REAL", "REENTRANT", "RETURN", "SELECTOR",
    "SHORTINT", "SMALL", "STRUCTURE", "THEN", "TO", "WHILE", "WORD", "XOR",
    # abréviations courantes des programmes MTC (définies par LITERALLY dans DECGEN_R.LIT, MTC.LIT...)
    "DEC", "LIT", "EXT", "PROC",
}
BUILTINS = {"LOW", "HIGH", "DOUBLE", "LENGTH", "LAST", "SIZE", "SHL", "SHR", "ROL", "ROR", "OUTPUT", "INPUT",
            "MOVB", "MOVW", "SETB", "SETW", "TIME", "FIX", "FLOAT", "ABS", "IABS", "SIGNED", "UNSIGN"}
MTC_ARRAYS = {"REG": "R", "LF": "L", "EF": "E"}
MTC_LIMITS = {"REG": 512, "LF": 768, "EF": 512}

# Constantes GEM et couleurs (PRCGEM_R.LIT V8.17, VIDRGB_R.LIT V8.45) : repli si les inclusions sont introuvables
BUILTIN_LIT = {
    "TYPBYTE": "000H", "TYPADDR": "100H", "TYPRMTC": "200H", "TYPFLOT": "300H", "TYPSTRU": "400H",
    "TYPTEXT": "800H", "TYPFOLW": "1000H", "TYPUPDT": "2000H", "TYPEDIT": "4000H", "TYPLAST": "8000H",
    "TYPENTR": "5000H", "TYPIACT": "6000H", "TYPIMTR": "7000H",
    "TYPCPC": "0001H", "TYPDRAW": "0002H", "TYPBITO": "0004H", "TYPBITI": "0008H", "TYPACTI": "0010H",
    "TYPTREE": "0020H", "TYPTITL": "0040H", "TYPMENU": "0041H", "TYPMENV": "0042H", "TYPMENH": "0044H",
    "TYPMENX": "0048H", "TYPGBOX": "0080H", "VALSIGN": "008H",
    "BCKBLK": "00H", "BCKBLU": "20H", "BCKGRN": "10H", "BCKRED": "40H", "BCKBGR": "30H", "BCKVIO": "60H",
    "BCKAMB": "50H", "BCKWHI": "70H", "FORBLK": "0H", "FORBLU": "2H", "FORGRN": "1H", "FORRED": "4H",
    "FORBGR": "3H", "FORVIO": "6H", "FORAMB": "5H", "FORWHI": "7H", "FORFLK": "8H", "BCKFLK": "80H",
    "TRUE": "0FFH", "FALSE": "000H", "RESET": "001H",
    "NOLF": "768", "NOREG": "512", "NOEF": "512",
}
for _i in range(1, 8):
    BUILTIN_LIT[f"DECIMAL{_i}"] = f"{_i}H"
for _i in range(1, 16):
    BUILTIN_LIT[f"ASCLEN{_i}"] = f"0{_i:X}0H"

# Couleurs : bit 0 = vert, bit 1 = bleu, bit 2 = rouge (VIDRGB_R.LIT)
COLOR_NAMES = {0: "noir", 1: "vert", 2: "bleu", 3: "bleu-vert", 4: "rouge", 5: "ambre", 6: "violet", 7: "blanc"}
COLOR_NAMES_EN = {0: "black", 1: "green", 2: "blue", 3: "cyan", 4: "red", 5: "amber", 6: "violet", 7: "white"}
PALETTE = {0: "#000000", 1: "#4CC21E", 2: "#2A7BD0", 3: "#3CC8C8", 4: "#E8502A", 5: "#F2A93B", 6: "#C060C0",
           7: "#F2EAD0"}          # teintes calées sur des photos d'écrans GEM (terminal RGB, FSF 150)


def norm(name):
    """Nom PL/M normalisé : majuscules, sans « $ » (PL/M ignore le $ dans les identificateurs)."""
    return name.upper().replace("$", "")


# ---------------------------------------------------------------------------------------------- jetons
TK_COMMENT, TK_STRING, TK_NUMBER, TK_WORD, TK_DIRECTIVE, TK_OP, TK_SPACE = range(7)
_RE_NUM = re.compile(r"[0-9][0-9A-Fa-f$]*[HhBbOoQqDd]?")
_RE_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_$]*")


def tokenize(text):
    """[(type, début, fin, texte)] couvrant tout le texte (positions en caractères)."""
    out = []
    n = len(text)
    i = 0
    line_start = True
    while i < n:
        c = text[i]
        if c == "\n":
            out.append((TK_SPACE, i, i + 1, c))
            i += 1
            line_start = True
            continue
        if c in " \t\r\x1a\f":
            j = i
            while j < n and text[j] in " \t\r\x1a\f":
                j += 1
            out.append((TK_SPACE, i, j, text[i:j]))
            i = j
            continue
        if c == "$" and line_start:                      # directive de compilation ($INCLUDE, $LARGE...)
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append((TK_DIRECTIVE, i, j, text[i:j]))
            i = j
            continue
        line_start = False
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append((TK_COMMENT, i, j, text[i:j]))
            i = j
            continue
        if c == "'":
            j = i + 1
            while j < n:
                if text[j] == "'":
                    if j + 1 < n and text[j + 1] == "'":
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            out.append((TK_STRING, i, j, text[i:j]))
            i = j
            continue
        if c.isdigit():
            m = _RE_NUM.match(text, i)
            out.append((TK_NUMBER, i, m.end(), m.group(0)))
            i = m.end()
            continue
        if c.isalpha() or c == "_":
            m = _RE_WORD.match(text, i)
            out.append((TK_WORD, i, m.end(), m.group(0)))
            i = m.end()
            continue
        if text.startswith(":=", i) or text.startswith("<>", i) or text.startswith("<=", i) \
                or text.startswith(">=", i):
            out.append((TK_OP, i, i + 2, text[i:i + 2]))
            i += 2
            continue
        out.append((TK_OP, i, i + 1, c))
        i += 1
    return out


def parse_number(s):
    """Nombre PL/M : 1AH (hexadécimal), 101B, 17O / 17Q, 12D ou 12 ; le « $ » est ignoré."""
    s = s.replace("$", "").upper()
    try:
        if s.endswith("H"):
            return int(s[:-1], 16)
        if s.endswith("B") and set(s[:-1]) <= set("01"):
            return int(s[:-1], 2)
        if s[-1:] in ("O", "Q"):
            return int(s[:-1], 8)
        if s.endswith("D") and s[:-1].isdigit():
            return int(s[:-1])
        return int(s)
    except ValueError:
        return None


def blank_comments(text):
    """Texte de même longueur où commentaires et directives sont remplacés par des espaces (sauts de ligne gardés)."""
    chars = list(text)
    for kind, a, b, _t in tokenize(text):
        if kind in (TK_COMMENT, TK_DIRECTIVE):
            for k in range(a, b):
                if chars[k] != "\n":
                    chars[k] = " "
    return "".join(chars)


def split_top(text, start=0, sep=","):
    """Découpe aux séparateurs de premier niveau (hors parenthèses et chaînes) : [(morceau, position)]."""
    parts, depth, cur_start, i, n = [], 0, 0, 0, len(text)
    while i < n:
        c = text[i]
        if c == "'":
            j = i + 1
            while j < n:
                if text[j] == "'":
                    if j + 1 < n and text[j + 1] == "'":
                        j += 2
                        continue
                    break
                j += 1
            i = j + 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        elif c == sep and depth == 0:
            parts.append((text[cur_start:i], start + cur_start))
            cur_start = i + 1
        i += 1
    parts.append((text[cur_start:], start + cur_start))
    return parts


def matching_paren(text, i):
    """Indice de la parenthèse fermante qui correspond à text[i] == '(' (chaînes ignorées), ou -1."""
    depth, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "'":
            j = i + 1
            while j < n and not (text[j] == "'" and not (j + 1 < n and text[j + 1] == "'")):
                j += 2 if text[j] == "'" else 1
            i = j + 1
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


# ---------------------------------------------------------------------------------------------- inclusions
def _ci_find(folder, name):
    """Fichier `name` dans `folder`, sans tenir compte de la casse ; nom DOS 8.3 tronqué accepté."""
    if not folder or not os.path.isdir(folder):
        return None
    wanted = [name.upper()]
    stem, ext = os.path.splitext(name)
    if len(stem) > 8:
        wanted.append((stem[:8] + ext).upper())
    try:
        entries = os.listdir(folder)
    except OSError:
        return None
    for e in entries:
        if e.upper() in wanted:
            return os.path.join(folder, e)
    return None


def ci_path(root, *parts):
    """Chemin sous `root` en retrouvant la casse réelle de chaque partie (utile hors Windows)."""
    cur = root
    for p in parts:
        found = _ci_find(cur, p) if cur and os.path.isdir(cur) else None
        cur = found or os.path.join(cur, p)
    return cur


def attach_map(v30_root, series_folder="MTC86"):
    """Noms logiques UDI (:SYS:, :EXC:...) -> dossiers, d'après ATTACH86.CSD / ATTACH80.CSD de V30_root."""
    out = {}
    if not v30_root:
        return out
    att = _ci_find(v30_root, "ATTACH80.CSD" if series_folder.upper() == "MTC80" else "ATTACH86.CSD")
    if att:
        try:
            with open(att, "rb") as f:
                for raw in f.read().decode("cp437", "replace").splitlines():
                    m = re.match(r"\s*attach\s+:(\w+):\s*=\s*c:[/\\]v30_root[/\\](.*)$", raw.strip(), re.I)
                    if m:
                        out[m.group(1).upper()] = ci_path(v30_root, *[p for p in re.split(r"[/\\]", m.group(2))
                                                                      if p])
        except OSError:
            pass
    out.setdefault("SYS", ci_path(v30_root, series_folder, "SYS"))
    out.setdefault("INC", ci_path(v30_root, series_folder, "USR"))
    out.setdefault("USR", ci_path(v30_root, series_folder, "USR"))
    return out


def resolve_include(spec, base_folder, v30_root):
    """Chemin réel d'une inclusion « :SYS:DECGEN_RMX.LIT » ou « ..\\INCLUDES\\VIDEO.LIT », ou None."""
    spec = spec.strip().strip("'\"")
    m = re.match(r":(\w+):(.*)$", spec)
    if m:
        folder = attach_map(v30_root).get(m.group(1).upper())
        rest = m.group(2)
    else:
        folder, rest = base_folder, spec
    parts = [p for p in re.split(r"[/\\]", rest) if p]
    if not parts or not folder:
        return None
    for p in parts[:-1]:
        if p == "..":
            folder = os.path.dirname(folder)
        elif p != ".":
            sub = _ci_find(folder, p)
            if sub is None:
                return None
            folder = sub
    return _ci_find(folder, parts[-1])


def guess_v30_root(path):
    """Dossier V30_root qui contient le fichier (dossier qui contient UDI.EXE), ou ""."""
    d = os.path.dirname(os.path.abspath(path)) if path else ""
    for _ in range(8):
        if not d:
            break
        if _ci_find(d, "UDI.EXE"):
            return d
        nd = os.path.dirname(d)
        if nd == d:
            break
        d = nd
    return ""


# ---------------------------------------------------------------------------------------------- modèle
class Problem:
    __slots__ = ("sev", "line", "col", "length", "key", "args")

    def __init__(self, sev, line, col, length, key, **args):
        self.sev, self.line, self.col, self.length, self.key, self.args = sev, line, col, length, key, args

    def __repr__(self):
        return f"{self.sev}@{self.line + 1}:{self.key}{self.args}"


class Decl:
    """Une déclaration DECLARE : nom, dimension, type, champs de structure, valeurs DATA / INITIAL."""

    def __init__(self, name, pos):
        self.name, self.pos = name, pos
        self.dim = None              # nombre, "*" ou None
        self.type = ""               # BYTE, WORD, POINTER, STRUCTURE...
        self.fields = []             # noms des champs d'une structure
        self.public = self.external = False
        self.data = None             # [(texte d'un élément, position)]
        self.at = None


class GemObject:
    """Objet d'un arbre GEM : X, Y, COLOR, SUB$COLOR, FLAG$PTR, VTYP, O."""

    def __init__(self, tree, index, values, raw, pos, line):
        self.tree, self.index = tree, index
        self.x, self.y, self.color, self.sub_color, self.flag, self.vtyp, self.obj = values
        self.raw = raw               # textes d'origine des 7 champs
        self.pos, self.line = pos, line

    # --- décodage du type (PRCGEM_R.LIT) ---
    @property
    def kind(self):
        v = self.vtyp if isinstance(self.vtyp, int) else 0
        base = v & 0x0F00
        return {0x000: "byte", 0x100: "addr", 0x200: "rmtc", 0x300: "float", 0x400: "struct",
                0x800: "text"}.get(base, "other")

    def flags(self):
        v = self.vtyp if isinstance(self.vtyp, int) else 0
        return {"follow": bool(v & 0x1000), "update": bool(v & 0x2000), "edit": bool(v & 0x4000),
                "last": bool(v & 0x8000)}

    @property
    def low(self):
        return (self.vtyp & 0xFF) if isinstance(self.vtyp, int) else 0

    @property
    def is_hidden(self):
        return self.x == -1 or self.x == 0xFF


class PlmFile:
    def __init__(self, text, path="", v30_root=None, includes=True, peers=None):
        self.peers = [m for m in (peers or []) if m is not None]   # autres .P86 liés au même GEM
        self.text = text.replace("\x1a", "")
        self.path = path or ""
        self.folder = os.path.dirname(os.path.abspath(path)) if path else ""
        self.v30_root = guess_v30_root(path) if v30_root is None else v30_root
        self.line_starts = [0] + [m.end() for m in re.finditer(r"\n", self.text)]
        self.code = blank_comments(self.text)
        self.lits = {}               # nom normalisé -> texte du LITERALLY
        self.include_names = set()   # noms déclarés dans les fichiers inclus
        self.lit_origin = {}         # nom normalisé -> fichier (ou "") où il est défini
        self.includes = []           # [(spécification, chemin trouvé ou None, ligne)]
        self.decls = {}              # nom normalisé -> Decl
        self.procs = []              # [{name, line, public, external, params}]
        self.module = ""
        self.strings = {}            # nom normalisé -> {name, declared, text, line, pos}
        self.trees = []              # [(nom, [GemObject])]
        self.lists = {}              # nom normalisé -> [éléments évalués] (menus, listes d'actions, boîtes)
        self.lists_raw = {}          # nom normalisé -> [textes d'origine des éléments]
        self.string_tables = {}      # nom normalisé -> {décalage: chaîne} (pupitres GENPUP : @TEXT0(41))
        self.refs = []               # [{var, kind, line, col, length, access, where}]
        self.problems = []
        self._parse(includes)

    # --- positions ---
    def line_of(self, pos):
        lo, hi = 0, len(self.line_starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.line_starts[mid] <= pos:
                lo = mid
            else:
                hi = mid - 1
        return lo

    def col_of(self, pos):
        return pos - self.line_starts[self.line_of(pos)]

    def _problem(self, sev, pos, length, key, **args):
        self.problems.append(Problem(sev, self.line_of(pos), self.col_of(pos), length, key, **args))

    # --- analyse ---
    def _parse(self, includes):
        for m in re.finditer(r"^\s*\$\s*INCLUDE\s*\(([^)]*)\)", self.text, re.I | re.M):
            found = resolve_include(m.group(1), self.folder, self.v30_root) if (self.folder or self.v30_root) else None
            self.includes.append((m.group(1).strip(), found, self.line_of(m.start())))
            if includes and found:
                self._load_lits_from(found, depth=0)
        for k, v in BUILTIN_LIT.items():
            if k not in self.lits:
                self.lits[k] = v
                self.lit_origin.setdefault(k, None)
        self._collect_lits(self.code, "")
        mm = re.search(r"\b([A-Za-z_][\w$]*)\s*:\s*DO\s*;", self.code, re.I)
        if mm:
            self.module = mm.group(1)
        self._parse_procs()
        self._parse_decls()
        self._build_gem()
        self._parse_refs()
        self._checks()

    def _load_lits_from(self, path, depth):
        if depth > 4:
            return
        try:
            with open(path, "rb") as f:
                txt = f.read().decode("cp437", "replace")
        except OSError:
            return
        code = blank_comments(txt.replace("\x1a", ""))
        self._collect_lits(code, path)
        # noms déclarés dans un fichier d'inclusion (NVR409.INC : variables en mémoire non volatile...)
        for m in re.finditer(r"\b(?:DECLARE|DEC)\s+(\(([^)]*)\)|[A-Za-z_][\w$]*)", code, re.I):
            names = m.group(2).split(",") if m.group(2) is not None else [m.group(1)]
            self.include_names |= {norm(n.strip()) for n in names if n.strip()}
        for m in re.finditer(r"\b([A-Za-z_][\w$]*)\s*:\s*(?:PROCEDURE|PROC)\b", code, re.I):
            self.include_names.add(norm(m.group(1)))
        for m in re.finditer(r"^\s*\$\s*INCLUDE\s*\(([^)]*)\)", txt, re.I | re.M):
            sub = resolve_include(m.group(1), os.path.dirname(path), self.v30_root)
            if sub:
                self._load_lits_from(sub, depth + 1)

    def _collect_lits(self, code, origin):
        for m in re.finditer(r"\b([A-Za-z_][\w$]*)\s+(LITERALLY|LIT)\s+'((?:[^']|'')*)'", code, re.I):
            self.lits[norm(m.group(1))] = m.group(3).replace("''", "'")
            self.lit_origin[norm(m.group(1))] = origin

    def _parse_procs(self):
        for m in re.finditer(r"\b([A-Za-z_][\w$]*)\s*:\s*(PROCEDURE|PROC)\b([^;]*);", self.code, re.I):
            attrs = m.group(3).upper()
            params = re.match(r"\s*\(([^)]*)\)", m.group(3))
            self.procs.append({
                "name": m.group(1), "line": self.line_of(m.start(1)), "pos": m.start(1),
                "public": "PUBLIC" in attrs, "external": bool(re.search(r"\bEXT(ERNAL)?\b", attrs)),
                "params": [p.strip() for p in params.group(1).split(",")] if params else [],
            })

    def _statements(self):
        """Instructions DECLARE / DEC : [(texte après le mot-clé, position)]."""
        out = []
        for m in re.finditer(r"\b(DECLARE|DEC)\b", self.code, re.I):
            # le mot doit commencer une instruction (début, ';', ':' d'étiquette, ou DO)
            j = m.start() - 1
            while j >= 0 and self.code[j] in " \t\r\n":
                j -= 1
            if j >= 0 and self.code[j] not in ";:" and not self.code[max(0, j - 1):j + 1].upper() == "DO":
                continue
            k = m.end()
            depth, n = 0, len(self.code)
            while k < n:
                c = self.code[k]
                if c == "'":
                    k += 1
                    while k < n and not (self.code[k] == "'" and not (k + 1 < n and self.code[k + 1] == "'")):
                        k += 2 if self.code[k] == "'" else 1
                elif c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                elif c == ";" and depth <= 0:
                    break
                k += 1
            out.append((self.code[m.end():k], m.end()))
        return out

    def _parse_decls(self):
        for body, start in self._statements():
            for item, ipos in split_top(body, start):
                d = self._parse_item(item, ipos)
                if d is not None:
                    self.decls[norm(d.name)] = d

    def _parse_item(self, item, ipos):
        m = re.match(r"\s*", item)
        i = m.end()
        if i >= len(item):
            return None
        if item[i] == "(":                     # déclaration factorisée (A,B,C) BYTE : seuls les noms comptent
            close = matching_paren(item, i)
            for name, p in split_top(item[i + 1:close], ipos + i + 1):
                nm = name.strip()
                if re.match(r"[A-Za-z_][\w$]*$", nm):
                    d = Decl(nm, p + len(name) - len(name.lstrip()))
                    self.decls[norm(nm)] = d
            return None
        m = re.match(r"([A-Za-z_][\w$]*)", item[i:])
        if not m:
            return None
        d = Decl(m.group(1), ipos + i)
        rest_start = i + m.end()
        rest = item[rest_start:]
        if re.match(r"\s+(LITERALLY|LIT)\b", rest, re.I):
            return None
        m2 = re.match(r"\s*\(\s*(\*|[^()]*)\s*\)", rest)
        if m2:
            dim = m2.group(1).strip()
            d.dim = "*" if dim == "*" else self.eval(dim)
            rest_start += m2.end()
            rest = item[rest_start:]
        mt = re.match(r"\s*(STRUCTURE|BYTE|WORD|DWORD|POINTER|INTEGER|REAL|SELECTOR|ADDRESS|LABEL|HWORD|QWORD)\b",
                      rest, re.I)
        if mt:
            d.type = mt.group(1).upper()
            if d.type == "STRUCTURE":
                p = rest.find("(", mt.end())
                if p >= 0:
                    close = matching_paren(rest, p)
                    d.fields = self._field_names(rest[p + 1:close])
        up = rest.upper()
        d.public = bool(re.search(r"\bPUBLIC\b", up))
        d.external = bool(re.search(r"\bEXT(ERNAL)?\b", up))
        for kw in ("DATA", "INITIAL"):
            km = re.search(r"\b" + kw + r"\s*\(", rest, re.I)
            if km:
                p = km.end() - 1
                close = matching_paren(rest, p)
                if close > p:
                    d.data = split_top(rest[p + 1:close], ipos + rest_start + p + 1)
                break
        am = re.search(r"\bAT\s*\(([^)]*)\)", rest, re.I)
        if am:
            d.at = am.group(1).strip()
        return d

    def _field_names(self, text):
        names = []
        for part, _p in split_top(text):
            part = part.strip()
            if part.startswith("("):
                close = matching_paren(part, 0)
                names += [x.strip() for x in part[1:close].split(",") if x.strip()]
            else:
                m = re.match(r"([A-Za-z_][\w$]*)", part)
                if m:
                    names.append(m.group(1))
        return [norm(n) for n in names]

    # --- évaluation des expressions ---
    def eval(self, expr, depth=0):
        """Valeur d'une expression constante : entier, chaîne, ('ref', NOM), ('mtc', 'REG', n) ou None."""
        expr = expr.strip()
        if not expr or depth > 12:
            return None
        if expr.startswith("'") and expr.endswith("'") and len(expr) >= 2:
            return expr[1:-1].replace("''", "'")
        m = re.match(r"@\s*([A-Za-z_][\w$]*)\s*(?:\(\s*([^()]*)\s*\))?$", expr)
        if m:
            name = norm(m.group(1))
            if name in MTC_ARRAYS and m.group(2) is not None:
                idx = self.eval(m.group(2), depth + 1)
                return ("mtc", name, idx if isinstance(idx, int) else None)
            idx = self.eval(m.group(2), depth + 1) if m.group(2) is not None else None
            return ("ref", m.group(1), idx if isinstance(idx, int) else None)
        toks = [t for t in tokenize(expr) if t[0] != TK_SPACE]
        return self._eval_tokens(toks, depth)

    def _eval_tokens(self, toks, depth):
        vals, ops = [], []
        prec = {"+": 1, "-": 1, "PLUS": 1, "MINUS": 1, "OR": 0, "XOR": 0, "AND": 0, "*": 2, "/": 2, "MOD": 2}

        def apply():
            op = ops.pop()
            b = vals.pop()
            a = vals.pop()
            if not isinstance(a, int) or not isinstance(b, int):
                vals.append(None)
                return
            vals.append({"+": a + b, "-": a - b, "PLUS": a + b, "MINUS": a - b, "*": a * b,
                         "/": a // b if b else None, "MOD": a % b if b else None,
                         "AND": a & b, "OR": a | b, "XOR": a ^ b}[op])

        i, expect_val, neg = 0, True, False
        while i < len(toks):
            kind, _a, _b, t = toks[i]
            up = t.upper()
            if expect_val:
                if t == "-":
                    neg = not neg
                    i += 1
                    continue
                if t == "(":
                    depth_p, j = 1, i + 1
                    while j < len(toks) and depth_p:
                        depth_p += {"(": 1, ")": -1}.get(toks[j][3], 0)
                        j += 1
                    v = self._eval_tokens(toks[i + 1:j - 1], depth + 1)
                    i = j
                elif kind == TK_NUMBER:
                    v = parse_number(t)
                    i += 1
                elif kind == TK_WORD and norm(t) in self.lits:
                    v = self.eval(self.lits[norm(t)], depth + 1)
                    i += 1
                else:
                    return None
                if neg and isinstance(v, int):
                    v = -v
                neg = False
                vals.append(v)
                expect_val = False
            else:
                if up not in prec:
                    return None
                while ops and prec[ops[-1]] >= prec[up]:
                    apply()
                ops.append(up)
                expect_val = True
                i += 1
        while ops and len(vals) >= 2:
            apply()
        return vals[0] if len(vals) == 1 else None

    # --- GEM ---
    def _build_gem(self):
        gem_fields = ["X", "Y", "COLOR", "SUBCOLOR", "FLAGPTR", "VTYP", "O"]
        for key, d in self.decls.items():
            if not d.data:
                continue
            vals = [(self.eval(t), t.strip(), p + len(t) - len(t.lstrip())) for t, p in d.data]
            if d.type == "STRUCTURE" and d.fields == gem_fields:
                objs = []
                for k in range(0, len(vals) - len(vals) % 7, 7):
                    chunk = vals[k:k + 7]
                    v = [x[0] for x in chunk]
                    for idx in (0, 1, 2, 3):
                        if isinstance(v[idx], int) and v[idx] >= 0:
                            v[idx] &= 0xFF
                    obj = GemObject(d.name, k // 7, v, [x[1] for x in chunk], chunk[0][2],
                                    self.line_of(chunk[0][2]))
                    objs.append(obj)
                self.trees.append((d.name, objs))
                if len(vals) % 7:
                    self._problem("error", d.pos, len(d.name), "p86.tree_fields", tree=d.name, n=len(vals))
                if isinstance(d.dim, int) and d.dim != len(objs):
                    # moins d'objets que la dimension : accepté par PL/M (fin du tableau à zéro, jamais lue après
                    # TYP$LAST) ; plus d'objets : refusé à la compilation
                    self._problem("error" if len(objs) > d.dim else "warning", d.pos, len(d.name), "p86.tree_count", tree=d.name, dim=d.dim,
                                  n=len(objs))
            elif d.type == "BYTE" and self._string_table(key, d, vals):
                pass
            else:
                self.lists[key] = [v[0] for v in vals]
                self.lists_raw[key] = [v[1] for v in vals]
        self.trees.sort(key=lambda t: t[1][0].pos if t[1] else 0)

    def _string_table(self, key, d, vals):
        """Tableau d'octets fait de chaînes précédées de leur longueur : 12,'MENU ESSAI  ' ou, dans les
        pupitres générés (GENPUP), plusieurs entrées à la suite 040,'TEXTE 1',040,'TEXTE 2'... désignées
        dans les arbres par @NOM(décalage en octets)."""
        if len(vals) < 2 or not isinstance(vals[0][0], int):
            return False
        entries = []
        offset = 0
        i = 0
        while i < len(vals):
            n = vals[i][0]
            if not isinstance(n, int) or i + 1 >= len(vals) or not isinstance(vals[i + 1][0], str):
                return False
            j = i + 1
            parts = []
            while j < len(vals) and isinstance(vals[j][0], str):
                parts.append(vals[j][0])
                j += 1
            text = "".join(parts)
            entries.append((offset, {"name": d.name, "declared": n, "text": text,
                                     "line": self.line_of(vals[i + 1][2]), "pos": vals[i][2],
                                     "offset": offset}))
            offset += 1 + len(text)
            i = j
        self.strings[key] = entries[0][1]
        if len(entries) > 1:
            self.string_tables[key] = dict(entries)
        return True

    def string_of(self, value):
        """Chaîne désignée par @NOM ou @NOM(décalage) ; None si inconnue."""
        name = self.ref_name(value)
        if not name:
            return None
        key = norm(name)
        idx = value[2] if len(value) > 2 else None
        for m in [self] + self.peers:
            if idx:
                table = m.string_tables.get(key)
                if table:
                    return table.get(idx)
            elif key in m.strings:
                return m.strings[key]
        return None

    def public_names(self):
        return {k for k, d in self.decls.items() if d.public} | {norm(p["name"]) for p in self.procs if p.get("public")}

    def tree(self, name, _peers=True):
        for n, objs in self.trees:
            if norm(n) == norm(name):
                return objs
        if _peers:
            for peer in self.peers:
                objs = peer.tree(name, _peers=False)
                if objs:
                    return objs
        return []

    def tree_file(self, name):
        """Fichier qui définit un arbre (celui-ci ou un fichier lié)."""
        for n, _objs in self.trees:
            if norm(n) == norm(name):
                return self.path
        for peer in self.peers:
            if peer.tree(name, _peers=False):
                return peer.path
        return ""

    def list_of(self, name):
        key = norm(name or "")
        if key in self.lists:
            return self.lists[key]
        for peer in self.peers:
            if key in peer.lists:
                return peer.lists[key]
        return []

    def home_tree(self):
        """Arbre de l'écran d'accueil (INIT$GEM$TREE), sinon le premier arbre."""
        d = self.decls.get("INITGEMTREE")
        if d and d.data:
            v = self.eval(d.data[0][0])
            if isinstance(v, tuple) and v[0] == "ref" and self.tree(v[1]):
                return v[1]
        return self.trees[0][0] if self.trees else ""

    def ref_name(self, value):
        return value[1] if isinstance(value, tuple) and value[0] == "ref" else None

    def is_nul(self, value):
        return isinstance(value, tuple) and value[0] == "ref" and norm(value[1]) == "NULTREE"

    def describe_object(self, o, lang="fr"):
        """Description courte d'un objet GEM (infobulles, aperçu)."""
        en = lang != "fr"
        fl = o.flags()
        kind = o.kind
        parts = []
        if kind == "text":
            s = self.string_of(o.obj)
            parts.append(("text" if en else "texte") + (f" « {s['text'].strip()} »" if s else ""))
            if fl["edit"] and fl["follow"]:
                parts.append("operator choice" if en else "choix de l'opérateur")
        elif kind in ("rmtc", "byte", "addr", "float"):
            width = (o.low >> 4) & 0xF
            target = o.obj
            what = {"rmtc": "register" if en else "registre", "byte": "byte" if en else "octet",
                    "addr": "address" if en else "adresse", "float": "real" if en else "réel"}[kind]
            if isinstance(target, tuple) and target[0] == "mtc":
                what += f" {MTC_ARRAYS[target[1]]}{target[2]}"
            parts.append(what)
            if width:
                parts.append(f"{width} " + ("characters" if en else "caractères"))
            if o.low & 7:
                parts.append(f"{o.low & 7} " + ("decimals" if en else "décimales"))
            if fl["edit"]:
                parts.append("editable" if en else "saisissable")
            elif fl["update"]:
                parts.append("refreshed" if en else "rafraîchi")
        elif kind == "struct":
            low = o.low
            if low & 0x80:
                parts.append("box / clear area" if en else "cadre / effacement de zone")
            elif low & 0x40:
                parts.append({0x41: "menu", 0x42: "vertical menu" if en else "menu vertical",
                              0x44: "horizontal menu" if en else "menu horizontal",
                              0x48: "matrix menu" if en else "menu matrice"}.get(low, "menu"))
            elif low & 0x0C:
                pts = bit_points(self, o)
                what = ("inputs" if en else "voyants d'entrées") if low & 0x08 else \
                       ("outputs" if en else "voyants de sorties")
                parts.append(f"{len(pts)} {what} : " + ", ".join(t for _x, _y, t in pts[:6])
                             + (" …" if len(pts) > 6 else ""))
            elif low & 0x10:
                parts.append("action (flag)" if en else "action (flag)")
            elif fl["edit"] and fl["update"]:
                parts.append("action of the previous choice" if en else "action du choix précédent")
            elif low & 0x20:
                parts.append("sub-tree" if en else "sous-arbre")
            else:
                parts.append("structure")
        if isinstance(o.flag, tuple) and o.flag[0] == "mtc":
            parts.append(("colour depends on " if en else "couleur selon ")
                         + f"{MTC_ARRAYS[o.flag[1]]}{o.flag[2]}")
        if fl["last"]:
            parts.append("last object" if en else "dernier objet")
        pos = "" if o.is_hidden else f" ({o.x}, {o.y})"
        return ", ".join(parts) + pos

    # --- références aux variables MTC ---
    def _parse_refs(self):
        code = self.code
        decl_names = []                     # positions des noms déclarés (« DEC REG(512) DWORD EXTERNAL »)
        for body, start in self._statements():
            for item, ipos in split_top(body, start):
                mm = re.match(r"\s*\(?\s*", item)
                for part, ppos in split_top(item[mm.end():].split(")")[0] if item.lstrip().startswith("(")
                                            else item[mm.end():], ipos + mm.end()):
                    nm = re.match(r"\s*([A-Za-z_][\w$]*)", part)
                    if nm:
                        decl_names.append(ppos + nm.start(1))
                    if not item.lstrip().startswith("("):
                        break
        decl_names = set(decl_names)
        for m in re.finditer(r"(@?)\b(REG|LF|EF)\s*\(\s*([^()]*?)\s*\)", code, re.I):
            if m.start(2) in decl_names:
                continue
            arr = m.group(2).upper()
            idx = self.eval(m.group(3))
            if not isinstance(idx, int):
                continue
            after = code[m.end():m.end() + 3]
            access = "read"
            if m.group(1):
                access = "gem"
            elif re.match(r"\s*=(?!=)", after):
                before = code[:m.start()].rstrip()
                if not before or before[-1] in ";" or re.search(r"\b(THEN|ELSE|DO)$", before, re.I):
                    access = "write"
            self.refs.append({"var": f"{MTC_ARRAYS[arr]}{idx}", "array": arr, "index": idx,
                              "line": self.line_of(m.start(2)), "col": self.col_of(m.start(2)),
                              "length": m.end() - m.start(2), "access": access, "pos": m.start(2)})
        for m in re.finditer(r"\bCALL\s+SMTCL\s*\(\s*([^,()]+)\s*,", code, re.I):
            idx = self.eval(m.group(1))
            if isinstance(idx, int):
                self.refs.append({"var": f"L{idx}", "array": "LF", "index": idx,
                                  "line": self.line_of(m.start(1)), "col": self.col_of(m.start(1)),
                                  "length": len(m.group(1)), "access": "write", "pos": m.start(1)})
        # usage dans les écrans : affiché, saisi, couleur
        for tname, objs in self.trees:
            for o in objs:
                for value, role in ((o.obj, "edit" if o.flags()["edit"] else "show"), (o.flag, "color")):
                    if isinstance(value, tuple) and value[0] == "mtc" and isinstance(value[2], int):
                        for r in self.refs:
                            if r["access"] == "gem" and r["line"] >= o.line and r["var"] == \
                                    f"{MTC_ARRAYS[value[1]]}{value[2]}" and "screen" not in r:
                                r["screen"], r["role"] = tname, role
                                break

    def usage(self):
        """{variable MTC : [(rôle, écran ou routine, ligne)]} ; rôle = show, edit, color, read, write."""
        out = {}
        for r in self.refs:
            role = r.get("role") or ("read" if r["access"] == "gem" else r["access"])
            where = r.get("screen") or self.proc_at(r["line"]) or self.module
            out.setdefault(r["var"], []).append((role, where, r["line"]))
        return out

    def proc_at(self, line):
        best = ""
        for p in self.procs:
            if not p["external"] and p["line"] <= line:
                best = p["name"]
        return best

    # --- contrôles ---
    def _checks(self):
        for key, s in self.strings.items():
            n, txt = s["declared"], s["text"]
            if n == len(txt):
                continue
            if n < len(txt):
                cut = txt[n:]
                if cut.strip():
                    self._problem("warning", s["pos"], len(str(n)), "p86.str_cut", name=s["name"],
                                  declared=n, actual=len(txt), cut=cut)
                else:
                    self._problem("info", s["pos"], len(str(n)), "p86.str_space", name=s["name"],
                                  declared=n, actual=len(txt))
            else:
                self._problem("warning", s["pos"], len(str(n)), "p86.str_short", name=s["name"],
                              declared=n, actual=len(txt))
        known = set(self.decls) | {norm(p["name"]) for p in self.procs} | set(MTC_ARRAYS) | self.include_names
        for peer in self.peers:                      # noms PUBLIC des autres fichiers du même GEM
            known |= peer.public_names()
        for tname, objs in self.trees:
            if objs and not objs[-1].flags()["last"]:
                o = objs[-1]
                self._problem("error", o.pos, len(o.raw[0]), "p86.no_last", tree=tname)
            for o in objs[:-1]:
                if o.flags()["last"]:
                    self._problem("warning", o.pos, len(o.raw[0]), "p86.last_early", tree=tname, n=o.index + 1)
            for o in objs:
                if not o.is_hidden:
                    if isinstance(o.x, int) and not 0 <= o.x < SCREEN_W:
                        self._problem("error", o.pos, len(o.raw[0]), "p86.bad_x", x=o.x)
                    if isinstance(o.y, int) and not 0 <= o.y < SCREEN_H:
                        self._problem("error", o.pos, len(o.raw[0]), "p86.bad_y", y=o.y)
                    w = self.object_width(o)
                    if isinstance(o.x, int) and w and o.x + w > SCREEN_W and o.kind != "struct":
                        self._problem("warning", o.pos, len(o.raw[0]), "p86.overflow", x=o.x, w=w)
                if not isinstance(o.vtyp, int):
                    self._problem("warning", o.pos, len(o.raw[0]), "p86.bad_type", text=o.raw[5])
                for value, raw in ((o.obj, o.raw[6]), (o.flag, o.raw[4])):
                    name = self.ref_name(value)
                    if name and norm(name) not in known:
                        self._problem("error", o.pos, len(o.raw[0]), "p86.unknown_ref", name=name)
        for key, values in self.lists.items():
            d = self.decls[key]
            for v in values:
                name = self.ref_name(v)
                if name and norm(name) not in known:
                    self._problem("error", d.pos, len(d.name), "p86.unknown_ref", name=name)
        for r in self.refs:
            if r["index"] >= MTC_LIMITS[r["array"]] or r["index"] < 0:
                self.problems.append(Problem("error", r["line"], r["col"], r["length"], "p86.bad_index",
                                             var=r["var"], max=MTC_LIMITS[r["array"]] - 1))
        for spec, found, line in self.includes:
            if not found and (self.folder or self.v30_root):
                self.problems.append(Problem("info", line, 0, 0, "p86.include_missing", name=spec))
        self.problems.sort(key=lambda p: ({"error": 0, "warning": 1, "info": 2}[p.sev], p.line, p.col))

    def object_width(self, o):
        if o.kind == "text":
            s = self.string_of(o.obj)
            return len(shown_text(s)) if s else 0
        if o.kind in ("rmtc", "byte", "addr", "float"):
            return (o.low >> 4) & 0xF
        return 0

    def check_against(self, mtc_names):
        """Problèmes supplémentaires : variables R / L / E utilisées ici mais absentes du programme MTC
        (`mtc_names` : noms déclarés ou utilisés dans le programme, en majuscules)."""
        out = []
        seen = set()
        for r in self.refs:
            if r["var"] not in mtc_names and r["var"] not in seen:
                seen.add(r["var"])
                out.append(Problem("warning", r["line"], r["col"], r["length"], "p86.not_in_mtc", var=r["var"]))
        return out


# ---------------------------------------------------------------------------------------------- rendu
class Screen:
    def __init__(self):
        self.chars = [[" "] * SCREEN_W for _ in range(SCREEN_H)]
        self.attrs = [[0x00] * SCREEN_W for _ in range(SCREEN_H)]
        self.edit = [[False] * SCREEN_W for _ in range(SCREEN_H)]
        self.regions = []            # [(x, y, largeur, hauteur, GemObject)]
        self.notes = []

    def put(self, x, y, text, attr, edit=False):
        if not (isinstance(x, int) and isinstance(y, int)) or not 0 <= y < SCREEN_H:
            return
        for k, ch in enumerate(text):
            if 0 <= x + k < SCREEN_W:
                self.chars[y][x + k] = ch if " " <= ch <= "~" or ord(ch) > 160 else "?"
                self.attrs[y][x + k] = attr
                self.edit[y][x + k] = edit

    def fill(self, x, y, w, h, attr):
        for yy in range(max(0, y), min(SCREEN_H, y + h)):
            for xx in range(max(0, x), min(SCREEN_W, x + w)):
                self.chars[yy][xx] = " "
                self.attrs[yy][xx] = attr
                self.edit[yy][xx] = False

    def text_at(self, y):
        return "".join(self.chars[y])


def shown_text(s):
    """Texte réellement affiché : la longueur annoncée en tête fait foi (complété par des espaces)."""
    n = s["declared"] if isinstance(s.get("declared"), int) and s["declared"] >= 0 else len(s["text"])
    return s["text"][:n].ljust(n)


def _attr_of(model, o, flags_on):
    attr = o.color
    if isinstance(o.flag, tuple) and o.flag[0] == "mtc":
        var = f"{MTC_ARRAYS[o.flag[1]]}{o.flag[2]}"
        if var in flags_on:
            attr = o.sub_color
    return attr if isinstance(attr, int) and attr >= 0 else 0x07


def format_value(value, width, decimals):
    if not width:
        return ""
    try:
        v = float(value)
    except (TypeError, ValueError):
        v = 0.0
    s = f"{v / (10 ** decimals):.{decimals}f}" if decimals else str(int(v))
    return s.rjust(width)[-width:]


class BitMark:
    """Voyant d'entrée / sortie TOR dans l'aperçu (état simulé par un clic)."""

    def __init__(self, parent, x, y, label):
        self.parent, self.x, self.y, self.label = parent, x, y, label
        self.line, self.tree = parent.line, parent.tree
        self.is_input = bool(parent.low & 0x08)
        self.key = (norm(parent.tree), x, y)


def first_choice(model, tree_name):
    """Premier texte « choix de l'opérateur » (TYP$TEXT+TYP$FOLW+TYP$EDIT) : ligne sous le curseur à l'affichage."""
    for o in model.tree(tree_name):
        fl = o.flags()
        if o.kind == "text" and fl["edit"] and fl["follow"] and not o.is_hidden:
            return o
    return None


def render(model, tree_name, flags_on=(), values=None, depth=0, bits_on=(), selected=None):
    """Écran estimé d'un arbre GEM. `flags_on` : variables L à 1 (couleurs), `values` : {"R332": 12},
    `bits_on` : clés BitMark.key des voyants allumés, `selected` : choix sous le curseur (None = le premier)."""
    scr = Screen()
    values = values or {}
    if selected is None:
        selected = first_choice(model, tree_name)
    _render_into(model, scr, tree_name, set(flags_on), values, depth, set(bits_on), selected)
    return scr


def _render_into(model, scr, tree_name, flags_on, values, depth, bits_on=frozenset(), selected=None):
    objs = model.tree(tree_name)
    for o in objs:
        if o.kind == "struct" and not o.low & 0x40 and o.low & 0x0C:     # TYP$BITI / TYP$BITO
            for x, y, label in bit_points(model, o):
                mark = BitMark(o, x, y, label)
                scr.put(x, y, BIT_MARK, BIT_ATTR_ON if mark.key in bits_on else BIT_ATTR_OFF)
                scr.regions.append((x, y, 1, 1, mark))
            continue
        if o.is_hidden or not isinstance(o.x, int) or not isinstance(o.y, int):
            continue
        attr = _attr_of(model, o, flags_on)
        kind = o.kind
        fl = o.flags()
        if kind == "struct":
            low = o.low
            target = model.ref_name(o.obj)
            if low & 0x80:                                       # GBOX : zone effacée de la taille de la boîte
                box = model.list_of(target)
                w = box[0] if box and isinstance(box[0], int) else SCREEN_W - o.x
                h = box[1] if len(box) > 1 and isinstance(box[1], int) else SCREEN_H - o.y
                scr.fill(o.x, o.y, w, h, attr)
            elif low & 0x40:                                     # menu : liste (texte, arbre)
                items = model.list_of(target)
                row = 0
                width = 0
                for k in range(0, len(items) - 1, 2):
                    if model.is_nul(items[k]):
                        break
                    s = model.string_of(items[k])
                    if s:
                        text = shown_text(s)
                        if low == 0x44:                         # menu horizontal
                            scr.put(o.x + width, o.y, text, attr)
                            width += len(text) + 2
                        else:
                            scr.put(o.x, o.y + row * MENU_SPACING, text, attr)
                            width = max(width, len(text))
                        row += 1
                h = 1 if low == 0x44 else max(1, (row - 1) * MENU_SPACING + 1)
                scr.regions.append((o.x, o.y, max(width, 1), h, o))
                if low != 0x44 and row > 1:
                    scr.notes.append("menu")
            continue
        if kind == "text":
            s = model.string_of(o.obj)
            text = shown_text(s) if s else "?"
            if o is selected and isinstance(attr, int):      # ligne sous le curseur : vidéo inverse
                attr = ((attr & 0x07) << 4) | ((attr >> 4) & 0x07)
            scr.put(o.x, o.y, text, attr)
            scr.regions.append((o.x, o.y, len(text), 1, o))
            continue
        width = (o.low >> 4) & 0xF
        var = None
        if isinstance(o.obj, tuple) and o.obj[0] == "mtc":
            var = f"{MTC_ARRAYS[o.obj[1]]}{o.obj[2]}"
        text = format_value(values.get(var, 0), width, o.low & 7)
        scr.put(o.x, o.y, text, attr, edit=fl["edit"])
        scr.regions.append((o.x, o.y, max(width, 1), 1, o))


BIT_MARK = "\u25A0"             # voyant d'une entrée / sortie TOR
BIT_ATTR_ON = 0x05              # jaune (ambre) : à 1, d'après l'écran de la FSF 150
BIT_ATTR_OFF = 0x04             # rouge : à 0


def bit_points(model, o):
    """Voyants d'un objet TYP$BITI / TYP$BITO : liste (X, Y, BI|BO) terminée par -1 -> [(x, y, texte)]."""
    key = norm(model.ref_name(o.obj) or "")
    vals = model.list_of(key)
    raw = next((m.lists_raw[key] for m in [model] + model.peers if key in m.lists_raw), [])
    out = []
    for k in range(0, len(vals) - 2, 3):
        x, y = vals[k], vals[k + 1]
        if not isinstance(x, int) or not isinstance(y, int) or x < 0 or x == 0xFF:
            break
        out.append((x, y, raw[k + 2] if k + 2 < len(raw) else ""))
    return out


def links_of(model, tree_name):
    """Arbres atteignables depuis un arbre (entrées de menu) : [(texte, arbre)]."""
    out = []
    for o in model.tree(tree_name):
        if o.kind == "struct" and o.low & 0x40:
            items = model.list_of(model.ref_name(o.obj))
            for k in range(0, len(items) - 1, 2):
                if model.is_nul(items[k]):
                    break
                s = model.string_of(items[k])
                t = model.ref_name(items[k + 1])
                if t and model.tree(t):
                    out.append(((s["text"].strip() if s else t), t))
    return out


def flags_of_tree(model, tree_name):
    """Variables L dont dépend la couleur des objets d'un arbre (pour l'aperçu)."""
    out = []
    for o in model.tree(tree_name):
        if isinstance(o.flag, tuple) and o.flag[0] == "mtc":
            v = f"{MTC_ARRAYS[o.flag[1]]}{o.flag[2]}"
            if v not in out:
                out.append(v)
    return out


_PEER_CACHE = {}


def folder_peers(path, v30_root=None):
    """Modèles des autres .P86 du dossier (même GEM : ils sont liés ensemble par LINK86), mis en cache."""
    folder = os.path.dirname(os.path.abspath(path))
    out = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for n in names:
        p = os.path.join(folder, n)
        if not n.upper().endswith(".P86") or os.path.normcase(p) == os.path.normcase(os.path.abspath(path)):
            continue
        try:
            key = (os.path.normcase(p), os.path.getmtime(p), os.path.getsize(p))
        except OSError:
            continue
        m = _PEER_CACHE.get(key)
        if m is None:
            try:
                text, _e, _l, _f = read_source(p)
                m = PlmFile(text, p, v30_root)
            except Exception:
                continue
            _PEER_CACHE[key] = m
        out.append(m)
    return out


def read_source(path):
    """(texte, encodage, fin de ligne, fin de fichier Ctrl-Z) d'un fichier source DOS."""
    with open(path, "rb") as f:
        raw = f.read()
    eof = raw.endswith(b"\x1a")
    if eof:
        raw = raw.rstrip(b"\x1a")
    for enc in ("utf-8", "cp850"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    eol = "\r\n" if b"\r\n" in raw else ("\n" if b"\n" in raw else "\r\n")
    return text, enc, eol, eof


def write_source(path, text, encoding, eof=False):
    """Écrit le fichier de façon sûre (fichier temporaire, puis remplacement)."""
    data = text.encode(encoding, "replace")
    if eof:
        data += b"\x1a"
    tmp = path + ".tmp~"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)
