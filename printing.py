"""Impression et export PDF du programme (texte vectoriel, numéros de ligne, commentaires en couleur, cartouche)."""
import datetime
import os

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QPageLayout, QPageSize, QPainter, QPdfWriter
from PyQt6.QtPrintSupport import QPrintDialog, QPrinter
from PyQt6.QtWidgets import QFileDialog, QMessageBox

from grafcet_view import draw_title_block
from toast import notify
from translations import tr
from mtc_parser import rev_register_of

COMMENT_COLOR = "#2E7D32"
TEXT_COLOR = "#000000"
NUM_COLOR = "#808080"
SECTION_COLOR = "#1F4E79"


def is_comment_line(line):
    return line.lstrip().startswith("/")


def wrap_line(line, width):
    """Découpe une ligne trop longue en morceaux de `width` caractères (au moins un morceau)."""
    line = line.expandtabs(4)
    if width < 10 or len(line) <= width:
        return [line]
    return [line[i:i + width] for i in range(0, len(line), width)]


def build_rows(sections, width):
    """sections = [(titre, texte)] -> liste de lignes à dessiner :
    ('section', titre) | ('line', numéro, texte, est_commentaire, est_suite)."""
    rows = []
    for title, text in sections:
        if not text.strip():
            continue
        rows.append(("section", title))
        for n, raw in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
            comment = is_comment_line(raw)
            for k, part in enumerate(wrap_line(raw, width)):
                rows.append(("line", n if k == 0 else None, part, comment, k > 0))
    return rows


def title_info(main):
    path = getattr(main, "current_file_path", None) or ""
    plc = os.path.splitext(os.path.basename(path))[0] or "—"
    from mtc_parser import Revision
    get = getattr(main, "revision_reg", None)
    rev = Revision(str(getattr(main, "current_rev_value", "") or "—"), get() if callable(get) else "R255")
    return plc, rev, datetime.date.today().strftime("%d/%m/%Y")


def paint_program(device, sections, info, font_family="Courier New", color=True):
    """Dessine toutes les pages sur un QPagedPaintDevice (QPdfWriter ou QPrinter). Retourne le nombre de pages."""
    plc, rev, today = info
    painter = QPainter(device)
    try:
        painter.setRenderHints(QPainter.RenderHint.TextAntialiasing)
        dpi = float(device.logicalDpiX())
        mm = dpi / 25.4
        width, height = float(device.width()), float(device.height())
        block_h = 16 * mm
        body_h = height - block_h - 5 * mm

        font = QFont(font_family)
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setFixedPitch(True)
        font.setPixelSize(max(6, int(3.3 * mm)))
        painter.setFont(font)
        fm = QFontMetricsF(painter.font())
        char_w = fm.horizontalAdvance("0")
        line_h = fm.height() * 1.08
        num_w = char_w * 6
        width_chars = max(20, int((width - num_w - 2 * mm) / char_w))
        per_page = max(1, int(body_h / line_h))

        rows = build_rows(sections, width_chars)
        # pagination : un titre de section ne reste jamais seul en bas de page
        pages, cur = [], []
        for r in rows:
            if len(cur) >= per_page or (r[0] == "section" and len(cur) >= per_page - 2 and cur):
                pages.append(cur)
                cur = []
            cur.append(r)
        if cur or not pages:
            pages.append(cur)

        for p, page in enumerate(pages):
            if p:
                device.newPage()
            y = 0.0
            for r in page:
                if r[0] == "section":
                    bold = QFont(font)
                    bold.setBold(True)
                    painter.setFont(bold)
                    painter.setPen(QColor(SECTION_COLOR if color else TEXT_COLOR))
                    painter.drawText(QRectF(0, y, width, line_h), Qt.AlignmentFlag.AlignVCenter, r[1])
                    painter.setPen(QColor(NUM_COLOR if color else TEXT_COLOR))
                    painter.drawLine(int(0), int(y + line_h), int(width), int(y + line_h))
                    painter.setFont(font)
                else:
                    _k, num, txt, comment, _cont = r
                    if num is not None:
                        painter.setPen(QColor(NUM_COLOR if color else TEXT_COLOR))
                        painter.drawText(QRectF(0, y, num_w - char_w, line_h),
                                         Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(num))
                    painter.setPen(QColor(COMMENT_COLOR if (comment and color) else TEXT_COLOR))
                    painter.drawText(QRectF(num_w + char_w * 0.5, y, width - num_w, line_h),
                                     Qt.AlignmentFlag.AlignVCenter, txt)
                y += line_h
            draw_title_block(painter, QRectF(0, height - block_h, width, block_h), [
                (tr("graf.cart_plc"), plc, 24),
                (tr("print.cart_doc"), tr("print.cart_program"), 22),
                (tr("graf.cart_rev", reg=rev_register_of(rev)), rev, 16),
                (tr("graf.cart_date"), today, 14),
                (tr("graf.cart_page"), f"{p + 1} / {len(pages)}", 10),
            ])
        return len(pages)
    finally:
        painter.end()


def program_sections(main):
    """Les trois onglets (historique, déclarations, programme) sous forme [(titre, texte)]."""
    from ui_main import tab_names  # import tardif : évite l'import circulaire
    names = tab_names()
    return [(names[i].strip(), main.editors_top[i].text()) for i in range(len(main.editors_top))]


def export_pdf(main):
    info = title_info(main)
    path, _f = QFileDialog.getSaveFileName(main, tr("print.pdf_title"), f"programme_{info[0]}.pdf", "PDF (*.pdf)")
    if not path:
        return
    try:
        writer = QPdfWriter(path)
        writer.setResolution(150)
        writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        writer.setPageOrientation(QPageLayout.Orientation.Portrait)
        pages = paint_program(writer, program_sections(main), info, main.font_family)
    except Exception as exc:
        QMessageBox.warning(main, tr("common.warning"), str(exc))
        return
    notify(main, tr("toast.saved_pages", name=os.path.basename(path), n=pages), path)


def print_program(main):
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    printer.setPageOrientation(QPageLayout.Orientation.Portrait)
    dlg = QPrintDialog(printer, main)
    dlg.setWindowTitle(tr("print.title"))
    if dlg.exec() != QPrintDialog.DialogCode.Accepted:
        return
    try:
        paint_program(printer, program_sections(main), title_info(main), main.font_family,
                      color=printer.colorMode() == QPrinter.ColorMode.Color)
    except Exception as exc:
        QMessageBox.warning(main, tr("common.warning"), str(exc))
