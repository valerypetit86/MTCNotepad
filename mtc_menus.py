"""Aperçu des menus de l'écran de l'automate (1.14.0), tels que le MTC les construit à partir des déclarations.

D'après « How to write PL/MTC programs », MTC Declaration Defined Menus :
  - le texte affiché pour une variable est celui placé entre apostrophes dans le commentaire de sa déclaration
    (« R100  'Start pos'ition » s'affiche « R100 <valeur> Start pos ») ; une apostrophe non refermée prend la fin du
    commentaire ; 63 caractères au plus ;
  - une ligne de commentaire de la partie déclarations qui contient un texte entre apostrophes (« /'POSITIONS' »)
    est un titre : les variables qui suivent forment un groupe, une entrée du menu ;
  - MTC86 / MTC90 : menu principal Registres/SA, Flags L/Séquences, Entrées/Sorties, Diagnostic ; les registres
    et SA sans titre vont dans « Registres non groupés », R0-R99 dans « Registres système » ; les entrées / sorties
    sans titre dans « Entrées non groupées » / « Sorties non groupées » ;
  - MTC80 : le menu principal est la liste des titres (registres, SA, flags E), plus « Registres système » et
    « Registres non groupés » ; texte affiché pour E, SA et R seulement.
Logique pure, sans Qt.
"""
import re

from mtc_tools import declaration_texts, parse_declaration, LINE_SPLIT

MAX_TEXT = 63


def shown_text(comment):
    """Texte affiché par l'automate : les morceaux entre apostrophes, mis bout à bout."""
    c = comment or ""
    if "'" not in c:
        return ""
    parts = c.split("'")
    pieces = [parts[i] for i in range(1, len(parts), 2)]       # entre apostrophes ; la dernière, non refermée,
                                                                  # prend la fin du commentaire
    text = " ".join(p.strip() for p in pieces if p.strip())
    return text[:MAX_TEXT]


def _heading(line):
    """Titre d'un groupe : ligne de commentaire « / » (pas « // ») contenant un texte entre apostrophes."""
    if not re.match(r"^/[ \t]*'", line) or line.startswith("//"):
        return ""
    return shown_text(line[1:]).strip(" *-=_") or ""


def _kind(name, addr):
    up = name.upper()
    m = re.match(r'^\d+/([A-Za-z]+)/', addr or "")
    if m:
        t = m.group(1).upper()
        if t in ("BI", "MI"):
            return "in"
        if t in ("BO", "MO"):
            return "out"
        return "other"
    if re.fullmatch(r'SA\d+(:\d+)?', up):
        return "sa"
    if re.fullmatch(r'R\d+', up):
        return "r"
    if re.fullmatch(r'E\d+', up):
        return "e"
    if re.fullmatch(r'L\d+', up):
        return "l"
    if re.fullmatch(r'\d+T', up):
        return "t"
    return "other"


def declared_items(texts):
    """[(titre du groupe ou "", nom, adresse, texte affiché, onglet, ligne)] dans l'ordre du fichier."""
    out = []
    for tab, text in declaration_texts(texts):
        group = ""
        for n, raw in enumerate(LINE_SPLIT.split(text)):
            if raw.startswith("/"):
                h = _heading(raw)
                if h:
                    group = h
                continue
            if raw[:5].upper() == "USER:":
                continue
            d = parse_declaration(raw)
            if not d:
                continue
            q = raw.find("'")                         # texte affiché : depuis la première apostrophe
            out.append((group, d["names"][0], d["addr"], shown_text(raw[q:]) if q >= 0 else "", tab, n))
    return out


def operator_menus(texts, series):
    """[(entrée du menu principal, [(sous-menu, [(nom, texte, onglet, ligne)])])] selon la série."""
    items = declared_items(texts)

    def entry(name, text, tab, line):
        return (name, text, tab, line)

    def grouped(kinds, sys_regs=False, nogroup_label="", nogroup_by_kind=None):
        groups, order = {}, []
        for group, name, addr, text, tab, line in items:
            k = _kind(name, addr)
            if k not in kinds:
                continue
            if sys_regs and k == "r" and int(re.sub(r'\D', '', name) or 0) < 100:
                key = "@sys"
            elif group:
                key = group
            else:
                key = "@none:" + (nogroup_by_kind or {}).get(k, nogroup_label)
            if key not in groups:
                groups[key] = []
                order.append(key)
            groups[key].append(entry(name, text, tab, line))
        out = []
        for key in order:
            if key.startswith("@"):
                continue
            out.append((key, groups[key]))
        for key in order:
            if key == "@sys":
                out.append(("menu.sys_regs", groups[key]))
        for key in order:
            if key.startswith("@none:"):
                out.append((key[6:], groups[key]))
        return out

    if series == "80":
        regs = grouped({"r", "sa", "e"}, sys_regs=True, nogroup_by_kind={"r": "menu.no_group_r",
                                                                        "sa": "menu.no_group_sa",
                                                                        "e": "menu.no_group_e"})
        return [("menu.main_80", regs)]
    regs = grouped({"r", "sa"}, sys_regs=True, nogroup_by_kind={"r": "menu.no_group_r", "sa": "menu.no_group_sa"})
    # flags et séquences : présentés en vue d'ensemble, sans les titres des déclarations
    flags = [(lab, [entry(n, t, tb, ln) for g, n, a, t, tb, ln in items if _kind(n, a) == k])
             for k, lab in (("l", "menu.flags"), ("e", "menu.events"), ("t", "menu.sequences"))]
    flags = [(lab, ents) for lab, ents in flags if ents]
    io = grouped({"in", "out"}, nogroup_by_kind={"in": "menu.no_group_in", "out": "menu.no_group_out"})
    return [("menu.regs_sa", regs), ("menu.flags_seq", flags), ("menu.io", io), ("menu.diag", [])]
