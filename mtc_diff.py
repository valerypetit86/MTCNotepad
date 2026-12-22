"""Rapport de modifications entre deux versions d'un programme MTC (logique pure, sans Qt).

Entrée : deux listes [historique, déclarations, programme]. Sortie : lignes (catégorie, élément, détail)."""
import re

from mtc_grafcet import extract_grafcets
from mtc_parser import extract_revision
from mtc_tools import declaration_texts, variable_table
from translations import tr

CAT_REV, CAT_VAR_ADD, CAT_VAR_DEL, CAT_VAR_MOD = "rev", "var_added", "var_removed", "var_changed"
CAT_SEQ_ADD, CAT_SEQ_DEL, CAT_SEQ_MOD = "seq_added", "seq_removed", "seq_changed"


def _norm(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _full_text(texts):
    return "\n".join(texts)


def _vars(texts):
    """name(UPPER) -> {addr, restr, comment, type}. Une variable déclarée deux fois garde la première."""
    out = {}
    for r in variable_table(texts):
        out.setdefault(r["name"].upper(), {"name": r["name"], "addr": r["addr"], "restr": r["restr"],
                                           "comment": _norm(r["comment"]), "type": r["type"]})
    return out


def _grafcets(texts):
    decl = [t for _i, t in declaration_texts(texts)]
    try:
        return extract_grafcets(texts[2] if len(texts) > 2 else "", decl)
    except Exception:
        return {}


def _graph_sig(g):
    steps = set(g.steps)
    trans = {(t["src"], t["dst"], _norm(t["recept"])) for t in g.transitions}
    acts = {}
    for n, st in g.steps.items():
        fields = {(_norm(a["text"]), _norm(a["cond"])) for a in st.get("actions", [])}
        if fields:
            acts[n] = fields
    return steps, trans, acts


def _fmt_trans(t):
    src, dst, rec = t
    return f"{src} → {dst}" + (f"  [{rec}]" if rec else "")


def change_report(old_texts, new_texts, reg="R255", old_reg=None):
    """Liste de (catégorie, élément, détail), triée : révision, variables, séquences.
    reg : registre de révision (R255 ; sur un GME, R199, R240… : voir mtc_parser.revision_register) ; old_reg :
    celui de la version de référence, lu dans ses propres déclarations (1.17.1), reg par défaut."""
    rows = []
    old_reg = old_reg or reg
    old_rev = extract_revision(_full_text(old_texts), old_reg)[1]
    new_rev = extract_revision(_full_text(new_texts), reg)[1]
    if old_rev != new_rev or old_reg != reg:
        rows.append((CAT_REV, reg if old_reg == reg else f"{old_reg} → {reg}", f"{old_rev} → {new_rev}"))

    ov, nv = _vars(old_texts), _vars(new_texts)
    for key in sorted(nv.keys() - ov.keys()):
        v = nv[key]
        rows.append((CAT_VAR_ADD, v["name"], f'{v["addr"]}  {v["comment"]}'.strip()))
    for key in sorted(ov.keys() - nv.keys()):
        v = ov[key]
        rows.append((CAT_VAR_DEL, v["name"], f'{v["addr"]}  {v["comment"]}'.strip()))
    for key in sorted(ov.keys() & nv.keys()):
        a, b = ov[key], nv[key]
        diffs = []
        if a["addr"] != b["addr"]:
            diffs.append(tr('chg.d_addr', old=a['addr'], new=b['addr']))
        if a["restr"] != b["restr"]:
            diffs.append(tr('chg.d_restr', old=a['restr'] or '—', new=b['restr'] or '—'))
        if a["comment"] != b["comment"]:
            diffs.append(tr('chg.d_comment', old=a['comment'], new=b['comment']))
        if diffs:
            rows.append((CAT_VAR_MOD, b["name"], " ; ".join(diffs)))

    og, ng = _grafcets(old_texts), _grafcets(new_texts)
    for seq in sorted(ng.keys() - og.keys()):
        rows.append((CAT_SEQ_ADD, f"{seq}T", ng[seq].decl or ""))
    for seq in sorted(og.keys() - ng.keys()):
        rows.append((CAT_SEQ_DEL, f"{seq}T", og[seq].decl or ""))
    for seq in sorted(og.keys() & ng.keys()):
        s1, t1, a1 = _graph_sig(og[seq])
        s2, t2, a2 = _graph_sig(ng[seq])
        parts = []
        if s2 - s1:
            parts.append(tr("chg.d_steps_added", list=", ".join(map(str, sorted(s2 - s1)))))
        if s1 - s2:
            parts.append(tr("chg.d_steps_removed", list=", ".join(map(str, sorted(s1 - s2)))))
        for t in sorted(t2 - t1, key=str):
            parts.append(tr("chg.d_trans_added", t=_fmt_trans(t)))
        for t in sorted(t1 - t2, key=str):
            parts.append(tr("chg.d_trans_removed", t=_fmt_trans(t)))
        changed = sorted(n for n in (a1.keys() | a2.keys()) if a1.get(n) != a2.get(n))
        if changed:
            parts.append(tr("chg.d_actions", list=", ".join(map(str, changed))))
        if parts:
            rows.append((CAT_SEQ_MOD, f"{seq}T", "\n".join(parts)))
    return rows
