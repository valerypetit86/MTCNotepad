"""Rapport de modifications présenté comme une fiche de tests à imprimer (logique pure : produit du HTML)."""
import html

from translations import tr
from mtc_parser import rev_register_of

MONO = "font-family:'Courier New',monospace; font-size:8pt;"
OLD_BG = "#FDE7E7"
NEW_BG = "#E6F4EA"


def _lines_html(start, lines, bg, changed=None):
    """Lignes numérotées, police à chasse fixe, espaces conservés ; `changed` : lignes modifiées (en gras), les
    autres lignes de l'équation en gris."""
    if not lines:
        return f"<span style='color:#808080'><i>{html.escape(tr('sheet.none'))}</i></span>"
    out = []
    for k, raw in enumerate(lines):
        n = start + k
        text = html.escape(raw.expandtabs(4)).replace(" ", "&nbsp;") or "&nbsp;"
        if changed is not None:
            text = f"<b>{text}</b>" if changed[k] else f"<span style='color:#606060'>{text}</span>"
        out.append(f"<span style=\"{MONO}\"><span style='color:#808080'>{n:>4}&nbsp;</span>{text}</span>")
    return "<br>".join(out)


def _decl_table(block, decls, old_decls=None):
    """Tableau d'aide à la lecture : variables citées dans le bloc, avec leur déclaration.
    1.17.1 : chaque programme a ses propres déclarations. Les variables des lignes actuelles sont décrites par les
    déclarations actuelles (`decls`) ; celles qui ne figurent que dans les anciennes lignes, par les déclarations de
    la version de référence (`old_decls`), sur le fond rose de la colonne « avant » ; une variable des deux versions
    dont la déclaration a changé a ses deux lignes."""
    import re
    old_decls = decls if old_decls is None else old_decls

    def words(lines):
        out = []
        for line in lines:
            if line.lstrip().startswith("/"):
                continue
            for m in re.finditer(r"[A-Za-z0-9_$]+(?::\d+)?", line.split("'", 1)[0]):
                word = m.group(0).upper()
                if any(c.isalpha() for c in word) and word not in out:
                    out.append(word)
        return out

    def key_of(word):
        seq = re.fullmatch(r"(\d+)T\d+", word)
        return f"{seq.group(1)}T" if seq else word

    def row(word, d, bg=None):
        addr = d["addr"] if d["type"] in ("BI", "BO") else ""
        style = f" bgcolor='{bg}'" if bg else ""
        return (f"<tr{style}><td style=\"{MONO}\">{html.escape(word)}</td><td style=\"{MONO}\">{html.escape(addr)}</td>"
                f"<td>{html.escape(d['comment'])}</td></tr>")

    rows = []
    new_words = words(block["new"])
    for word in new_words:
        d = decls.get(key_of(word))
        if d is not None:
            rows.append(row(word, d))
        o = old_decls.get(key_of(word)) if word in words(block["old"]) else None
        if o is not None and (d is None or (o["addr"], o["comment"]) != (d["addr"], d["comment"])):
            rows.append(row(word, o, OLD_BG))
    for word in words(block["old"]):
        if word in new_words:
            continue
        o = old_decls.get(key_of(word))
        if o is not None:
            rows.append(row(word, o, OLD_BG))
    if not rows:
        return ""
    head = "".join(f"<th align='left' bgcolor='#EEEEEE'>{html.escape(tr(k))}</th>"
                   for k in ("sheet.col_var", "sheet.col_addr", "sheet.col_comment"))
    return ("<table border='0' cellspacing='0' cellpadding='1' width='100%' style='font-size:7.5pt'>"
            "<col width='12%'><col width='12%'><col width='76%'><tr>" + head + "</tr>" + "".join(rows) + "</table>")


def _table(blocks, with_seq, decls=None, old_decls=None):
    if not blocks:
        return f"<p><i>{html.escape(tr('sheet.no_change'))}</i></p>"
    head = [tr("sheet.col_no")] + ([tr("sheet.col_seq")] if with_seq else []) + [
        tr("sheet.col_old"), tr("sheet.col_new"), tr("sheet.col_test"), tr("sheet.col_ok")]
    rows = ["<tr>" + "".join(f"<th bgcolor='#D9E2F3'>{html.escape(h)}</th>" for h in head) + "</tr>"]
    for k, b in enumerate(blocks, start=1):
        cells = [f"<td align='center'>{k}</td>"]
        if with_seq:
            cells.append(f"<td align='center'>{(str(b['seq']) + 'T') if b['seq'] is not None else '&nbsp;'}</td>")
        cells.append(f"<td bgcolor='{OLD_BG}'>{_lines_html(b['old_start'], b['old'], OLD_BG, b.get('old_changed'))}</td>")
        cells.append(f"<td bgcolor='{NEW_BG}'>{_lines_html(b['new_start'], b['new'], NEW_BG, b.get('new_changed'))}</td>")
        cells.append("<td>&nbsp;<br>&nbsp;<br>&nbsp;</td>")
        cells.append(f"<td align='center'>&#9744; {html.escape(tr('sheet.ok'))}<br>&#9744; {html.escape(tr('sheet.nok'))}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
        if decls:                                  # déclarations des variables du bloc, sous la ligne concernée
            sub = _decl_table(b, decls, old_decls)
            if sub:
                rows.append("<tr><td>&nbsp;</td>" + ("<td>&nbsp;</td>" if with_seq else "")
                            + f"<td colspan='2'>{sub}</td><td colspan='2'>&nbsp;</td></tr>")
    widths = ([4] + ([6] if with_seq else []) + [34, 34, 14, 8])
    cols = "".join(f"<col width='{w}%'>" for w in widths)
    return ("<table border='1' cellspacing='0' cellpadding='4' width='100%'>" + cols + "".join(rows) + "</table>")


def build_sheet(old_texts, new_texts, info, ref_name):
    """HTML de la fiche. info = (automate, révision actuelle, date) ; ref_name = nom de la version de référence.
    Seules les modifications du programme sont reprises, chacune avec ses équations complètes et, en dessous, les
    déclarations des variables citées. Retourne (html, nombre_de_blocs_programme, 0)."""
    from line_map import equation_blocks
    from mtc_tools import variable_table
    plc, rev, today = info
    program_blocks = equation_blocks(old_texts[2], new_texts[2]) if len(old_texts) > 2 else []
    decls, old_decls = {}, {}                      # chaque programme a ses propres déclarations (1.17.1)
    for texts, table in ((new_texts, decls), (old_texts, old_decls)):
        for r in variable_table(texts):
            table.setdefault(r["name"].upper(), r)
    esc = html.escape
    head = (
        "<table border='1' cellspacing='0' cellpadding='5' width='100%'><tr>"
        f"<td><small>{esc(tr('graf.cart_plc'))}</small><br><b>{esc(plc)}</b></td>"
        f"<td><small>{esc(tr('sheet.ref'))}</small><br><b>{esc(ref_name)}</b></td>"
        f"<td><small>{esc(tr('graf.cart_rev', reg=rev_register_of(rev)))}</small><br><b>{esc(rev)}</b></td>"
        f"<td><small>{esc(tr('graf.cart_date'))}</small><br><b>{esc(today)}</b></td>"
        f"<td><small>{esc(tr('sheet.tester'))}</small><br>&nbsp;</td>"
        f"<td><small>{esc(tr('sheet.visa'))}</small><br>&nbsp;</td></tr></table>")
    body = (
        f"<h2 style='margin:6px 0'>{esc(tr('sheet.title'))}</h2>{head}"
        f"<h3 style='margin:10px 0 4px 0'>{esc(tr('sheet.program'))} ({len(program_blocks)})</h3>"
        f"<p style='margin:0 0 4px 0; color:#606060'><small>{esc(tr('sheet.eq_note'))}</small></p>"
        + _table(program_blocks, True, decls, old_decls) +
        f"<p style='margin-top:12px'><b>{esc(tr('sheet.remarks'))}</b></p>"
        "<table border='1' cellspacing='0' width='100%'><tr><td>&nbsp;<br>&nbsp;<br>&nbsp;<br>&nbsp;</td></tr></table>")
    return f"<html><body style=\"font-family:'Segoe UI',Arial,sans-serif; font-size:9pt;\">{body}</body></html>", \
        len(program_blocks), 0
