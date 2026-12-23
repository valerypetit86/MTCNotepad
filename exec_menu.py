"""Aperçu du menu « MTC-Registers/SA » de l'exec (série 86) construit à partir du programme MTC.

Sur l'automate, l'exec liste les registres par groupes : chaque ligne `/' TITRE` de la partie déclarations ouvre un
groupe, `/''` le ferme. Le menu affiche « System registers » puis, dans l'ordre du programme, le titre de chaque
groupe qui contient au moins une déclaration de registre R (vérifié sur MTC448 : 18 groupes, puis « < MORE > »),
puis les groupes d'entrées SA (déduit, à confirmer).
Le titre est repris tel quel, espace de tête comprise.

Partie logique (sans Qt, testée par selftest.py) : parse_groups(), register_menu(), checks(), render_page().
Fenêtre : ExecMenuDialog.
"""
import datetime
import re

import plm_model as pm

COL = 22                 # colonne des entrées (photo MTC448, exec anglais)
COL_FR = 19              # colonne des entrées des exec français (photos MTC358)
FIRST_ROW = 4
PER_PAGE = 19            # « System registers » + 18 groupes sur la première page
ATTR = 0x05              # ambre sur noir (terminal de MTC448)
ATTR_SEL = 0x50          # vidéo inverse
TITLE = "MTC-Registers/SA"            # exec anglais (EXCV11, MTC448)
TITLE_FR = "MTC-REGISTRES/SA"         # exec français (EXCV10, MTC409 / MTC370)
SYSTEM = "System registers"           # entrée propre à l'exec anglais (absente des photos MTC409 / MTC370)
MAX_TITLE = pm.SCREEN_W - COL

_DECL = re.compile(r"^\s*([A-Z]{1,4})(\d+)\b")


OUTSIDE_DECLS = {}        # déclarations hors groupe du dernier parse_all : {"R": [...], "SA": [...]}
_SEQ_DECL = re.compile(r"^\s*(\d+)T\b", re.I)
_ADDR_TYPE = re.compile(r"^\d+/([A-Za-z]+)/\d+")


def parse_all(sections):
    """Groupes /' ... /'' des sections [(onglet, texte)] (historique et déclarations, dans l'ordre du fichier).
    Renvoie (groupes, registres R hors groupe, nombre de SA hors groupe). Un groupe =
    {title, tab, line, kinds{préfixe: n}, regs[], flags (L), seqs (séquences nT), types{BI, BO...}, closed}."""
    from mtc_checker import parse_declaration
    groups, outside, outside_sa = [], [], 0
    OUTSIDE_DECLS.clear()
    cur = None
    for tab, text in sections:
        for i, raw in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n")):
            line = raw.rstrip()
            if line.startswith("/''"):
                if cur is not None:
                    cur["closed"] = True
                cur = None
                continue
            if line.startswith("/'"):
                cur = {"title": line[2:], "tab": tab, "line": i, "kinds": {}, "regs": [], "flags": 0, "seqs": 0,
                       "types": {}, "closed": False, "decls": []}
                groups.append(cur)
                continue
            if line.startswith("/") or line.startswith("//"):
                continue
            if _SEQ_DECL.match(line):
                if cur is not None:
                    cur["seqs"] += 1
                    d = parse_declaration(line)
                    cur["decls"].append({"name": line.split()[0], "comment": d["comment"] if d else "",
                                         "tab": tab, "line": i})
                continue
            m = _DECL.match(line)
            if not m:
                continue
            prefix = m.group(1)
            d = parse_declaration(line)
            decl = {"name": line.split()[0].split("/")[0].split("[")[0], "comment": d["comment"] if d else "",
                    "tab": tab, "line": i}
            if cur is None:
                if prefix == "R":
                    outside.append((f"R{m.group(2)}", tab, i))
                    OUTSIDE_DECLS.setdefault("R", []).append(decl)
                elif prefix == "SA":
                    outside_sa += 1
                    OUTSIDE_DECLS.setdefault("SA", []).append(decl)
                continue
            cur["decls"].append(decl)
            cur["kinds"][prefix] = cur["kinds"].get(prefix, 0) + 1
            if prefix == "R":
                cur["regs"].append(f"R{m.group(2)}")
            elif prefix == "L":
                cur["flags"] += 1
            t = _ADDR_TYPE.match(d["addr"]) if d and d.get("addr") else None
            if t:
                typ = t.group(1).upper()
                cur["types"][typ] = cur["types"].get(typ, 0) + 1
    return groups, outside, outside_sa


def parse_groups(sections):
    """(groupes, registres hors groupe) : voir parse_all."""
    groups, outside, _sa = parse_all(sections)
    return groups, outside


# ---------------------------------------------------------------------------------------------- terminal
# Le type d'afficheur se lit dans le script de génération du dossier (.CSD / .BAT / .CS) :
#   * terminal vidéo 80 x 25 : exec \EXC\EXCVnn.86 et / ou écrans GEM (XGEMnnn, .P86) — MTC317, 352, 409, 448 ;
#   * afficheur deux lignes : tables M512_014, M522_014, M525_014 (MTC033, 459, 441, 492, 500) ;
#   * autres exécutifs (MEX86033, HMAV1_02...) : type inconnu.
# Séries 80 et 90 : toujours deux lignes.
_VIDEO_RE = re.compile(r"(EXCV\d+|XGEM\w*)", re.I)
_LCD_RE = re.compile(r"(M5\d\d_\d+)", re.I)
_SCRIPT_EXT = (".CSD", ".CS", ".BAT", ".SUB", ".CSDS")
EXEC_LANG = {"EXCV11": "en"}          # sinon : français (EXCV10 vérifié ; EXCV05 supposé)
_terminal_cache = {}


def terminal_of(folder):
    """{"kind": "video" | "lcd" | None, "exec": "EXCV10" | "", "lang": "fr" | "en", "why": texte} du dossier."""
    import os
    folder = os.path.abspath(folder or ".")
    try:
        names = os.listdir(folder)
    except OSError:
        names = []
    sig = tuple(sorted((n, os.path.getmtime(os.path.join(folder, n))) for n in names
                       if n.upper().endswith(_SCRIPT_EXT) or n.upper().endswith(".P86")))
    hit = _terminal_cache.get(folder)
    if hit and hit[0] == sig:
        return hit[1]
    exe, video, lcd = "", "", ""
    for n, _m in sig:
        if n.upper().endswith(".P86"):
            video = video or n
            continue
        try:
            with open(os.path.join(folder, n), "rb") as f:
                txt = f.read(200_000).decode("cp850", "replace")
        except OSError:
            continue
        for m in _VIDEO_RE.finditer(txt):
            w = m.group(1).upper()
            if w.startswith("EXCV") and not exe:
                exe = w
            video = video or w
        m = _LCD_RE.search(txt)
        if m and not lcd:
            lcd = m.group(1).upper()
    if video:
        info = {"kind": "video", "exec": exe, "lang": EXEC_LANG.get(exe, "fr"), "why": exe or video}
    elif lcd:
        info = {"kind": "lcd", "exec": "", "lang": "fr", "why": lcd}
    else:
        info = {"kind": None, "exec": "", "lang": "fr", "why": ""}
    _terminal_cache[folder] = (sig, info)
    return info


_ESC_RE = re.compile(r"\x1b.?|[\x00-\x08\x0b-\x1f]")


def has_system_entry(term):
    """Entrée « registres système » : présente sur les exec EXCV07 (MTC358) et EXCV11 (MTC448), absente de la
    photo de MTC409 (EXCV10)."""
    return not term or term.get("exec") != "EXCV10"


def program_title(history, fallback=""):
    """Titre affiché en haut à gauche : ligne « /<codes imprimante>/'TITRE » (MTC409) ou groupe vide « /'TITRE »
    suivi de « /'' » (MTC358, MTC448), dans l'historique et les déclarations ; sinon `fallback` (nom du fichier)."""
    lines = history.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    for k, raw in enumerate(lines):
        clean = _ESC_RE.sub("", raw)
        m = re.match(r"^/+'(?!')(.+)", clean)
        if not m or not m.group(1).strip():
            continue
        if "\x1b" in raw:                             # « /ESC R/'MTC409 ... » : titre avec codes imprimante
            return m.group(1).strip()
        nxt = next((x.strip() for x in lines[k + 1:] if x.strip()), "")
        if nxt.startswith("/''"):                     # groupe vide « /'MTC358 : MMF ... » puis « /'' » (MTC358, MTC448)
            return m.group(1).strip()
    return fallback


# Textes de l'exec. Français : relevés sur les photos de MTC358 (EXCV07) et MTC409 (EXCV10). Anglais : titre
# « MTC-Registers/SA » et « System registers » relevés sur MTC448 (EXCV11) ; les autres textes anglais sont supposés.
TEXTS = {
    "fr": {"main_head": "MODE MTC - MENU PRINCIPAL",
           "main": ["MTC-REGISTRES/SA", "MTC-SEQUENCES/L-FLAGS", "MTC-ENTREE/SORTIE", "DIAGNOSTICS"],
           "regs_out": "REGISTRES NON INCLUS DANS UN GROUPE", "system": "REGISTRES SYSTEME",
           "sa_out": "SA-SWITCHS NON INCLUS DANS UN GROUPE",
           "flags_sys": "FLAGS LOGIQUES SYSTEME", "flags_assoc": "FLAGS ASSOCIES"},
    "en": {"main_head": "MTC MODE - MAIN MENU",
           "main": ["MTC-Registers/SA", "MTC-Sequences/L-flags", "MTC-Input/Output", "Diagnostics"],
           "regs_out": "Registers not included in a group", "system": SYSTEM,
           "sa_out": "SA-switches not included in a group",
           "flags_sys": "System logic flags", "flags_assoc": "Associated flags"},
}
MENU_KEYS = ["regs", "flags", "io", "diag"]          # sous-menus du menu principal, dans l'ordre


def register_menu(groups, lang="en", outside_r=0, outside_sa=0, system=None):
    """Menu « Registres/SA » : [(texte, groupe ou None)].
    [registres hors groupe] [registres système], les groupes qui déclarent des registres R, [SA hors groupe], puis
    les groupes d'entrées SA. Vérifié sur MTC358 (exec français EXCV07 : les deux lignes « NON INCLUS » ne sont
    présentes que s'il y a des registres / SA hors groupe), MTC448 (anglais) et MTC409 (EXCV10 : pas de
    « registres système »). `system` : None = selon la langue (anglais : oui)."""
    t = TEXTS["en" if lang == "en" else "fr"]
    if system is None:
        system = lang == "en"
    head = ([(t["regs_out"], None)] if outside_r else []) + ([(t["system"], None)] if system else [])
    mid = [(t["sa_out"], None)] if outside_sa else []
    return (head + [(g["title"], g) for g in groups if g["regs"]] + mid
            + [(g["title"], g) for g in groups if not g["regs"] and g["kinds"].get("SA")])


def flags_menu(groups, lang="en"):
    """Menu « Séquences/L-flags » (photo MTC358) : flags système, flags associés, groupes de flags L, puis
    groupes de séquences."""
    t = TEXTS["en" if lang == "en" else "fr"]
    return ([(t["flags_sys"], None), (t["flags_assoc"], None)]
            + [(g["title"], g) for g in groups if g["flags"] and not g["regs"]]
            + [(g["title"], g) for g in groups if g["seqs"] and not g["flags"] and not g["regs"]])


def io_menu(groups):
    """Menu « Entrée/Sortie » (photo MTC358) : groupes de sorties BO, puis groupes d'entrées BI."""
    return ([(g["title"], g) for g in groups if g["types"].get("BO")]
            + [(g["title"], g) for g in groups if g["types"].get("BI") and not g["types"].get("BO")])


def main_menu(lang="en"):
    t = TEXTS["en" if lang == "en" else "fr"]
    return [(label, key) for label, key in zip(t["main"], MENU_KEYS)]


def build_menus(texts, lang="en", system=None):
    """{"main": [...], "regs": [...], "flags": [...], "io": [...], "diag": []} d'après les textes des onglets."""
    groups, outside, outside_sa = parse_all([(0, texts[0]), (1, texts[1])])
    out_decls = {k: list(v) for k, v in OUTSIDE_DECLS.items()}
    t = TEXTS["en" if lang == "en" else "fr"]
    regs = register_menu(groups, lang, len(outside), outside_sa, system)
    pseudo = {t["regs_out"]: out_decls.get("R", []), t["sa_out"]: out_decls.get("SA", [])}
    # lignes « non inclus dans un groupe » : groupes virtuels (liste des variables hors groupe)
    regs = [(text, {"title": text, "tab": None, "line": None, "decls": pseudo[text], "regs": [], "kinds": {},
                    "flags": 0, "seqs": 0, "types": {}, "virtual": True}) if g is None and text in pseudo else (text, g)
            for text, g in regs]
    return {"main": main_menu(lang), "regs": regs,
            "flags": flags_menu(groups, lang), "io": io_menu(groups), "diag": [], "_groups": groups,
            "_outside": out_decls}


def variable_entries(group, key="regs"):
    """Écran d'un groupe (touche EX) : les variables du groupe propres au menu (Registres/SA : R, ou SA pour un
    groupe d'entrées SA ; Séquences/L-flags : L, ou séquences ; Entrée/Sortie : toutes) : [(nom, déclaration)]."""
    decls = group.get("decls", [])
    if key == "regs":
        pref = "R" if group.get("regs") else "SA"
        if not group.get("virtual"):
            decls = [d for d in decls if re.match(pref + r"\d", d["name"], re.I)]
    elif key == "flags":
        decls = [d for d in decls if re.match(r"L\d" if group.get("flags") else r"\d+T\b", d["name"], re.I)]
    return [(d["name"], d) for d in decls]


VAR_COL = 2              # écran d'un groupe : colonne du nom (mise en page supposée)


def render_variables(entries, page, selected, values, program="", when=None, title="", entry=""):
    """Écran d'un groupe : « NOM   valeur   commentaire » par ligne, la saisie en cours en bas à gauche."""
    scr = pm.Screen()
    when = when or datetime.datetime.now()
    scr.put(1, 0, program[:56], ATTR)
    scr.put(59, 0, when.strftime("%y-%m-%d") + "    " + when.strftime("%H.%M.%S"), ATTR)
    title = title.strip()[:pm.SCREEN_W]
    scr.put((pm.SCREEN_W - len(title)) // 2, 2, title, ATTR)
    start = page * PER_PAGE
    for k, (name, d) in enumerate(entries[start:start + PER_PAGE]):
        idx = start + k
        value = str(values.get(name.upper(), "0"))
        line = f"{name:<10}{value:>10}   {d.get('comment', '')}"[:pm.SCREEN_W - VAR_COL]
        scr.put(VAR_COL, FIRST_ROW + k, line, ATTR_SEL if idx == selected else ATTR)
        scr.regions.append((VAR_COL, FIRST_ROW + k, max(1, len(line)), 1, (idx, d)))
    if page < pages(entries) - 1:
        scr.put(3, 23, "< MORE >", ATTR)
    return scr


def status_line(scr, entry="", message=""):
    """Ligne du bas : saisie en cours à gauche (« R10_ »), message de l'exec (« E020 Invalid key... »)."""
    if message:
        scr.put(2, 24, message[:pm.SCREEN_W - 3], ATTR)
    elif entry:
        scr.put(2, 24, (entry + "_")[:20], ATTR_SEL)
    return scr


INVALID_KEY = "E020      Invalid key in keyboard input"      # message relevé sur les photos de MTC358
UNKNOWN_VAR = "E021      Variable not found"                  # supposé


def find_variable(menus, name):
    """(clé du menu, entrée du groupe, indice de la variable) de la variable `name` (R10, SA3, L5, E12, T4...),
    cherchée dans les groupes des menus puis dans les variables hors groupe ; None si absente."""
    up = name.strip().upper()
    for key in ("regs", "flags", "io"):
        for idx, (_text, g) in enumerate(menus.get(key, [])):
            if not isinstance(g, dict):
                continue
            for k, d in enumerate(g.get("decls", [])):
                if d["name"].upper() == up:
                    return key, idx, k
    for g in menus.get("_groups", []):
        for k, d in enumerate(g.get("decls", [])):
            if d["name"].upper() == up:
                return None, g, k
    return None


def program_marks(text):
    """Lignes /' ou /'' de la partie programme : [(ligne, titre)]."""
    out = []
    for i, raw in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n")):
        if raw.lstrip().startswith("/'"):
            out.append((i, raw.strip()[2:]))
    return out


_LAST = [None, None]


def analyse_cached(texts):
    """analyse(texts), partagé entre la vérification et le plan pour un même texte (1.17.5). Résultat lu, jamais
    modifié par ses utilisateurs."""
    key = tuple(texts)
    if _LAST[0] != key:
        _LAST[:] = [key, analyse(texts)]
    return _LAST[1]


def analyse(texts):
    """(groupes, registres hors groupe, marques /' du programme) d'après les textes [historique, déclarations,
    programme] des onglets."""
    groups, outside = parse_groups([(0, texts[0]), (1, texts[1])])
    marks = program_marks(texts[2]) if len(texts) > 2 else []
    return groups, outside, marks


def problem_list(groups, outside, marks=()):
    """Remarques au format du contrôle du programme (mtc_checker._problem) : clé de traduction + arguments."""
    def pb(sev, tab, line, length, key, **args):
        return {"sev": sev, "tab": tab, "line": line, "col": 0, "length": length, "key": key, "args": args,
                "ranges": [(line, 0, length)]}
    out = []
    for k, g in enumerate(groups):
        n = len(g["title"]) + 2
        if (g["regs"] or g["kinds"].get("SA")) and len(g["title"]) > MAX_TITLE:
            out.append(pb("warning", g["tab"], g["line"], n, "xm.too_long", title=g["title"].strip(),
                          n=len(g["title"]), max=MAX_TITLE))
        if not g["regs"] and not g["kinds"] and g["tab"] == 1:
            out.append(pb("info", g["tab"], g["line"], n, "xm.empty", title=g["title"].strip()))
        if not g["closed"] and g["kinds"]:
            nxt = groups[k + 1]["title"].strip() if k + 1 < len(groups) else ""
            out.append(pb("info", g["tab"], g["line"], n, "xm.unclosed_next" if nxt else "xm.unclosed",
                          title=g["title"].strip(), next=nxt))
    if len(outside) > 10:                       # programme sans groupes : une seule remarque
        name, tab, line = outside[0]
        out.append(pb("info", tab, line, len(name), "xm.outside_many", n=len(outside),
                      first=", ".join(o[0] for o in outside[:5])))
    else:
        for name, tab, line in outside:
            out.append(pb("info", tab, line, len(name), "xm.outside", var=name))
    for line, title in marks:
        out.append(pb("info", 2, line, len(title) + 2, "xm.in_program", title=title.strip() or "/''"))
    return out


def checks(groups, outside, marks=()):
    """[(gravité, onglet, ligne, message traduit)] pour la fenêtre du menu."""
    from translations import tr
    return [(p["sev"], p["tab"], p["line"], tr(p["key"], **p["args"])) for p in problem_list(groups, outside, marks)]


def describe_line(texts, tab, line, lang="en", system=None):
    """Infobulle d'une ligne /' : place du groupe dans le menu de l'exec (HTML), ou "" si ce n'est pas un titre."""
    from translations import tr
    import html as _html
    groups, _outside, marks = analyse(texts)
    for g in groups:
        if g["tab"] == tab and g["line"] == line:
            entries = build_menus(texts, lang, system)["regs"]
            idx = next((k for k, (_t, gg) in enumerate(entries) if gg is g), None)
            head = f"<b>{_html.escape(tr('xm.tip_title'))}</b> « {_html.escape(g['title'].strip())} »<br>"
            if idx is None:
                body = tr("xm.tip_absent")
            else:
                body = tr("xm.tip_place", page=idx // PER_PAGE + 1, pos=idx % PER_PAGE + 1,
                          n=len(g["regs"]) or g["kinds"].get("SA", 0),
                          what="R" if g["regs"] else "SA")
            return head + _html.escape(body) + f"<br><small><i>{_html.escape(tr('xm.tip_open'))}</i></small>"
    if tab == 2 and any(m[0] == line for m in marks):
        return f"<b>{_html.escape(tr('xm.tip_title'))}</b><br>" + _html.escape(tr("xm.in_program", title=""))
    return ""


def group_at(texts, tab, line, lang="en", system=None):
    """Indice dans le menu « Registres/SA » du groupe dont le titre est à (onglet, ligne), ou None."""
    entries = build_menus(texts, lang, system)["regs"]
    for k, (_t, g) in enumerate(entries):
        if g is not None and g["tab"] == tab and g["line"] == line:
            return k
    return None


def pages(entries):
    return max(1, (len(entries) + PER_PAGE - 1) // PER_PAGE)


def render_page(entries, page, selected, program="", when=None, lang="en", title=None):
    """Écran 80 x 25 d'une page du menu ; `selected` = indice global de l'entrée sous le curseur. Ligne du haut
    (photos MTC358) : titre du programme à gauche, « AA-MM-JJ    HH.MM.SS » à droite ; titre du menu centré."""
    scr = pm.Screen()
    when = when or datetime.datetime.now()
    scr.put(1, 0, program[:56], ATTR)
    scr.put(59, 0, when.strftime("%y-%m-%d") + "    " + when.strftime("%H.%M.%S"), ATTR)
    if title is None:
        title = TITLE if lang == "en" else TITLE_FR
    scr.put((pm.SCREEN_W - len(title)) // 2, 2, title, ATTR)
    col = COL if lang == "en" else COL_FR
    n_pages = pages(entries)
    start = page * PER_PAGE
    for k, (text, group) in enumerate(entries[start:start + PER_PAGE]):
        idx = start + k
        shown = text[:pm.SCREEN_W - col]
        scr.put(col, FIRST_ROW + k, shown, ATTR_SEL if idx == selected else ATTR)
        scr.regions.append((col, FIRST_ROW + k, max(1, len(shown)), 1, (idx, group)))
    if page < n_pages - 1:
        scr.put(3, 23, "< MORE >", ATTR)
    return scr


# ---------------------------------------------------------------------------------------------- fenêtre
# Clavier ASERTI du poste opérateur, relevé sur les photos de MTC358 (coordonnées en pixels de la photo,
# redressée). Le rond gris est la zone tactile ; le cadre et le libellé sont sérigraphiés sur la plaque.
KB_PLATE = (70, 185, 1260, 650)                     # plaque aluminium (x0, y0, x1, y1)
KB_R = 21                                           # rayon des ronds
KB_FRAMES = [                                       # cadres sérigraphiés sans touche propre
    (246, 352, 450, 410),                           # E R T
    (692, 414, 762, 478),                           # L
    (840, 396, 1003, 613),                          # flèches
    (285, 287, 788, 346),                           # bloc SA | CL | EX | SE
]
KB_DIVIDERS = [410, 536, 660]                       # séparations verticales du bloc SA | CL | EX | SE


def _kb_keys():
    """(clé, libellé, cx, cy, cadre ou None, position du libellé : 'in', 'left', 'envoi', None)."""
    keys = []
    row1 = [("MENU", "MENU\nPRINCIPAL", 110, 272), ("PUPITRE", "PUPITRE", 282, 444), ("F1", "FONCTION 1", 454, 616),
            ("F2", "FONCTION 2", 627, 789), ("F3", "FONCTION 3", 800, 963)]
    for key, text, x0, x1 in row1:
        keys.append((key, text, x1 - 31, 242, (x0, 205, x1, 278), "left"))
    keys.append(("MODE", "MODE\nPRODUCTION\n/MTC", 244, 316, (112, 287, 274, 346), "left"))
    for key, x0, x1 in (("SA", 285, 410), ("CL", 410, 536), ("EX", 536, 660), ("SE", 660, 788)):
        keys.append((key, key, x1 - 29, 316, (x0, 287, x1, 346), "left_noframe"))
    keys.append(("CORR", "CORRECTION", 930, 316, (798, 287, 962, 346), "left"))
    keys.append(("ENVOI", "ENVOI", 1102, 252, (1053, 208, 1221, 326), "envoi"))
    for k, c in enumerate("AZERTYUIOP"):
        keys.append((c, c, (144, 211, 280, 346, 414, 486, 553, 623, 692, 762)[k], 382, None, "in"))
    for k, c in enumerate("QSDFGHJKLM"):
        keys.append((c, c, (180, 248, 316, 383, 452, 520, 589, 657, 727, 796)[k], 448, None, "in"))
    for k, c in enumerate(["BLANK1", "W", "X", "C", "V", "B", "N", "BLANK2"]):
        keys.append((c, "" if c.startswith("BLANK") else c, (146, 213, 283, 351, 419, 487, 555, 622)[k], 511, None, "in"))
    keys.append((" ", "ESPACE", 314, 572, (283, 544, 545, 600), "space"))
    for key, text, cx, cy in (("UP", "↑", 921, 433), ("LEFT", "←", 868, 505), ("RIGHT", "→", 966, 505),
                              ("DOWN", "↓", 921, 576)):
        keys.append((key, text, cx, cy, None, "in"))
    pad = ["1", "2", "3", "4", "5", "6", "7", "8", "9", ".", "0", "PM"]
    for k, key in enumerate(pad):
        keys.append((key, "+/-" if key == "PM" else ("•" if key == "." else key),
                     (1047, 1126, 1205)[k % 3], (362, 436, 506, 582)[k // 3], None, "in"))
    return keys


KEYBOARD = _kb_keys()
FRAMED_KEYS = {"E", "R", "T", "L", "SA"}            # touches encadrées : début d'un nom de variable
UNUSED_KEYS = {"F1", "F2", "F3", "BLANK1", "BLANK2"}   # FONCTION 1, 2, 3 : non utilisées


def _dialog_class():
    from PyQt6.QtCore import Qt, QPointF, QRectF
    from PyQt6.QtGui import (QBrush, QColor, QFont, QFontMetricsF, QLinearGradient, QPainter, QPainterPath, QPen,
                             QRadialGradient)
    from PyQt6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton,
                                 QSizePolicy, QSplitter, QVBoxLayout, QWidget)
    from p86_window import ScreenView
    from translations import tr

    class Keyboard(QWidget):
        """Clavier ASERTI du poste opérateur, dessiné d'après les photos de MTC358.

        Seul le rond gris est une zone tactile, comme sur la machine ; cadres et libellés sont sérigraphiés."""

        def __init__(self, on_key, parent=None):
            super().__init__(parent)
            self.on_key = on_key
            self.hover = None
            self.down = None
            self.setMouseTracking(True)
            self.setMinimumHeight(190)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        # --- géométrie : coordonnées photo -> widget
        def _frame(self):
            x0, y0, x1, y1 = KB_PLATE
            pw, ph = x1 - x0 + 24, y1 - y0 + 24
            s = min(self.width() / pw, self.height() / ph)
            ox = (self.width() - pw * s) / 2 - (x0 - 12) * s
            oy = (self.height() - ph * s) / 2 - (y0 - 12) * s
            return s, ox, oy

        def key_at(self, pos):
            s, ox, oy = self._frame()
            x, y = (pos.x() - ox) / s, (pos.y() - oy) / s
            for key, _t, cx, cy, _f, _m in KEYBOARD:
                if (x - cx) ** 2 + (y - cy) ** 2 <= (KB_R + 3) ** 2:
                    return None if key.startswith("BLANK") else key
            return None

        # --- souris
        def mouseMoveEvent(self, event):
            key = self.key_at(event.position())
            if key != self.hover:
                self.hover = key
                self.setCursor(Qt.CursorShape.PointingHandCursor if key else Qt.CursorShape.ArrowCursor)
                self.setToolTip(tr("xm.key_unused") if key in ("F1", "F2", "F3") else "")
                self.update()

        def leaveEvent(self, event):
            self.hover = None
            self.update()

        def mousePressEvent(self, event):
            if event.button() == Qt.MouseButton.LeftButton:
                self.down = self.key_at(event.position())
                self.update()

        def mouseReleaseEvent(self, event):
            key, self.down = self.down, None
            self.update()
            if key and key == self.key_at(event.position()):
                self.on_key(key)

        # --- dessin
        def paintEvent(self, event):
            s, ox, oy = self._frame()
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.fillRect(self.rect(), QColor("#E2C165"))          # pupitre jaune
            p.translate(ox, oy)
            p.scale(s, s)
            x0, y0, x1, y1 = KB_PLATE
            grad = QLinearGradient(x0, y0, x1, y1)
            grad.setColorAt(0, QColor("#CDD0D3"))
            grad.setColorAt(1, QColor("#B4B7BB"))
            p.setPen(QPen(QColor("#7C7F83"), 2))
            p.setBrush(QBrush(grad))
            p.drawRoundedRect(QRectF(x0, y0, x1 - x0, y1 - y0), 6, 6)
            ink = QPen(QColor("#1C1C1C"), 3)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(ink)
            for fx0, fy0, fx1, fy1 in KB_FRAMES:
                p.drawRect(QRectF(fx0, fy0, fx1 - fx0, fy1 - fy0))
            for dx in KB_DIVIDERS:
                p.drawLine(QPointF(dx, 287), QPointF(dx, 346))
            p.setBrush(QColor("#1C1C1C"))
            p.drawEllipse(QPointF(1007, 286), 4, 4)                  # voyant
            label = QFont("Arial Narrow")
            label.setStretch(QFont.Stretch.SemiCondensed)
            for key, text, cx, cy, frame, mode in KEYBOARD:
                if frame and mode in ("left", "envoi", "space"):
                    p.setPen(ink)
                    p.setBrush(Qt.BrushStyle.NoBrush)
                    p.drawRect(QRectF(frame[0], frame[1], frame[2] - frame[0], frame[3] - frame[1]))
                self._draw_round(p, key, cx, cy)
                if not text:
                    continue
                p.setPen(QColor("#1C1C1C"))
                if mode in ("left", "left_noframe"):
                    lines = text.count("\n") + 1
                    label.setPixelSize(17 if lines == 1 else (16 if lines == 2 else 14))
                    p.setFont(label)
                    rect = QRectF(frame[0] + 4, frame[1], cx - KB_R - frame[0] - 8, frame[3] - frame[1])
                    p.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
                elif mode == "envoi":
                    label.setPixelSize(22)
                    p.setFont(label)
                    p.drawText(QRectF(1080, 290, 130, 30), Qt.AlignmentFlag.AlignCenter, "E N V O I")
                elif mode == "space":
                    label.setPixelSize(20)
                    p.setFont(label)
                    p.drawText(QRectF(cx + KB_R, frame[1], frame[2] - cx - KB_R, frame[3] - frame[1]),
                               Qt.AlignmentFlag.AlignCenter, "E S P A C E")
                else:
                    self._draw_engraved(p, text, cx, cy)
            logo = QFont("Arial", 1, QFont.Weight.Black)
            logo.setItalic(True)
            logo.setPixelSize(40)
            p.setFont(logo)
            p.setPen(QColor("#1C1C1C"))
            p.drawText(QRectF(590, 555, 200, 45), Qt.AlignmentFlag.AlignCenter, "ASERTI")
            logo.setPixelSize(12)
            logo.setItalic(False)
            logo.setWeight(QFont.Weight.Bold)
            p.setFont(logo)
            p.drawText(QRectF(620, 598, 160, 16), Qt.AlignmentFlag.AlignCenter, "ELECTRONIC")
            p.end()

        def _draw_round(self, p, key, cx, cy):
            base = QColor("#8F9296")
            if key == self.down:
                base = QColor("#6A7F9E")
            elif key == self.hover:
                base = QColor("#A9B8CE")
            grad = QRadialGradient(QPointF(cx - 6, cy - 7), KB_R * 1.3)
            grad.setColorAt(0, base.lighter(118))
            grad.setColorAt(1, base.darker(112))
            p.setPen(QPen(QColor("#3A3C3F"), 2.5))
            p.setBrush(QBrush(grad))
            p.drawEllipse(QPointF(cx, cy), KB_R, KB_R)
            p.setPen(Qt.PenStyle.NoPen)                               # texture pointillée de la membrane
            p.setBrush(QColor(0, 0, 0, 28))
            for dx in range(-KB_R + 4, KB_R - 2, 5):
                for dy in range(-KB_R + 4, KB_R - 2, 5):
                    if dx * dx + dy * dy < (KB_R - 4) ** 2:
                        p.drawEllipse(QPointF(cx + dx + (dy % 10) / 4, cy + dy), 0.9, 0.9)

        def _draw_engraved(self, p, text, cx, cy):
            font = QFont("Arial", 1, QFont.Weight.Bold)
            font.setPixelSize(26 if len(text) == 1 else 15)
            if text in "↑←→↓":
                font.setPixelSize(30)
            path = QPainterPath()
            w = QFontMetricsF(font).horizontalAdvance(text)
            path.addText(QPointF(cx - w / 2, cy + font.pixelSize() * 0.36), font, text)
            p.setPen(QPen(QColor("#1E1F21"), 1.6))
            p.setBrush(QColor("#B9BCC0"))
            p.drawPath(path)

    class ExecMenuDialog(QDialog):
        def __init__(self, main):
            super().__init__(main)
            self.main = main
            self.setWindowTitle(tr("xm.title"))
            self.resize(1180, 900)
            self.page = 0
            self.selected = 0
            self.entries = []
            self.menu_key = "main"                 # main, regs, flags, io, diag ou group (liste des variables)
            self.menus = {}
            self.group = None                      # groupe affiché (menu_key == "group")
            self.group_parent = ("regs", 0)        # menu et entrée d'où l'on vient
            self.entry = ""                        # saisie en cours (en bas à gauche)
            self.message = ""                      # message de l'exec (ligne du bas)
            self.values = {}                       # valeurs saisies (simulation : rien n'est écrit)
            self.view = ScreenView()
            self.view.parent_window = self
            self.view.object_clicked.connect(self.on_click)
            self.view.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.keyboard = Keyboard(self.press)
            self.btn_prev = QPushButton("◀ " + tr("xm.prev"))
            self.btn_next = QPushButton(tr("xm.next") + " ▶")
            self.btn_prev.clicked.connect(lambda: self.set_page(self.page - 1))
            self.btn_next.clicked.connect(lambda: self.set_page(self.page + 1))
            self.lbl_page = QLabel("")
            self.btn_back = QPushButton("⌂ " + tr("xm.back_main"))
            self.btn_back.setToolTip(tr("xm.back_main_tip"))
            self.btn_back.clicked.connect(lambda: self.press("MENU"))
            btn_refresh = QPushButton(tr("xm.refresh"))
            btn_refresh.clicked.connect(self.refresh)
            from help_popup import help_button     # aide : bouton « ? » (le texte gris sous le clavier était illisible)
            help_btn = help_button(self, tr("xm.title"),
                                   lambda: " ".join(t for t in (tr("xm.note"), tr("xm.keys_note"),
                                                                self.lbl_exec.text()) if t))
            left = QWidget()
            lv = QVBoxLayout(left)
            lv.addWidget(self.view, 3)
            nav = QHBoxLayout()
            nav.addWidget(self.btn_back)
            nav.addWidget(self.btn_prev)
            nav.addWidget(self.lbl_page)
            nav.addWidget(self.btn_next)
            nav.addStretch(1)
            nav.addWidget(btn_refresh)
            nav.addWidget(help_btn)
            lv.addLayout(nav)
            lv.addWidget(self.keyboard, 2)
            self.lbl_exec = QLabel("")             # exec détecté : affiché dans l'aide « ? »
            self.problems = QListWidget()
            self.problems.itemDoubleClicked.connect(self.on_problem)
            right = QWidget()
            rv = QVBoxLayout(right)
            rv.setContentsMargins(0, 0, 0, 0)
            self.lbl_problems = QLabel("")
            rv.addWidget(self.lbl_problems)
            rv.addWidget(self.problems, 1)
            split = QSplitter(Qt.Orientation.Horizontal)
            split.addWidget(left)
            split.addWidget(right)
            split.setSizes([860, 320])
            lay = QVBoxLayout(self)
            lay.addWidget(split)
            self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            self.refresh()

        # ---------------------------------------------------------------- données
        def refresh(self):
            texts = self.main.program_texts()
            import os
            path = getattr(self.main, "current_file_path", "") or ""
            self.term = terminal_of(os.path.dirname(path)) if path else terminal_of("")
            self.lang = self.term["lang"]
            self.prog = program_title((texts[0] + "\n" + texts[1]) if len(texts) > 1 else "",
                                      os.path.splitext(os.path.basename(path))[0])
            groups, outside, marks = analyse(texts)
            self.menus = build_menus(texts, self.lang, has_system_entry(self.term))
            if self.menu_key == "group":
                self.menu_key, sel = self.group_parent
                self.selected = sel
            self.entries = self.menus.get(self.menu_key, [])
            self.page = min(self.page, pages(self.entries) - 1)
            self.selected = max(0, min(self.selected, len(self.entries) - 1))
            self.problems.clear()
            probs = checks(groups, outside, marks)
            for sev, tab, line, msg in probs:
                it = QListWidgetItem({"warning": "⚠ ", "info": "ℹ "}.get(sev, "") + msg)
                it.setForeground(QBrush(QColor("#8A6100" if sev == "warning" else "#1565C0")))
                it.setData(Qt.ItemDataRole.UserRole, (tab, line))
                self.problems.addItem(it)
            n_groups = sum(1 for _t, g in self.menus["regs"] if isinstance(g, dict) and not g.get("virtual"))
            self.lbl_problems.setText(tr("xm.summary", groups=n_groups, problems=len(probs)))
            self.lbl_exec.setText(tr("xm.exec_info", exec=self.term["exec"] or "?",
                                     langue=tr("xm.lang_" + self.lang)))
            self.set_page(self.page)

        # ---------------------------------------------------------------- navigation
        def show_menu(self, key, selected=0):
            """Affiche le menu principal ou un de ses sous-menus."""
            self.menu_key = key
            self.group = None
            self.entries = self.menus.get(key, [])
            self.selected = max(0, min(selected, len(self.entries) - 1))
            self.set_page(self.selected // PER_PAGE)

        def show_group(self, group, parent_key, parent_idx, selected=0):
            """Liste des variables d'un groupe (touche EX sur un groupe, ou recherche d'une variable)."""
            self.group = group
            self.group_parent = (parent_key, parent_idx)
            self.menu_key = "group"
            self.entries = variable_entries(group, parent_key)
            self.selected = max(0, min(selected, len(self.entries) - 1))
            self.set_page(self.selected // PER_PAGE)

        def menu_title(self):
            t = TEXTS["en" if self.lang == "en" else "fr"]
            if self.menu_key == "main":
                return t["main_head"]
            if self.menu_key == "group":
                return self.group["title"] if self.group else ""
            return t["main"][MENU_KEYS.index(self.menu_key)]

        def set_page(self, page):
            n = pages(self.entries)
            self.page = max(0, min(page, n - 1))
            if self.menu_key == "group":
                scr = render_variables(self.entries, self.page, self.selected, self.values, self.prog,
                                       title=self.menu_title())
            else:
                scr = render_page(self.entries, self.page, self.selected, self.prog, lang=self.lang,
                                  title=self.menu_title())
            self.view.set_screen(status_line(scr, self.entry, self.message))
            self.lbl_page.setText(tr("xm.page", page=self.page + 1, pages=n))
            self.btn_prev.setEnabled(self.page > 0)
            self.btn_next.setEnabled(self.page < n - 1)
            self.btn_back.setEnabled(self.menu_key != "main")

        def move(self, delta):
            if not self.entries:
                return
            self.selected = max(0, min(len(self.entries) - 1, self.selected + delta))
            self.set_page(self.selected // PER_PAGE)

        def enter(self):
            """EX : entrée dans le menu ou le groupe sélectionné."""
            if not self.entries:
                return self.invalid()
            _text, target = self.entries[self.selected]
            if self.menu_key == "main":
                if target == "diag":
                    return self.invalid()
                self.show_menu(target)
            elif self.menu_key in ("regs", "flags", "io") and isinstance(target, dict):
                self.show_group(target, self.menu_key, self.selected)
            else:
                self.invalid()

        def up_level(self):
            """MENU PRINCIPAL : remonte d'un niveau, jusqu'au menu principal."""
            if self.menu_key == "group":
                key, idx = self.group_parent
                self.show_menu(key, idx if key != "main" else 0)
            elif self.menu_key != "main":
                self.show_menu("main", MENU_KEYS.index(self.menu_key))

        def send(self):
            """ENVOI : valide la saisie (nom de variable : y aller ; valeur : l'affecter à la variable sélectionnée)."""
            text = self.entry.strip().upper()
            self.entry = ""
            if not text:
                return self.invalid()
            if text[0].isalpha():
                found = find_variable(self.menus, text)
                if found is None:
                    self.message = UNKNOWN_VAR
                    return self.set_page(self.page)
                key, gref, k = found
                if key is None:                    # groupe absent des menus (ex. temporisations) : liste quand même
                    self.show_group(gref, "main", 0, k)
                else:
                    self.show_group(self.menus[key][gref][1], key, gref, k)
                return
            if self.menu_key == "group" and self.entries:
                name = self.entries[self.selected][0].upper()
                self.values[name] = text
                return self.set_page(self.page)
            self.invalid()

        def invalid(self):
            self.message = INVALID_KEY
            self.set_page(self.page)

        def press(self, key):
            """Touche du clavier ASERTI (ou équivalent du clavier du PC)."""
            self.message = ""
            if key == "UP":
                return self.move(-1)
            if key == "DOWN":
                return self.move(1)
            if key == "LEFT":
                return self.move(-PER_PAGE)
            if key == "RIGHT":
                return self.move(PER_PAGE)
            if key == "EX":
                return self.enter()
            if key == "MENU":
                self.entry = ""
                return self.up_level()
            if key == "ENVOI":
                return self.send()
            if key == "CORR":
                self.entry = self.entry[:-1]
                return self.set_page(self.page)
            if key in ("PUPITRE", "MODE"):         # écrans GEM (pupitres, mode production)
                if hasattr(self.main, "open_p86_of_program"):
                    self.main.open_p86_of_program()
                return
            if key in FRAMED_KEYS:                 # SA, L, R, E, T : début d'un nom de variable
                self.entry = key
                return self.set_page(self.page)
            if key == "PM":
                if self.entry and not self.entry[0].isalpha():
                    self.entry = self.entry[1:] if self.entry.startswith("-") else "-" + self.entry
                elif not self.entry:
                    self.entry = "-"
                return self.set_page(self.page)
            if len(key) == 1 and (key.isdigit() or key == "."):
                if len(self.entry) < 12:
                    self.entry += key
                return self.set_page(self.page)
            return self.invalid()                  # autres lettres, FONCTION 1-3, CL, SE

        def keyPressEvent(self, event):
            k = event.key()
            text = event.text().upper()
            mapping = {Qt.Key.Key_Up: "UP", Qt.Key.Key_Down: "DOWN", Qt.Key.Key_Left: "LEFT", Qt.Key.Key_Right: "RIGHT",
                       Qt.Key.Key_PageUp: "LEFT", Qt.Key.Key_PageDown: "RIGHT", Qt.Key.Key_Escape: "MENU",
                       Qt.Key.Key_Backspace: "CORR", Qt.Key.Key_Delete: "CORR"}
            if k in mapping:
                return self.press(mapping[k])
            if k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                return self.press("ENVOI" if self.entry else "EX")
            if text == "S" and self.entry == "":
                return self.press("SA")
            if text and (text.isdigit() or text == "."):
                return self.press(text)
            if text == "-":
                return self.press("PM")
            if text in ("E", "R", "T", "L"):
                return self.press(text)
            if text.isalpha():
                return self.press(text)
            super().keyPressEvent(event)

        # ---------------------------------------------------------------- souris
        def object_tip(self, region):
            idx, group = region
            if isinstance(group, str):
                return tr("xm.tip_submenu") if group != "diag" else tr("xm.tip_diag")
            if group is None:
                return tr("xm.tip_system")
            if self.menu_key == "group":
                return f"<b>{group.get('name', '')}</b><br>{group.get('comment', '')}<br><i>{tr('xm.tip_click')}</i>"
            if group.get("virtual"):
                return tr("xm.tip_count", n=len(group["decls"])) + "<br><i>" + tr("xm.tip_ex") + "</i>"
            n = len(variable_entries(group, self.menu_key))
            return (f"<b>{group['title'].strip()}</b><br>" + tr("xm.tip_count", n=n) + "<br><i>" + tr("xm.tip_ex")
                    + "<br>" + tr("xm.tip_click") + "</i>")

        def on_click(self, region):
            idx, target = region
            self.message = ""
            if isinstance(target, str):            # menu principal : ouvre le sous-menu
                self.selected = idx
                return self.enter()
            self.selected = idx
            self.set_page(self.page)
            if isinstance(target, dict) and target.get("tab") is not None:
                self.main.goto_position(target["tab"], target["line"])
            self.setFocus()

        def on_problem(self, item):
            tab, line = item.data(Qt.ItemDataRole.UserRole)
            self.main.goto_position(tab, line)

    return ExecMenuDialog


def open_dialog(main, select=None):
    """Ouvre le menu de l'exec ; `select` = indice de l'entrée à placer sous le curseur."""
    dlg = getattr(main, "_exec_menu_dlg", None)
    if dlg is None:
        dlg = _dialog_class()(main)
        main._exec_menu_dlg = dlg
    else:
        dlg.refresh()
    if select is not None:                         # Ctrl+clic sur une ligne /' : menu « Registres/SA »
        dlg.show_menu("regs", select)
    elif dlg.menu_key != "main" and not dlg.isVisible():
        dlg.show_menu("main")
    dlg.show()
    dlg.raise_()
    dlg.activateWindow()
    return dlg
