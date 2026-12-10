"""
Extraction et mise en page des grafcets d'un programme MTC (aucune dépendance à l'interface).

Une séquence « 1T » contient les étapes 1T0, 1T1, 1T2... (étape 0 = repos / étape initiale).
Une transition est un bloc dont une action active l'étape kTm alors que la condition contient
l'étape kTj de la même séquence (j -> m). La condition complète est la réceptivité.

extract_grafcets(texte_programme, textes_declarations) -> {séquence: Grafcet}
layout(grafcet) -> primitives de dessin (étapes, transitions, étiquettes) en coordonnées de scène.
"""
import re

from mtc_checker import LINE_SPLIT, parse_statements

RE_STEP_REF = re.compile(r'(?<![A-Za-z0-9_$:])(\\?)\s*(\d+)[Tt](\d+)(?![A-Za-z0-9_$])')
RE_STEP_NAME = re.compile(r'^(\d+)[Tt](\d+)$')


def step_name(seq, n):
    return f"{seq}T{n}"


def parse_step(word):
    """'1t5' -> (1, 5) ; sinon None."""
    m = RE_STEP_NAME.match(word.strip())
    return (int(m.group(1)), int(m.group(2))) if m else None


class Grafcet:
    def __init__(self, seq):
        self.seq = seq
        self.name = ""                 # description de la déclaration « 1T »
        self.decl = ""                 # déclaration complète (« 1T  description ») ; vide si non déclarée
        self.steps = {}                # n -> {"line": première ligne utile, "activated": bool, "used": bool}
        self.transitions = []          # dict(src, dst, recept, line, cross_in, cross_out)
        self.forcings = []             # activations sans étape source (initialisation, forçage)
        self.blocks = []               # blocs (srcs, dsts, recept) : ET si plusieurs sources ou cibles
        self.free_actions = []         # actions conditionnées seulement par des étapes non actives (\1T0 & …)

    def step(self, n):
        return self.steps.setdefault(n, {"line": None, "activated": False, "used": False, "actions": []})

    def touch(self, n, line, activated=False, used=False):
        s = self.step(n)
        if s["line"] is None or (activated and not s["activated"]):
            s["line"] = line
        s["activated"] |= activated
        s["used"] |= used

    # --- analyse -------------------------------------------------------
    def successors(self):
        out = {}
        for t in self.transitions:
            out.setdefault(t["src"], []).append(t["dst"])
        return out

    def reachable(self):
        """Étapes atteignables depuis l'étape 0 (étape initiale) ou depuis un forçage."""
        succ = self.successors()
        todo = [0] + [f["dst"] for f in self.forcings]
        seen = set()
        while todo:
            n = todo.pop()
            if n in seen:
                continue
            seen.add(n)
            todo.extend(succ.get(n, []))
        return seen

    def dead_ends(self):
        succ = self.successors()
        return {n for n in self.steps if n != 0 and n not in succ}


def _clean(text):
    return re.sub(r"\s+", " ", text).strip()


def action_items(acts, comment="", comment_line=None):
    """Lignes du rectangle d'actions d'une étape : commentaire d'étape en tête (« / 3T20 : … ») ; les actions de
    même condition regroupées (« condition ⇒ YV1, YV2 ») ; une ligne trop longue continue sur la suivante plutôt
    que d'être coupée ; au-delà de ACT_MAXLINES lignes, « … (+n) »."""
    items = []
    if comment:
        txt = "« " + comment + " »"
        items.append({"text": txt if len(txt) <= ACT_MAXCHARS else txt[:ACT_MAXCHARS - 2] + "…»", "action": "",
                      "cond": "", "comment": comment, "line": comment_line, "kind": "comment"})
    groups = []                                   # [cond, [actions]] dans l'ordre d'apparition
    for a in acts:
        for gr in groups:
            if gr[0] == a["cond"] and a["cond"]:
                gr[1].append(a)
                break
        else:
            groups.append([a["cond"], [a]])
    lines = []
    for cond, members in groups:
        head = (cond + " ⇒ ") if cond else ""
        cur, cur_members = head, []
        for a in members:
            piece = a["text"]
            sep = ", " if cur_members else ""
            if cur_members and len(cur) + len(sep) + len(piece) > ACT_MAXCHARS:
                lines.append((cur, cond, cur_members))
                cur, cur_members, sep = " " * min(len(head), 4) + "  ", [], ""
            cur += sep + piece
            cur_members.append(a)
        lines.append((cur, cond, cur_members))
    def eqs(members):
        """Équations complètes du programme (étape comprise), une par condition : [(condition, actions)]."""
        out = []
        for a in members:
            full = a.get("full", a["cond"])
            if out and out[-1][0] == full:
                out[-1][1].append(a["text"])
            else:
                out.append((full, [a["text"]]))
        return [(c, ", ".join(t)) for c, t in out]

    room = ACT_MAXLINES - len(items)
    for k, (txt, cond, members) in enumerate(lines):
        if k >= room and len(lines) > room:
            rest = [a for _t, _c, ms in lines[k:] for a in ms]
            items.append({"text": f"… (+{len(rest)})", "action": "", "cond": "",
                          "comment": "\n".join(((a["cond"] + " ⇒ ") if a["cond"] else "") + a["text"] for a in rest),
                          "line": rest[0]["line"], "eqs": eqs(rest)})
            break
        short = txt if len(txt) <= ACT_MAXCHARS + 6 else txt[:ACT_MAXCHARS + 5] + "…"
        items.append({"text": short, "action": ", ".join(a["text"] for a in members), "cond": cond,
                      "comment": "\n".join(a["comment"] for a in members if a["comment"]),
                      "line": members[0]["line"], "eqs": eqs(members)})
    return items


RE_STEP_COMMENT = re.compile(r'^\s*/\s*(\d+)[Tt](\d+)\s*:\s*(.*?)\s*$')


def extract_grafcets(programme, declarations=()):
    descr = {}
    decls = {}
    for text in declarations:
        for raw in LINE_SPLIT.split(text):
            if not raw.strip() or raw[0] in " \t./":
                continue
            fields = [x.strip() for x in raw.split("\t") if x.strip()]
            if not fields:
                continue
            m = re.match(r'^(\d+)[Tt]$', fields[0])
            if m and int(m.group(1)) not in descr:
                desc = " ".join(fields[1:]).lstrip("' ").strip()
                descr[int(m.group(1))] = desc
                decls[int(m.group(1))] = f"{fields[0]}  {desc}".strip()

    graphs = {}

    def graph(seq):
        if seq not in graphs:
            g = Grafcet(seq)
            g.name = descr.get(seq, "")
            g.decl = decls.get(seq, "")
            graphs[seq] = g
        return graphs[seq]

    lines = LINE_SPLIT.split(programme)
    for st in parse_statements(lines):
        cond_line = st["segments"][0][0] if st["segments"] else None
        cond = _clean(" ".join(t for _l, t in st["segments"]))
        matches = list(RE_STEP_REF.finditer(cond))
        refs = [(bool(m.group(1)), int(m.group(2)), int(m.group(3))) for m in matches]
        for neg, k, j in refs:
            graph(k).touch(j, cond_line, used=True)

        # actions (hors activations d'étapes) : rattachées à la première étape citée dans la condition
        owner = next((m for m in matches if not m.group(1)), None)
        # étapes qui portent les actions : la première étape citée, plus chaque autre étape qui n'apparaît plus dans
        # la condition affichée (« (1T1 # 1T15) & L103 » : L102 sur 1T1 et sur 1T15)
        owners = []
        if owner is not None:
            owners.append((int(owner.group(2)), int(owner.group(3))))
            shown = display_receptivity(cond, owner.group(0).lstrip("\\ "))
            for m in matches:
                k2, j2 = int(m.group(2)), int(m.group(3))
                if m.group(1) or (k2, j2) in owners:
                    continue
                if not re.search(r'(?<![0-9A-Za-z_$])' + step_name(k2, j2) + r'(?![0-9A-Za-z_$])', shown, re.I):
                    owners.append((k2, j2))
        for ok, oj in owners:
            # condition de l'action sans l'étape qui la porte : « (3T1 # 3T2) & SQA5 » sur 3T1 -> « SQA5 »
            rest = display_receptivity(cond, step_name(ok, oj))
            if rest == "=1":
                rest = ""
            for line, field, _off in st["actions"]:
                f = field.strip()
                ms = re.match(r'^(\\?)\s*(\d+)[Tt](\d+)$', f)
                if not f or (ms and int(ms.group(2)) == ok):
                    continue                                 # étape de la même séquence : c'est une transition
                # étape d'une autre séquence (« 3T1 » activée depuis 2T9) : écrite dans les actions de l'étape
                parts = lines[line].split("\t")
                comment = parts[2].strip() if len(parts) > 2 else ""
                graph(ok).step(oj)["actions"].append(
                    {"text": f, "cond": rest, "comment": comment, "line": line, "full": " ".join(cond.split())})
        if owner is None and matches:
            # seulement des étapes niées : cadre « Hors étapes » du grafcet de la première étape citée
            for line, field, _off in st["actions"]:
                f = field.strip()
                if not f or re.match(r'^\\?\s*\d+[Tt]\d+$', f):
                    continue
                parts = lines[line].split("\t")
                comment = parts[2].strip() if len(parts) > 2 else ""
                full = " ".join(cond.split())
                graph(int(matches[0].group(2))).free_actions.append(
                    {"text": f, "cond": full, "comment": comment, "line": line, "full": full})

        targets = []                              # étapes activées par ce bloc
        for line, field, _off in st["actions"]:
            m = re.match(r'^\\?\s*(\d+)[Tt](\d+)$', field.strip())
            if m and not field.strip().startswith("\\"):
                targets.append((int(m.group(1)), int(m.group(2)), line))
        for k, m_, line in targets:
            graph(k).touch(m_, line, activated=True)

        for k in sorted({t[0] for t in targets}):
            g = graph(k)
            dsts = [(m_, line) for kk, m_, line in targets if kk == k]
            sources = []
            for neg, kk, j in refs:
                if kk == k and not neg and j not in sources:
                    sources.append(j)
            cross_in = sorted({step_name(kk, j) for _n, kk, j in refs if kk != k})
            cross_out = sorted({step_name(kk, m_) for kk, m_, _l in targets if kk != k})
            if not sources:
                for dst, line in dsts:
                    g.forcings.append({"dst": dst, "recept": cond, "line": line, "cross_in": cross_in})
                continue
            # plusieurs étapes d'une même séquence reliées par ET (sans OU) : synchronisation
            groups = [sources] if (len(sources) > 1 and "#" not in cond) else [[x] for x in sources]
            for srcs in groups:
                block = {"srcs": list(srcs), "dsts": [d for d, _l in dsts], "recept": cond,
                         "line": min(l for _d, l in dsts), "cross_in": cross_in, "cross_out": cross_out}
                g.blocks.append(block)
                for src in srcs:
                    for dst, line in dsts:
                        g.transitions.append({"src": src, "dst": dst, "recept": cond, "line": line,
                                              "cross_in": cross_in, "cross_out": cross_out})
    # commentaires d'étape : ligne « / 3T20 : Commentaire » n'importe où dans le programme
    for k, raw in enumerate(lines):
        m = RE_STEP_COMMENT.match(raw)
        if m and m.group(3) and int(m.group(1)) in graphs and int(m.group(2)) in graphs[int(m.group(1))].steps:
            s = graphs[int(m.group(1))].steps[int(m.group(2))]
            s["comment"] = m.group(3)
            s["comment_line"] = k
    return dict(sorted(graphs.items()))


# ----------------------------------------------------------------------
# Mise en page (placement par rangs, façon Sugiyama)
# ----------------------------------------------------------------------
# - une étape est toujours entrée par le haut et quittée par le bas ;
# - divergence / convergence en OU : une ligne horizontale unique, une barre de transition
#   sur chaque branche ;
# - divergence / convergence en ET : double ligne horizontale, une seule barre de transition ;
# - un saut en avant passe par un couloir vertical voisin des étapes (étapes « fantômes ») ;
# - un retour en arrière passe par un couloir latéral extérieur (à gauche ou à droite).
import time

STEP = 34            # côté d'une étape
HW_STEP = 60         # demi-largeur réservée à une étape (distance mini entre centres = 2 x)
HW_BAR = 26
HW_DUM = 15
BARROW = 44          # hauteur d'une ligne contenant une barre ET
LANE = 22
LANE0 = 30
MARGIN = 50
TAG_W = 170
TIME_BUDGET = 0.5
BRANCH_MIN = 40      # écart minimal entre deux branches d'une divergence (barres lisibles séparément)
RENVOI_STEP = 40     # écart entre l'étape et la branche d'un renvoi (étape à plusieurs sorties)
SHORT_RENVOI = 2     # option « Renvois » : un retour de 1 ou 2 rangs reste tracé
SHORT_SPAN = 3       # retour court : couloir tout proche
ARROW_CLEAR = 10     # les retours arrivent au-dessus de la pointe de flèche, puis descendent
FORCE_DX = 34        # forçage d'une étape déjà atteinte par le haut : branche décalée à gauche du tronc
FORCE_JOIN = 8       # hauteur de la jonction de cette branche au-dessus de l'étape
ARRIVE = 14          # réserve au-dessus d'une étape : l'arrivée horizontale la plus basse finit 22 px au-dessus
ACT_GAP = 14         # distance entre l'étape et le rectangle des actions
ACT_LINE = 18        # hauteur d'une action
ACT_CHAR = 7.0       # largeur estimée d'un caractère (police à chasse fixe)
ACT_MAXCHARS = 48      # au-delà, une ligne d'actions continue sur la suivante (rien n'est coupé)
ACT_MAXLINES = 16
BO_DROP = 44         # retour en arrière : la barre de transition est posée juste sous l'étape source
BO_STEP = 16         # espacement vertical entre deux retours partant du même rang
BAR_DROP = 9         # transition simple : barre posée juste sous l'étape (ou la divergence) qui la précède
HOP_R = 4            # rayon du petit pont dessiné à un croisement
COND_LINE = 13       # hauteur d'une ligne de condition (police du dessin)
COND_CHAR = 5.6      # largeur moyenne d'un caractère de condition
COND_MAXW = 260      # au-delà, la condition est coupée plus court par le placement
BAR_CLEAR = 14       # distance minimale entre une barre de transition et un coude (ou une ligne de divergence)
AUTO_RENVOI = 10**6  # (désactivé) les retours sont toujours tracés, sauf si l'option « renvois » est cochée
FAN_STEP = 30        # écart entre deux transitions côte à côte sous une divergence
RENVOI_H = 66        # hauteur réservée sous une étape pour un renvoi (branche, barre, repère « ↑ étape »)
ALIGN_W = 40.0       # poids d'alignement de deux étapes qui se suivent sans divergence


def _pava(z, w=None):
    """Meilleure approximation (moindres carrés pondérés) non décroissante de z."""
    w = w or [1.0] * len(z)
    blocks = []                                   # [somme pondérée, poids, effectif]
    for v, k in zip(z, w):
        blocks.append([v * k, k, 1])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            s, kk, n = blocks.pop()
            blocks[-1][0] += s
            blocks[-1][1] += kk
            blocks[-1][2] += n
    out = []
    for s, kk, n in blocks:
        out.extend([s / kk] * n)
    return out


def _empty_layout():
    return {"steps": [], "paths": [], "return_paths": [], "labels": [], "actions": [], "arrows": [], "bars": [],
            "notes": [], "width": 200, "height": 100, "crossings": 0, "renvois": 0, "free": None}


def _build_graph(g, dissolved):
    """Noeuds ('s', n) et ('b', i) ; arêtes {u, v, blk, kind}."""
    nodes = [("s", n) for n in sorted(g.steps)]
    edges = []
    merged = {}
    for i, b in enumerate(g.blocks):
        et = (len(b["srcs"]) > 1 or len(b["dsts"]) > 1) and i not in dissolved
        if et:
            nodes.append(("b", i))
            for s in b["srcs"]:
                edges.append({"u": ("s", s), "v": ("b", i), "blk": i, "kind": "in"})
            for d in b["dsts"]:
                edges.append({"u": ("b", i), "v": ("s", d), "blk": i, "kind": "out"})
        else:
            for s in b["srcs"]:
                for d in b["dsts"]:
                    key = (s, d)
                    if key in merged:              # plusieurs conditions pour une même transition : OU
                        merged[key]["blks"].append(i)
                        continue
                    e = {"u": ("s", s), "v": ("s", d), "blk": i, "blks": [i], "kind": "simple"}
                    merged[key] = e
                    edges.append(e)
    return nodes, edges


def initial_zero_on_top(g):
    """True si l'étape 0 est l'étape de départ de la séquence : une transition en sort, ou aucun forçage ne lance la
    séquence ailleurs. False quand l'étape 0 n'est qu'une étape de fin (rien n'en sort, séquence lancée par forçage)."""
    if 0 not in g.steps:
        return False
    if any(t["src"] == 0 for t in g.transitions):
        return True
    return not any(f["dst"] != 0 for f in g.forcings)


def _classify(g, nodes, edges):
    """DFS : arêtes de retour, ordre topologique."""
    succ = {n: [] for n in nodes}
    for k, e in enumerate(edges):
        succ[e["u"]].append((e["v"], k))
    for n in succ:
        succ[n].sort(key=lambda x: (x[0][0] != "s", x[0][1], x[1]))
    # Étape 0 : étape de départ (en haut) seulement si une transition en sort. Sinon (séquence lancée par un
    # forçage, qui revient à 0 à la fin : sous-programme, cycle unique…), l'étape 0 est une étape de fin et se place
    # où le déroulement la mène, en général en bas (1.15.0).
    zero_start = initial_zero_on_top(g)
    roots = []
    if zero_start:
        roots.append(("s", 0))
    roots += [("s", f["dst"]) for f in sorted(g.forcings, key=lambda f: f["dst"])]
    roots += [n for n in nodes if n[0] == "s"] + [n for n in nodes if n[0] == "b"]
    state, back, post = {}, set(), []
    for root in roots:
        if root in state:
            continue
        state[root] = 1
        stack = [(root, iter(succ[root]))]
        while stack:
            node, it = stack[-1]
            advanced = False
            for v, k in it:
                if v not in state:
                    state[v] = 1
                    stack.append((v, iter(succ[v])))
                    advanced = True
                    break
                if state[v] == 1:
                    back.add(k)
            if not advanced:
                state[node] = 2
                post.append(node)
                stack.pop()
    # étape 0 de départ : une liaison qui y revient est toujours un retour
    if zero_start:
        for k, e in enumerate(edges):
            if e["v"] == ("s", 0) and e["u"] != ("s", 0):
                back.add(k)
    return back, list(reversed(post))


def layout(g, renvois=False, actions=True, conditions=True, oneline=False):
    """Mise en page (voir _layout). Règle d'or : une ligne de divergence ou de convergence n'est jamais coupée par un
    autre trait. Tant qu'il en reste une, la mise en page est refaite avec une correction : couloir de retour repoussé
    à l'extérieur du dessin, ou partie du dessin écartée pour laisser la ligne d'un seul tenant."""
    lay = _layout_fixed(g, renvois, actions, conditions, oneline, set())
    if lay.get("merged"):
        # convergences avancées gardées seulement si elles n'ajoutent pas de croisement
        plain = _layout_fixed(g, renvois, actions, conditions, oneline, set(lay["merged"]))
        if len(plain["hops"]) < len(lay["hops"]):
            lay = plain
    lay.pop("merged", None)
    _add_free_box(g, lay, actions)
    return lay


def _add_free_box(g, lay, actions):
    """Cadre « Hors étapes » sous le grafcet : actions conditionnées seulement par des étapes non actives."""
    lay["free"] = None
    if not actions or not g.free_actions:
        return
    items = action_items(g.free_actions)
    w = max(len(i["text"]) for i in items) * ACT_CHAR + 14
    x, y = 24.0, lay["height"] - MARGIN + 30
    lay["free"] = {"x": x, "y": y, "w": w, "h": ACT_LINE * len(items), "items": items, "line_h": ACT_LINE,
                   "line": g.free_actions[0]["line"]}
    lay["height"] = y + ACT_LINE * len(items) + MARGIN
    lay["width"] = max(lay["width"], x + w + 24)


def _layout_fixed(g, renvois, actions, conditions, oneline, nomerge):
    """Mise en page refaite avec des corrections tant qu'une ligne de divergence ou de convergence est coupée."""
    fixes = {"global": set(), "shifts": [], "ext": {}, "nomerge": set(nomerge)}
    lay = None
    for _ in range(12):
        lay = _layout(g, renvois, actions, conditions, oneline, fixes)
        todo = lay.pop("_cuts", [])
        if not todo:
            break
        progress = False
        for c in todo:
            if c[0] == "nomerge" and c[1] not in fixes["nomerge"]:
                fixes["nomerge"].add(c[1])
                progress = True
            elif c[0] == "lane" and c[1] not in fixes["global"]:
                fixes["global"].add(c[1])
                progress = True
            elif c[0] == "shift" and c[1:] not in fixes["shifts"]:
                fixes["shifts"].append(c[1:])
                progress = True
            elif c[0] == "ext" and fixes["ext"].get((c[1], c[2]), 0) < c[3] - 0.5:
                fixes["ext"][(c[1], c[2])] = c[3]
                progress = True
        if not progress:
            break
    lay.pop("_cuts", None)
    return lay


def _layout(g, renvois, actions, conditions, oneline, fixes):
    """
    Retourne {steps, paths, arrows, bars, notes, width, height, crossings} :
      steps  : [{n, name, x, y, size, initial, status, line}]
      paths  : [[(x, y), ...]]            polylignes (traits fins)
      arrows : [(x, y)]                   pointes de flèche (vers le bas, au-dessus des étapes)
      bars   : [{bar, double, recept, line, tags, tag_pos, tag_left, src, dst}]
               'bar' = (x1, y1, x2, y2) ; 'double' = [(x1, x2, y)] doubles lignes ET
      notes  : [{dst, text, recept, line, x, y, points}]    forçages (entrée par le haut)
    """
    nums = sorted(g.steps)
    if not nums:
        return _empty_layout()

    # ---------------- graphe en couches
    dissolved = set()
    for _ in range(6):
        nodes, edges = _build_graph(g, dissolved)
        back, order = _classify(g, nodes, edges)
        bad = {edges[k]["blk"] for k in back if edges[k]["kind"] != "simple"}
        if not bad:
            break
        dissolved |= bad
    kind = {n: n[0] for n in nodes}
    rank = {}
    preds = {n: [] for n in nodes}
    for k, e in enumerate(edges):
        if k not in back:
            preds[e["v"]].append((e["u"], k))
    for n in order:
        rank[n] = max([rank[u] + 1 for u, _k in preds[n]] or [0])
    # arêtes en couches (avec étapes fantômes pour les sauts en avant)
    segs = []                                          # (a, b, edge index)
    dummies = []
    # convergence avancée : des liaisons longues vers une même étape, leur transition passée, se rejoignent dès que
    # possible (un seul trait au lieu de traits parallèles) ; la liaison qui part le plus haut porte le trait commun
    join = {}                                          # arête -> (arête qui porte le trait commun, rang de jonction)
    joined = set()                                     # étapes fantômes où des liaisons se rejoignent
    by_v = {}
    for k, e in enumerate(edges):
        if k not in back and e["kind"] == "simple" and e["v"][0] == "s" and e["v"] not in fixes.get("nomerge", ()) \
                and rank[e["u"]] + 2 <= rank[e["v"]] - 1:
            by_v.setdefault(e["v"], []).append(k)
    for v, ks in by_v.items():
        if len(ks) < 2:
            continue
        ks.sort(key=lambda k: (rank[edges[k]["u"]], k))
        k1 = ks[0]
        for k in ks[1:]:
            jr = max(rank[edges[k]["u"]], rank[edges[k1]["u"]]) + 2
            if jr <= rank[v] - 1:
                join[k] = (k1, jr)
    for k, e in enumerate(edges):
        if k in back:
            continue
        chain = [e["u"]]
        end = rank[e["v"]] if k not in join else join[k][1]
        for r in range(rank[e["u"]] + 1, end):
            d = ("d", k, r)
            rank[d] = r
            kind[d] = "d"
            dummies.append(d)
            chain.append(d)
        if k in join:
            d = ("d", join[k][0], join[k][1])         # étape fantôme du trait commun (créée avec sa liaison)
            joined.add(d)
            chain.append(d)
        else:
            chain.append(e["v"])
        for a, b in zip(chain, chain[1:]):
            segs.append((a, b, k))
    R = max(rank.values())
    ranks = [[] for _ in range(R + 1)]
    label_w = {}                                       # largeur estimée de la condition de chaque transition
    if conditions:
        for k, e in enumerate(edges):
            if kind.get(e["u"]) != "s":
                continue
            blk = _merge_blocks(g, e.get("blks", [e["blk"]]))
            label = display_receptivity(blk["recept"], step_name(g.seq, e["u"][1])) or "=1"
            lines = [" ".join(label.split())] if oneline else wrap_condition(" ".join(label.split()), 40)[:6]
            label_w[k] = min(COND_MAXW, max(len(t) for t in lines) * COND_CHAR)
    allnodes = nodes + dummies

    def keyof(nd):
        if nd[0] == "s":
            return nd[1]
        if nd[0] == "b":
            b = g.blocks[nd[1]]
            return min(b["srcs"] + b["dsts"]) + 0.5
        return edges[nd[1]]["v"][1] if edges[nd[1]]["v"][0] == "s" else 0
    for nd in sorted(allnodes, key=lambda x: (keyof(x), x[0])):
        ranks[rank[nd]].append(nd)
    O = {n: [] for n in allnodes}
    I = {n: [] for n in allnodes}
    for sidx, (a, b, k) in enumerate(segs):
        O[a].append(sidx)
        I[b].append(sidx)
    sp = {n: [segs[i][1] for i in O[n]] for n in allnodes}
    pp = {n: [segs[i][0] for i in I[n]] for n in allnodes}

    # ---------------- ordre dans les rangs (barycentres)
    pos = {}
    for r in ranks:
        for i, nd in enumerate(r):
            pos[nd] = float(i)
    for it in range(6):
        down = it % 2 == 0
        seq = range(1, R + 1) if down else range(R - 1, -1, -1)
        for r in seq:
            nb = pp if down else sp
            def bary(nd):
                v = [pos[x] for x in nb[nd]]
                return sum(v) / len(v) if v else pos[nd]
            ranks[r].sort(key=lambda nd: (bary(nd), pos[nd]))
            for i, nd in enumerate(ranks[r]):
                pos[nd] = float(i)

    # ---------------- branches d'une divergence rangées selon la direction de leur cible finale : un saut vers une
    # étape située à droite part à droite (divergence équilibrée, moins de croisements)
    def cpos(nd):
        rl = ranks[rank[nd]]
        return pos[nd] - (len(rl) - 1) / 2
    for r in range(R):
        for parent in ranks[r]:
            kids = [c for c in sp[parent] if rank.get(c) == r + 1]
            if len(kids) < 2 or not any(c[0] == "d" for c in kids):
                continue
            def final(c):
                return edges[c[1]]["v"] if c[0] == "d" else c
            slots = sorted(pos[c] for c in kids)
            order = sorted(kids, key=lambda c: (cpos(final(c)), pos[c]))
            if [pos[c] for c in order] == slots:
                continue
            rl = ranks[r + 1]
            for c, sl in zip(order, slots):
                rl[int(sl)] = c
            for i, nd in enumerate(rl):
                pos[nd] = float(i)

    # ---------------- échanges de voisins qui réduisent les croisements entre liaisons (« greedy switch »)
    def pair_cross(a, b):
        """Croisements entre les liaisons de a et de b (a placé avant b), avec le rang du dessus et celui du dessous."""
        c = 0
        for nb in (pp, sp):
            for x1 in nb[a]:
                for x2 in nb[b]:
                    if pos[x1] > pos[x2]:
                        c += 1
        return c
    for _it in range(4):
        swapped = False
        for r in range(R + 1):
            rl = ranks[r]
            for i in range(len(rl) - 1):
                a, b = rl[i], rl[i + 1]
                if set(pp[a]) & set(pp[b]):
                    continue                          # branches d'une même divergence : rangées selon leur cible
                if pair_cross(b, a) < pair_cross(a, b):
                    rl[i], rl[i + 1] = b, a
                    pos[a], pos[b] = float(i + 1), float(i)
                    swapped = True
        if not swapped:
            break

    # ---------------- abscisses (moindres carrés sous contrainte de séparation)
    # rectangles d'actions à droite des étapes
    boxes = {}
    if actions:
        for n in nums:
            items = action_items(g.steps[n].get("actions", []), g.steps[n].get("comment", ""),
                                 g.steps[n].get("comment_line"))
            # sous-programme lancé depuis cette étape (liens entre séquences, 1.14.0) : « ↪ 5T »
            for l in getattr(g, "links", []):
                if l["kind"] == "call" and l["src"] == (g.seq, n):
                    items.insert(0, {"text": "↪ " + l["name"], "action": "", "cond": "", "comment": "",
                                     "line": l["line"], "kind": "call", "call": l["dst"][0]})
            if not items:
                continue
            w = max(len(i["text"]) for i in items) * ACT_CHAR + 14
            boxes[("s", n)] = {"w": w, "h": ACT_LINE * len(items), "items": items}
    frc_w = {}                     # largeur du texte des forçages de chaque étape (une ligne par forçage)
    for f in g.forcings:
        part = " ".join((display_receptivity(f["recept"], "") or "=1").split())
        lines = [part] if oneline else wrap_condition(part, 40)
        frc_w[f["dst"]] = max([frc_w.get(f["dst"], 0)] + [len(x) * COND_CHAR for x in lines])
    hwl, hwr = {}, {}
    for n in allnodes:
        if kind[n] == "s":
            hwl[n] = HW_STEP
            hwr[n] = max(HW_STEP, STEP / 2 + ACT_GAP + boxes[n]["w"] + 10) if n in boxes else HW_STEP
            if conditions and n[1] in frc_w:          # conditions du forçage à droite de sa barre : place gardée
                hwr[n] = max(hwr[n], 9 + 5 + frc_w[n[1]] + 12)
        else:
            hwl[n] = hwr[n] = HW_BAR if kind[n] == "b" else HW_DUM
    x = {}
    for r in ranks:
        cum = 0.0
        for i, nd in enumerate(r):
            if i:
                cum += hwr[r[i - 1]] + hwl[nd]
            x[nd] = cum
        mid = x[r[-1]] / 2 if r else 0
        for nd in r:
            x[nd] -= mid

    # liaisons simples (une sortie -> une entrée, étapes fantômes comprises) : les deux noeuds sont alignés en priorité
    up_al, down_al = {}, {}
    for a, b, _k in segs:
        if len(O[a]) == 1 and len(I[b]) == 1:
            up_al[b] = a
            down_al[a] = b

    def align_w(a, b):
        """Deux étapes : alignement prioritaire ; un saut (étapes fantômes) peut plier pour leur laisser la place."""
        return ALIGN_W if kind[a] != "d" and kind[b] != "d" else 3.0

    def settle(rlist, nb, align):
        if not rlist:
            return
        offs, cum = [], 0.0
        for i, nd in enumerate(rlist):
            if i:
                cum += hwr[rlist[i - 1]] + hwl[nd]
            offs.append(cum)
        z, w = [], []
        for nd, o in zip(rlist, offs):
            if nd in align:
                z.append(x[align[nd]] - o)
                w.append(align_w(nd, align[nd]))
            else:
                v = [x[p] for p in nb[nd]]
                z.append((sum(v) / len(v) if v else x[nd]) - o)
                w.append(1.0)
        for nd, f, o in zip(rlist, _pava(z, w), offs):
            x[nd] = f + o
    for it in range(8):
        if it % 2 == 0:
            for r in range(1, R + 1):
                settle(ranks[r], pp, up_al)
        else:
            for r in range(R - 1, -1, -1):
                settle(ranks[r], sp, down_al)
    # passe finale, de haut en bas : sous une divergence, branches à égale distance et centrées sous l'étape (ou la
    # barre) du dessus, branche du milieu dans son prolongement ; ailleurs, chaque noeud sous ses prédécesseurs
    def settle_targets(rlist, nb, targets):
        if not rlist:
            return
        offs, cum = [], 0.0
        for i, nd in enumerate(rlist):
            if i:
                cum += hwr[rlist[i - 1]] + hwl[nd]
            offs.append(cum)
        z, w = [], []
        for nd, o in zip(rlist, offs):
            if nd in targets:
                want, k = targets[nd], ALIGN_W
            elif nd in up_al:                             # passe finale : alignement strict de deux étapes
                want, k = x[up_al[nd]], align_w(nd, up_al[nd]) * 25
            else:
                v = [x[p] for p in nb[nd]]
                want, k = (sum(v) / len(v) if v else x[nd]), 1.0
            z.append(want - o)
            w.append(k)
        for nd, f, o in zip(rlist, _pava(z, w), offs):
            x[nd] = f + o
    for r in range(1, R + 1):
        targets = {}
        for parent in ranks[r - 1]:
            kids = []
            for c in sp[parent]:
                if rank.get(c) == r and c not in kids:
                    kids.append(c)
            if len(kids) < 2:
                continue
            kids.sort(key=lambda c: pos[c])
            gap = max(hwr[a] + hwl[b] for a, b in zip(kids, kids[1:]))
            # la condition d'une branche s'écrit à droite de sa barre : la branche suivante est assez loin pour
            # qu'elle tienne entre les deux (divergence élargie si besoin)
            for c in kids[:-1]:
                ks = [segs[i][2] for i in O[parent] if segs[i][1] == c]
                if ks:
                    gap = max(gap, label_w.get(ks[0], 0) + 24)
            mid = (len(kids) - 1) / 2
            for i, c in enumerate(kids):
                if len(set(pp[c])) == 1:                  # pas pour une étape de convergence (plusieurs parents)
                    targets[c] = x[parent] + (i - mid) * gap
        settle_targets(ranks[r], pp, targets)

    # redressement : deux étapes qui se suivent sans divergence sont mises dans le même axe en déplaçant d'un bloc
    # la partie du dessous qui ne dépend que d'elles (ou celle du dessus), seulement si la place est libre
    rpos = {}
    for r in ranks:
        r.sort(key=lambda nd: x[nd])
        for i, nd in enumerate(r):
            rpos[nd] = i

    def dominated(start, nxt, prv):
        grp, todo = {start}, [start]
        while todo:
            n = todo.pop()
            for m in nxt[n]:
                if m not in grp and all(q in grp for q in prv[m]):
                    grp.add(m)
                    todo.append(m)
        return grp

    def can_shift(grp, delta):
        for n in grp:
            r = ranks[rank[n]]
            i = rpos[n]
            if i > 0 and r[i - 1] not in grp and x[n] + delta - x[r[i - 1]] < hwr[r[i - 1]] + hwl[n] - 0.5:
                return False
            if i + 1 < len(r) and r[i + 1] not in grp and x[r[i + 1]] - x[n] - delta < hwr[n] + hwl[r[i + 1]] - 0.5:
                return False
        return True
    links = sorted(((a, b) for b, a in up_al.items() if kind[a] == "s" and kind[b] == "s"), key=lambda ab: rank[ab[0]])
    # puis les sauts en avant (étapes fantômes) : un trait droit plutôt qu'un escalier
    links += sorted(((a, b) for b, a in up_al.items() if kind[a] == "d" or kind[b] == "d"), key=lambda ab: rank[ab[0]])
    for _round in range(3):
        moved = False
        for a, b in links:
            delta = x[a] - x[b]
            if abs(delta) < 0.5:
                if kind[b] == "s" and all(abs(x[c] - x[a]) >= 0.5 or c == b for c in sp[a]):
                    x[b] = x[a]                       # écart d'arrondi : même abscisse exacte
                continue
            for grp, d in ((dominated(b, sp, pp), delta), (dominated(a, pp, sp), -delta)):
                if not (a in grp and b in grp) and can_shift(grp, d):
                    for n in grp:
                        x[n] += d
                    x[b] = x[a]
                    moved = True
                    break
        if not moved:
            break

    # ---------------- retours en arrière
    backs_all = []
    for k in sorted(back):
        e = edges[k]
        backs_all.append({"k": k, "u": e["u"], "v": e["v"], "blk": e["blk"]})
    into_count = {}
    for b in backs_all:
        into_count[b["v"]] = into_count.get(b["v"], 0) + 1
    for b in backs_all:
        b["span"] = rank[b["u"]] - rank[b["v"]]
        # option « Renvois » : tous les retours deviennent des renvois, sauf les retours courts (1 ou 2 rangs)
        b["ren"] = bool(renvois and b["span"] > SHORT_RENVOI
                        or (into_count[b["v"]] >= AUTO_RENVOI and b["span"] >= 2))
    ren_list = [b for b in backs_all if b["ren"]]
    backs = [b for b in backs_all if not b["ren"]]
    bo, bi = {}, {}
    for b in backs:
        bo[b["u"]] = bo.get(b["u"], 0) + 1
        bi[b["v"]] = bi.get(b["v"], 0) + 1
    forced = {}
    for f in g.forcings:
        forced.setdefault(("s", f["dst"]), []).append(f)

    # ---------------- hauteurs
    rowh = []
    for r in ranks:
        h = 0
        for nd in r:
            h = max(h, STEP if kind[nd] == "s" else BARROW if kind[nd] == "b" else 0)
        for nd in r:
            if nd in boxes:
                h = max(h, boxes[nd]["h"])
        rowh.append(max(h, STEP))
    bo_r = [sum(bo.get(nd, 0) for nd in r) for r in ranks]      # un niveau propre à chaque retour
    bo_h = [(BO_DROP + BO_STEP * n) if n else 0 for n in bo_r]  # hauteur occupée sous le rang par les retours
    bi_r = [sum(bi.get(nd, 0) for nd in r) for r in ranks]
    # hauteur occupée au-dessus du rang : les arrivées à l'horizontale (retours, convergences) restent au-dessus de la
    # flèche, reliées à l'étape par un petit trait vertical
    bi_w = [6 * n + ARRIVE for n in bi_r]
    ren_targets = {b["v"] for b in ren_list}
    fan = {nd for nd in nodes if kind[nd] == "s" and bo.get(nd, 0) > 0 and len(O[nd]) + bo[nd] > 1}
    # forçage dessiné comme une transition au-dessus de l'étape : « ↯ Forçage », barre, puis ses conditions (une par
    # forçage, toutes affichées) à côté ; hauteur réservée au-dessus du rang
    frc_parts, frc_h = {}, {}
    for nd, lst in forced.items():
        parts = [" ".join((display_receptivity(f["recept"], "") or "=1").split()) for f in lst]
        frc_parts[nd] = parts
        n = 0 if not conditions else len(parts) if oneline else sum(len(wrap_condition(p, 40)) for p in parts)
        frc_h[nd] = 26 + (n - 0.5) * COND_LINE if n else 32
    for nd in ren_targets:
        frc_h.setdefault(nd, 26)
    frc_hr = [max([frc_h.get(nd, 0) for nd in r] or [0]) for r in ranks]
    ren_out_r = [0] * (R + 1)
    for b in ren_list:
        ren_out_r[rank[b["u"]]] = RENVOI_H
    div_g, conv_g = [], []
    for r in range(R):
        div_g.append(any((len(O[nd]) > 1 or nd in fan) and kind[nd] == "s" for nd in ranks[r]))
        conv_g.append(any(len(I[nd]) > 1 and kind[nd] == "s" for nd in ranks[r + 1]))
    top_margin = MARGIN + bi_w[0] + (frc_hr[0] + 2 if frc_hr[0] else 0) + 10
    ytop = [top_margin]
    gaps = []
    # hauteur des conditions écrites à côté des barres : l'écart entre deux rangs leur laisse la place, pour qu'elles
    # restent à côté de leur transition au lieu d'être repoussées loin (avec un trait de rappel)
    text_h = [0.0] * (R + 1)
    if conditions:
        for k, e in enumerate(edges):
            if k in back or kind[e["u"]] != "s":
                continue
            blk = _merge_blocks(g, e.get("blks", [e["blk"]]))
            label = display_receptivity(blk["recept"], step_name(g.seq, e["u"][1])) or "=1"
            n_lines = 1 if oneline else min(6, len(wrap_condition(" ".join(label.split()), 40)))
            text_h[rank[e["u"]]] = max(text_h[rank[e["u"]]], COND_LINE * n_lines)
    for r in range(R):
        gp = 30 + ren_out_r[r] + bo_h[r] + (8 if div_g[r] else 0) + (8 if conv_g[r] else 0) + bi_w[r + 1] \
            + frc_hr[r + 1]
        if text_h[r]:
            gp = max(gp, text_h[r] + 34 + ren_out_r[r] + bo_h[r] + bi_w[r + 1] + (16 if div_g[r] else 0)
                     + frc_hr[r + 1])
        gp = max(gp, 46)
        gaps.append(gp)
        ytop.append(ytop[-1] + rowh[r] + gp)
    ybot = [ytop[r] + rowh[r] for r in range(R + 1)]
    height = ybot[R] + 18 + ren_out_r[R] + bo_h[R] + MARGIN

    # ---------------- retours : côtés, couloirs, décalages
    extl = {n: (STEP / 2 if kind[n] == "s" else 14 if kind[n] == "b" else 8) for n in allnodes}
    extr = dict(extl)
    for n, bx in boxes.items():
        extr[n] = STEP / 2 + ACT_GAP + bx["w"]
    # étape qui a une suite et des retours : les barres des retours se placent après la condition de la branche
    # extérieure, avec leur propre condition ; les couloirs sont repoussés d'autant (de la place pour écrire)
    ren_n = {}
    for b in ren_list:                                # branches de renvoi à gauche de l'étape, avec leur condition
        ren_n[b["u"]] = ren_n.get(b["u"], 0) + 1
        extl[b["u"]] = max(extl[b["u"]], RENVOI_STEP * ren_n[b["u"]] + label_w.get(b["k"], 0) + 14)
    fan_need = {}
    for (u, sd), val in fixes.get("ext", {}).items():
        if u in extr:
            if sd > 0:
                extr[u] = max(extr[u], val)
            else:
                extl[u] = max(extl[u], val)
    for u in fan:
        outs = [(x[segs[i][1]], segs[i][2]) for i in O[u]]
        dirs = {(-1 if xv < x[u] - 1 else 1) for xv, _k in outs if abs(xv - x[u]) > 1}
        rets = {-1: [], 1: []}
        for k in sorted(back):
            if edges[k]["u"] != u:
                continue
            if len(dirs) == 1:                        # les retours partent du côté opposé à la suite
                rets[-next(iter(dirs))].append(k)
            else:                                     # côté choisi plus tard : place réservée des deux côtés
                rets[-1].append(k)
                rets[1].append(k)
        for sd, ks in rets.items():
            if not ks:
                continue
            pool = outs + [(x[u], None)]
            edge_x, edge_k = (max if sd > 0 else min)(pool, key=lambda t: t[0])
            room = (label_w.get(edge_k, 0) + 16) if (sd > 0 and edge_k is not None) else 0
            need = abs(edge_x - x[u]) + max(room, FAN_STEP) + FAN_STEP * (len(ks) - 1) \
                + max(label_w.get(k, 0) for k in ks) + 14
            fan_need[(u, sd)] = need
            if sd > 0:
                extr[u] = max(extr[u], need)
            else:
                extl[u] = max(extl[u], need)
    xmin = min(x[n] - extl[n] for n in allnodes)
    xmax = max(x[n] + extr[n] for n in allnodes)

    _ext_cache = {}

    def local_ext(r1, r2):
        """Étendue horizontale des noeuds des rangs r1..r2 (pour les couloirs des retours courts)."""
        key = (r1, r2)
        if key not in _ext_cache:
            ns = [nd for r in range(r1, r2 + 1) for nd in ranks[r]]
            _ext_cache[key] = (min(x[n] - extl[n] for n in ns), max(x[n] + extr[n] for n in ns))
        return _ext_cache[key]

    # branches qui avancent depuis une étape à sorties multiples : barres serrées contre l'étape, puis le trait va vers la cible
    fxb, fidx, fdirs = {}, {}, {}
    for u in fan:
        elig = [i for i in O[u] if edges[segs[i][2]]["kind"] == "simple" and kind[segs[i][1]] in ("s", "d")]
        left = sorted((i for i in elig if x[segs[i][1]] < x[u] - 1), key=lambda i: x[segs[i][1]])
        right = sorted((i for i in elig if x[segs[i][1]] > x[u] + 1), key=lambda i: -x[segs[i][1]])
        fdirs[u] = {-1} if left and not right else {1} if right and not left else {-1, 1} if left else set()
        # les branches qui avancent descendent directement vers leur cible depuis la ligne de divergence (2 coudes
        # au lieu de 4) ; seules les barres des retours restent serrées contre l'étape

    def plan(sides):
        out_g, in_g = {}, {}
        for b in backs:
            out_g.setdefault((rank[b["u"]], sides[b["k"]]), []).append(b)
            in_g.setdefault((rank[b["v"]], sides[b["k"]]), []).append(b)
        info = {}
        # un niveau horizontal distinct par retour (sinon les traits se confondent en une fausse barre) ;
        # ordre choisi pour qu'une horizontale ne coupe pas le tronc d'un autre retour
        # les deux côtés d'un même rang ont des niveaux différents : deux retours partant en sens opposés ne se
        # superposent pas sur leur horizontale
        first = {}
        for (r_, side) in sorted(out_g, key=lambda k: (k[0], -k[1])):
            lst = out_g[(r_, side)]
            lst.sort(key=lambda b: (-side * x[b["u"]], rank[b["u"]] - rank[b["v"]], b["v"][1]))
            a0 = first.get(r_, 0)
            lvl, prev_b = -1, None
            for b in lst:
                # retours voisins vers une même étape, chacun seul sous son étape : un même niveau, réunis par une
                # ligne de convergence (un seul trait jusqu'au couloir au lieu de traits parallèles)
                if not (prev_b is not None and b["v"] == prev_b["v"] and b["u"] not in fan and prev_b["u"] not in fan
                        and ("r", b["v"]) not in fixes.get("nomerge", ())):
                    lvl += 1
                info.setdefault(b["k"], {})["a"] = a0 + lvl
                info[b["k"]]["rj"] = (r_, side, a0 + lvl)
                prev_b = b
            first[r_] = a0 + lvl + 1
        for (_r, side), lst in in_g.items():
            lst.sort(key=lambda b: (-side * x[b["v"]], b["v"][1], rank[b["u"]] - rank[b["v"]], b["u"][1]))
            idx = {}
            for b in lst:                                     # les retours vers une même étape se rejoignent : un seul niveau
                info.setdefault(b["k"], {})["b"] = idx.setdefault(b["v"], len(idx))
        for b in backs:
            inf = info[b["k"]]
            inf["yo"] = ybot[rank[b["u"]]] + ren_out_r[rank[b["u"]]] + BO_DROP + BO_STEP * inf["a"]
            inf["yi"] = ytop[rank[b["v"]]] - 8 - ARROW_CLEAR - 6 * inf["b"]
            inf["lo"], inf["hi"] = min(inf["yo"], inf["yi"]), max(inf["yo"], inf["yi"])
            inf["side"] = sides[b["k"]]
        # retours vers une même étape, du même côté : un seul couloir (ils se rejoignent avant de remonter)
        groups = {}
        for b in backs:
            groups.setdefault((b["v"], sides[b["k"]]), []).append(b)
        glist = []
        for (v, side), mem in groups.items():
            gi = {"v": v, "side": side, "mem": mem,
                  "lo": min(info[m["k"]]["lo"] for m in mem), "hi": max(info[m["k"]]["hi"] for m in mem),
                  "local": all(m["span"] <= SHORT_SPAN and m["u"] not in fan for m in mem),
                  "rmax": max(rank[m["u"]] for m in mem)}
            glist.append(gi)
        used = {1: 0, -1: 0}

        def overl(i1, i2):
            return not (i1["hi"] < i2["lo"] - 3 or i1["lo"] > i2["hi"] + 3)

        def base(gi, lane):
            if gi["local"] and gi["v"] not in fixes["global"]:
                lo_x, hi_x = local_ext(rank[gi["v"]], gi["rmax"])
            else:
                lo_x, hi_x = xmin, xmax
            return hi_x + LANE0 + lane * LANE if gi["side"] > 0 else lo_x - LANE0 - lane * LANE

        for side in (1, -1):
            placed = []
            for gi in sorted((g2 for g2 in glist if g2["side"] == side),
                             key=lambda g2: (g2["hi"] - g2["lo"], g2["v"][1])):
                lane = 0
                for linf in placed:
                    if linf["local"] == gi["local"] and overl(gi, linf):
                        lane = max(lane, linf["lane"] + 1)
                while any(overl(gi, linf) and abs(base(gi, lane) - linf["lx"]) < 14 for linf in placed):
                    lane += 1
                gi["lane"] = lane
                gi["lx"] = base(gi, lane)
                placed.append(gi)
                used[side] = max(used[side], lane + 1)
                for m in gi["mem"]:
                    info[m["k"]]["lane"] = lane
                    info[m["k"]]["lx"] = gi["lx"]
        verts, horiz = [], []
        for gid, gi in enumerate(glist):
            verts.append((gi["lx"], gi["lo"], gi["hi"], gid))
            for m in gi["mem"]:
                inf = info[m["k"]]
                xs, xd = x[m["u"]], x[m["v"]]
                horiz.append((inf["yo"], min(xs, gi["lx"]), max(xs, gi["lx"]), gid))
                horiz.append((inf["yi"], min(xd, gi["lx"]), max(xd, gi["lx"]), gid))
        cr = 0
        for vx, y1, y2, kk in verts:
            for hy, xa, xb, hk in horiz:
                if hk != kk and xa < vx < xb and y1 < hy < y2:
                    cr += 1
        trunks = [(x[b["u"]], ybot[rank[b["u"]]], info[b["k"]]["yo"], b["u"]) for b in backs]
        for b in backs:                               # horizontale de départ d'un retour qui coupe le tronc d'un autre
            inf_ = info[b["k"]]
            lo_, hi_ = min(x[b["u"]], inf_["lx"]), max(x[b["u"]], inf_["lx"])
            for tx, ty1, ty2, tu in trunks:
                if tu != b["u"] and lo_ + 1 < tx < hi_ - 1 and ty1 < inf_["yo"] < ty2 - 0.5:
                    cr += 1
        for hy, xa, xb, _hk in horiz:                 # horizontales des retours qui traversent une liaison
            for vx, y1, y2 in fverts:
                if xa + 1 < vx < xb - 1 and y1 < hy < y2:
                    cr += 1
        return info, used, cr, horiz

    # traits verticaux (approchés) des liaisons qui avancent, pour compter les croisements avec les retours
    fverts = []
    for a, b, _k in segs:
        r = rank[a]
        for xv in {x[a], x[b]}:
            fverts.append((xv, ybot[r], ytop[r + 1]))
        if kind[a] == "d":
            fverts.append((x[a], ytop[r], ybot[r]))
    sides = {b["k"]: (-1 if (x[b["v"]] + x[b["u"]]) / 2 <= (xmin + xmax) / 2 else 1) for b in backs}
    for b in backs:                                   # les retours partent du côté opposé à la suite
        if b["u"] in fan and len(fdirs[b["u"]]) == 1:
            sides[b["k"]] = -next(iter(fdirs[b["u"]]))
    bplan = plan(sides)

    def cost(p):
        pen = 30 * sum(1 for b in backs if b["u"] in fan and sides[b["k"]] in fdirs[b["u"]])
        return p[2] * 100 + pen + p[1][1] + p[1][-1] + 1.5 * abs(p[1][1] - p[1][-1])      # couloirs équilibrés de chaque côté
    best = cost(bplan)
    t0 = time.time()
    improved = bool(backs)
    while improved and time.time() - t0 < TIME_BUDGET:
        improved = False
        for b in backs:
            if time.time() - t0 > TIME_BUDGET:
                break
            sides[b["k"]] *= -1
            cand = plan(sides)
            if cost(cand) < best:
                best, bplan, improved = cost(cand), cand, True
            else:
                sides[b["k"]] *= -1
    # côtés connus : une liaison étrangère qui descend dans la zone des barres de retour couperait leur ligne de
    # divergence ; tout ce qui est au-delà est écarté d'autant (la largeur garde la divergence d'un seul tenant)
    widened = False
    for u in sorted(fan, key=lambda n: rank[n]):
        for sd in (-1, 1):
            if not any(b["u"] == u and sides[b["k"]] == sd for b in backs) or (u, sd) not in fan_need:
                continue
            need = fan_need[(u, sd)]
            own = {segs[i][1] for i in O[u]}
            obst = [xv for a2, b2, _k2 in segs if rank[a2] == rank[u] and a2 != u
                    for xv in ({x[a2]} | ({x[b2]} if b2 not in own else set())) if 0 < sd * (xv - x[u]) < need]
            if not obst:
                continue
            near = min(obst, key=lambda v: abs(v - x[u]))
            shift = need - abs(near - x[u]) + 16
            for n2 in list(x):
                if sd * (x[n2] - near) >= -0.5:
                    x[n2] += sd * shift
            widened = True
    for thr, sd, delta in fixes["shifts"]:            # corrections demandées par un passage précédent
        for n2 in list(x):
            if sd * (x[n2] - thr) >= -0.5:
                x[n2] += sd * delta
        widened = True
    if widened:
        xmin = min(x[n] - extl[n] for n in allnodes)
        xmax = max(x[n] + extr[n] for n in allnodes)
        _ext_cache.clear()
        bplan = plan(sides)
    binfo, lanes_used, bcross, bhoriz = bplan

    # ---------------- géométrie des noeuds
    def free_bot(nd):
        """Bas de l'étape ou de son rectangle d'actions s'il descend plus bas : au-dessus, une condition écrite à
        droite de sa barre recouvrirait les actions."""
        if nd in boxes and boxes[nd]["h"] > STEP:
            return ytop[rank[nd]] + boxes[nd]["h"]
        return nbot(nd)

    def nbot(nd):                                     # bas du noeud (départ des liaisons)
        if kind[nd] == "s":
            return ytop[rank[nd]] + STEP
        return ybot[rank[nd]]

    def bar_in_y(nd):                                 # ligne de barre ET d'arrivée
        return ytop[rank[nd]] + 7

    def bar_out_y(nd):
        return ybot[rank[nd]] - 7

    # ---------------- liaisons
    paths, bars, arrows = [], [], set()
    jlines = []                                       # lignes de divergence / convergence : (y, x1, x2, départ, arrivée)
    nomerge = set()                                   # convergences avancées à défaire au passage suivant
    pkeys, rkeys = [], []                             # (départ, arrivée) de chaque tracé : partage légitime si commun
    used_xe = {}
    bar_pos = []

    def put_bar(bx, by):
        for _ in range(8):
            if all(not (abs(bx - ox) < 20 and abs(by - oy) < 15) for ox, oy in bar_pos):
                break
            by += 8                                   # deux barres proches se lisent comme une barre double (ET)
        bar_pos.append((bx, by))
        return by

    tag_rects = []

    def place_tag(bb):
        """Décale l'étiquette de liaison vers le bas tant qu'elle en recouvre une autre."""
        if not bb["tags"]:
            return
        w = 6.4 * len("  ".join(bb["tags"])) + 4
        tx, ty = bb["tag_pos"]
        for _ in range(30):
            x1 = tx - w if bb["tag_left"] else tx
            r = (x1, ty, x1 + w, ty + 12)
            if all(r[2] < o[0] or r[0] > o[2] or r[3] < o[1] or r[1] > o[3] for o in tag_rects):
                tag_rects.append(r)
                break
            ty += 12
        bb["tag_pos"] = (tx, ty)

    ydv = {}                                          # ligne de divergence des étapes à sorties multiples
    for u in fan:
        right = any(x[segs[i][1]] > x[u] + 1 for i in O[u]) or any(sides[b["k"]] > 0 for b in backs if b["u"] == u)
        # sous l'étape ; sous son rectangle d'actions si une branche part vers la droite (elle le traverserait)
        ydv[u] = (max(free_bot(u), ybot[rank[u]] if (u in boxes and right) else 0) if u in boxes else nbot(u)) \
            + ren_out_r[rank[u]] + 10
    seg_info = {}
    # traits verticaux de chaque intervalle entre rangs : en haut (départs) et en bas (arrivées)
    top_v, bot_v = {}, {}
    for a2, b2, k2 in segs:
        top_v.setdefault(rank[a2], []).append((x[a2], edges[k2]["u"], edges[k2]["v"]))
        bot_v.setdefault(rank[a2], []).append((x[b2], edges[k2]["u"], edges[k2]["v"]))

    def cut(r, xa, xz, where, u_, v_):
        """Abscisses des liaisons étrangères entre xa et xz dans l'intervalle r. Une ligne de divergence (« top ») n'est
        partagée qu'avec les branches de la même divergence (même départ), une ligne de convergence (« bot ») qu'avec
        celles de la même convergence (même arrivée) : toute autre liaison la couperait."""
        lo_, hi_ = min(xa, xz), max(xa, xz)
        # les traits de départ (en haut) et d'arrivée (en bas) peuvent traverser tout l'intervalle : les deux comptent
        return sorted(xv for xv, eu, ev in top_v.get(r, []) + bot_v.get(r, [])
                      if lo_ + 1 < xv < hi_ - 1 and (eu != u_ if where == "top" else ev != v_))
    xe_of = {}
    for sidx, (a, b, k) in enumerate(segs):
        r = rank[a]
        top_gap, bot_gap = ybot[r], ytop[r + 1]
        y0 = top_gap + ren_out_r[r] + bo_h[r]
        y_div = ydv[a] if a in fan else y0 + 8        # divergence juste sous l'étape
        y1 = bot_gap - bi_w[r + 1] - frc_hr[r + 1]
        y_conv = y1 - 8
        div = (len(O[a]) > 1 or a in fan) and kind[a] == "s"
        conv = len(I[b]) > 1 and (kind[b] == "s" or b in joined)
        xu, xw = x[a], x[b]
        sync_in = kind[b] == "b" and len(I[b]) > 1
        fork_out = kind[a] == "b" and len(O[a]) > 1
        if sync_in:
            xe = xu
        elif fork_out:
            xe = xw
        elif div and conv:
            # de préférence dans l'axe de l'étape d'arrivée (ou de départ) : 2 coudes au lieu de 4
            u_, v_ = edges[k]["u"], edges[k]["v"]
            cands = [c for c in (xw, xu) if (r, round(c / 10)) not in used_xe]
            free = [c for c in cands if not cut(r, xu, c, "top", u_, v_)]
            if free:
                xe = free[0]
            else:                                     # ligne de divergence non coupée : quitter avant l'obstacle
                obst = cut(r, xu, xw, "top", u_, v_)
                sg = 1 if xw > xu else -1
                xe = ((obst[0] if sg > 0 else obst[-1]) - sg * 15) if obst else (cands[0] if cands else (xu + xw) / 2)
            key = (r, round(xe / 10))
            while key in used_xe:
                xe += 10
                key = (r, round(xe / 10))
            used_xe[key] = 1
        elif div:
            xe = xw
            # une ligne de divergence n'est jamais coupée : la branche la quitte avant la première liaison étrangère,
            # puis rejoint sa cible par un trait de liaison (un croisement y est dessiné avec un petit pont)
            obst = cut(r, xu, xw, "top", edges[k]["u"], edges[k]["v"])
            if obst:
                sg = 1 if xw > xu else -1
                near = obst[0] if sg > 0 else obst[-1]
                xe = near - sg * 15
                if abs(xe - xu) < 15:
                    xe = xu + sg * 15
        elif conv:
            xe = xu
        else:
            xe = xu
        xe_of[sidx] = xe
    # branches d'une même divergence rangées dans l'ordre de leurs cibles (sinon une branche croise sa voisine) et
    # assez écartées pour que leurs barres ne se lisent pas comme une seule (la condition s'écrit entre deux branches)
    for a in allnodes:
        if kind[a] != "s":
            continue
        grp = [i for i in O[a] if not (kind[segs[i][1]] == "b" and len(I[segs[i][1]]) > 1)]
        if len(grp) < 2:
            continue
        xu = x[a]
        by_target = sorted(grp, key=lambda i: (x[segs[i][1]], xe_of[i]))
        slots = sorted(xe_of[i] for i in grp)
        new = dict(zip(by_target, slots))
        # la branche dont la cible est dans l'axe de l'étape reste en place ; les autres s'écartent de part et d'autre
        anchor = min(by_target, key=lambda i: (abs(x[segs[i][1]] - xu), abs(new[i] - xu), i))
        ai = by_target.index(anchor)

        roomy = [True]

        def need_between(lft, rgt):
            if abs(x[segs[rgt][1]] - x[segs[lft][1]]) <= 1:
                return 0                                  # même cible : un seul trait
            return max(BRANCH_MIN, label_w.get(segs[lft][2], 0) + 24) if roomy[0] else BRANCH_MIN

        # rien à faire si les branches sont déjà dans l'ordre de leurs cibles et lisiblement écartées
        cur = sorted(grp, key=lambda i: xe_of[i])
        if [x[segs[i][1]] for i in cur] == sorted(x[segs[i][1]] for i in cur) and all(
                xe_of[q] - xe_of[p_] >= BRANCH_MIN or abs(x[segs[q][1]] - x[segs[p_][1]]) <= 1
                for p_, q in zip(cur, cur[1:])):
            continue

        def spread(pos_, start, pack):
            """Écarte les branches depuis `start` vers l'extérieur ; `pack` (-1 / 1) : ce côté-là est d'abord tassé
            vers l'intérieur à partir de sa branche extrême (qui reste devant l'obstacle qui l'avait arrêtée)."""
            pos_ = dict(pos_)
            n_ = len(by_target)
            if pack > 0:
                for j in range(n_ - 1, start, -1):
                    lf, rg = by_target[j - 1], by_target[j]
                    nd_ = need_between(lf, rg)
                    if nd_ and pos_[rg] - pos_[lf] < nd_:
                        pos_[lf] = pos_[rg] - nd_
            if pack < 0:
                for j in range(0, start):
                    lf, rg = by_target[j], by_target[j + 1]
                    nd_ = need_between(lf, rg)
                    if nd_ and pos_[rg] - pos_[lf] < nd_:
                        pos_[rg] = pos_[lf] + nd_
            for j in range(1, n_):                        # puis vers l'extérieur, de part et d'autre
                lf, rg = by_target[j - 1], by_target[j]
                nd_ = need_between(lf, rg)
                if j > start and nd_ and pos_[rg] - pos_[lf] < nd_:
                    pos_[rg] = pos_[lf] + nd_
            for j in range(n_ - 1, 0, -1):
                lf, rg = by_target[j - 1], by_target[j]
                nd_ = need_between(lf, rg)
                if j <= start and nd_ and pos_[rg] - pos_[lf] < nd_:
                    pos_[lf] = pos_[rg] - nd_
            return pos_

        # règle d'or : une ligne de divergence n'est jamais coupée (ni par une liaison, ni par le couloir d'un retour,
        # au-delà de l'étendue des étapes) ; sinon les branches restent où elles étaient
        cands = [spread(new, ai, 0)]
        roomy[0] = False                                  # sinon : écart minimal seulement (la condition se place ailleurs)
        cands += [spread(new, ai, 0), spread(new, ai, 1), spread(new, ai, -1), new]
        for cand in cands:
            if all(abs(cand[i] - xe_of[i]) < 0.5 or xmin + 5 < cand[i] < xmax - 5 and not cut(rank[a], xu, cand[i], "top", edges[segs[i][2]]["u"],
                                                            edges[segs[i][2]]["v"]) for i in grp):
                xe_of.update(cand)
                break
    for sidx, (a, b, k) in enumerate(segs):
        r = rank[a]
        top_gap, bot_gap = ybot[r], ytop[r + 1]
        y0 = top_gap + ren_out_r[r] + bo_h[r]
        y_div = ydv[a] if a in fan else y0 + 8        # divergence juste sous l'étape
        y1 = bot_gap - bi_w[r + 1] - frc_hr[r + 1]
        y_conv = y1 - 8
        div = (len(O[a]) > 1 or a in fan) and kind[a] == "s"
        conv = len(I[b]) > 1 and (kind[b] == "s" or b in joined)
        xu, xw = x[a], x[b]
        sync_in = kind[b] == "b" and len(I[b]) > 1
        fork_out = kind[a] == "b" and len(O[a]) > 1
        xe = xe_of[sidx]
        conv_ok = True
        if conv and not sync_in and not fork_out and abs(xe - xw) > 0.5 \
                and cut(r, xe, xw, "bot", edges[k]["u"], edges[k]["v"]):
            conv_ok = False                           # ligne de convergence non coupée : trajet à mi-hauteur
        y_hi = y_div if div else y0
        y_lo = y_conv if conv else y1
        ym = (y_hi + y_lo) / 2
        # départ
        if kind[a] == "d":
            ys = ytop[rank[a]]
        elif fork_out:
            ys = bar_out_y(a)
        else:
            ys = nbot(a)
        pts = [(xe if fork_out else xu, ys)]
        xbar = fxb.get(sidx)
        if xbar is not None:                          # barre contre l'étape, puis trait horizontal vers la cible
            y_f = min(y_div + BAR_DROP + 11 + 14 * fidx[sidx], max(y_div + BAR_DROP + 4, y_lo - 8))
            pts += [(xu, y_div), (xbar, y_div), (xbar, y_f), (xe, y_f)]
        elif not fork_out and xe != xu:
            pts += [(xu, y_div), (xe, y_div)]
            if div:
                jlines.append((y_div, min(xu, xe), max(xu, xe), edges[k]["u"], edges[k]["v"], "d"))
        # arrivée
        if sync_in:
            ye = bar_in_y(b)
            xend = xe
        else:
            ye = ytop[rank[b]]
            xend = xw
        if xe != xend:
            yh = y_conv if (conv and conv_ok) else ym
            pts += [(xe, yh), (xend, yh)]
            if conv and conv_ok:
                jlines.append((yh, min(xe, xend), max(xe, xend), edges[k]["u"], edges[k]["v"],
                               "cj" if b in joined else "c"))
            elif conv and b in joined:
                nomerge.add(edges[k]["v"])            # jonction impossible sans couper : traits séparés
        pts.append((xend, ye))
        paths.append(pts)
        pkeys.append((edges[k]["u"], edges[k]["v"]))
        if kind[b] == "s":
            arrows.add((xw, ytop[rank[b]]))
        seg_info[sidx] = {"xe": xe, "div": div, "conv": conv, "y_hi": y_hi, "y_lo": y_lo, "ym": ym,
                          "xu": xu, "xw": xw, "xb": xbar if xbar is not None else xe}

    # barres des transitions simples : sur le premier tronçon de leur chaîne
    first_seg = {}
    for sidx, (a, b, k) in enumerate(segs):
        if edges[k]["u"] == a:
            first_seg[k] = sidx
    def names(lst):
        return " + ".join(step_name(g.seq, s) for s in lst)
    for k, sidx in first_seg.items():
        e = edges[k]
        if e["kind"] != "simple":
            continue
        si = seg_info[sidx]
        blk = _merge_blocks(g, e.get("blks", [e["blk"]]))
        xe = si["xe"]
        y_a = si["y_hi"]
        y_b = si["y_lo"] if (si["conv"] or si["xe"] == si["xw"]) else si["ym"]
        xe = si["xb"]
        if si["div"]:                                 # sous une divergence : juste sous la ligne de divergence
            by = put_bar(xe, min(y_a + BAR_DROP, max(y_a, y_b - 6)))
        else:                                         # deux étapes qui se suivent : au milieu de la liaison
            b_nd = segs[sidx][1]
            straight = abs(si["xe"] - si["xw"]) < 0.5 and not si["conv"] and kind[b_nd] == "s"
            y_end = ytop[rank[b_nd]] - ARROW_CLEAR if straight else y_b
            by = put_bar(xe, round((free_bot(e["u"]) + y_end) / 2))
        bars.append({"bar": (xe - 9, by, xe + 9, by), "double": [], "recept": blk["recept"], "line": blk["line"],
                     "tags": _tags(blk), "tag_pos": (xe + 14, by - 7), "tag_left": False,
                     "src": step_name(g.seq, e["u"][1]), "dst": step_name(g.seq, e["v"][1])})

    # barres ET : une seule barre, doubles lignes d'entrée et de sortie
    for nd in allnodes:
        if kind[nd] != "b":
            continue
        blk = g.blocks[nd[1]]
        xb = x[nd]
        t, h = ytop[rank[nd]], rowh[rank[nd]]
        ymid = t + h / 2
        ins = [seg_info[i]["xe"] for i in I[nd]]
        outs = [seg_info[i]["xe"] for i in O[nd]]
        dbl = []
        if len(ins) > 1:
            lo, hi = min(ins + [xb]), max(ins + [xb])
            dbl += [(lo, hi, t + 7), (lo, hi, t + 11)]
            paths.append([(xb, t + 11), (xb, ymid)])
            pkeys.append((nd, nd))
        else:
            paths.append([(xb, t), (xb, ymid)])
            pkeys.append((nd, nd))
        if len(outs) > 1:
            lo, hi = min(outs + [xb]), max(outs + [xb])
            dbl += [(lo, hi, t + h - 11), (lo, hi, t + h - 7)]
            paths.append([(xb, ymid), (xb, t + h - 11)])
            pkeys.append((nd, nd))
        else:
            paths.append([(xb, ymid), (xb, t + h)])
            pkeys.append((nd, nd))
        by = put_bar(xb, ymid)
        bars.append({"bar": (xb - 9, by, xb + 9, by), "double": dbl, "recept": blk["recept"], "line": blk["line"],
                     "tags": _tags(blk), "tag_pos": (xb + 14, by - 7), "tag_left": False,
                     "src": names(blk["srcs"]), "dst": names(blk["dsts"])})

    # retours en arrière (couloirs)
    rpaths, labels = [], []
    rspans = []                                       # (premier, dernier point) de la partie colorée de chaque retour
    fan_x = {}                                        # noeud divergent -> abscisses des branches qui avancent
    for sidx, (a, b2, k) in enumerate(segs):
        if a in fan:
            fan_x.setdefault(a, []).append((seg_info[sidx]["xb"], k))
    vsegs = []                                        # traits verticaux des liaisons : (x, y bas, y haut, départ, arrivée)
    for pts, (ku, kv) in zip(paths, pkeys):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(x1 - x2) < 0.5:
                vsegs.append((x1, min(y1, y2), max(y1, y2), ku, kv))

    def free_x(xb, y1, y2, u, v):
        """Le trait vertical (xb, y1..y2) ne touche aucune liaison étrangère (ni même départ, ni même arrivée)."""
        return all(abs(xb - vx) >= 8 or min(y2, vy2) - max(y1, vy1) <= 2 or ku == u or kv == v
                   for vx, vy1, vy2, ku, kv in vsegs)
    bar_x = {}
    ext_fix = []
    for u in fan:
        for side in (-1, 1):
            grp = sorted((b for b in backs if b["u"] == u and sides[b["k"]] == side), key=lambda b: binfo[b["k"]]["a"])
            pool = fan_x.get(u, []) + [(x[u], None)]
            edge, edge_k = (min if side < 0 else max)(pool, key=lambda t: t[0])
            # la condition de la branche extérieure s'écrit à droite de sa barre : le premier retour à droite
            # se place après elle
            first_gap = max(FAN_STEP, label_w.get(edge_k, 0) + 16) if (side > 0 and edge_k is not None) else FAN_STEP
            prev = edge
            for j in range(len(grp) - 1, -1, -1):   # de l'intérieur vers l'extérieur ; la plus extérieure est la plus haute
                b = grp[j]
                yo, lx = binfo[b["k"]]["yo"], binfo[b["k"]]["lx"]

                def crossings(xa, xz, y):
                    lo_, hi_ = min(xa, xz), max(xa, xz)
                    return sum(1 for vx, vy1, vy2, ku, kv in vsegs
                               if lo_ + 1 < vx < hi_ - 1 and vy1 < y < vy2 and ku != b["u"] and kv != b["v"])
                best = None
                start = first_gap if prev == edge else FAN_STEP
                for m in range(0, 40):                # par demi-écarts, à partir de la place libre
                    xb = prev + side * (start + FAN_STEP / 2 * m)
                    if not free_x(xb, ydv[u], yo, b["u"], b["v"]):
                        continue                      # trait commun avec une autre liaison : interdit
                    # la ligne de divergence ne doit pas traverser une liaison (elle se lirait comme une jonction) ;
                    # l'horizontale du retour (en couleur) peut en croiser une, à défaut
                    # un croisement est dessiné avec un petit pont : permis, mais évité si possible
                    # la ligne de divergence n'est jamais coupée (sauf s'il n'y a aucune autre place)
                    # ni sur la ligne de divergence d'une autre étape à la même hauteur (règle d'or)
                    lo_b, hi_b = min(x[u], xb), max(x[u], xb)
                    shared = sum(1 for jy, ja, jb, ju, _jv, _jt in jlines
                                 if ju != u and abs(jy - ydv[u]) < 3 and min(hi_b, jb) - max(lo_b, ja) > -4)
                    score = 1000 * crossings(edge, xb, ydv[u]) + 10 * crossings(xb, lx, yo) + m + 5000 * shared
                    if best is None or score < best[0]:
                        best = (score, xb)
                xb = best[1] if best else prev + side * FAN_STEP
                prev = xb
                bar_x[b["k"]] = xb
                reach = abs(xb - x[u]) + label_w.get(b["k"], 0) + 14   # barre + sa condition : dans la réserve ?
                if reach > (extr[u] if side > 0 else extl[u]) + 1:
                    ext_fix.append(("ext", u, side, round(reach, 1)))
                vsegs.append((xb, ydv[u], yo, b["u"], b["v"]))
    for b in backs:
        inf = binfo[b["k"]]
        e = edges[b["k"]]
        xs, xd = x[b["u"]], x[b["v"]]
        lx = inf["lx"]
        left = inf["side"] < 0
        if b["k"] in bar_x:                           # branche d'une divergence en OU
            xb = bar_x[b["k"]]
            yd = ydv[b["u"]]
            pts = [(xs, nbot(b["u"])), (xs, yd), (xb, yd), (xb, inf["yo"])]
            jlines.append((yd, min(xs, xb), max(xs, xb), b["u"], b["v"], "dr"))
            by = put_bar(xb, yd + BAR_DROP)
        else:                                         # seule sortie : barre sur le tronc, sous l'étape
            xb = xs
            pts = [(xs, nbot(b["u"])), (xs, inf["yo"])]
            joined_r = sum(1 for o in backs if o["k"] not in bar_x and binfo[o["k"]]["rj"] == inf["rj"]) > 1
            by = put_bar(xs, (free_bot(b["u"]) + inf["yo"]) / 2 if (inf["a"] == 0 or joined_r) else inf["yo"] - 4)
        rpaths.append(pts + [(lx, inf["yo"]), (lx, inf["yi"]), (xd, inf["yi"]), (xd, ytop[rank[b["v"]]])])
        rkeys.append((b["u"], b["v"]))
        # partie colorée du retour : après la divergence (s'il en part une) et avant l'arrivée commune sur l'étape
        shared_in = bool(I[b["v"]]) or into_count[b["v"]] > 1 or b["v"] in forced
        start = 2 if b["k"] in bar_x else 0
        rspans.append((start, len(rpaths[-1]) - (2 if shared_in else 1)))
        arrows.add((xd, ytop[rank[b["v"]]]))
        blk = _merge_blocks(g, e.get("blks", [e["blk"]]))
        bars.append({"bar": (xb - 9, by, xb + 9, by), "double": [], "recept": blk["recept"], "line": blk["line"],
                     "tags": _tags(blk), "tag_pos": (xb + (-12 if left else 12), by - 7), "tag_left": left,
                     "src": step_name(g.seq, e["u"][1]), "dst": step_name(g.seq, e["v"][1])})

    # retours réunis sur un même niveau : ligne de convergence entre leurs troncs
    rjoin = {}
    for b in backs:
        inf = binfo[b["k"]]
        if b["k"] not in bar_x:
            rjoin.setdefault(inf["rj"], []).append(b)
    rmerged = set()
    for _key, mem in rjoin.items():
        if len(mem) > 1:
            xs_ = [x[m["u"]] for m in mem]
            lx_ = binfo[mem[0]["k"]]["lx"]
            far = min(xs_) if lx_ > max(xs_) else max(xs_)            # tronc le plus éloigné du couloir
            near = max(xs_) if lx_ > max(xs_) else min(xs_)
            jlines.append((binfo[mem[0]["k"]]["yo"], min(far, near), max(far, near), mem[0]["u"], mem[0]["v"], "cr"))
            rmerged.add(("r", mem[0]["v"]))

    # renvois : court trait sous l'étape source, repère « ↑ cible » (le trait complet est supprimé)
    ren_k = {}
    for b in ren_list:
        e = edges[b["k"]]
        u, v = b["u"], b["v"]
        busy = bool(O[u]) or bo.get(u, 0) > 0
        k = ren_k.get(u, 0)
        ren_k[u] = k + 1
        y_base = free_bot(u)                         # sous l'étape, ou sous son rectangle d'actions s'il descend plus bas
        if busy or k:
            # l'étape a d'autres sorties : le renvoi est une branche de divergence, à gauche (le côté des actions
            # est à droite), avec sa barre sur son propre trait
            xs = x[u] - RENVOI_STEP * (k + 1)
            y_d = y_base + 8
            y_e = y_d + 36
            pts = [(x[u], nbot(u)), (x[u], y_d), (xs, y_d), (xs, y_e)]
            jlines.append((y_d, xs, x[u], u, v, "dr"))
            by = put_bar(xs, (y_d + y_e) / 2)
        else:
            xs = x[u]
            y_e = max(nbot(u) + 36, y_base + 36)
            pts = [(xs, nbot(u)), (xs, y_e)]
            by = put_bar(xs, (nbot(u) + y_e) / 2)
        rpaths.append(pts)
        rkeys.append((u, v))
        rspans.append((2 if len(pts) == 4 else 0, len(pts) - 1))     # renvoi : coloré après sa divergence
        blk = _merge_blocks(g, e.get("blks", [e["blk"]]))
        left = True                                   # condition et repère à gauche : à droite, les actions
        bars.append({"bar": (xs - 9, by, xs + 9, by), "double": [], "recept": blk["recept"], "line": blk["line"],
                     "tags": _tags(blk), "tag_pos": (xs - 12, by - 7), "tag_left": left,
                     "src": step_name(g.seq, u[1]), "dst": step_name(g.seq, v[1])})
        labels.append({"text": "↑ " + step_name(g.seq, v[1]), "x": xs - 5, "y": y_e + 2,
                       "left": left, "line": g.steps[v[1]]["line"], "dst": step_name(g.seq, v[1]),
                       "recept": blk["recept"]})

    # forçages et arrivées de renvois : entrée par le haut, au-dessus des lignes d'arrivée
    notes = []
    for nd in sorted(set(forced) | ren_targets, key=lambda n: n[1]):
        lst = forced.get(nd, [])
        rets = []
        for b in ren_list:
            if b["v"] == nd:
                e = edges[b["k"]]
                rets.append((step_name(g.seq, b["u"][1]),
                             _merge_blocks(g, e.get("blks", [e["blk"]]))["recept"]))
        top = ytop[rank[nd]]
        ys = top - bi_w[rank[nd]] - 8 - (frc_h[nd] - 6)
        # étape déjà atteinte par une transition venant du dessus (étape 0 de fin) : le forçage est une branche à
        # part, à gauche, réunie au tronc juste au-dessus de l'étape (convergence en OU), et non posé sur le trait
        side = bool(lst) and bool(I[nd])
        xw = x[nd] - FORCE_DX if side else x[nd]
        yb = ys + 18
        if side:
            # barre de forçage à la hauteur de la barre de la transition qui arrive sur le tronc : les réceptivités
            # de la convergence en OU se lisent côte à côte
            trunk = [b["bar"][1] for b in bars if b.get("src") and not b.get("forced")
                     and b["dst"] == step_name(g.seq, nd[1]) and abs((b["bar"][0] + b["bar"][2]) / 2 - x[nd]) < 1
                     and b["bar"][1] < top]
            if trunk:
                yb = max(trunk)
                ys = yb - 18
        text = []
        if lst:
            text.append("↯")                    # « ↯ Forçage » : libellé traduit par la vue
            bars.append({"bar": (xw - 9, yb, xw + 9, yb), "double": [], "recept": " | ".join(f["recept"] for f in lst),
                         "line": lst[0]["line"], "tags": [], "tag_pos": (xw + 12, yb - 6), "tag_left": side,
                         "src": "", "dst": step_name(g.seq, nd[1]), "forced": True, "parts": frc_parts[nd]})
        if rets:
            srcs = ", ".join(r[0] for r in rets)
            text.append("↓ " + (srcs if len(srcs) <= 34 else srcs[:32] + "…"))
        notes.append({"dst": nd[1], "text": "  ".join(text),
                      "forced": " | ".join(f["recept"] for f in lst), "returns": rets,
                      "line": lst[0]["line"] if lst else g.steps[nd[1]]["line"],
                      "x": xw - 6 if side else xw + 6, "y": ys + 4, "left": side,
                      "points": [(xw, ys), (xw, top - FORCE_JOIN), (x[nd], top - FORCE_JOIN), (x[nd], top)] if side
                      else [(xw, ys), (xw, top)]})
        arrows.add((x[nd], top))               # branche de forçage : une seule flèche, sur le tronc au-dessus de l'étape

    # étapes
    reach = g.reachable()
    dead = g.dead_ends()
    steps = []
    for n in nums:
        nd = ("s", n)
        inf = g.steps[n]
        status = "unreachable" if n not in reach else ("dead_end" if n in dead else "ok")
        if not inf["activated"] and n != 0:
            status = "never_activated" if status == "ok" else status
        steps.append({"n": n, "name": step_name(g.seq, n), "x": x[nd] - STEP / 2, "y": ytop[rank[nd]],
                      "size": STEP, "initial": n == 0, "status": status, "line": inf["line"]})

    # un trait de liaison horizontal (pas une ligne de divergence / convergence) trop près d'une horizontale de retour
    # se décale dans son intervalle : une liaison et un retour ne se touchent jamais
    rh = []
    for pts, (ku, kv) in zip(rpaths, rkeys):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(y1 - y2) < 0.5 and abs(x1 - x2) > 0.5:
                rh.append((y1, min(x1, x2), max(x1, x2), ku, kv))
    jl_set = {(round(jy), round(ja), round(jb)) for jy, ja, jb, _u, _v, _t in jlines}

    def clash(y, xa, xb, ku, kv, me=None):
        if any(abs(y - hy) < 6 and min(xb, hb) - max(xa, ha) > 2 and hu != ku and hv != kv
               for hy, ha, hb, hu, hv in rh):
            return True
        for qi, qpts in enumerate(paths):             # les autres liaisons aussi
            if qi == me or pkeys[qi][0] == ku or pkeys[qi][1] == kv:
                continue
            for (qa, qy), (qb, qy2) in zip(qpts, qpts[1:]):
                if abs(qy - qy2) < 0.5 and abs(y - qy) < 6 and min(xb, max(qa, qb)) - max(xa, min(qa, qb)) > 2:
                    return True
        return False
    def vclash(xv, ya, yb, ku, kv, me):
        """Trait vertical (xv, ya..yb) collé (moins de 6 px) à un vertical étranger sur une longueur commune."""
        lo_, hi_ = min(ya, yb), max(ya, yb)
        for plist, klist, is_r in ((paths, pkeys, False), (rpaths, rkeys, True)):
            for qi, qpts in enumerate(plist):
                if (not is_r and qi == me) or klist[qi][0] == ku or klist[qi][1] == kv:
                    continue
                for (qa, qy1), (qb, qy2) in zip(qpts, qpts[1:]):
                    if abs(qa - qb) < 0.5 and abs(qa - xv) < 6 and min(hi_, max(qy1, qy2)) - max(lo_, min(qy1, qy2)) > 2:
                        return True
        return False
    for pi, pts in enumerate(paths):
        ku, kv = pkeys[pi]
        for j in range(1, len(pts) - 2):
            (x1, y1), (x2, y2) = pts[j], pts[j + 1]
            if abs(y1 - y2) > 0.5 or abs(x1 - x2) < 0.5:
                continue
            xa, xb = min(x1, x2), max(x1, x2)
            ya0, yb0 = pts[j - 1][1], pts[j + 2][1]

            def bad(y):
                return clash(y, xa, xb, ku, kv, pi) or vclash(x1, ya0, y, ku, kv, pi) or vclash(x2, y, yb0, ku, kv, pi)
            if (round(y1), round(xa), round(xb)) in jl_set or not bad(y1):
                continue
            top_lim, bot_lim = ya0 + 8, yb0 - 8
            for dy in (8, -8, 16, -16, 24, -24, 32, -32):
                ny = y1 + dy
                if top_lim <= ny <= bot_lim and not bad(ny):
                    pts[j] = (x1, ny)
                    pts[j + 1] = (x2, ny)
                    break

    # une barre de transition ne touche jamais un coude : elle reste à BAR_CLEAR px au moins des extrémités du trait
    # vertical qui la porte (coude, ligne de divergence / convergence, flèche d'arrivée)
    vert, horz = [], []
    for pts in paths + rpaths:
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(x1 - x2) < 0.5 and abs(y1 - y2) > 0.5:
                vert.append((x1, min(y1, y2), max(y1, y2)))
            elif abs(y1 - y2) < 0.5 and abs(x1 - x2) > 0.5:
                horz.append((y1, min(x1, x2), max(x1, x2)))
    arrow_set = {(round(ax), round(ay)) for ax, ay in arrows}

    def run_at(xc, y):
        """Trait vertical continu passant par (xc, y) : (haut, bas), traits colinéaires bout à bout réunis."""
        mine = sorted((a, b) for vx, a, b in vert if abs(vx - xc) < 0.5)
        lo = hi = None
        for a, b in mine:
            if a - 0.5 <= y <= b + 0.5:
                lo, hi = a, b
        if lo is None:
            return None
        changed = True
        while changed:
            changed = False
            for a, b in mine:
                if a < lo - 0.5 and b >= lo - 0.5:
                    lo, changed = a, True
                if b > hi + 0.5 and a <= hi + 0.5:
                    hi, changed = b, True
        # un trait horizontal qui rejoint ou traverse le vertical (ligne de divergence, jonction) le coupe aussi
        for hy, xa, xb in horz:
            if xa - 0.5 <= xc <= xb + 0.5 and lo + 0.5 < hy < hi - 0.5:
                if hy <= y:
                    lo = max(lo, hy)
                else:
                    hi = min(hi, hy)
        return lo, hi
    placed_y = {}
    for bb in sorted(bars, key=lambda b: b["bar"][1]):
        if bb["double"] or bb.get("forced"):
            continue                                  # barre ET : posée au milieu de sa ligne ; forçage : fixe
        x1, y, x2, _y2 = bb["bar"]
        xc = (x1 + x2) / 2
        run = run_at(xc, y)
        if run is None:
            continue
        lo, hi = run
        bottom = hi - (ARROW_CLEAR if (round(xc), round(hi)) in arrow_set else 0)
        a, b = lo + BAR_CLEAR, bottom - BAR_CLEAR
        ny = min(max(y, a), b) if a <= b else (lo + bottom) / 2
        for oy in placed_y.get(round(xc), []):        # deux barres sur un même trait : écartées
            if abs(ny - oy) < 2 * BAR_CLEAR and a <= b:
                ny = min(max(oy + 2 * BAR_CLEAR, a), b)
        placed_y.setdefault(round(xc), []).append(ny)
        if ny != y:
            bb["bar"] = (x1, ny, x2, ny)
            bb["tag_pos"] = (bb["tag_pos"][0], bb["tag_pos"][1] + ny - y)

    # forçage en branche : barre remise à la hauteur de celle de la transition qui arrive sur le tronc (après
    # l'ajustement ci-dessus), pour lire les réceptivités de la convergence en OU côte à côte
    for nt in notes:
        if not nt.get("left"):
            continue
        name = step_name(g.seq, nt["dst"])
        xt, yj = nt["points"][-1][0], nt["points"][1][1]
        fb = next((b for b in bars if b.get("forced") and b["dst"] == name), None)
        trunk = [b["bar"][1] for b in bars if b.get("src") and not b.get("forced") and b["dst"] == name
                 and abs((b["bar"][0] + b["bar"][2]) / 2 - xt) < 1 and b["bar"][1] < yj]
        if fb and trunk:
            dy = max(trunk) - fb["bar"][1]
            x1, y1, x2, _y2 = fb["bar"]
            fb["bar"] = (x1, y1 + dy, x2, y1 + dy)
            fb["tag_pos"] = (fb["tag_pos"][0], fb["tag_pos"][1] + dy)
            nt["y"] += dy
            nt["points"][0] = (nt["points"][0][0], nt["points"][0][1] + dy)

    for bb in bars:
        if not bb.get("forced"):
            place_tag(bb)

    # rectangles d'actions
    act_out = []
    for nd, bx in boxes.items():
        top = ytop[rank[nd]]
        by0 = top + STEP / 2 - bx["h"] / 2 if bx["h"] <= STEP else top
        bx0 = x[nd] + STEP / 2 + ACT_GAP
        act_out.append({"step": step_name(g.seq, nd[1]), "x": bx0, "y": by0, "w": bx["w"], "h": bx["h"],
                        "link": ((x[nd] + STEP / 2, top + STEP / 2), (bx0, top + STEP / 2)),
                        "items": bx["items"], "line_h": ACT_LINE})

    # ---------------- règle d'or : lignes de divergence / convergence jamais coupées (contrôle avant décalage)
    cuts = []
    vlist = []
    for pts, (ku, kv) in zip(paths, pkeys):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(x1 - x2) < 0.5 and abs(y1 - y2) > 0.5:
                vlist.append((x1, min(y1, y2), max(y1, y2), ku, kv, None))
    for pts, (ku, kv) in zip(rpaths, rkeys):
        lane_x = pts[4][0] if len(pts) >= 8 else (pts[2][0] if len(pts) == 6 else None)
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(x1 - x2) < 0.5 and abs(y1 - y2) > 0.5:
                vlist.append((x1, min(y1, y2), max(y1, y2), ku, kv, kv if lane_x is not None and abs(x1 - lane_x) < 0.5
                              else None))
    for jy, jx1, jx2, ju, jv, jt in jlines:
        for vx, vy1, vy2, ku, kv, lane_v in vlist:
            # coupée, ou touchée par un trait étranger qui s'y arrête (jonction trompeuse)
            if (ku == ju if jt[0] == "d" else kv == jv) or not (jx1 + 1 < vx < jx2 - 1 and vy1 - 0.5 <= jy <= vy2 + 0.5):
                continue
            if jt == "cj":
                cuts.append(("nomerge", jv))          # convergence avancée coupée : les traits restent séparés
            elif jt == "cr":
                cuts.append(("nomerge", ("r", jv)))   # retours réunis coupés : retours séparés
            elif lane_v is not None:
                cuts.append(("lane", lane_v))
            else:
                src_x = x.get(ju, (jx1 + jx2) / 2)
                sd = 1 if vx > src_x else -1
                far = jx2 if sd > 0 else jx1
                cuts.append(("shift", round(vx, 3), sd, round(abs(far - vx) + 20, 3)))
    cuts += [("nomerge", v) for v in nomerge]
    if cuts:
        cuts += ext_fix                               # réserve trop courte : agrandie au passage suivant

    # ---------------- décalage horizontal et dimensions
    lxs = [binfo[b["k"]]["lx"] for b in backs]
    left_x = min([xmin] + [v for v in lxs if v < xmin + 1])
    right_x = max([xmax] + [v for v in lxs if v > xmax - 1])
    left_tags = any(bb["tag_left"] and bb["tags"] for bb in bars) or any(lb["left"] for lb in labels)
    left_edge = left_x - 10 - (TAG_W if left_tags else 0)
    dx = 24 - left_edge
    right_edge = right_x + TAG_W
    for st in steps:
        st["x"] += dx
    paths = [[(px + dx, py) for px, py in p] for p in paths]
    rpaths = [[(px + dx, py) for px, py in p] for p in rpaths]
    arrows = [(ax + dx, ay) for ax, ay in arrows]
    for bb in bars:
        x1, y1, x2, y2 = bb["bar"]
        bb["bar"] = (x1 + dx, y1, x2 + dx, y2)
        bb["double"] = [(a + dx, b + dx, yy) for a, b, yy in bb["double"]]
        bb["tag_pos"] = (bb["tag_pos"][0] + dx, bb["tag_pos"][1])
    for nt in notes:
        nt["x"] += dx
        nt["points"] = [(px + dx, py) for px, py in nt["points"]]
    for lb in labels:
        lb["x"] += dx
    for ab in act_out:
        ab["x"] += dx
        ab["link"] = tuple((px + dx, py) for px, py in ab["link"])
    # croisements : l'horizontale passe au-dessus du vertical par un petit pont (aucun contact entre les deux traits)
    hops = []
    hs, vs = [], []

    jl_dx = [(yy, xa + dx, xb + dx) for yy, xa, xb, _u, _v, _t in jlines]

    def _shared(hk, hi, vk, vi, hy, vx):
        """Même départ ou même arrivée ET rencontre sur la ligne de divergence / convergence : jonction, pas un
        croisement (deux branches d'une même étape qui se croisent ailleurs ont un petit pont)."""
        ka = (pkeys if hk == "f" else rkeys)[hi]
        kb = (pkeys if vk == "f" else rkeys)[vi]
        if not (ka[0] == kb[0] or ka[1] == kb[1]):
            return False
        return any(abs(yy - hy) < 0.5 and xa - 0.5 <= vx <= xb + 0.5 for yy, xa, xb in jl_dx)
    for kind_p, plist in (("f", paths), ("r", rpaths)):
        for i, pts in enumerate(plist):
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                if abs(y1 - y2) < 0.5 and abs(x1 - x2) > 0.5:
                    hs.append((y1, min(x1, x2), max(x1, x2), kind_p, i))
                elif abs(x1 - x2) < 0.5 and abs(y1 - y2) > 0.5:
                    vs.append((x1, min(y1, y2), max(y1, y2), kind_p, i))
    seen = set()
    for hy, xa, xb, hk, hi in hs:
        for vx, ya, yb, vk, vi in vs:
            if (hk, hi) != (vk, vi) and xa + HOP_R < vx < xb - HOP_R and ya + HOP_R < hy < yb - HOP_R \
                    and not _shared(hk, hi, vk, vi, hy, vx):
                key = (round(vx), round(hy))
                if key not in seen:
                    seen.add(key)
                    hops.append({"x": vx, "y": hy, "h": hk, "v": vk})
    return {"steps": steps, "paths": paths, "return_paths": rpaths, "return_spans": rspans, "labels": labels,
            "actions": act_out, "arrows": arrows,
            "hops": hops, "_cuts": cuts, "merged": sorted({edges[k]["v"] for k in join} | rmerged),
            "junction_lines": [(yy, xa + dx, xb + dx, str(ju), str(jv), jt) for yy, xa, xb, ju, jv, jt in jlines],
            "bars": bars, "notes": notes, "width": right_edge + dx + 24, "height": height,
            "path_keys": [(str(a), str(b)) for a, b in pkeys], "return_keys": [(str(a), str(b)) for a, b in rkeys],
            "crossings": bcross, "renvois": len(ren_list)}


OU_SEP = "\n— ou —\n"                # séparateur des conditions alternatives d'une même transition


def wrap_condition(text, width=40):
    """Écrit une réceptivité sur le moins de lignes possible (largeur `width`), en coupant de préférence après un
    & ou un # de premier niveau ; « — ou — » (conditions alternatives) reste seul sur sa ligne."""
    out = []
    for k, part in enumerate(re.split(r"\s*—\s*ou\s*—\s*", str(text or ""))):
        if k:
            out.append("— ou —")
        out.extend(_wrap_terms(" ".join(part.split()), width))
    return out or [""]


def _terms(text):
    """« A & (B # C) # D » -> ["A &", "(B # C) #", "D"] (opérateurs de premier niveau en fin de terme)."""
    terms, depth, cur, i = [], 0, "", 0
    while i < len(text):
        ch = text[i]
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if depth == 0 and ch in "&#" and cur.strip():
            terms.append(cur.strip() + " " + ch)
            cur = ""
        else:
            cur += ch
        i += 1
    if cur.strip():
        terms.append(cur.strip())
    return terms


def _wrap_terms(text, width):
    lines = []
    for term in _terms(text):
        if len(term) > width:                       # terme trop long : coupé à l'intérieur (parenthèses)
            inner = _wrap_inner(term, width)
        else:
            inner = [term]
        for piece in inner:
            if lines and len(lines[-1]) + 1 + len(piece) <= width and not lines[-1].endswith("("):
                lines[-1] += " " + piece
            else:
                lines.append(piece)
    return lines or [""]


def _wrap_inner(term, width):
    """Terme long « (A & B # C) & » : coupé après les & / # intérieurs, puis au besoin aux espaces."""
    pieces = re.split(r"(?<=[&#])\s+", term)
    out = []
    for p in pieces:
        if out and len(out[-1]) + 1 + len(p) <= width:
            out[-1] += " " + p
        else:
            while len(p) > width:
                cut = p.rfind(" ", 0, width)
                cut = cut if cut > 0 else width
                out.append(p[:cut])
                p = p[cut:].strip()
            out.append(p)
    return out


def junction_cuts(lay):
    """Règle d'or : lignes de divergence / convergence coupées par un trait étranger -> [(x, y)] (doit être vide)."""
    allp = list(lay["paths"]) + list(lay["return_paths"])
    keys = list(lay.get("path_keys", [])) + list(lay.get("return_keys", []))
    out = []
    for jy, jx1, jx2, ju, jv, jt in lay.get("junction_lines", []):
        for p, (ku, kv) in zip(allp, keys):
            if (ku == ju) if jt[0] == "d" else (kv == jv):  # même divergence / même convergence seulement
                continue
            for (x1, y1), (x2, y2) in zip(p, p[1:]):
                if abs(x1 - x2) < 0.5 and abs(y1 - y2) > 0.5 and jx1 + 1 < x1 < jx2 - 1 \
                        and min(y1, y2) - 0.5 <= jy <= max(y1, y2) + 0.5:
                    out.append((x1, jy))
    return out


def overlaps(lay, tol=5.0):
    """Tracés qui se touchent ou se superposent sans partager ni départ ni arrivée : [(i, j)] (indices dans
    paths + return_paths). Deux segments parallèles à moins de `tol` px sur une longueur commune comptent."""
    allp = list(lay["paths"]) + list(lay["return_paths"])
    keys = list(lay.get("path_keys", [])) + list(lay.get("return_keys", []))
    segs = []
    for i, pts in enumerate(allp):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(x1 - x2) < 0.5 and abs(y1 - y2) > 0.5:
                segs.append((i, "v", x1, min(y1, y2), max(y1, y2)))
            elif abs(y1 - y2) < 0.5 and abs(x1 - x2) > 0.5:
                segs.append((i, "h", y1, min(x1, x2), max(x1, x2)))
    out = set()
    for a in range(len(segs)):
        i, o, c, lo, hi = segs[a]
        for b in range(a + 1, len(segs)):
            j, o2, c2, lo2, hi2 = segs[b]
            if i == j or o != o2 or abs(c - c2) >= tol:
                continue
            if keys and (keys[i][0] == keys[j][0] or keys[i][1] == keys[j][1]):
                continue                              # même divergence ou même convergence : trait commun voulu
            if min(hi, hi2) - max(lo, lo2) > 2:
                out.add((min(i, j), max(i, j)))
    return sorted(out)


def _merge_blocks(g, blks):
    """Une transition portée par plusieurs blocs (conditions alternatives) : réceptivités en OU."""
    bl = [g.blocks[i] for i in blks]
    cin = sorted({x for b in bl for x in b.get("cross_in", [])})
    cout = sorted({x for b in bl for x in b.get("cross_out", [])})
    return {"recept": OU_SEP.join(b["recept"] for b in bl) if len(bl) > 1 else bl[0]["recept"],
            "line": min(b["line"] for b in bl), "cross_in": cin, "cross_out": cout}


def _tags(blk):
    tags = []
    if blk.get("cross_in"):
        tags.append("⇄ " + " ".join(blk["cross_in"]))
    if blk.get("cross_out"):
        tags.append("→ " + " ".join(blk["cross_out"]))
    return tags


def _split_top(text, sep):
    """Découpe `text` sur `sep` hors parenthèses."""
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == sep and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return parts


def display_receptivity(recept, src):
    """Réceptivité telle qu'on la lit sur un grafcet : sans l'étape (ou les étapes) source de la transition, déjà
    portée(s) par le dessin. « 4T1 & \\SQA9 & (SQA5 # SQA6) » (source 4T1) -> « \\SQA9 & (SQA5 # SQA6) » ;
    « (4T7 # 4T12) & \\SBA4 » (source 4T12) -> « \\SBA4 » ; il ne reste rien -> « =1 »."""
    alts_ou = re.split(r"\s*—\s*ou\s*—\s*", str(recept or ""))
    if len(alts_ou) > 1:               # plusieurs blocs pour une même transition : chaque alternative est épurée
        return OU_SEP.join(display_receptivity(a, src) for a in alts_ou)
    text = " ".join(str(recept or "").split())
    sources = {m.upper() for m in re.findall(r"\d+T\d+", str(src or ""), re.I)}
    if not text or not sources:
        return text

    def is_source(term):
        t = term.strip()
        while t.startswith("(") and t.endswith(")") and _split_top(t[1:-1], "&") == [t[1:-1]]:
            t = t[1:-1].strip()
        alts = [a.strip() for a in _split_top(t, "#")]
        # « 4T1 » ou « (4T7 # 4T12) » : étapes seulement, dont au moins une source de la transition
        return bool(alts) and all(re.fullmatch(r"\d+T\d+", a, re.I) for a in alts) \
            and any(a.upper() in sources for a in alts)
    def strip_and(alt):
        terms = [x.strip() for x in _split_top(alt, "&") if x.strip()]
        kept = [x for x in terms if not is_source(x)]
        return " & ".join(kept) if len(kept) != len(terms) else alt.strip(), not kept

    alts = _split_top(text, "#")
    if len(alts) > 1:                  # « A # B » au premier niveau : chaque alternative est épurée séparément
        done = [strip_and(a) for a in alts]
        if any(empty for _t, empty in done):
            return text                # une alternative réduite à l'étape seule : on garde le texte complet
        return " # ".join(t for t, _e in done)
    out, empty = strip_and(text)
    return "=1" if empty else out


# ------------------------------------------------------------------------------------- liens entre séquences (1.14.0)
def _positive_names(cond):
    """Noms testés à 1 dans une condition (pas ceux précédés de « \\ »)."""
    out = set()
    for m in re.finditer(r'(\\?)\s*([A-Za-z_$][A-Za-z0-9_$]*(?::\d+)?)', cond or ""):
        start = m.start(2)
        if start and re.match(r'[A-Za-z0-9_$:.]', cond[start - 1]):
            continue
        if not m.group(1):
            out.add(m.group(2).upper())
    return out


def _positive_steps(cond):
    return {(int(m.group(2)), int(m.group(3))) for m in RE_STEP_REF.finditer(cond or "") if not m.group(1)}


def sequence_links(graphs):
    """Liens entre séquences, pour comprendre qui attend qui :
      - « flag » : une étape d'une séquence pose une variable (L150…) qu'une transition d'une AUTRE séquence attend ;
      - « step » : une transition attend directement l'étape d'une autre séquence (2T4 & 1T4 → 2T5) ;
      - « call » : sous-programme — l'étape a de A lance la séquence B (B quitte 0 sur « A a ») et A attend que B
        soit revenue à 0 (« Aa & B0 → … »).
    Chaque lien : {kind, name, src: (seq, step), dst: (seq, step), to: étape suivante, line}."""
    setters = {}
    for k, g in graphs.items():
        for j, st in g.steps.items():
            for a in st.get("actions", []):
                t = a["text"].strip()
                if t.startswith("\\") or "=" in t or "(" in t or RE_STEP_REF.fullmatch(t):
                    continue
                setters.setdefault(t.upper(), []).append((k, j, a["line"]))
    links = []
    for k2, g2 in graphs.items():
        for tr_ in g2.transitions:
            names = _positive_names(tr_["recept"])
            for name in sorted(names):
                for k, j, _line in setters.get(name, []):
                    if k != k2:
                        links.append({"kind": "flag", "name": name, "src": (k, j), "dst": (k2, tr_["src"]),
                                      "to": tr_["dst"], "line": tr_["line"]})
            for k, j in sorted(_positive_steps(tr_["recept"])):
                if k != k2:
                    links.append({"kind": "step", "name": step_name(k, j), "src": (k, j), "dst": (k2, tr_["src"]),
                                  "to": tr_["dst"], "line": tr_["line"]})
    # sous-programmes : A à l'étape a attend B0, et B quitte 0 quand A est à l'étape a
    starts = {(l["dst"][0], l["src"]) for l in links if l["kind"] == "step" and l["dst"][1] == 0}
    seen = set()
    for l in links:
        if l["kind"] != "step":
            continue
        (kb, jb), (ka, ja) = l["src"], l["dst"]
        if jb == 0 and (kb, (ka, ja)) in starts and (ka, ja, kb) not in seen:
            seen.add((ka, ja, kb))
            links.append({"kind": "call", "name": f"{kb}T", "src": (ka, ja), "dst": (kb, 0), "to": l["to"],
                          "line": l["line"]})
    return links
