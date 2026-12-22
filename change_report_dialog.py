"""Affichage > Rapport de modifications : fiche de tests à imprimer (original et modifié côte à côte, déclarations
en dessous)."""
import datetime
import os

from PyQt6.QtCore import QMarginsF
from PyQt6.QtGui import QPageLayout, QPageSize, QPdfWriter
from PyQt6.QtPrintSupport import QPrintDialog, QPrinter
from PyQt6.QtWidgets import (QDialog, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton,
                             QTextBrowser, QVBoxLayout)

from mtc_diff import change_report
from mtc_parser import parse_mtc_file
from mtc_tools import write_xlsx
from printing import title_info
from test_sheet import build_sheet
from toast import notify
from translations import tr


class ChangeReportDialog(QDialog):
    def __init__(self, main, old_texts, ref_name):
        super().__init__(main)
        self.main = main
        self.old_texts = list(old_texts)
        self.ref_name = ref_name
        self.setWindowTitle(tr("chg.title"))
        self.resize(1100, 700)
        lay = QVBoxLayout(self)
        self.head = QLabel("")
        self.head.setWordWrap(True)
        lay.addWidget(self.head)
        self.view = QTextBrowser()
        lay.addWidget(self.view, 1)
        bar = QHBoxLayout()
        self.buttons = {}
        for key, slot in (("chg.print", self.print_sheet), ("chg.pdf", self.export_pdf),
                          ("chg.xlsx", self.export), ("chg.other", self.choose_other)):
            b = QPushButton(tr(key))
            b.clicked.connect(lambda _c=False, f=slot: f())
            bar.addWidget(b)
            self.buttons[key] = b
        bar.addStretch(1)
        b_close = QPushButton(tr("btn.close"))
        b_close.clicked.connect(self.close)
        bar.addWidget(b_close)
        lay.addLayout(bar)
        note = QLabel(tr("chg.note"))
        note.setWordWrap(True)
        note.setStyleSheet("color: #606060;")
        lay.addWidget(note)
        self.rebuild()

    # ------------------------------------------------------------------
    def _rev_reg(self):
        """Registre de révision du programme (R255 ; R199, R240… sur un GME)."""
        get = getattr(self.main, "revision_reg", None)
        return get() if callable(get) else "R255"

    def _old_rev_reg(self):
        """Registre de révision de la version de référence, lu dans ses propres déclarations (1.17.1)."""
        import mtc_gme
        from mtc_parser import revision_register
        full = "".join(self.old_texts)
        return revision_register(full, mtc_gme.is_gme(getattr(self.main, "current_file_path", None), full))

    def rebuild(self):
        new_texts = self.main.program_texts()
        self.rows = change_report(self.old_texts, new_texts, self._rev_reg(), self._old_rev_reg())
        self.html, n_prog, n_decl = build_sheet(self.old_texts, new_texts, title_info(self.main), self.ref_name)
        self.view.setHtml(self.html)
        self.head.setText(tr("chg.intro2", ref=self.ref_name, prog=n_prog, decl=n_decl))
        for key in ("chg.print", "chg.pdf", "chg.xlsx"):
            self.buttons[key].setEnabled(bool(n_prog or n_decl or self.rows))

    def choose_other(self):
        picked = pick_reference(self.main)
        if picked is None:
            return
        self.old_texts, self.ref_name = picked
        self.rebuild()

    def _document(self):
        """Document Qt de la fiche (texte vectoriel, paysage)."""
        from PyQt6.QtGui import QTextDocument
        doc = QTextDocument()
        doc.setHtml(self.html)
        return doc

    def export_pdf(self):
        plc = title_info(self.main)[0]
        path, _f = QFileDialog.getSaveFileName(self, tr("chg.pdf"), f"fiche_tests_{plc}.pdf", "PDF (*.pdf)")
        if not path:
            return
        try:
            writer = QPdfWriter(path)
            writer.setResolution(120)
            writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
            writer.setPageOrientation(QPageLayout.Orientation.Landscape)
            writer.setPageMargins(QMarginsF(10, 10, 10, 10), QPageLayout.Unit.Millimeter)
            self._document().print(writer)
        except Exception as exc:
            QMessageBox.warning(self, tr("common.warning"), str(exc))
            return
        notify(self, tr("toast.saved", name=os.path.basename(path)), path)

    def print_sheet(self):
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        printer.setPageOrientation(QPageLayout.Orientation.Landscape)
        printer.setPageMargins(QMarginsF(10, 10, 10, 10), QPageLayout.Unit.Millimeter)
        dlg = QPrintDialog(printer, self)
        dlg.setWindowTitle(tr("chg.print"))
        if dlg.exec() != QPrintDialog.DialogCode.Accepted:
            return
        try:
            self._document().print(printer)
        except Exception as exc:
            QMessageBox.warning(self, tr("common.warning"), str(exc))

    def export(self):
        base = os.path.splitext(os.path.basename(self.main.current_file_path or "MTC"))[0]
        default = f"Modifications_{base}_{datetime.date.today():%Y%m%d}.xlsx"
        path, _f = QFileDialog.getSaveFileName(self, tr("chg.xlsx"), default, "Excel (*.xlsx)")
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        try:
            rows = [[tr(f"chg.kind_{k}", reg=self._rev_reg()), item, detail] for k, item, detail in self.rows]
            write_xlsx(path, tr("chg.sheet"), [tr("chg.col_kind"), tr("chg.col_item"), tr("chg.col_detail")],
                       rows, (24, 18, 90), center=(0, 1),
                       header_text="&L" + base.replace("&", "&&") + "&C" + tr("chg.title").replace("&", "&&")
                       + "&R" + datetime.date.today().strftime("%d/%m/%Y"), footer_text="&C&P / &N")
        except OSError:
            QMessageBox.warning(self, tr("common.warning"), tr("graf.export_error", path=path))
            return
        notify(self, tr("toast.saved", name=os.path.basename(path)), path)


def pick_reference(main):
    """Demande la version antérieure (fichier .mtc, par exemple une archive du même dossier) ;
    retourne ([historique, déclarations, programme], nom du fichier) ou None."""
    start = os.path.dirname(os.path.abspath(main.current_file_path)) if main.current_file_path else ""
    path, _f = QFileDialog.getOpenFileName(main, tr("chg.pick_title"), start, tr("file.filter"))
    if not path:
        return None
    try:
        data = parse_mtc_file(path, None)
    except Exception as exc:
        QMessageBox.critical(main, tr("common.error"), str(exc))
        return None
    return [data["history"], data["declarations"], data["programme"]], os.path.basename(path)


def show_change_report(main):
    if len(main.editors_top) < 3 or not main.current_file_path:
        QMessageBox.information(main, tr("common.warning"), tr("cmp.no_file"))
        return
    current = main.program_texts()
    if main.compare_path and main.baseline is not None:           # comparaison en cours : on la reprend
        old, ref = list(main.baseline), os.path.basename(main.compare_path)
    elif main.baseline is not None and list(main.baseline) != current:   # modifications en cours : version enregistrée
        old, ref = list(main.baseline), tr("chg.ref_disk")
    else:                                                           # rien en cours : version antérieure à choisir
        QMessageBox.information(main, tr("chg.title"), tr("chg.ask_previous"))
        picked = pick_reference(main)
        if picked is None:
            return
        old, ref = picked
    dlg = ChangeReportDialog(main, old, ref)
    dlg.exec()
