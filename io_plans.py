"""Plans de câblage des cartes d'E/S MTC80/86 et étiquettes d'entrées (Outils > Plans de câblage BI / BO).

Reprend ce que font les scripts Excel du service (MTC_BI, MTC-BO) sans modèle ni macro : une feuille par carte,
copie de la feuille « exemple » (mise en page dans io_plan_data.py), titre de la carte et nom de chaque E/S dans
sa case « Variable ». Toutes les cartes déclarées sont traitées (les scripts se limitaient à BI 34-37 et BO
132-134). Une E/S libre (non déclarée) laisse sa case vide. Classeur BI : feuille « Afficheur » (étiquettes 4 × 8
noms, un bloc par carte d'entrées déclarée)."""
import re
import zipfile
from xml.sax.saxutils import escape

import io_plan_data as D
from mtc_tools import variable_table

SCHEME_RGB = {"tx1": "000000", "dk1": "000000", "lt1": "FFFFFF", "bg1": "FFFFFF", "accent1": "4472C4"}


# adresses traitées : carte sur 2 ou 3 chiffres, index sur 2 chiffres (xx/BI/xx, xxx/BI/xx, xx/BO/xx, xxx/BO/xx)
RE_PLAN_ADDR = re.compile(r"^(\d{2,3})/(BI|BO)/(\d{2})$", re.IGNORECASE)


def io_names(texts, kind):
    """{(carte, index): nom} des entrées (kind "BI") ou sorties ("BO") déclarées au format xx/BI/xx ou xxx/BI/xx
    (BO de même) ; les autres formes (1/BI/3 d'un MTC90…) sont ignorées. Plusieurs noms : « A/B »."""
    out = {}
    for r in variable_table(texts):
        m = RE_PLAN_ADDR.match((r["addr"] or "").strip())
        if not m or m.group(2).upper() != kind:
            continue
        key = (int(m.group(1)), int(m.group(3)))
        names = out.setdefault(key, [])
        if r["name"] not in names:
            names.append(r["name"])
    return {k: "/".join(v) for k, v in out.items()}


def cards_found(names, kind):
    """Cartes déclarées (adresse de carte), par adresse croissante."""
    return sorted({card for card, _i in names})


FONT_SIZES = (72, 48, 36, 28, 26, 24, 22, 20, 18, 16, 14, 12, 11, 10, 9, 8, 7, 6)   # tailles proposées par Excel
SEGOE_FACTOR = 1.12          # Segoe UI (étiquettes) un peu plus large que Calibri


def text_width_pt(text, size, factor=1.0):
    """Largeur approchée d'un texte en points (métriques de Calibri)."""
    widths = D.CALIBRI_WIDTHS
    return sum(widths.get(ch, widths["M"]) for ch in text) * size / 1000 * factor


def column_width_pt(width_chars):
    """Largeur d'une colonne Excel (en caractères de Calibri 11) en points, marges de la cellule déduites."""
    return int(width_chars * 7 + 5) * 0.75 - 4


def fit_size(text, size, width_chars, factor=1.0):
    """Taille de police de départ, ou la taille d'Excel immédiatement inférieure, jusqu'à ce que le texte tienne dans
    la case (6 au minimum)."""
    avail = column_width_pt(width_chars)
    for s in (size,) + tuple(x for x in FONT_SIZES if x < size):
        if text_width_pt(text, s, factor) <= avail:
            return s
    return FONT_SIZES[-1]


def _resized(style, size):
    font, fill, border, align, nf = style
    return (re.sub(r'<sz val="[\d.]+"\s*/>', f'<sz val="{size:g}"/>', font), fill, border, align, nf)


def _font_size(style):
    m = re.search(r'<sz val="([\d.]+)"', style[0])
    return float(m.group(1)) if m else 11.0


def _col_width(lay, ref):
    col = _col_num(_split(ref)[0])
    for a, b, w, _h in lay["cols"]:
        if a <= col <= b:
            return w
    return 8.43


def card_title(card, kind):
    return f"BI{card}" if kind == "BI" else f"{card}BO"


# ---------------------------------------------------------------- écriture .xlsx (sans dépendance externe)
def _col_num(letters):
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def _col_name(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _split(ref):
    m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    return m.group(1), int(m.group(2))


class _Styles:
    """cellXfs construits à partir de (police, remplissage, bordure, alignement, format) en XML."""

    def __init__(self):
        self.fonts, self.fills, self.borders, self.xfs = [], [
            '<fill><patternFill patternType="none"/></fill>', '<fill><patternFill patternType="gray125"/></fill>'], [], []
        self.index = {}
        self.add(('<font><sz val="11"/><color theme="1"/><name val="Calibri"/><family val="2"/></font>',
                  '<fill><patternFill patternType="none"/></fill>', '<border><left/><right/><top/><bottom/><diagonal/></border>',
                  {}, "0"))

    @staticmethod
    def _pos(lst, xml):
        xml = re.sub(r"\s+/>", "/>", xml)
        if xml not in lst:
            lst.append(xml)
        return lst.index(xml)

    def add(self, style):
        font, fill, border, align, nf = style
        key = (re.sub(r"\s+/>", "/>", font), re.sub(r"\s+/>", "/>", fill), re.sub(r"\s+/>", "/>", border),
               tuple(sorted(align.items())), nf)
        if key in self.index:
            return self.index[key]
        f, fl, b = self._pos(self.fonts, font), self._pos(self.fills, fill), self._pos(self.borders, border)
        al = "".join(f' {k}="{v}"' for k, v in sorted(align.items()))
        xf = (f'<xf numFmtId="{nf}" fontId="{f}" fillId="{fl}" borderId="{b}" xfId="0" applyFont="1" applyFill="1" '
              f'applyBorder="1" applyNumberFormat="1"' + (f' applyAlignment="1"><alignment{al}/></xf>' if al else "/>"))
        self.xfs.append(xf)
        self.index[key] = len(self.xfs) - 1
        return self.index[key]

    def xml(self):
        return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                f'<fonts count="{len(self.fonts)}">{"".join(self.fonts)}</fonts>'
                f'<fills count="{len(self.fills)}">{"".join(self.fills)}</fills>'
                f'<borders count="{len(self.borders)}">{"".join(self.borders)}</borders>'
                '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
                f'<cellXfs count="{len(self.xfs)}">{"".join(self.xfs)}</cellXfs>'
                '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')


def _cell(ref, style, value):
    if value is None or value == "":
        return f'<c r="{ref}" s="{style}"/>'
    if isinstance(value, (int, float)):
        return f'<c r="{ref}" s="{style}"><v>{value}</v></c>'
    return f'<c r="{ref}" s="{style}" t="inlineStr"><is><t xml:space="preserve">{escape(str(value))}</t></is></c>'


def _sheet_xml(cells, cols, rows, merges, landscape, drawing=False, fit=True, row_breaks=()):
    """cells : {ref: (style, valeur)} ; fit : une page (plans) ; sinon taille réelle (étiquettes)."""
    by_row = {}
    for ref, sv in cells.items():
        col, row = _split(ref)
        by_row.setdefault(row, []).append((_col_num(col), ref, sv))
    out = []
    for row in sorted(set(by_row) | set(rows)):
        items = "".join(_cell(ref, s, v) for _n, ref, (s, v) in sorted(by_row.get(row, [])))
        ht = f' ht="{rows[row]}" customHeight="1"' if row in rows else ""
        out.append(f'<row r="{row}"{ht}>{items}</row>')
    hidden = ' hidden="1"'
    col_xml = "".join(f'<col min="{a}" max="{b}" width="{w}" customWidth="1"{hidden if h else ""}/>'
                      for a, b, w, h in cols)
    merge_xml = (f'<mergeCells count="{len(merges)}">' + "".join(f'<mergeCell ref="{m}"/>' for m in merges)
                 + "</mergeCells>") if merges else ""
    fit_xml = '<sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>' if fit else ""
    setup = (f'<pageSetup paperSize="9" orientation="{"landscape" if landscape else "portrait"}"'
             + (' fitToWidth="1" fitToHeight="1"' if fit else "") + "/>")
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'{fit_xml}<sheetViews><sheetView showGridLines="0" workbookViewId="0"/></sheetViews>'
            '<sheetFormatPr defaultRowHeight="15"/>'
            f'<cols>{col_xml}</cols><sheetData>{"".join(out)}</sheetData>{merge_xml}'
            '<pageMargins left="0.7" right="0.7" top="0.75" bottom="0.75" header="0.3" footer="0.3"/>'
            f'{setup}'
            + (f'<rowBreaks count="{len(row_breaks)}" manualBreakCount="{len(row_breaks)}">'
               + "".join(f'<brk id="{r}" max="16383" man="1"/>' for r in row_breaks) + "</rowBreaks>" if row_breaks else "")
            + ('<drawing r:id="rId1"/>' if drawing else "") + "</worksheet>")


def _drawing_xml():
    body = "".join(D.BI_DRAWING)
    for name, rgb in SCHEME_RGB.items():          # couleurs du thème remplacées par leur valeur (pas de thème ici)
        body = re.sub(rf'<a:schemeClr val="{name}"\s*/>', f'<a:srgbClr val="{rgb}"/>', body)
        body = re.sub(rf'<a:schemeClr val="{name}">(.*?)</a:schemeClr>', rf'<a:srgbClr val="{rgb}">\1</a:srgbClr>', body)
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" '
            'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">' + body + "</xdr:wsDr>")


def card_sheet(styles, kind, card, names):
    """Cellules d'une feuille de carte (copie de « exemple ») : {ref: (style, valeur)}."""
    lay = D.BI if kind == "BI" else D.BO
    smap = [styles.add(s) for s in lay["styles"]]
    cells = {ref: (smap[s], v) for ref, s, v in lay["cells"]}
    title = card_title(card, kind)
    if kind == "BI":
        cells["O2"] = (cells.get("O2", (0, None))[0], title)
    else:
        cells["F11"] = (cells.get("F11", (0, None))[0], title)
        cells["O2"] = (cells.get("O2", (0, None))[0], title)
        for ref in ("B2", "F2", "J2"):
            cells[ref] = (cells[ref][0], "N° sortie")
    base = {ref: s for ref, s, _v in lay["cells"]}
    for idx, ref in lay["io"]:
        name = names.get((card, idx), "")
        st = lay["styles"][base[ref]] if ref in base else None
        if name and st is not None:
            size = _font_size(st)
            fitted = fit_size(name, size, _col_width(lay, ref))
            cells[ref] = (styles.add(_resized(st, fitted)) if fitted != size else cells[ref][0], name)
        else:
            cells[ref] = (cells.get(ref, (0, None))[0], name)
    return cells, lay


LABEL_TITLE_FILL = '<fill><patternFill patternType="solid"><fgColor rgb="FFD9E1F2"/><bgColor indexed="64"/></patternFill></fill>'


LABEL_W, LABEL_GAP = 10.5, 1.5              # largeur d'une colonne de noms, écart entre deux blocs


def label_sheet(styles, names, cards):
    """Feuille « Afficheur » : un bloc par carte d'entrées (3 par bande), titre « Entrée en NN BI », 8 lignes × 4
    colonnes de noms (index 0-7, 8-15, 16-23, 24-31). A4 paysage à taille réelle, 2 bandes par page.
    Retourne (cellules, colonnes, lignes, fusions, sauts de page)."""
    font = '<font><sz val="11"/><color theme="1"/><name val="Segoe UI"/><family val="2"/></font>'
    title_font = '<font><sz val="11"/><color theme="1"/><name val="Calibri"/><family val="2"/></font>'
    none = '<fill><patternFill patternType="none"/></fill>'

    def border(l, r, t, b):
        side = lambda tag, st: f'<{tag} style="{st}"><color indexed="64"/></{tag}>'
        return f'<border>{side("left", l)}{side("right", r)}{side("top", t)}{side("bottom", b)}<diagonal/></border>'
    title = styles.add((title_font, LABEL_TITLE_FILL, border("thin", "thin", "thin", "thin"), {"vertical": "center"}, "0"))
    cells, cols, rows, merges = {}, [], {}, []
    for k, card in enumerate(cards):
        band, pos = divmod(k, 3)
        top = 3 + band * 12                     # titre ; noms sur les lignes top+2 à top+9
        first = 1 + pos * 5                     # 4 colonnes de noms + 1 colonne d'écart
        cells[f"{_col_name(first)}{top}"] = (title, f"Entrée en {card} BI")
        cells[f"{_col_name(first + 1)}{top}"] = (title, None)
        merges.append(f"{_col_name(first)}{top}:{_col_name(first + 1)}{top}")
        rows[top] = 16.5
        for c in range(4):
            for r in range(8):
                name = names.get((card, c * 8 + r), "")
                size = fit_size(name, 11, LABEL_W, SEGOE_FACTOR) if name else 11
                st = styles.add((re.sub(r'<sz val="11"/>', f'<sz val="{size:g}"/>', font), none,
                                 border("medium" if c == 0 else "thin", "medium" if c == 3 else "thin",
                                        "medium" if r == 0 else "thin", "medium" if r == 7 else "thin"),
                                 {"vertical": "center"}, "0"))
                cells[f"{_col_name(first + c)}{top + 2 + r}"] = (st, name)
                rows[top + 2 + r] = 16.5
    for pos in range(3):
        first = 1 + pos * 5
        cols.append((first, first + 3, LABEL_W, False))
        cols.append((first + 4, first + 4, LABEL_GAP, False))
    bands = (len(cards) + 2) // 3
    return cells, cols, rows, merges, [2 + b * 12 for b in range(2, bands, 2)]


def write_plans(path, texts, kind):
    """Écrit le classeur des plans (BI ou BO). Retourne la liste des titres de cartes (vide : rien écrit)."""
    names = io_names(texts, kind)
    cards = cards_found(names, kind)
    if not cards:
        return []
    styles = _Styles()
    sheets = []                                 # (nom, xml, avec dessin)
    for card in cards:
        cells, lay = card_sheet(styles, kind, card, names)
        sheets.append((card_title(card, kind), _sheet_xml(cells, lay["cols"], lay["rows"], lay["merges"], True,
                                                          drawing=kind == "BI"), kind == "BI"))
    if kind == "BI":
        cells, cols, rows, merges, breaks = label_sheet(styles, names, cards)
        sheets.append(("Afficheur", _sheet_xml(cells, cols, rows, merges, True, fit=False, row_breaks=breaks), False))
    _write_package(path, sheets, styles)
    return [card_title(c, kind) for c in cards]


def _write_package(path, sheets, styles):
    wb_sheets = "".join(f'<sheet name="{escape(n)}" sheetId="{i + 1}" r:id="rId{i + 1}"/>' for i, (n, _x, _d) in enumerate(sheets))
    rels = "".join(f'<Relationship Id="rId{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                   f'relationships/worksheet" Target="worksheets/sheet{i + 1}.xml"/>' for i in range(len(sheets)))
    rels += (f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
             'relationships/styles" Target="styles.xml"/>')
    ct = "".join(f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" ContentType="application/vnd.openxmlformats-'
                 'officedocument.spreadsheetml.worksheet+xml"/>' for i in range(len(sheets)))
    drawings = [i for i, (_n, _x, d) in enumerate(sheets) if d]
    ct += "".join(f'<Override PartName="/xl/drawings/drawing{k + 1}.xml" ContentType="application/vnd.openxmlformats-'
                  'officedocument.drawing+xml"/>' for k in range(len(drawings)))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.'
                   'spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.'
                   'spreadsheetml.styles+xml"/>' + ct + "</Types>")
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
                   'officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                   f'<sheets>{wb_sheets}</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>')
        z.writestr("xl/styles.xml", styles.xml())
        for i, (_n, xml, d) in enumerate(sheets):
            z.writestr(f"xl/worksheets/sheet{i + 1}.xml", xml)
            if d:
                k = drawings.index(i) + 1
                z.writestr(f"xl/worksheets/_rels/sheet{i + 1}.xml.rels",
                           '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                           '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                           '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
                           f'relationships/drawing" Target="../drawings/drawing{k}.xml"/></Relationships>')
                z.writestr(f"xl/drawings/drawing{k}.xml", _drawing_xml())
