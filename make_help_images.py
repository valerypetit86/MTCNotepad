"""Captures d'écran de l'aide : l'application se photographie elle-même (PNG nets, cadrés sur chaque fenêtre).

    python make_help_images.py [programme.mtc] [--lang fr,en] [--no-compile]

Programme par défaut : C:\\V30_root\\mtc86\\appli\\MTC352\\MTC352.MTC (sinon un petit programme d'exemple).
Résultat : help_images\\<langue>\\<page>.png (puis <page>_2.png, ...), affichés en haut de la page d'aide
correspondante (help_view.py). Les réglages de l'utilisateur ne sont pas touchés (dossier temporaire) ; le
programme n'est jamais enregistré. La capture « compile » lance une vraie compilation (fichiers .OBJ / .HEX
réécrits dans le dossier du programme, comme sous DOSBox) : --no-compile pour l'éviter.
"""
import os
import sys
import tempfile
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
DEFAULT_PROGRAM = r"C:\V30_root\mtc86\appli\MTC352\MTC352.MTC"
OUT = os.path.join(HERE, "help_images")
WIN_SIZE = (1280, 800)

log_lines = []


def log(msg):
    print(msg)
    log_lines.append(msg)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    langs = ["fr", "en"]
    for a in sys.argv[1:]:
        if a.startswith("--lang="):
            langs = [x.strip() for x in a.split("=", 1)[1].split(",") if x.strip()]
    do_compile = "--no-compile" not in sys.argv
    program = args[0] if args else DEFAULT_PROGRAM

    from PyQt6.QtCore import QPoint, QRect
    from PyQt6.QtGui import QColor, QPainter
    from PyQt6.QtWidgets import QApplication, QDialog, QFileDialog, QMenu, QMessageBox

    tmp = tempfile.mkdtemp(prefix="mtc_help_images_")
    # aucune boîte bloquante ; réglages et copies de secours dans un dossier temporaire
    for nm in ("information", "warning", "critical", "question"):
        setattr(QMessageBox, nm, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok))
    QMessageBox.exec = lambda self: 0
    QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: ("", ""))
    QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: ("", ""))
    QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: "")

    app = QApplication.instance() or QApplication(sys.argv[:1])
    import version
    for mod in list(sys.modules.values()):
        if getattr(mod, "user_dir", None) is version.user_dir:
            mod.user_dir = lambda: tmp
    version.user_dir = lambda: tmp
    from main import apply_light_theme
    apply_light_theme(app)

    if not os.path.isfile(program):
        import selftest
        program = os.path.join(tmp, "EXEMPLE.MTC")
        with open(program, "w", encoding="latin-1", newline="") as f:
            f.write(selftest.SAMPLE)
        do_compile = False
        log(f"Programme introuvable : exemple intégré utilisé ({program})")

    def pump(seconds=0.3):
        end = time.time() + seconds
        while time.time() < end:
            app.processEvents()
            time.sleep(0.02)

    for lang in langs:
        folder = os.path.join(OUT, lang)
        os.makedirs(folder, exist_ok=True)
        for old in os.listdir(folder):              # pas d'anciennes captures orphelines
            if old.lower().endswith(".png"):
                try:
                    os.remove(os.path.join(folder, old))
                except OSError:
                    pass
        counts = {}

        def next_name(page):
            n = counts.get(page, 0) + 1
            counts[page] = n
            return page if n == 1 else f"{page}_{n}"

        def write(name, pm, extra=""):
            pm.save(os.path.join(folder, name + ".png"), "PNG")
            log(f"  [{lang}] {name}.png  {pm.width()}x{pm.height()}{extra}")

        def save(page, widget, crop=None):
            """Capture de page : <page>.png puis <page>_2.png... (insérées automatiquement dans la page d'aide)."""
            try:
                pump()
                write(next_name(page), widget.grab(crop) if crop is not None else widget.grab())
            except Exception:
                log(f"  [{lang}] ÉCHEC capture {page} :\n{traceback.format_exc()}")

        def rect_in(widget, ancestor):
            """Rectangle d'un widget dans les coordonnées (logiques) d'un de ses parents."""
            return QRect(widget.mapTo(ancestor, QPoint(0, 0)), widget.size())

        def composite(base_widget, overlays, crop=None, pad=8):
            """Photo de base_widget avec des fenêtres flottantes (menus, listes déroulantes) dessinées par-dessus,
            recadrée sur `crop` (coordonnées logiques) agrandi pour contenir les fenêtres flottantes."""
            base = base_widget.grab()
            ratio = base.devicePixelRatio() or 1.0
            painter = QPainter(base)
            area = QRect(crop) if crop is not None else None
            for pm, gpos in overlays:
                at = base_widget.mapFromGlobal(gpos)
                w = int(pm.width() / (pm.devicePixelRatio() or 1.0))
                h = int(pm.height() / (pm.devicePixelRatio() or 1.0))
                painter.drawPixmap(at, pm)
                painter.setPen(QColor("#9E9E9E"))
                painter.drawRect(at.x(), at.y(), w - 1, h - 1)
                if area is not None:
                    area = area.united(QRect(at.x(), at.y(), w, h))
            painter.end()
            if area is None:
                return base
            area = area.adjusted(-pad, -pad, pad, pad).intersected(QRect(0, 0, base_widget.width(),
                                                                         base_widget.height()))
            return base.copy(QRect(int(area.x() * ratio), int(area.y() * ratio),
                                   int(area.width() * ratio), int(area.height() * ratio)))

        def save_with_menu(name, menu, global_pos, margin=(260, 140, 40)):
            """Fenêtre principale avec un menu dessiné par-dessus (aucun menu réellement ouvert)."""
            try:
                pump()
                menu.adjustSize()
                mp = menu.grab()
                at = win.mapFromGlobal(global_pos)
                mh = int(mp.height() / (mp.devicePixelRatio() or 1.0))
                mw = int(mp.width() / (mp.devicePixelRatio() or 1.0))
                right, above, below = margin
                top = max(0, at.y() - above)
                crop = QRect(0, top, min(win.width(), at.x() + mw + right),
                             min(win.height(), at.y() + mh + below) - top)
                write(name, composite(win, [(mp, global_pos)], crop, pad=0), " (avec menu)")
            except Exception:
                log(f"  [{lang}] ÉCHEC capture {name} :\n{traceback.format_exc()}")

        def popup_of(combo):
            """Ouvre la liste déroulante, la photographie et la referme : (pixmap, position globale)."""
            combo.showPopup()
            pump(0.5)
            popup = combo.view().window()
            pm = popup.grab()
            gpos = popup.mapToGlobal(QPoint(0, 0))
            combo.hidePopup()
            pump(0.2)
            return pm, gpos

        def step(name, func):
            try:
                func()
            except Exception:
                log(f"  [{lang}] ÉCHEC étape {name} :\n{traceback.format_exc()}")

        import translations
        translations.set_language(lang)
        import ui_main
        win = ui_main.MTCNotepad()
        win.resize(*WIN_SIZE)
        win.move(40, 40)
        win.show()
        pump(0.5)
        win.load_file(program, quiet=True)
        pump(1.5)
        prog_ed = win.editors_top[2]

        def show_line(tab, line):
            win.tabs.setCurrentIndex(tab)
            ed = win.editors_top[tab]
            line = max(0, min(line, ed.lines() - 1))
            ed.setCursorPosition(line, 0)
            ed.SendScintilla(ed.SCI_SETFIRSTVISIBLELINE, max(0, line - 3))
            pump()

        def snap(name, widget, crop=None):
            """Capture nommée : help_images/<langue>/<name>.png (repère <!--img:name--> du texte d'aide)."""
            try:
                pump()
                write(name, widget.grab(crop) if crop is not None else widget.grab())
            except Exception:
                log(f"  [{lang}] ÉCHEC capture {name} :\n{traceback.format_exc()}")

        import re
        from collections import Counter
        counter = Counter(re.findall(r"(?<![A-Za-z0-9_])((?:SQ|SA|YV|KA|SB|L|E)\d+)(?![A-Za-z0-9_:])",
                                     prog_ed.text()))
        frequent = [w for w, c in counter.most_common() if 4 <= c <= 25]

        # --- prise en main ------------------------------------------------------
        log(f"  [{lang}] programme : {program}")
        step("main_window", lambda: (show_line(2, 40), snap("main_window", win)))
        decl_tab = 1 if win.editors_top[1].lines() > 5 else 0
        if decl_tab == 0:
            log(f"  [{lang}] onglet Déclarations vide (pas de repère / ***** DECLARATIONS *****) : "
                "capture « tabs » faite sur l'onglet Historique")
        step("tabs", lambda: (show_line(decl_tab, 0), snap("tabs", win, QRect(0, 0, win.width(),
                                                                                 min(win.height(), 560)))))
        step("statusbar", lambda: snap("statusbar", win.status_bar))

        def open_dialog():
            from open_dialog import OpenDialog
            dlg = OpenDialog("", win)
            dlg.show()
            snap("open", dlg)
            dlg.close()
        step("open", open_dialog)

        def workspace():
            win.toggle_workspace(True)
            win.update_workspace()
            pump(0.5)
            snap("workspace", win.workspace_dock)
            import project_files as pf
            groups, _h = pf.scan_folder(os.path.dirname(os.path.abspath(program)))
            rows = groups.get("script") or groups.get("result") or groups.get("doc") or []
            if not rows:
                log(f"  [{lang}] aucun script/listing dans le dossier : capture text_viewer ignorée")
                return
            w = win.open_text_file(rows[0][1])
            w.resize(900, 520)
            w.move(80, 80)
            pump(0.6)
            snap("text_viewer", w)
            w.close()
        step("workspace", workspace)

        # --- lire et naviguer -------------------------------------------------
        step("view", lambda: (show_line(2, 40), win.on_toggle_split_triggered(True), snap("view", win),
                              win.on_toggle_split_triggered(False)))

        def search():
            word = frequent[0] if frequent else (counter.most_common(1)[0][0] if counter else "R255")
            log(f"  [{lang}] mot recherché : {word} ({counter.get(word, 0)} fois)")
            win.show_search_panel()
            win.search_input.setText(word)
            win.perform_occurrence_search()
            pump(0.5)
            snap("search", win)
            win.occurrences_dock.hide()
            win.show_replace()
            pump(0.4)
            dlg = getattr(win, "_replace_dlg", None)
            if dlg is not None:
                dlg.find_edit.setText(word)
                snap("replace", dlg)
                dlg.close()
        step("search", search)

        def watch():
            show_line(2, 40)
            names = frequent[:3]
            for n in names:
                win.toggle_watch(n)
            pump(0.5)
            log(f"  [{lang}] variables surveillées : {', '.join(names)}")
            snap("watch", win)
            win.clear_watch()
            pump(0.2)
        step("watch", watch)

        def context_menu():
            # le menu contextuel est photographié au lieu d'être affiché (pas de boucle bloquante)
            original_exec = QMenu.exec

            def grab_menu(menu, *a, **k):
                gpos = a[0] if a and isinstance(a[0], QPoint) else menu.pos()
                save_with_menu("context", menu, gpos)
                return None
            QMenu.exec = grab_menu
            try:
                show_line(2, 40)
                ed = prog_ed
                line = 40
                for i in range(40, min(ed.lines(), 400)):
                    t = ed.text(i)
                    if t.strip() and not t.lstrip().startswith("/"):
                        line = i
                        break
                pos = ed.positionFromLineIndex(line, 0)
                x = ed.SendScintilla(ed.SCI_POINTXFROMPOSITION, 0, pos) + 4
                y = ed.SendScintilla(ed.SCI_POINTYFROMPOSITION, 0, pos) + 4
                win.show_editor_menu(ed, ed.mapToGlobal(QPoint(x, y)), QPoint(x, y))
            finally:
                QMenu.exec = original_exec
        step("context", context_menu)

        # --- analyser ---------------------------------------------------------
        def check():
            win.run_check()
            win.show_problems_panel()
            pump(0.5)
            snap("check", win)
            win.problems_dock.hide()
        step("check", check)

        def tables():
            win.show_mnemonics()
            pump(0.8)
            dlg = win._mnemonics_dlg
            dlg.resize(1000, 640)
            snap("mnemonics", dlg)
            dlg.close()
            win.show_readings()
            pump(0.8)
            dlg = win._readings_dlg
            dlg.resize(1000, 640)
            snap("readings", dlg)
            dlg.close()
            win.toggle_outline(True)
            pump(0.6)
            show_line(2, 40)
            snap("outline", win)
            win.toggle_outline(False)
        step("tables", tables)

        def grafcets():
            win.show_grafcets()
            pump(1.5)
            dlg = win._grafcet_dlg
            dlg.resize(1200, 760)
            pump(1.0)
            snap("grafcets", dlg)
            dlg.close()
        step("grafcets", grafcets)

        # --- imprimer et exporter : fenêtre « Dossier machine » (photographiée au lieu d'être affichée) ---
        def dossier_dialog():
            import dossier
            original_exec = QDialog.exec

            def grab_dialog(dlg, *a, **k):
                dlg.show()
                dlg.adjustSize()
                snap("dossier", dlg)
                dlg.hide()
                return 0                      # « Annuler » : rien n'est généré
            QDialog.exec = grab_dialog
            try:
                dossier.export_dossier(win)
            finally:
                QDialog.exec = original_exec
        step("dossier", dossier_dialog)

        # --- réglages ---------------------------------------------------------
        def settings():
            from settings_dialog import SettingsDialog
            from ui_common import DEFAULT_SETTINGS, MIN_FONT_SIZE, MAX_FONT_SIZE
            names = ["settings_display", "settings_compare", "settings_grafcets", "settings_files",
                     "settings_check", "settings_update"]
            dlg = SettingsDialog(win.current_settings_values(), DEFAULT_SETTINGS, lambda *a: None,
                                 MIN_FONT_SIZE, MAX_FONT_SIZE, win)
            dlg.show()
            if dlg.tabs.count() != len(names):
                log(f"  [{lang}] la fenêtre Paramètres a {dlg.tabs.count()} onglets (6 attendus) : vérifier les noms")
            for i in range(dlg.tabs.count()):
                dlg.tabs.setCurrentIndex(i)
                snap(names[i] if i < len(names) else f"settings_{i + 1}", dlg)
            dlg.close()
        step("settings", settings)

        # --- compilation (avant toute modification du texte) ----------------
        def compile_page():
            """Pages « Compiler » : vues recadrées sur chaque zone de la fenêtre (repères <!--img:...--> de
            help_compile.py), avant et après une vraie compilation."""
            from PyQt6.QtWidgets import QGroupBox
            win.open_compile_dialog()
            pump(0.5)
            dlg = win._compile_dlg
            if dlg is None:
                raise RuntimeError("fenêtre Compiler non ouverte (module unicorn installé ?)")
            dlg.resize(900, 720)
            pump(0.5)
            boxes = dlg.findChildren(QGroupBox)
            top = next(b for b in boxes if b.isAncestorOf(dlg.combo_proc))
            cmd_box = next(b for b in boxes if b.isAncestorOf(dlg.edit_cmds))

            def shot(name, func):
                try:
                    func()
                except Exception:
                    log(f"  [{lang}] ÉCHEC capture {name} :\n{traceback.format_exc()}")

            shot("compile_target", lambda: write("compile_target", dlg.grab(rect_in(top, dlg))))
            shot("compile_proc", lambda: write("compile_proc", composite(dlg, [popup_of(dlg.combo_proc)],
                                                                          rect_in(top, dlg))))
            start_index = dlg.combo_proc.currentIndex()

            def script_view():
                if not dlg.btn_show_script.isVisible():
                    log(f"  [{lang}] pas de script dans le dossier : capture compile_script ignorée")
                    return
                dlg.btn_show_script.setChecked(True)
                pump(0.4)
                write("compile_script", dlg.grab(rect_in(cmd_box, dlg)))
                dlg.btn_show_script.setChecked(False)
                pump(0.3)
            shot("compile_script", script_view)
            shot("compile_cmds", lambda: (pump(), write("compile_cmds", dlg.grab(rect_in(cmd_box, dlg)))))
            shot("compile_env", lambda: write("compile_env", composite(dlg, [popup_of(dlg.combo_env)],
                                                                        rect_in(cmd_box, dlg))))

            def custom_view():
                std = next((p for p in dlg.procedures if p.key == "standard"), None)
                i = dlg.combo_proc.findData("custom")
                if i < 0:
                    return
                dlg.combo_proc.setCurrentIndex(i)
                pump(0.3)
                if std is not None:
                    dlg.edit_cmds.setPlainText("\n".join(std.lines))
                    dlg.combo_env.setCurrentIndex(max(0, dlg.combo_env.findData(std.env)))
                pump(0.3)
                write("compile_custom", composite(dlg, [], rect_in(cmd_box, dlg).united(rect_in(top, dlg))))
                dlg.edit_cmds.setPlainText("")         # rien de mémorisé pour le dossier
                dlg.combo_proc.setCurrentIndex(start_index)
                pump(0.3)
            shot("compile_custom", custom_view)

            if do_compile:
                dlg.start()
                end = time.time() + 600          # GEN352.CSD : PLM86, LINK86, LOC86, GENTAB, MCO86, OH86
                while dlg.worker is not None and time.time() < end:
                    pump(0.2)
                pump(0.5)
            shot("compile", lambda: write("compile", dlg.grab()))
            shot("compile_result", lambda: write("compile_result", dlg.grab(
                rect_in(dlg.lbl_result, dlg).united(rect_in(dlg.log, dlg)))))
            shot("compile_diag", lambda: write("compile_diag", dlg.grab(
                rect_in(dlg.diag_list.parentWidget(), dlg))))
            dlg.close()
            pump(0.3)
            bar = win.menuBar()
            act = next(a for a in bar.actions() if a.menu() is not None
                       and a.text().replace("&", "") == translations.tr("menu.compile").replace("&", ""))
            geo = bar.actionGeometry(act)
            save_with_menu("compile_menu", act.menu(), bar.mapToGlobal(geo.bottomLeft()), margin=(320, 30, 60))
        step("compile", compile_page)

        # --- éditeur PL/M (.P86) : écrans GEM du dossier du programme ---
        def p86_page():
            import ui_p86
            files = ui_p86.p86_files_in(os.path.dirname(os.path.abspath(program)))
            if not files:
                log(f"  [{lang}] aucun .P86 dans le dossier du programme : captures p86_* ignorées")
                return
            w = win.open_p86(files[0])
            if w is None:
                raise RuntimeError("éditeur .P86 non ouvert")
            w.resize(1360, 800)
            w.move(60, 60)
            pump(0.8)
            trees = [n for n, _o in w.model.trees]
            # écran le plus riche (le plus d'objets), avec ses flags à 1 pour montrer les couleurs
            best = max(trees, key=lambda n: len(w.model.tree(n))) if trees else ""
            if best:
                w.show_tree(best)
                import plm_model
                for var in plm_model.flags_of_tree(w.model, best)[:1]:
                    w.toggle_flag(var, True)
                pump(0.3)
                objs = w.model.tree(best)
                field = next((o for o in objs if o.kind == "rmtc"), objs[0] if objs else None)
                if field is not None:
                    w.goto(field.line, 0)
            pump(0.5)
            snap("p86_window", w)
            snap("p86_preview", w.side)
            w.editor.setModified(False)
            w.close()
            pump(0.3)
        step("p86", p86_page)

        # --- édition, barre d'outils, comparaison, fiche de tests (modifications en mémoire, jamais enregistrées) ---
        def edit():
            win.on_toggle_edit_triggered(True)
            pump(0.3)
            ed = prog_ed
            line = 45 if ed.lines() > 50 else 2
            ed.insertAt("/ AJOUT POUR L'EXEMPLE DE L'AIDE\n", line, 0)
            ed.insertAt("/ (ligne modifiée)\n", line + 6, 0)
            win.refresh_diff()
            show_line(2, line - 2)
            pump(0.5)
            snap("edit", win)
            # barre d'outils complète : un signet posé fait apparaître les boutons signet ◀ ▶
            try:
                win.toggle_bookmark(ed, line + 2)
            except Exception:
                pass
            pump(0.4)
            snap("toolbar", win.toolbar)
            acts = [win.action_insert_decl, win.action_outline_mark, win.action_outline_mark2]
            rects = [win.toolbar.widgetForAction(x).geometry() for x in acts if win.toolbar.widgetForAction(x)]
            if rects:
                r = rects[0]
                for x in rects[1:]:
                    r = r.united(x)
                snap("markers", win.toolbar, r.adjusted(-6, -4, 6, 4).intersected(win.toolbar.rect()))
        step("edit", edit)

        def compare():
            win.toggle_original(True)
            pump(0.8)
            snap("compare", win)
            win.toggle_original(False)
        step("compare", compare)

        def report():
            from change_report_dialog import ChangeReportDialog
            dlg = ChangeReportDialog(win, list(win.baseline), translations.tr("chg.ref_disk"))
            dlg.show()
            pump(0.8)
            snap("report", dlg)
            dlg.close()
        step("report", report)

        # fermeture sans enregistrer
        for ed in win.editors_top + win.editors_bottom:
            ed.setModified(False)
        win.has_unsaved_changes = lambda: False
        for name in ("_grafcet_dlg", "_mnemonics_dlg", "_readings_dlg", "_help_dlg", "_replace_dlg"):
            d = getattr(win, name, None)
            if d is not None:
                d.close()
        win.close()
        pump(0.3)

    with open(os.path.join(OUT, "captures.log"), "w", encoding="utf-8") as f:
        f.write("\n".join(log_lines) + "\n")
    log(f"\nTerminé : {OUT}")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        os.makedirs(OUT, exist_ok=True)
        with open(os.path.join(OUT, "captures.log"), "a", encoding="utf-8") as f:
            f.write("\n".join(log_lines) + "\n" + traceback.format_exc())
    if "--pause" in sys.argv:
        input("Entrée pour fermer...")
