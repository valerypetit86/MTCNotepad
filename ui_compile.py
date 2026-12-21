"""Compilation sans DOSBox (menu Outils, Ctrl+F9) : classe « mixin » de la fenêtre principale.

Les compilateurs d'origine de V30_root (MCO80, MCO86, MCO.EXE, OH80, OH86, PLM86, LINK86...) sont exécutés par
l'émulateur intégré (mtc_dosemu / mtc_toolchain / mtc_compile) ; la fenêtre est dans compile_dialog.py.
Le module « unicorn » (émulateur 8086) est nécessaire : s'il manque, le menu reste présent et explique pourquoi.
"""
from ui_common import *


def compile_available():
    """(True, "") si l'émulateur peut fonctionner, sinon (False, raison)."""
    try:
        import unicorn
        # Création d'un vrai processeur 8086 : unicorn 2.1+ charge alors son module d'architecture
        # (unicorn.unicorn_py3.arch.intel), que PyInstaller oublie s'il n'est pas déclaré (main.spec).
        unicorn.Uc(unicorn.UC_ARCH_X86, unicorn.UC_MODE_16)
        return True, ""
    except Exception as e:          # module absent, DLL introuvable ou exe incomplet
        return False, str(e)


class CompileMixin:
    def create_compile_menu(self, menubar):
        """Menu « Outils » (à créer avant le menu « ? »)."""
        self._compile_dlg = None
        self.action_compile = QAction(make_icon("compile"), tr("act.compile"), self)
        self.action_compile.setShortcut("Ctrl+F9")
        self.action_compile.setToolTip(tr("tip.compile"))
        self.action_compile.setStatusTip(tr("tip.compile"))
        self.action_compile.triggered.connect(lambda *_: self.open_compile_dialog())
        self.action_compile.setVisible(False)          # affiché pour un programme local (update_compile_action)

        self.action_compile_root = QAction(tr("act.compile_root"), self)
        self.action_compile_root.setToolTip(tr("tip.compile_root"))
        self.action_compile_root.triggered.connect(lambda *_: self.choose_compile_root())

        # injection du .HEX dans un MTC90 par le câble série USB (remplace Tera Term)
        self._inject_dlg = None
        self.action_inject = QAction(tr("act.inject"), self)
        self.action_inject.setToolTip(tr("tip.inject"))
        self.action_inject.setStatusTip(tr("tip.inject"))
        self.action_inject.triggered.connect(lambda *_: self.open_inject_dialog())
        self.action_inject.setVisible(False)           # affiché pour un programme de MTC90 (update_compile_action)

        menu = menubar.addMenu(tr("menu.compile"))
        menu.addAction(self.action_compile)
        menu.addAction(self.action_inject)
        menu.addSeparator()
        menu.addAction(self.action_compile_root)
        self.create_p86_actions(menu)              # sources PL/M (.P86) : ui_p86.py
        menu.addSeparator()
        for kind in ("BI", "BO"):                 # plans de câblage des cartes MTC80/86 (io_plans.py)
            act = QAction(tr(f"plan.act_{kind.lower()}"), self)
            act.setToolTip(tr(f"plan.tip_{kind.lower()}"))
            act.triggered.connect(lambda _c=False, k=kind: self.export_io_plans(k))
            menu.addAction(act)
            setattr(self, f"action_plan_{kind.lower()}", act)
        return menu

    def export_io_plans(self, kind):
        """Outils > Plans de câblage BI / BO (MTC80/86) : classeur Excel, une feuille par carte déclarée et, pour les
        entrées, la feuille d'étiquettes. Jamais enregistré à côté d'un programme du réseau."""
        import io_plans
        import mtc_series
        from toast import notify
        if mtc_series.series_of(self.current_file_path or "") == "90":
            QMessageBox.information(self, tr(f"plan.act_{kind.lower()}").rstrip(".…"), tr("plan.mtc90"))
            return
        texts = self.program_texts()
        names = io_plans.io_names(texts, kind)
        if not io_plans.cards_found(names, kind):
            QMessageBox.information(self, tr(f"plan.act_{kind.lower()}").rstrip(".…"), tr(f"plan.none_{kind.lower()}"))
            return
        src = self.current_file_path or ""
        stem = os.path.splitext(os.path.basename(src))[0] or "MTC"
        folder = os.path.dirname(src) if src and not is_network_path(src) else os.path.expanduser("~/Documents")
        path, _f = QFileDialog.getSaveFileName(self, tr(f"plan.act_{kind.lower()}").rstrip(".…"),
                                               os.path.join(folder, f"{stem}_plans_{kind}.xlsx"), "Excel (*.xlsx)")
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        if is_network_path(path):
            QMessageBox.warning(self, tr("common.warning"), tr("plan.network"))
            return
        try:
            cards = io_plans.write_plans(path, texts, kind)
        except OSError:
            QMessageBox.warning(self, tr("common.warning"), tr("graf.export_error", path=path))
            return
        notify(self, tr("plan.saved", name=os.path.basename(path), cards=", ".join(cards)), path)

    def in_compile_root(self, path=None):
        """True si le fichier est dans V30_root (dossier choisi pour la compilation ou C:\\V30_root)."""
        path = path if path is not None else self.current_file_path
        if not path:
            return False
        p = os.path.normcase(os.path.abspath(path))
        for root in {self.compile_root_default(), V30_ROOT}:
            r = os.path.normcase(os.path.abspath(root))
            try:
                if os.path.commonpath([p, r]) == r:
                    return True
            except ValueError:
                pass
        return False

    def compile_allowed(self, path=None):
        """Compilation possible pour un programme enregistré sur ce PC (dossier de travail, V30_root, clé USB) ; jamais
        pour un fichier du réseau (J:, \\serveur\…) : la compilation écrit le .HEX et les listings à côté du .MTC, et
        les dossiers du réseau ne sont jamais modifiés. Les outils sont pris dans V30_root (fenêtre Compiler)."""
        path = path if path is not None else self.current_file_path
        return bool(path) and not is_network_path(path) and not self.is_gme_program(path)

    def is_gme_program(self, path=None):
        """1.17.0 : programme de GME, compilé sur la machine elle-même (menu 4.4, F6) : pas de compilation ici."""
        import mtc_gme
        path = path if path is not None else self.current_file_path
        head = ""
        editors = getattr(self, "editors_top", None)
        if editors and path == self.current_file_path:
            try:
                head = editors[0].text()
            except (RuntimeError, AttributeError):
                head = ""
        return mtc_gme.is_gme(path, head)

    def update_compile_action(self):
        """Compiler : affiché pour tout programme ouvert depuis ce PC, masqué pour un fichier du réseau."""
        if hasattr(self, "action_compile"):
            self.action_compile.setVisible(self.compile_allowed())
        if hasattr(self, "action_inject"):
            import mtc_inject
            self.action_inject.setVisible(bool(self.current_file_path) and mtc_inject.is_mtc90(self.current_file_path))

    def compile_root_default(self):
        return str(self.settings.value("compile/v30_root", "") or "") or V30_ROOT

    def open_compile_dialog(self):
        ok, why = compile_available()
        if not ok:
            QMessageBox.warning(self, tr("bld.title_short"), tr("bld.no_engine", err=why))
            return
        path = self.current_file_path
        if not path:
            QMessageBox.information(self, tr("bld.title_short"), tr("bld.no_file"))
            return
        if self.is_gme_program(path):
            QMessageBox.information(self, tr("bld.title_short"), tr("bld.gme"))
            return
        if not self.compile_allowed(path):
            QMessageBox.information(self, tr("bld.title_short"), tr("bld.network"))
            return
        # avertissements ou erreurs encore présents : prévenir avant de compiler
        if getattr(self, "check_enabled", True) and hasattr(self, "run_check"):
            try:
                self.run_check()
                serious = [p for p in self.problems if p["sev"] != "info"]
            except Exception:
                serious = []
            if serious:
                errors = sum(1 for p in serious if p["sev"] == "error")
                if not ask_yes_no(self, tr("bld.title_short"),
                                  tr("bld.problems", errors=errors, warnings=len(serious) - errors),
                                  default_yes=False):
                    if hasattr(self, "show_problems_panel"):
                        self.show_problems_panel()
                    return
        from compile_dialog import CompileDialog
        dlg = self._compile_dlg
        if dlg is not None:
            try:
                same = os.path.normcase(dlg.mtc_path) == os.path.normcase(os.path.abspath(path))
                if dlg.isVisible() and same:
                    dlg.raise_()
                    dlg.activateWindow()
                    return
                if dlg.isVisible():
                    dlg.close()
                    if dlg.isVisible():          # compilation en cours non interrompue
                        return
            except RuntimeError:                 # fenêtre déjà détruite par Qt
                pass
        dlg = CompileDialog(self, path, self.settings, V30_ROOT)
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        dlg.destroyed.connect(lambda *_: setattr(self, "_compile_dlg", None))
        self._compile_dlg = dlg
        dlg.show()

    def update_eprom_label(self, force=False):
        """Barre d'état : EPROM à programmer (série 80 / 86), adresse de début du .HEX et remplissage."""
        lbl = getattr(self, "lbl_eprom", None)
        if lbl is None:
            return
        import datetime
        import eprom
        import mtc_inject
        path = self.current_file_path
        hexp = mtc_inject.hex_path_for(path) if path and eprom.series_of(path) else None
        try:
            mtime = os.path.getmtime(hexp) if hexp else None
        except OSError:
            mtime = None
        key = (path, hexp, mtime)
        if not force and getattr(self, "_eprom_key", None) == key:
            return
        self._eprom_key = key
        series = eprom.series_of(path) if path else None
        if series is None:
            lbl.setVisible(False)
            self.sep_eprom.setVisible(False)
            return
        info = eprom.eprom_info(path, hexp) if hexp else None
        color = ""
        if info is None:
            text, tip = tr("eprom.no_hex"), tr("eprom.no_hex_tip")
        else:
            start = eprom.fmt_addr(info["start"])
            names = tr("eprom.names_" + info["series"])
            used_kb = max(1, round(info["used"] / 1024))
            when = datetime.datetime.fromtimestamp(mtime).strftime("%d/%m/%Y %H:%M") if mtime else "?"
            if info["type"]:
                cap_kb = info["capacity"] // 1024
                text = tr("eprom.text", count=info["count"], type=info["type"], names=names, start=start,
                          used=used_kb, cap=cap_kb, pct=info["pct"])
                tip = tr("eprom.tip", hex=os.path.basename(hexp), date=when, start=start,
                         end=eprom.fmt_addr(info["end"]), used=info["used"], type=info["type"], names=names,
                         size=eprom.EPROM_SIZE[info["type"]] // 1024)
                if not info["fits"] or info["pct"] > 100:
                    color, tip = "#C62828", tip + "\n\n" + tr("eprom.too_big")
                elif info["pct"] >= 90:
                    color = "#B35C00"
            else:
                text = tr("eprom.unknown", start=start, used=used_kb)
                tip = tr("eprom.unknown_tip", hex=os.path.basename(hexp), date=when, start=start)
        # 1.14.0 : le programme empiète sur un autre .HEX du dossier (routines GEM…) avec un contenu différent
        if hexp:
            try:
                clash = eprom.hex_conflicts(hexp)
            except Exception:
                clash = []
            if clash:
                color = "#C62828"
                text = "⚠ " + text
                tip += "\n\n" + "\n".join(tr("eprom.clash", other=n, addr=eprom.fmt_addr(a), n=k) for n, a, k in clash)
        lbl.setText(" " + text + " ")
        lbl.setToolTip(tip)
        lbl.setStyleSheet(f"color:{color}; font-weight:bold;" if color else "")
        lbl.setVisible(True)
        self.sep_eprom.setVisible(True)

    def open_inject_dialog(self):
        """Injecter le .HEX du programme ouvert dans un MTC90 (Outils > Injecter dans le MTC90)."""
        import mtc_inject
        path = self.current_file_path
        if not path or not mtc_inject.is_mtc90(path):
            QMessageBox.information(self, tr("inj.title_short"), tr("inj.not_mtc90"))
            return
        if not mtc_inject.hex_path_for(path):
            QMessageBox.information(self, tr("inj.title_short"), tr("inj.no_hex_msg"))
            return
        from inject_dialog import InjectDialog, serial_available
        ok, why = serial_available()
        if not ok:
            QMessageBox.warning(self, tr("inj.title_short"), tr("inj.no_serial", err=why))
            return
        dlg = self._inject_dlg
        if dlg is not None:
            try:
                if dlg.isVisible():
                    dlg.raise_()
                    dlg.activateWindow()
                    return
            except RuntimeError:
                pass
        dlg = InjectDialog(self, path, self.settings, modified=self.has_unsaved_changes())
        dlg.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        dlg.destroyed.connect(lambda *_: setattr(self, "_inject_dlg", None))
        self._inject_dlg = dlg
        dlg.show()

    def choose_compile_root(self):
        folder = QFileDialog.getExistingDirectory(self, tr("bld.pick_root"), self.compile_root_default())
        if folder:
            folder = os.path.normpath(folder)
            self.settings.setValue("compile/v30_root", folder)
            self.settings.sync()
            self.status_bar.showMessage(tr("bld.root_set", path=folder), 6000)

    def goto_source_line(self, line, fragment=""):
        """Va à la ligne `line` du fichier (1 = première ligne) répartie sur les trois onglets (les sections se
        suivent dans le fichier) ; à défaut, cherche le texte `fragment` (ligne citée par MCO80 / MCO86)."""
        editors = self.editors_top
        if line and len(editors) >= 3:
            remaining = int(line)
            texts = [ed.text() for ed in editors]
            for tab, text in enumerate(texts):
                n = len(line_split(text)) - 1          # chaque section se termine par une fin de ligne
                if remaining <= n or tab == len(texts) - 1:
                    self.goto_position(tab, remaining - 1)
                    self.raise_()
                    return True
                remaining -= n
        frag = (fragment or "").strip()
        if frag:
            for exact in (True, False):
                for tab, ed in enumerate(editors):
                    for i in range(ed.lines()):
                        t = ed.text(i)
                        if (t.strip() == frag) if exact else (frag in t):
                            self.goto_position(tab, i)
                            self.raise_()
                            return True
        self.status_bar.showMessage(tr("bld.goto_missing"), 5000)
        return False


def line_split(text):
    return re.split(r"\r\n|\r|\n", text)
