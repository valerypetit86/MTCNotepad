"""Fichier > Dossier machine : Excel (E/S par carte, mnémoniques, relevé SA/R) + PDF du programme + PDF des grafcets."""
import os

from PyQt6.QtGui import QPageLayout, QPageSize, QPdfWriter
from PyQt6.QtWidgets import QCheckBox, QDialog, QFileDialog, QLabel, QMessageBox, QPushButton, QVBoxLayout

import printing
from grafcet_view import GrafcetDialog
from mtc_tools import machine_sheets, write_workbook
from translations import tr
from mtc_parser import rev_register_of

LABEL_KEYS = ("sheet_info", "col_item", "col_value", "plc", "rev", "date", "sheet_io", "col_card", "col_addr",
              "col_var", "col_comment", "col_free", "free", "yes", "sheet_mnemo", "col_type", "col_restr",
              "sheet_read", "col_read", "col_write", "sheet_anom", "col_sev", "col_tab", "col_line", "col_msg",
              "no_anom", "sev_error", "sev_warning", "sev_info")


def labels(reg="R255"):
    """reg : registre de révision du programme (R255 ; R199, R240… sur un GME), cité par le libellé « rev »."""
    return {k: tr(f"dm.{k}", reg=reg) for k in LABEL_KEYS}


def problem_rows(main):
    """Résultat de la vérification (panneau Problèmes) : [[gravité, onglet, ligne, message]]."""
    from ui_common import tab_names
    lab = labels()
    names = tab_names()
    rows = []
    for p in getattr(main, "problems", []) or []:
        try:
            rows.append([lab.get("sev_" + p["sev"], p["sev"]), names[p["tab"]], p["line"] + 1,
                         tr(p["key"], **p["args"])])
        except Exception:
            continue
    return rows


def export_dossier(main):
    if not main.current_file_path and not any(ed.text().strip() for ed in main.editors_top):
        QMessageBox.information(main, tr("dm.title"), tr("dm.nothing"))
        return
    opts = QDialog(main)
    opts.setWindowTitle(tr("dm.title"))
    lay = QVBoxLayout(opts)
    lay.addWidget(QLabel(tr("dm.intro")))
    c_xlsx = QCheckBox(tr("dm.opt_xlsx"))
    c_prog = QCheckBox(tr("dm.opt_prog"))
    c_graf = QCheckBox(tr("dm.opt_graf"))
    for c in (c_xlsx, c_prog, c_graf):
        c.setChecked(True)
        lay.addWidget(c)
    go = QPushButton(tr("dm.choose_folder"))
    go.setDefault(True)
    go.clicked.connect(opts.accept)
    lay.addWidget(go)
    if opts.exec() != QDialog.DialogCode.Accepted:
        return
    start = os.path.dirname(main.current_file_path) if main.current_file_path else ""
    folder = QFileDialog.getExistingDirectory(main, tr("dm.title"), start)
    if not folder:
        return
    info = printing.title_info(main)
    plc = info[0]
    done, errors = [], []
    texts = main.program_texts()
    if c_xlsx.isChecked():
        path = os.path.join(folder, f"{plc}_dossier_machine.xlsx")
        try:
            write_workbook(path, machine_sheets(texts, labels(rev_register_of(info[1])), info, problem_rows(main)))
            done.append(path)
        except Exception as exc:
            errors.append(f"{path} : {exc}")
    if c_prog.isChecked():
        path = os.path.join(folder, f"{plc}_programme.pdf")
        try:
            writer = QPdfWriter(path)
            writer.setResolution(150)
            writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
            writer.setPageOrientation(QPageLayout.Orientation.Portrait)
            printing.paint_program(writer, printing.program_sections(main), info, main.font_family)
            done.append(path)
        except Exception as exc:
            errors.append(f"{path} : {exc}")
    if c_graf.isChecked():
        path = os.path.join(folder, f"{plc}_grafcets.pdf")
        try:
            dlg = getattr(main, "_grafcet_dlg", None)
            created = dlg is None
            if created:
                dlg = GrafcetDialog(main, main.grafcet_texts, main.goto_program_line, main.settings)
            else:
                dlg.refresh()
            if dlg.write_pdf(path):
                done.append(path)
            if created:
                dlg.close()
                dlg.deleteLater()
        except Exception as exc:
            errors.append(f"{path} : {exc}")
    text = tr("dm.done", folder=folder, files="\n".join(os.path.basename(p) for p in done)) if done else ""
    if errors:
        text += ("\n\n" if text else "") + tr("dm.errors") + "\n" + "\n".join(errors)
    QMessageBox.information(main, tr("dm.title"), text or tr("dm.nothing"))
