"""Auto-test de MTC Notepad, lancé par build.bat avant la compilation.

    python selftest.py            tests logiques + test d'interface sans écran (Qt « offscreen »)
    python selftest.py --no-gui   tests logiques seulement

Code de sortie : 0 = tout est bon ; 1 = un test logique échoue (le build s'arrête) ;
2 = seul le test d'interface a échoué (avertissement : le build peut continuer après confirmation).
Les fichiers .mtc placés dans le dossier « tests » à côté de ce script sont aussi analysés (facultatif)."""
import faulthandler
import glob
import os
import sys
import tempfile
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
faulthandler.dump_traceback_later(180, exit=True)       # garde-fou : jamais de build bloqué

SAMPLE_HISTORY = "//\t\t\t\n/ AUTOMATE DE TEST\n/ DERNIERE MODIFICATION LE 01 01 26\n"
SAMPLE_DECL = ("/ ***** DECLARATIONS *****\n\n"
               "SQ1\t34/BI/00\t'Capteur 1\n"
               "SQ2\t34/BI/02\t'Capteur 2\n"
               "YV1\t129/BO/01\t'Vanne 1\n"
               "SA1:0\tSelecteur position 0\n"
               "1T\tSequence de test\n")
SAMPLE_PROG = ("//\t\t\t\n/ ***** INITIALIZATION *****\n\n"
               "L0\tR255=010126\tRevision\n\t\\SA3\n\t1T0\n\n"
               "1T0\tSQ1\t1T1\tAttente\n"
               "1T1\tSQ2\tYV1\tMarche\n\t\\1T1\n\t1T0\n")
SAMPLE = SAMPLE_HISTORY + SAMPLE_DECL + SAMPLE_PROG

results = []


def check(name, func):
    try:
        func()
        results.append((name, None))
    except Exception:
        results.append((name, traceback.format_exc()))


# ---------------------------------------------------------------- tests logiques
def t_imports():
    import importlib
    mods = ["translations", "mtc_locate", "mtc_parser", "mtc_checker", "mtc_grafcet", "mtc_tools", "mtc_diff", "replace_core",
            "help_texts"]
    try:
        import PyQt6  # noqa: F401
        mods += ["mtc_lexer"]
    except ImportError:
        pass
    for mod in mods:
        importlib.import_module(mod)


def t_translations():
    import translations
    import csv
    seen = {}
    with open(os.path.join(HERE, "translations.csv"), encoding="utf-8-sig", newline="") as f:
        for n, row in enumerate(csv.reader(f, delimiter=";"), 1):
            if not row:
                continue
            if len(row) != 4:
                raise AssertionError(f"translations.csv, enregistrement {n} ({row[0]}) : {len(row)} colonnes au lieu de 4")
            if row[0] in seen:
                raise AssertionError(f"clé en double : {row[0]}")
            seen[row[0]] = row
    for lang in ("fr", "en", "sv"):
        translations.set_language(lang)
        for key in ("act.open", "rep.title", "dm.title", "chg.title", "print.title"):
            if translations.tr(key) == key:
                raise AssertionError(f"traduction manquante ({lang}) : {key}")
    translations.set_language("fr")


def t_parser_roundtrip():
    from mtc_parser import split_sections
    parts = split_sections(SAMPLE)
    if len(parts) != 3 or "".join(parts) != SAMPLE:
        raise AssertionError("découpe en 3 sections non réversible")
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "ROUNDTRIP.MTC")
        with open(path, "w", encoding="latin-1", newline="") as f:
            f.write(SAMPLE)
        from mtc_parser import parse_mtc_file, save_mtc_file
        data = parse_mtc_file(path, None)
        save_mtc_file(path, data["history"], data["declarations"], data["programme"], data.get("meta"))
        with open(path, encoding="latin-1", newline="") as f:
            if f.read() != SAMPLE:
                raise AssertionError("enregistrement : le fichier relu diffère de l'original")


def t_checker():
    from mtc_checker import check_mtc
    from mtc_parser import split_sections
    h, d, p = split_sections(SAMPLE)
    check_mtc([h, d, p])


def t_tools():
    from mtc_parser import split_sections
    import mtc_tools as t
    texts = list(split_sections(SAMPLE))
    rows = t.variable_table(texts, with_free=True)
    names = {r["name"] for r in rows if r["name"]}
    if not {"SQ1", "SQ2", "YV1"} <= names:
        raise AssertionError(f"variables déclarées non trouvées : {sorted(names)}")
    if not any(r.get("free") and r["addr"] == "34/BI/01" for r in rows):
        raise AssertionError("adresse libre 34/BI/01 non détectée")
    t.flow_problems(texts)
    t.reading_list(texts)
    t.cross_references(texts, "SQ1")
    t.outline(texts)
    with tempfile.TemporaryDirectory() as d:
        labels = {k: k for k in "sheet_info col_item col_value plc rev date sheet_io col_card col_addr col_var "
                  "col_comment col_free free yes sheet_mnemo col_type col_restr sheet_read col_read col_write "
                  "sheet_anom col_sev col_tab col_line col_msg no_anom".split()}
        path = os.path.join(d, "dossier.xlsx")
        sheets = t.machine_sheets(texts, labels, ("TEST", "010126", "01/01/2026"), [["warning", "Programme", 3, "m"]])
        mn = next(sh for sh in sheets if sh["name"] == "sheet_mnemo")
        if len(mn["headers"]) != 7 or len(mn["rows"][0]) != 7:
            raise AssertionError("dossier machine : colonnes Lue / Écrite absentes des mnémoniques")
        t.write_workbook(path, sheets)
        import zipfile
        with zipfile.ZipFile(path) as z:
            if z.testzip() is not None or "xl/worksheets/sheet5.xml" not in z.namelist():
                raise AssertionError("classeur Excel du dossier machine incomplet (feuille Anomalies)")


def t_grafcet():
    from mtc_grafcet import extract_grafcets
    from mtc_parser import split_sections
    h, d, p = split_sections(SAMPLE)
    graphs = extract_grafcets(p, [d])
    if 1 not in graphs:
        raise AssertionError("grafcet 1T non extrait")
    from mtc_grafcet import layout, junction_cuts as mg_cuts
    for g in graphs.values():
        for ren in (False, True):
            lay = layout(g, ren, True)
            if mg_cuts(lay):
                raise AssertionError("grafcet : ligne de divergence / convergence coupée (règle d'or)")
            if lay["crossings"] or not lay["steps"]:
                raise AssertionError("grafcet : disposition invalide (retours qui se croisent)")
            for p in lay["return_paths"]:         # chaque retour part d'une barre posée sous sa divergence
                if len(p) < 2 or p[0][0] != p[1][0]:
                    raise AssertionError("grafcet : départ de retour incorrect")


def t_assoc():
    import file_assoc
    cmd = file_assoc.command_line()
    if not cmd.endswith('"%1"') or file_assoc._exe_of(cmd) == "":
        raise AssertionError("commande d'association invalide : " + cmd)
    if file_assoc._exe_of('"C:\\a b\\x.exe" "%1"') != "C:\\a b\\x.exe":
        raise AssertionError("lecture de l'exécutable")
    if not file_assoc.available() and file_assoc.status() != "unsupported":
        raise AssertionError("statut hors Windows")


def t_locate():
    import tempfile
    from mtc_locate import parse_number, split_roots, find_project
    if parse_number(" mtc 415 ") != "415" or parse_number("415") != "415" or parse_number("a/b") is not None \
            or parse_number("") is not None:
        raise AssertionError("numéro de projet : saisie mal interprétée")
    if split_roots("A;B\nC; ") != ["A", "B", "C"]:
        raise AssertionError("dossiers de recherche mal découpés")
    with tempfile.TemporaryDirectory() as tmp:
        r80, r90 = os.path.join(tmp, "MTC80"), os.path.join(tmp, "MTC90")
        for root, folder, fname in ((r80, "mtc415", "MTC415.mtc"), (r90, "MTC415", "MTC415.MTC"),
                                    (r90, "MTC416", "autre.mtc"), (r90, "MTC417", "MTC417_v2.mtc"),
                                    (r90, "MTC034", "MTC34.mtc"), (r90, "MTC034", "MTC34_221026.000.MTC"),
                                    (r80, "MTC12", "MTC012.MTC"), (r80, "MTC12", "ESSAI.MTC")):
            os.makedirs(os.path.join(root, folder), exist_ok=True)
            with open(os.path.join(root, folder, fname), "w") as f:
                f.write("x")
        found, bad = find_project("415", [r80, r90, os.path.join(tmp, "absent")])
        if len(found) != 2 or len(bad) != 1:
            raise AssertionError("recherche par numéro : 2 fichiers attendus (casse ignorée) et 1 dossier inaccessible")
        if [os.path.basename(p) for p in find_project("416", [r90])[0]] != ["autre.mtc"] \
                or len(find_project("417", [r90])[0]) != 1 or find_project("999", [r80, r90])[0]:
            raise AssertionError("recherche par numéro : cas limites incorrects")
        # nom du fichier différent du dossier : MTC034\MTC34.mtc, MTC12\MTC012.MTC (zéros de tête ignorés)
        for num, want in (("34", ["MTC34.mtc"]), ("034", ["MTC34.mtc"]), ("MTC034", ["MTC34.mtc"]),
                          ("12", ["MTC012.MTC"])):
            got = [os.path.basename(p) for p in find_project(num, [r80, r90])[0]]
            if got != want:
                raise AssertionError(f"recherche par numéro {num} : {got} au lieu de {want}")
        from mtc_locate import programs_in
        if [os.path.basename(p) for p in programs_in(os.path.join(r80, "MTC12"))] != ["MTC012.MTC", "ESSAI.MTC"]:
            raise AssertionError("programmes du dossier : ordre")


def t_replace_core():
    import replace_core as rc
    text = "SA1:0 & SA1 & SA1:1\n/ SA1 en commentaire\nYV1\tSA1\n"
    regex = rc.build_regex("SA1", False, True)
    if len(rc.find_matches(text, regex)) != 3 or len(rc.find_matches(text, regex, True)) != 2:
        raise AssertionError("recherche : nombre d'occurrences inattendu")
    new, n = rc.replace_all(text, regex, "SB9", True)
    if n != 2 or "SB9" not in new or "/ SA1 en commentaire" not in new:
        raise AssertionError("remplacement : résultat inattendu")


def t_change_report():
    from mtc_diff import change_report
    from mtc_parser import split_sections
    old = list(split_sections(SAMPLE))
    new = list(old)
    new[1] = old[1].replace("'Capteur 2", "'Capteur 2 modifie") + "SQ3\t34/BI/05\t'Nouveau\n"
    kinds = {k for k, _i, _d in change_report(old, new)}
    if not {"var_added", "var_changed"} <= kinds:
        raise AssertionError(f"rapport de modifications incomplet : {kinds}")
    if change_report(old, old):
        raise AssertionError("fichiers identiques : le rapport devrait être vide")


def t_line_map_sheet():
    from line_map import build_line_map, diff_blocks
    from test_sheet import build_sheet
    from mtc_parser import split_sections
    a = "l1\nl2\nl3\nl4\n"
    b = "l1\nl2 bis\nl3\nnouveau\nl4\n"
    o2n, n2o = build_line_map(a, b)
    if o2n[2] != 2 or o2n[3] != 4 or n2o[4] != 3:
        raise AssertionError(f"correspondance de lignes inattendue : {o2n} {n2o}")
    blocks = diff_blocks(a, b)
    if len(blocks) != 2 or {x["kind"] for x in blocks} != {"replace", "insert"}:
        raise AssertionError(f"blocs inattendus : {blocks}")
    old = list(split_sections(SAMPLE))
    new = list(old)
    new[1] = old[1].replace("'Capteur 2", "'Capteur 2 modifie")
    new[2] = old[2].replace("1T1\tSQ2\tYV1", "1T1\tSQ1\tYV1")
    html, n_prog, n_decl = build_sheet(old, new, ("X", "010125", "01/01/2025"), "ref")
    # programme seulement, équation complète (\1T1 et 1T0 suivent), déclarations des variables sous le bloc
    if n_prog != 1 or n_decl != 0 or "Capteur 1" not in html or "\\1T1" not in html or "Vanne 1" not in html:
        raise AssertionError("fiche de tests : équations complètes et déclarations attendues")


def _check_settings(win):
    from settings_dialog import SettingsDialog
    from ui_common import DEFAULT_SETTINGS
    dlg = SettingsDialog(win.current_settings_values(), DEFAULT_SETTINGS, lambda *a: None, 6, 40, win)
    missing = set(DEFAULT_SETTINGS) - set(dlg.values())
    dlg.close()
    if missing:
        raise AssertionError(f"paramètres absents de la fenêtre : {missing}")
    t_watch_colors()
    win.apply_settings(win.current_settings_values())


def t_watch_colors():
    from ui_common import IND_WATCH, WATCH_COLORS
    if len(IND_WATCH) != 10 or len(WATCH_COLORS) != 10 or len(set(WATCH_COLORS)) != 10:
        raise AssertionError("10 couleurs de surveillance distinctes attendues")


def t_place_conditions():
    from grafcet_place import place_conditions
    lay = {"steps": [{"x": 100, "y": 100, "size": 34}], "actions": [{"x": 150, "y": 100, "w": 100, "h": 40}],
           "paths": [[(117, 134), (117, 300)]], "return_paths": [], "labels": [], "notes": [],
           "bars": [{"bar": (108, 200, 126, 200), "recept": "A&B&C", "tags": [], "double": []},
                    {"bar": (108, 205, 126, 205), "recept": "D#E", "tags": [], "double": []}]}
    res = place_conditions(lay, lambda t, w: [t], lambda ls: (len(ls[0]) * 6, 11), lambda t: (len(t) * 5, 10))
    if len(res) != 2:
        raise AssertionError("conditions non placées")
    r1, r2 = res[0][3], res[1][3]
    if not (r1[2] <= r2[0] or r2[2] <= r1[0] or r1[3] <= r2[1] or r2[3] <= r1[1]):
        raise AssertionError("conditions superposées")


def t_alignment():
    from line_map import alignment_pads, unchanged_ranges, split_lines, _opcodes
    old = "a\nb\nc\nd\ne\nf\ng\nh\n"
    new = "a\nB1\nB2\nB3\nd\ne\nf\nh\n"
    po, pn = alignment_pads(old, new)
    a, b = split_lines(old), split_lines(new)
    rows_a, rows_b = {}, {}
    r = 0
    for i in range(len(a)):
        rows_a[i] = r
        r += 1 + po.get(i, 0)
    r = 0
    for j in range(len(b)):
        rows_b[j] = r
        r += 1 + pn.get(j, 0)
    for tag, i1, i2, j1, j2 in _opcodes(a, b):
        if tag == "equal":
            for k in range(i2 - i1):
                if rows_a[i1 + k] != rows_b[j1 + k]:
                    raise AssertionError(f"lignes identiques non alignées : {po} {pn}")
    ranges = unchanged_ranges(old, new, 1)
    if not ranges or any(x[1] - x[0] != x[3] - x[2] for x in ranges):
        raise AssertionError(f"zones à masquer incohérentes : {ranges}")
    if unchanged_ranges(old, old):
        raise AssertionError("texte identique : rien à masquer")


def t_help():
    import help_texts
    pages = [x for x in dir(help_texts) if not x.startswith("_")]
    if not pages:
        raise AssertionError("aide vide")
    import re
    for lang in ("fr", "en"):
        sections = [s for _g, secs in help_texts.help_groups(lang) for s in secs]
        anchors = {a for a, _t, _b in sections}
        for a, _t, body in sections:
            for link in re.findall(r'href="#([^"]+)"', body):
                if link not in anchors:
                    raise AssertionError(f"aide ({lang}) : lien #{link} cassé dans la page {a}")
    fr = {a for _g, secs in help_texts.help_groups("fr") for a, _t, _b in secs}
    en = {a for _g, secs in help_texts.help_groups("en") for a, _t, _b in secs}
    if fr != en:
        raise AssertionError(f"aide : pages différentes entre fr et en : {sorted(fr ^ en)}")
    try:
        import PyQt6  # noqa: F401
    except ImportError:
        return
    import help_view
    if help_view.page_images("page-inexistante", "fr"):
        raise AssertionError("captures d'aide : page inexistante trouvée")
    if help_view.named_image("image-inexistante", "fr"):
        raise AssertionError("captures d'aide : image inexistante trouvée")


def t_user_files():
    folder = os.path.join(HERE, "tests")
    files = sorted(glob.glob(os.path.join(folder, "*.mtc")) + glob.glob(os.path.join(folder, "*.MTC")))
    from mtc_checker import check_mtc
    from mtc_grafcet import extract_grafcets
    from mtc_parser import parse_mtc_file
    import mtc_tools as t
    for path in files:
        data = parse_mtc_file(path, None)
        texts = [data["history"], data["declarations"], data["programme"]]
        check_mtc(texts)
        from mtc_grafcet import junction_cuts, layout
        for seq, g in extract_grafcets(texts[2], [texts[1]] if texts[1].strip() else [texts[0]]).items():
            cuts = junction_cuts(layout(g, False, True))      # règle d'or, sur les programmes réels
            if cuts:
                raise AssertionError(f"{os.path.basename(path)} {seq}T : divergence / convergence coupée {cuts[:3]}")
        t.variable_table(texts, with_free=True)
        t.flow_problems(texts)


def t_user_dir_recovery():
    import version
    d = version.user_dir()
    if not os.path.isdir(d):
        raise AssertionError("dossier utilisateur introuvable")
    try:
        import PyQt6  # noqa: F401
    except ImportError:
        return
    from ui_files import FileMixin
    if not FileMixin.pid_alive(os.getpid()) or FileMixin.pid_alive(0):
        raise AssertionError("pid_alive incorrect")


def t_v30_send():
    import v30_send
    with tempfile.TemporaryDirectory() as d:
        folder = os.path.join(d, "mtc86", "appli", "TEST")
        os.makedirs(folder)
        old = os.path.join(folder, "TEST.MTC")
        with open(old, "w") as f:
            f.write("ancien")
        work = os.path.join(d, "travail")
        os.makedirs(work)
        src = os.path.join(work, "test.mtc")
        with open(src, "w") as f:
            f.write("nouveau")
        found = v30_send.find_project_folders(src, d)
        if found != [folder]:
            raise AssertionError(f"dossier du projet non trouvé : {found}")
        if v30_send.find_project_folders(old, d):
            raise AssertionError("le bouton ne doit pas apparaître quand on travaille depuis le dossier")
        dest = v30_send.default_destination(src, folder)
        v30_send.send_file(src, dest)
        with open(old) as f:
            if f.read() != "nouveau" or os.listdir(folder) != ["TEST.MTC"]:
                raise AssertionError("envoi : fichier non remplacé proprement")


def t_compile():
    """Compilation sans DOSBox : analyse du journal, procédures et (si « unicorn » est installé) exécution
    d'un petit programme DOS par l'émulateur."""
    try:
        import unicorn  # noqa: F401
    except ImportError:
        print("      (module « unicorn » absent : compilation non testée — pip install unicorn)")
        return
    import mtc_compile as mc
    from mtc_toolchain import Toolchain
    d = mc.parse_diagnostics("Error mtc459.mtc 2354: parse error near '<EOL>'\nmco: 1 error, 0 warnings\n",
                             "C:\\X\\MTC459.MTC")
    if not d or d[0].line != 2354 or d[0].severity != "error":
        raise AssertionError(f"analyse du journal MCO.EXE : {d}")
    d = mc.parse_diagnostics("SA1:0 & SA3\tCALLI(RAMCLR\n*** ERROR 0 : Routine not found\n")
    if not d or d[0].source_text.strip() != "SA1:0 & SA3\tCALLI(RAMCLR":
        raise AssertionError(f"analyse du journal MCO80 : {d}")
    tmp = tempfile.mkdtemp(prefix="mtc_compile_")
    root = os.path.join(tmp, "V30_root")
    appli = os.path.join(root, "mtc86", "appli", "MTC999")
    os.makedirs(appli)
    open(os.path.join(root, "UDI.EXE"), "wb").close()
    with open(os.path.join(appli, "MTC999.MTC"), "w", encoding="latin-1", newline="") as f:
        f.write(SAMPLE)
    with open(os.path.join(appli, "GEN999.CSD"), "w") as f:
        f.write("MCO86 MTC999.MTC X\r\n")
    # TEST.COM (chargé en 100h) : affiche « OK » (INT 21h/09h), crée HELLO.HEX (3Ch/40h/3Eh), se termine (4Ch)
    com = bytes([0xB4, 0x09, 0xBA, 0x25, 0x01, 0xCD, 0x21,                 # 100 : afficher « OK »
                 0xB4, 0x3C, 0x31, 0xC9, 0xBA, 0x28, 0x01, 0xCD, 0x21,     # 107 : créer HELLO.HEX
                 0x89, 0xC3, 0xB4, 0x40, 0xB9, 0x02, 0x00, 0xBA, 0x25, 0x01, 0xCD, 0x21,   # 110 : écrire
                 0xB4, 0x3E, 0xCD, 0x21,                                   # 11C : fermer
                 0xB8, 0x00, 0x4C, 0xCD, 0x21])                            # 120 : fin
    com += b"OK$" + b"HELLO.HEX\x00"                                       # 125 / 128
    with open(os.path.join(appli, "TEST.COM"), "wb") as f:
        f.write(com)
    procs = {p.key: p for p in mc.procedures_for(os.path.join(appli, "MTC999.MTC"), root, "86")}
    if "script:GEN999.CSD" not in procs or "standard" not in procs:
        raise AssertionError(f"procédures : {list(procs)}")
    proc = mc.Procedure("custom", "test", mc.ENV_DOS, ["TEST.COM"])
    res = mc.CompileJob(os.path.join(appli, "MTC999.MTC"), root, "86", proc, timeout=60).run()
    if "OK" not in res.log or not res.outputs or res.returncode != 0:
        raise AssertionError(f"émulateur DOS : code {res.returncode}, sorties {res.outputs}\n{res.log}")
    # anciens scripts : outils copiés depuis un dossier UTIL qui n'existe plus -> C:\V30_ROOT\UTIL
    os.makedirs(os.path.join(root, "UTIL"))
    with open(os.path.join(root, "UTIL", "OUTIL.COM"), "wb") as f:
        f.write(com)
    proc = mc.Procedure("custom", "test", mc.ENV_DOS, ["COPY ..\\UTIL\\OUTIL.*", "OUTIL", "DEL OUTIL.COM"])
    res = mc.CompileJob(os.path.join(appli, "MTC999.MTC"), root, "86", proc, timeout=60).run()
    if "V30_ROOT\\UTIL" not in res.log.upper() or "1 fichier" not in res.log:
        raise AssertionError(f"repli vers V30_root\\UTIL :\n{res.log}")
    # compilation dans un processus séparé (compile_worker.py), comme dans l'application
    from compile_worker import ProcessJob
    proc = mc.Procedure("custom", "test", mc.ENV_DOS, ["TEST.COM"])
    res = ProcessJob(os.path.join(appli, "MTC999.MTC"), root, "86", proc, timeout=60).run()
    if "OK" not in res.log or not res.outputs or res.returncode != 0:
        raise AssertionError(f"processus de compilation : code {res.returncode}, sorties {res.outputs}\n{res.log}")


SAMPLE_P86 = """$LARGE DEBUG
TEST$MODULE:DO;
\tDEC REG(512) DWORD EXTERNAL, LF(768) BYTE EXTERNAL;
SMTCL:PROCEDURE (INDEX,STATUS) EXTERNAL;
\tDEC INDEX WORD,STATUS BYTE;
END SMTCL;
\tDEC Nul$Tree BYTE EXTERNAL;
\tDEC INIT$GEM$TREE POINTER AT (0DFFFCH) DATA(@GEM$Tree);
\tDEC Clr$Box STRUCTURE (X BYTE,Y BYTE,Sub POINTER) DATA (80,25,@Nul$Tree);
\tDEC TITRE (*) BYTE DATA (12,'MENU ESSAI  ');
\tDEC LONG (*) BYTE DATA (4,'TROP LONG');
\tDEC GEM$Tree (3) STRUCTURE (X BYTE,Y BYTE,COLOR BYTE,SUB$COLOR BYTE,
\t\tFLAG$PTR POINTER,VTYP WORD,O POINTER) PUBLIC DATA(
\t00,00,00H,00H,@Nul$Tree,0480H,@Clr$Box,
\t10,02,17H,01H,@LF(380),0800H,@TITRE,
\t10,05,07H,00H,@Nul$Tree,0200H+060H+4000H+8000H,@REG(332));
RAZ:PROCEDURE PUBLIC;
\tREG(331)=0;
\tCALL SMTCL(381,0FFH);
END RAZ;
END TEST$MODULE;
"""


SAMPLE_PUP = """PUP$MODULE:DO;
DEC Nul$Tree BYTE EXTERNAL;
DEC TEXT0 (*) BYTE DATA (
010,'PREMIER   ',
010,'SECOND    ');
DEC BIT$In0 (002) STRUCTURE (X BYTE,Y BYTE,BI BYTE) DATA (
007,002,35,
-1,-1,-1);
DEC AUX$Tree0 (003) STRUCTURE (X BYTE,Y BYTE,COLOR BYTE,SUB$COLOR BYTE,
        FLAG$PTR POINTER,VTYP WORD,O POINTER) PUBLIC DATA(
-1,-1,0,0,@Nul$Tree,TYP$STRU+TYP$BITI+TYP$UPDT,@BIT$In0,
20,002,BCK$BLU+FOR$WHI,BCK$BLK,@Nul$Tree,TYP$TEXT,@TEXT0(00000),
20,004,BCK$BLU+FOR$WHI,BCK$BLK,@Nul$Tree,TYP$TEXT+TYP$LAST,@TEXT0(00011));
END PUP$MODULE;
"""


def t_p86():
    import plm_model as pm
    m = pm.PlmFile(SAMPLE_P86, "", v30_root="", includes=False)
    if [n for n, _o in m.trees] != ["GEM$Tree"] or len(m.tree("GEM$Tree")) != 3:
        raise AssertionError(f"P86 : arbres mal lus {[(n, len(o)) for n, o in m.trees]}")
    keys = {p.key for p in m.problems}
    if "p86.str_cut" not in keys:
        raise AssertionError(f"P86 : texte trop long non signalé {m.problems}")
    if "p86.bad_index" in keys:
        raise AssertionError("P86 : la déclaration REG(512) est prise pour une référence")
    usage = m.usage()
    for var, role in (("R332", "edit"), ("R331", "write"), ("L381", "write"), ("L380", "color")):
        if not any(r[0] == role for r in usage.get(var, [])):
            raise AssertionError(f"P86 : usage de {var} ({role}) non trouvé : {usage}")
    scr = pm.render(m, "GEM$Tree")
    if "MENU ESSAI" not in scr.text_at(2) or scr.attrs[2][10] != 0x17:
        raise AssertionError(f"P86 : rendu incorrect : {scr.text_at(2)!r} {scr.attrs[2][10]:X}")
    if pm.render(m, "GEM$Tree", {"L380"}).attrs[2][10] != 0x01:
        raise AssertionError("P86 : la couleur ne suit pas le flag L380")
    if not scr.edit[5][10]:
        raise AssertionError("P86 : champ saisissable non repéré")
    if m.home_tree() != "GEM$Tree":
        raise AssertionError("P86 : écran d'accueil non trouvé")
    # pupitre généré (GENPUP) : table de textes @TEXT0(décalage), voyants TYP$BITI, arbre dans un autre .P86
    pup = pm.PlmFile(SAMPLE_PUP, "", v30_root="", includes=False)
    vis = pm.PlmFile("MOD:DO;\nDEC X POINTER DATA(@AUX$Tree0);\nEND MOD;\n", "", v30_root="", includes=False,
                     peers=[pup])
    if any(p.key == "p86.unknown_ref" for p in vis.problems) or not vis.tree("AUX$Tree0"):
        raise AssertionError("P86 : arbre PUBLIC d'un autre fichier non trouvé")
    scr = pm.render(pup, "AUX$Tree0")
    if "SECOND" not in scr.text_at(4) or scr.text_at(2)[7] != pm.BIT_MARK:
        raise AssertionError(f"P86 : pupitre mal rendu {scr.text_at(2)!r} {scr.text_at(4)!r}")
    toks = pm.tokenize("/* c */ X='a''b'; $INCLUDE(:SYS:A.LIT)")
    if [t[0] for t in toks if t[0] != pm.TK_SPACE][:3] != [pm.TK_COMMENT, pm.TK_WORD, pm.TK_OP]:
        raise AssertionError("P86 : découpage en jetons")


def t_equations():
    import mtc_tools as mt
    prog = "SQ1 & \\SQ2 &\n  SQ3\tYV1\n\tR10=R10+1\n/ comment\nSQ4\tYV2\n".split("\n")
    eq = mt.equations(prog)
    if eq[2]["lines"] != [0, 1, 2] or eq[0] is not eq[2] or 3 in eq or eq[4]["lines"] != [4]:
        raise AssertionError(f"équations : {eq}")
    if eq[0]["summary"] != "SQ1 & \\SQ2 & SQ3  ⇒  YV1 ; R10=R10+1":
        raise AssertionError(f"résumé d'équation : {eq[0]['summary']!r}")


def t_spaced_and_flags():
    import mtc_tools as mt
    cases = {"SQ1&\\SQ2#L3": "SQ1 & \\SQ2 # L3", "\tR10=R10+1": "\tR10 = R10 + 1", "R10=-1\tYV1": "R10 = -1\tYV1",
             "SQ1\tR2=R3 'a-b": "SQ1\tR2 = R3 'a-b", "/ a=b": "/ a=b"}
    for src, want in cases.items():
        if mt.spaced_line(src) != want:
            raise AssertionError(f"espaces autour des opérateurs : {src!r} -> {mt.spaced_line(src)!r}")
    texts = ["//\n", "/ ***** DECLARATIONS *****\nL105\t'flag\nL106\t'flag\n", "//\nSQ1\tL105\nSQ2\tL106\nSQ3\t\\L106\nL105 & L106\tYV1\n"]
    keys = [(p["key"], p["args"].get("name")) for p in mt.flow_problems(texts)]
    if ("chk.flag_never_reset", "L105") not in keys or ("chk.flag_never_reset", "L106") in keys:
        raise AssertionError(f"flag mis à 1 jamais remis à 0 : {keys}")


def t_logic_checks():
    """Contrôles de logique toujours actifs (avertissements)."""
    import mtc_tools as mt
    prog = ("//\nL0\t1T0\n1T0 & SQ1\t1T1\n1T1 & SQ2\t1T2\n\t1T3\n1T2 & 1T3 & SQ3\t1T0\n1T3 & SQ4\t1T0\n"
            "1T1\tDT5=10\n1T2 & LT7\tYV1\n2T0 & SQ5\t2T1\n//\n")
    probs = mt.logic_problems(["//\n", "1T\tseq\n2T\tseq 2\n", prog])
    got = {(p["key"], p["sev"]) for p in probs}
    want = {("chk.steps_together", "warning"), ("chk.two_steps_block", "warning"), ("chk.timer_not_tested", "warning"),
            ("chk.timer_never_loaded", "warning"), ("chk.step_blocked", "warning")}
    if got != want:
        raise AssertionError(f"contrôles de logique : {sorted(got)} au lieu de {sorted(want)}")
    blocked = [p["args"]["name"] for p in probs if p["key"] == "chk.step_blocked"]
    if blocked != ["2T1"]:
        raise AssertionError(f"séquence bloquée : {blocked} (1T a un forçage L0 : pas d'alerte)")
    from translations import tr
    for p in probs:
        tr(p["key"], **p["args"])
    if any(p["key"] == "chk.timer_not_tested" for p in mt.flow_problems(["//\n", "", prog])):
        raise AssertionError("temporisation non testée : signalée deux fois (information et avertissement)")


def t_batch_0211():
    """Titres R / r (nouveau et ancien format), dossier des schémas, étape d'une autre séquence dans les actions."""
    import mtc_tools as mt
    prog = ("//\n/*****         CYCLE AUTO SPINDLE 1         *****\n/ ----- COMMANDE LIQUIDE -----\n"
            "/ ***** ANCIEN TITRE *****\nSQ1\tYV1\n")
    secs = [(s[0], s[1]) for s in mt.outline(["//\n", "", prog])["sections"]]
    if secs != [("CYCLE AUTO SPINDLE 1", ""), ("COMMANDE LIQUIDE", "2"), ("ANCIEN TITRE", "")]:
        raise AssertionError(f"plan : titres R / r {secs}")
    import schematics
    base = tempfile.mkdtemp(prefix="mtc_schem_")
    os.makedirs(os.path.join(base, "MTC86", "MTC409 - Rectifieuse"))
    os.makedirs(os.path.join(base, "MTC86", "MTC4090"))
    path = os.path.join("C:", os.sep, "V30_root", "mtc86", "appli", "MTC409", "MTC409.MTC")
    got, found = schematics.schematics_folder(path, base)
    if not found or not got.endswith("MTC409 - Rectifieuse"):
        raise AssertionError(f"schémas électriques : {got}")
    got, found = schematics.schematics_folder(path.replace("409", "411"), base)
    if found or not got.endswith("MTC86"):
        raise AssertionError(f"schémas électriques (sans sous-dossier) : {got}")
    import mtc_grafcet as mg
    g = mg.extract_grafcets("//\nL0\t2T0\n2T0 & SQ1\t2T9\n2T9\t3T1\tJump to sorting sequence\n\t2T10\n",
                            ["2T\ta\n3T\tb\n"])
    if [a["text"] for a in g[2].steps[9]["actions"]] != ["3T1"]:
        raise AssertionError("grafcet : étape d'une autre séquence absente des actions")
    texts = ["//\n", "L105\t'flag\n", "//\nSQ1\t\\L105\n"]
    if [p["key"] for p in mt.flow_problems(texts)] != ["chk.flag_only_reset"]:
        raise AssertionError(f"flag seulement remis à 0 : {[p['key'] for p in mt.flow_problems(texts)]}")


def t_notes():
    import notes
    if notes.note_key(r"C:\V30_root\mtc86\appli\MTC034\MTC34.MTC".replace("\\", os.sep)) != "34" \
            or notes.note_key(os.path.join("x", "Divers", "MTC409_010997.003.MTC")) != "409" or notes.note_key("") != "":
        raise AssertionError("bloc-notes : clé du numéro de MTC")
    base = tempfile.mkdtemp(prefix="mtc_notes_")
    notes.save_note("34", "Vérifier SQ1\n", base)
    text, when = notes.load_note("34", base)
    if text != "Vérifier SQ1\n" or when is None:
        raise AssertionError("bloc-notes : relecture")
    notes.save_note("34", "  ", base)
    if notes.load_note("34", base)[0] != "" or os.path.exists(notes.note_path("34", base)):
        raise AssertionError("bloc-notes : note vide supprimée")


def t_next_revision():
    import datetime as _dt
    from ui_files import FileMixin
    d = _dt.date(2026, 11, 1)
    got = [FileMixin.next_revision(v, d) for v in ("011126", "011126.004", "311026", "abc", "")]
    if got != ["011126.001", "011126.005", None, None, None]:
        raise AssertionError(f"R255 automatique : {got}")


def t_grafcet_receptivity():
    import mtc_grafcet as mg
    cases = [("4T1 & \\SQA9 & (SQA5 # SQA6)", "4T1", "\\SQA9 & (SQA5 # SQA6)"),
             ("(4T7 # 4T12) & \\SBA4", "4T12", "\\SBA4"), ("4T6", "4T6", "=1"),
             ("SQ1 & 2T5", "4T1", "SQ1 & 2T5"), ("3T1 # SQ1", "3T1", "3T1 # SQ1")]
    for recept, src, want in cases:
        got = mg.display_receptivity(recept, src)
        if got != want:
            raise AssertionError(f"grafcet : condition affichée {recept!r} -> {got!r} au lieu de {want!r}")
    # conditions alternatives d'une même transition : l'étape source est retirée de chaque alternative
    got = mg.display_receptivity("1T29 & \\LR201 & 20T0\n— ou —\n1T29 & 20T0 & 2T0", "1T29")
    if got != "\\LR201 & 20T0\n— ou —\n20T0 & 2T0":
        raise AssertionError(f"grafcet : alternatives « — ou — » mal épurées : {got!r}")
    # écriture compacte : lignes de 40 caractères au plus, coupées après & ou # de premier niveau
    lines = mg.wrap_condition("SQ1 & SQ2 & \\SQ3 & (SA1 # SA2) & LT10 & L100 & L101 & L102 & L103", 40)
    if len(lines) != 2 or max(len(x) for x in lines) > 40 or not lines[0].endswith("&"):
        raise AssertionError(f"grafcet : condition mal coupée {lines}")
    if mg.wrap_condition("A & B — ou — C") != ["A & B", "— ou —", "C"]:
        raise AssertionError("grafcet : « — ou — » doit rester seul sur sa ligne")


def t_grafcet_layout_rules():
    """Étapes qui se suivent alignées, transition au milieu de la liaison, 2 coudes au plus par liaison."""
    import mtc_grafcet as mg
    prog = ("//\nL0\t1T0\n1T0 & SQ1\t1T1\n\t\\1T0\n1T1 & SQ2\t1T2\n\t\\1T1\n1T1 & SQ3\t1T3\n\t\\1T1\n"
            "1T2 & SQ4\t1T4\n\t\\1T2\n1T4 & SQ5\t1T5\n\t\\1T4\n1T3 & SQ6\t1T5\n\t\\1T3\n1T5 & SQ7\t1T0\n\t\\1T5\n"
            "1T2\tYV1\n1T2\tYV2\n1T2\tYV3\n1T4\tYV4\n")
    g = mg.extract_grafcets(prog, ["1T\tseq\n"])[1]
    lay = mg.layout(g, actions=True)
    st = {s["name"]: s for s in lay["steps"]}
    if abs(st["1T2"]["x"] - st["1T4"]["x"]) > 0.5:
        raise AssertionError(f"grafcet : 1T2 et 1T4 se suivent mais ne sont pas alignées {st['1T2']['x']} {st['1T4']['x']}")
    bar = next(b for b in lay["bars"] if b["src"] == "1T2")
    box = next(a for a in lay["actions"] if a["step"] == "1T2")       # sous le rectangle d'actions s'il dépasse
    top = max(st["1T2"]["y"] + st["1T2"]["size"], box["y"] + box["h"])
    mid = (top + st["1T4"]["y"] - mg.ARROW_CLEAR) / 2
    if abs(bar["bar"][1] - mid) > 2:
        raise AssertionError(f"grafcet : transition 1T2→1T4 pas au milieu de la liaison ({bar['bar'][1]} / {mid})")

    def bends(p):
        return sum(1 for a, b, c in zip(p, p[1:], p[2:]) if (a[0] == b[0]) != (b[0] == c[0]))
    if max(bends(p) for p in lay["paths"]) > 2:
        raise AssertionError("grafcet : liaison avec plus de 2 coudes")
    # cas de MTC409 (1T12) : divergence avec suite, sauts et retour ; aucune liaison ne touche un retour, et une
    # arrivée à l'horizontale finit par un petit trait vertical au-dessus de la flèche
    def blk(c, acts):
        return c + "\t" + acts[0] + "\n" + "".join("\t" + a + "\n" for a in acts[1:])
    prog = ("//\nL0\t1T0\n" + blk("1T0 & SQ1", ["1T1", "\\1T0"]) + blk("1T1 & SQ2", ["1T2", "\\1T1"])
            + blk("1T2 & \\SQ5 & LT10", ["1T30", "\\1T2"]) + blk("1T30 & SQ6", ["1T31", "\\1T30"])
            + blk("1T31 & \\SQ5 & LT10", ["1T0", "\\1T31"])
            + blk("(1T2 # 1T31) & SQ5 & \\L113", ["1T13", "\\1T2", "\\1T31"])
            + blk("(1T2 # 1T31) & SQ5 & L113", ["1T25", "\\1T2", "\\1T31"])
            + blk("1T13 & SQ7", ["1T15", "\\1T13"]) + blk("1T15 & SQ8", ["1T25", "\\1T15"])
            + blk("1T25 & SQ9", ["1T0", "\\1T25"]))
    lay = mg.layout(mg.extract_grafcets(prog, ["1T\tseq\n"])[1], actions=False)
    if mg.overlaps(lay):
        raise AssertionError(f"grafcet : liaisons qui se touchent {mg.overlaps(lay)}")
    for p in lay["paths"] + lay["return_paths"]:
        if len(p) > 2 and abs(p[-3][1] - p[-2][1]) < 0.5 and p[-1][1] - p[-2][1] < 18:
            raise AssertionError(f"grafcet : arrivée horizontale sur la flèche {p[-3:]}")
    # divergence à trois branches dont une étape de convergence (MTC409 11T22) : barres d'une même étape bien écartées,
    # branches dans l'ordre de leurs cibles, tout croisement a son petit pont, aucune divergence coupée
    prog = ("//\n1T0 & A\t1T1\n1T1 & B\t1T2\n1T1 & C\t1T5\n1T5 & D\t1T3\n1T2 & E\t1T3\n1T2 & F\t1T4\n"
            "1T3 & G\t1T4\n1T3 & H\t1T6\n1T2 & I\t1T6\n1T4 & J\t1T7\n1T6 & K\t1T7\n1T7 & L\t1T0\n")
    lay3 = mg.layout(mg.extract_grafcets(prog, ["1T\tseq\n"])[1], actions=False)
    bs3 = lay3["bars"]
    close3 = [(a["src"], a["dst"], b["dst"]) for i, a in enumerate(bs3) for b in bs3[i + 1:]
              if a["src"] == b["src"] and abs(a["bar"][1] - b["bar"][1]) < 14 and abs(a["bar"][0] - b["bar"][0]) < 30]
    hz, vt = [], []
    for i, pts in enumerate(lay3["paths"] + lay3["return_paths"]):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(y1 - y2) < .5 < abs(x1 - x2):
                hz.append((y1, min(x1, x2), max(x1, x2), i))
            elif abs(x1 - x2) < .5 < abs(y1 - y2):
                vt.append((x1, min(y1, y2), max(y1, y2), i))
    hop3 = {(round(h["x"]), round(h["y"])) for h in lay3["hops"]}
    bare = [(round(vx), round(hy)) for hy, xa, xb, i in hz for vx, ya, yb, j in vt
            if i != j and xa + 4 < vx < xb - 4 and ya + 4 < hy < yb - 4 and (round(vx), round(hy)) not in hop3
            and not any(abs(jy - hy) < .5 and ja - .5 <= vx <= jb + .5 for jy, ja, jb, *_r in lay3["junction_lines"])]
    if close3 or bare or mg.junction_cuts(lay3):
        raise AssertionError(f"grafcet : barres trop proches {close3}, croisements sans pont {bare}")
    # convergence avancée : deux longues liaisons vers une même étape se rejoignent après leurs transitions, par une
    # ligne de convergence jamais coupée
    prog = ("//\n1T0 & A\t1T1\n1T1 & B\t1T2\n1T2 & C\t1T3\n1T3 & D\t1T4\n1T4 & E\t1T5\n1T5 & F\t1T6\n"
            "1T1 & X\t1T6\n1T2 & Y\t1T6\n1T6 & G\t1T0\n")
    lay4 = mg.layout(mg.extract_grafcets(prog, ["1T\tseq\n"])[1], actions=False)
    if not any(j[5] == "cj" for j in lay4["junction_lines"]) or mg.junction_cuts(lay4) or lay4["hops"]:
        raise AssertionError(f"grafcet : convergence avancée {lay4['junction_lines']}")
    # retours voisins vers une même étape (MTC46 10T10..12 -> 10T9) : réunis par une ligne de convergence
    prog = ("//\n1T0 & A\t1T1\n1T1 & B\t1T2\n1T1 & C\t1T3\n1T1 & D\t1T4\n1T2 & E\t1T1\n1T3 & E\t1T1\n"
            "1T4 & E\t1T1\n1T1 & F\t1T5\n1T5 & G\t1T0\n")
    lay5 = mg.layout(mg.extract_grafcets(prog, ["1T\tseq\n"])[1], actions=False)
    if not any(j[5] == "cr" for j in lay5["junction_lines"]) or mg.junction_cuts(lay5) or mg.overlaps(lay5):
        raise AssertionError(f"grafcet : retours réunis {lay5['junction_lines']}")
    # étape 0 sans transition de sortie, séquence lancée par un forçage d'une autre étape : étape de fin, en bas
    # (règle 1.15.0, MTC515 3T)
    g0 = mg.extract_grafcets("//\n2T5 & SQ1\t1T1\n1T1 & SQ2\t1T2\n1T2 & SQ3\t1T0\n", ["1T\tseq\n"])[1]
    st0 = {s["n"]: s["y"] for s in mg.layout(g0, actions=False)["steps"]}
    if st0[0] < max(st0.values()) - 1:
        raise AssertionError(f"grafcet : étape 0 de fin pas en bas {st0}")
    # retour coloré seulement entre la divergence qu'il quitte et la convergence où il arrive
    if len(lay["return_spans"]) != len(lay["return_paths"]) or any(
            not (0 <= a < b <= len(p) - 1) for (a, b), p in zip(lay["return_spans"], lay["return_paths"])):
        raise AssertionError("grafcet : partie colorée des retours invalide")
    # une ligne de divergence ou de convergence n'est jamais coupée par un autre tracé
    allp = lay["paths"] + lay["return_paths"]
    keys = lay["path_keys"] + lay["return_keys"]
    for jy, jx1, jx2, ju, jv, jt in lay["junction_lines"]:
        for p, (ku, kv) in zip(allp, keys):
            if (ku == ju) if jt[0] == "d" else (kv == jv):
                continue
            for (x1, y1), (x2, y2) in zip(p, p[1:]):
                if abs(x1 - x2) < 0.5 and abs(y1 - y2) > 0.5 and jx1 + 1 < x1 < jx2 - 1 \
                        and min(y1, y2) - 0.5 <= jy <= max(y1, y2) + 0.5:
                    raise AssertionError(f"grafcet : ligne de divergence / convergence coupée ou touchée en ({x1}, {jy})")
    # chaque croisement entre deux tracés est dessiné avec un petit pont
    hs, vs = [], []
    for i, p in enumerate(lay["paths"] + lay["return_paths"]):
        for (x1, y1), (x2, y2) in zip(p, p[1:]):
            (hs if abs(y1 - y2) < 0.5 else vs).append((i, x1, y1, x2, y2))
    hop_at = {(round(h["x"]), round(h["y"])) for h in lay["hops"]}
    for i, x1, y1, x2, y2 in hs:
        for j, vx, va, _vx2, vb in vs:
            if i != j and min(x1, x2) + 5 < vx < max(x1, x2) - 5 and min(va, vb) + 5 < y1 < max(va, vb) - 5 \
                    and (round(vx), round(y1)) not in hop_at:
                raise AssertionError(f"grafcet : croisement sans pont en ({vx}, {y1})")
    # une barre de transition n'est jamais sur un coude ni collée à une ligne de divergence
    corners = []
    for p in lay["paths"] + lay["return_paths"]:
        for a, b, c in zip(p, p[1:], p[2:]):
            if (abs(a[0] - b[0]) < 0.5) != (abs(b[0] - c[0]) < 0.5):
                corners.append(b)
    for bb in lay["bars"]:
        x1, y1, x2, _y2 = bb["bar"]
        if any(abs(cx - (x1 + x2) / 2) < 1 and abs(cy - y1) < mg.BAR_CLEAR - 1 for cx, cy in corners):
            raise AssertionError(f"grafcet : barre {bb['src']} -> {bb['dst']} posée contre un coude")


def t_grafcet_divergence():
    import mtc_grafcet as mg
    prog = ("//\nL0\t1T0\n1T0 & SQ1\t1T1\n\t\\1T0\n"
            + "".join(f"1T1 & SQ{k}\t1T{k}\n\t\\1T1\n" for k in (2, 3, 4))
            + "".join(f"1T{k} & SQ{k + 3}\t1T5\n\t\\1T{k}\n" for k in (2, 3, 4))
            + "1T5 & SQ9\t1T0\n\t\\1T5\n")
    g = mg.extract_grafcets(prog, ["1T\tseq\n"])[1]
    x = {s["name"]: s["x"] for s in mg.layout(g, actions=False)["steps"]}
    # divergence en 3 : branche du milieu dans l'axe, branches à égale distance, étape du dessus au centre
    if abs(x["1T3"] - x["1T1"]) > 1 or abs((x["1T3"] - x["1T2"]) - (x["1T4"] - x["1T3"])) > 1 or x["1T2"] >= x["1T3"]:
        raise AssertionError(f"grafcet : divergence mal centrée {x}")


def t_exec_menus_358():
    """Menus de l'exec relevés sur les photos de MTC358 (exec français EXCV07)."""
    import exec_menu as xm
    hist = ("//\n/'MTC358 : MMF CONTROLE\n/''\nR900\t'hors groupe\nSA90\t'hors groupe\n"
            "/'LISTE DES FLAGS GENERAUX\nL100\t'f\n/''\n/'LISTE DES SA GENERAUX\nSA1\t'sa\n"
            "/'LISTE DES ENTREES MODULE A\nSQA1\t34/BI/00\t'e\n/''\n/'LISTE DES SORTIES DU MODULE A\nYVA1\t129/BO/00\t's\n/''\n"
            "/'REGISTRES MODULE A\nR10\t'r\n/''\n/'LISTE DES SEQUENCES MODULE A\n1T\tcycle\n/''\n")
    m = xm.build_menus([hist, "", "//\n"], "fr", True)
    want = {"regs": ["REGISTRES NON INCLUS DANS UN GROUPE", "REGISTRES SYSTEME", "REGISTRES MODULE A",
                     "SA-SWITCHS NON INCLUS DANS UN GROUPE", "LISTE DES SA GENERAUX"],
            "flags": ["FLAGS LOGIQUES SYSTEME", "FLAGS ASSOCIES", "LISTE DES FLAGS GENERAUX", "LISTE DES SEQUENCES MODULE A"],
            "io": ["LISTE DES SORTIES DU MODULE A", "LISTE DES ENTREES MODULE A"],
            "main": ["MTC-REGISTRES/SA", "MTC-SEQUENCES/L-FLAGS", "MTC-ENTREE/SORTIE", "DIAGNOSTICS"]}
    for key, entries in want.items():
        got = [t for t, _g in m[key]]
        if got != entries:
            raise AssertionError(f"menu {key} de l'exec : {got}")
    found = xm.find_variable(m, "R10")
    if not found or found[0] != "regs" or [n for n, _d in xm.variable_entries(m["regs"][found[1]][1], "regs")] != ["R10"]:
        raise AssertionError(f"recherche d'une variable (touche R puis ENVOI) : {found}")
    if [n for n, _d in xm.variable_entries(m["regs"][0][1], "regs")] != ["R900"]:
        raise AssertionError("registres non inclus dans un groupe : liste des variables")
    if xm.program_title(hist, "X") != "MTC358 : MMF CONTROLE":
        raise AssertionError("titre du programme : première ligne /'")
    import datetime as _dt
    scr = xm.render_page(m["regs"], 0, 0, "MTC358", _dt.datetime(2026, 10, 29, 16, 35, 5), "fr", "MTC-REGISTRES/SA")
    if "26-10-29    16.35.05" not in scr.text_at(0):
        raise AssertionError(f"date et heure de l'exec : {scr.text_at(0)!r}")


def t_exec_menu():
    import exec_menu as xm
    decl = ("/' POSITIONS\nR10\t'POS 1\nR11\t'POS 2\n/''\n/' DETECTEURS\nSQ1\t1/BI/0\t'DET\n/''\n"
            "/'VITESSES\nR20/LR20\t'VIT\n/''\n/' CHOIX\nSA1\t1/BI/1\t'SEL\n/''\n/' VIDE\n/''\nR99\t'SEUL\n")
    groups, outside = xm.parse_groups([(1, decl)])
    entries = [t for t, _g in xm.register_menu(groups)]
    if entries != [xm.SYSTEM, " POSITIONS", "VITESSES", " CHOIX"]:
        raise AssertionError(f"menu de l'exec : {entries}")
    if [o[0] for o in outside] != ["R99"]:
        raise AssertionError(f"registre hors groupe : {outside}")
    probs = {p["key"] for p in xm.problem_list(*xm.analyse(["", "/' A\nR1\t'X\n/' B\nR2\t'Y\n/''\n",
                                                              "/' DANS PROG\n"]))}
    if not {"xm.unclosed_next", "xm.in_program"} <= probs:
        raise AssertionError(f"menu de l'exec : contrôles {probs}")
    scr = xm.render_page(xm.register_menu(groups), 0, 1)
    if scr.text_at(5)[xm.COL:xm.COL + 10] != " POSITIONS" or scr.attrs[5][xm.COL] != xm.ATTR_SEL:
        raise AssertionError(f"menu de l'exec : rendu {scr.text_at(5)!r}")
    # exec français (EXCV10, photos MTC409 / MTC370) : pas de « System registers », titre en majuscules
    fr = [t for t, _g in xm.register_menu(groups, "fr")]
    scr = xm.render_page(xm.register_menu(groups, "fr"), 0, 0, "MTC409 DERNIERE GENERATION", lang="fr")
    if fr[0] != " POSITIONS" or "MTC-REGISTRES/SA" not in scr.text_at(2) or not scr.text_at(0).startswith(" MTC409 DER"):
        raise AssertionError(f"menu de l'exec en français : {fr} / {scr.text_at(2)!r} / {scr.text_at(0)!r}")
    if xm.program_title("\r\n//\t\r\n/\x1bR/'MTC409 DERNIERE GENERATION\r\n", "MTC409") != "MTC409 DERNIERE GENERATION" \
            or xm.program_title("// \r\n/ M T C\r\n", "MTC448") != "MTC448":
        raise AssertionError("titre du programme (ligne /ESC R/')")
    # paramètres de traduction : « lang » et « key » sont réservés par tr() (plantage constaté sur MTC409)
    import csv
    import translations
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "translations.csv"), encoding="utf-8-sig") as f:
        bad = [r[0] for r in csv.reader(f, delimiter=";") if r and any(("{lang}" in c or "{key}" in c) for c in r[1:])]
    if bad:
        raise AssertionError(f"traductions avec {{lang}} ou {{key}} (réservés) : {bad}")
    translations.tr("xm.exec_info", exec="EXCV10", langue=translations.tr("xm.lang_fr"))
    # type d'afficheur d'après le script du dossier
    cases = {"GEN409.CSD": (b"ATTACHFILE \\EXC\\EXCV10.86\r\nXGEM409.TAB\r\n", "video", "fr"),
             "GEN448.CSD": (b"\\EXC\\EXCV11.86\r\n", "video", "en"),
             "GEN459.BAT": (b"mco mtc459 m512_014\r\n", "lcd", "fr"),
             "GEN377.CSD": (b"MEX86033\r\n", None, "fr")}
    for name, (data, kind, lang) in cases.items():
        d = tempfile.mkdtemp(prefix="mtc_term_")
        with open(os.path.join(d, name), "wb") as f:
            f.write(data)
        t = xm.terminal_of(d)
        if (t["kind"], t["lang"]) != (kind, lang):
            raise AssertionError(f"afficheur {name} : {t}")
    d = tempfile.mkdtemp(prefix="mtc_term_")
    open(os.path.join(d, "VIS1.P86"), "wb").close()
    if xm.terminal_of(d)["kind"] != "video":
        raise AssertionError("afficheur : .P86 seul -> terminal vidéo")


def t_project_files():
    import project_files as pf
    tmp = tempfile.mkdtemp(prefix="mtc_pf_")
    files = {"MTC9.MTC": b"/ prog\r\n", "MTC9.NEW": b"/ prog\r\n", "VIS9.P86": b"/* gem */\r\n",
             "GEN9.CSD": b"UDISIS\r\nMCO MTC9.MTC EX\r\n", "MTC9.HEX": b":00000001FF\r\n",
             "LISEZ.MOI": "Même programme\r\n".encode("cp850"), "MES9.ASM": b"; msg\r\n",
             "MCO": bytes(range(256)) * 4, "EX.TAB": b"\x00\x01\x02", "DIVERS": b"texte\r\n\x1a\x00\x00",
             "VIS9.P86.bak": b"/* old */\r\n", "Valeurs.xlsx": b"PK\x03\x04\x00",
             "PUP9.MAN": b"/ COMMANDES MANUELLES\r\nL1 & SB5\r\n\tYV1\r\n",
             "Transfert.txt": b"Serveur -> Local\r\n", "MODIF.txt": b"modif\r\n"}
    for n, data in files.items():
        with open(os.path.join(tmp, n), "wb") as f:
            f.write(data)
    groups, hidden = pf.scan_folder(tmp)
    got = {k: [n for n, *_ in v] for k, v in groups.items() if v}
    want = {"prog": ["MTC9.MTC", "MTC9.NEW"], "plm": ["PUP9.MAN", "VIS9.P86"], "asm": ["MES9.ASM"], "script": ["GEN9.CSD"],
            "result": ["MTC9.HEX"], "doc": ["LISEZ.MOI"], "other": ["DIVERS"], "backup": ["VIS9.P86.bak"]}
    if got != want or hidden != 3:
        raise AssertionError(f"classement : {got} / binaires {hidden}")
    if [pf.open_mode(k) for k in ("prog", "plm", "script")] != ["main", "plm", "text"] \
            or pf.open_mode("plm", "PUP9.MAN") != "text":
        raise AssertionError("mode d'ouverture")
    text, enc, eol, eof = pf.read_text(os.path.join(tmp, "LISEZ.MOI"))
    if not text.startswith("Même") or enc != "cp850" or eol != "\r\n":
        raise AssertionError(f"lecture cp850 : {text!r} {enc}")
    if pf.decode_text("Réglé".encode("cp1252"))[1] != "cp1252":
        raise AssertionError("détection cp1252")
    from mtc_toolchain import Toolchain  # noqa: F401  (repli UTIL : voir t_compile)


def t_inject():
    """Injection MTC90 : contrôle Intel HEX, dialogue avec un moniteur MTC90 simulé, délais, journal."""
    import mtc_inject as mi
    tmp = tempfile.mkdtemp(prefix="mtc_inj_")
    d = os.path.join(tmp, "mtc90", "APPLI", "MTC999")
    os.makedirs(d)
    prog = os.path.join(d, "MTC999.MTC")
    open(prog, "wb").close()
    good = b":0200000262F3A7\r\n:10000700FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF9\r\n:00000001FF\r\n"
    with open(os.path.join(d, "mtc999.hex"), "wb") as f:
        f.write(good)
    hp = mi.hex_path_for(prog)
    if not hp or not mi.is_mtc90(prog) or mi.is_mtc90(os.path.join(tmp, "mtc86", "APPLI", "X.MTC")):
        raise AssertionError(f"injection : fichier .HEX ou série MTC90 {hp}")
    c = mi.check_hex(hp)
    if not c["ok"] or c["data_bytes"] != 16:
        raise AssertionError(f"injection : contrôle Intel HEX {c}")
    bad = good.replace(b"F9\r\n", b"F8\r\n", 1)
    with open(hp, "wb") as f:
        f.write(bad)
    if mi.check_hex(hp)["ok"] or not mi.check_hex(hp)["errors"][0][0] == 2:
        raise AssertionError("injection : somme de contrôle fausse non détectée")
    with open(hp, "wb") as f:
        f.write(good)
    # moniteur simulé : réponses de la procédure (ST et LO suivis d'Entrée, 2 et Y seuls)
    replies = {"\r": "\r\nMon>", "ST\r": "ST\r\nAre you sure to stopped MTC (Y/N)?: ",
               "Y1": "Y\r\nMTC STOPPED\r\nMon>", "LO\r": "LO\r\n1.NVR(Defaut)\r\n2.Flash Memory\r\n",
               "2": "2\r\nErase flash memory (Y/N)? : ", "Y2": "Y\r\nAre you sure (Y/N)? : ", "Y3": "Y\r\nWaiting"}
    # autre version du moniteur (MTC955) : « MON> », « Are you sure ( Y / [N] ) ? »
    import re as _re
    if not all(_re.search(mi.YN, x) for x in ("( Y / [N] ) ?", "(Y/N)", "( Y / N )", "[Y/N]".replace("[", "(").replace("]", ")"))):
        raise AssertionError("injection : question oui / non non reconnue")
    inj = mi.Injector(len(good))
    now, ys, sent, seen = 0.0, 0, [], []
    todo = inj.start(now)
    while todo:
        nxt = []
        for a in todo:
            seen.append(a[0] if a[0] != "step" else a[1])
            if a[0] == "send":
                key = a[1].decode()
                if key == "Y":
                    ys += 1
                    key = f"Y{ys}"
                sent.append(key)
                now += 0.3
                nxt += inj.feed(replies.get(key, ""), now)
            elif a[0] == "send_file":
                nxt += inj.feed("\r\nDownload started\r\n", now + 1)
                nxt += inj.file_sent(now + 5)
                nxt += inj.feed("Download finished\r\nMon>", now + 6)
        todo = nxt
    if inj.state != "done" or sent != ["\r", "ST\r", "Y1", "\r", "LO\r", "2", "Y2", "Y3"]:
        raise AssertionError(f"injection : dialogue {sent} {seen} {inj.state}")
    # automate déjà arrêté (MTC90, moniteur 2.3a) : après ST / Y, le moniteur redémarre sans « MTC STOPPED »
    inj = mi.Injector(10)
    acts = inj.start(0.0) + inj.feed("mon>", 0.5) + inj.feed("st\r\nAre you sure ( Y / [N] ) ? ", 1)
    acts += inj.feed("yMTC System monitor Version 2.3a\r\nPress any terminal key for monitor mode ...\r\n", 2)
    acts += inj.feed("\r\nmon>", 3)
    if ("step", "load") not in acts:
        raise AssertionError(f"injection : automate déjà arrêté {acts}")
    if mi.bytes_received("Download finished\r\n     31997 bytes received\r\nmon>") != 31997:
        raise AssertionError("injection : nombre d'octets reçus non lu")
    # MTC muet : trois relances d'Entrée puis échec à l'étape de connexion
    inj = mi.Injector(10)
    inj.start(0.0)
    acts = []
    for s in range(30):
        acts += inj.tick(float(s))
    if [a[0] for a in acts] != ["send", "send", "send", "fail"] or acts[-1][1] != "prompt":
        raise AssertionError(f"injection : délai dépassé {acts}")
    log = mi.log_injection(prog, hp, "COM4", "OK", 160)
    if not log or "COM4" not in open(log, encoding="utf-8").read():
        raise AssertionError("injection : journal")


def t_compile_restore():
    """Compilation ratée : le .HEX effacé par le script (« del mtcxxx.hex ») est remis en place, avec sa date."""
    try:
        import mtc_compile as mc
    except ImportError:                       # émulateur absent : testé avec la compilation
        return
    tmp = tempfile.mkdtemp(prefix="mtc_rest_")
    d = os.path.join(tmp, "mtc86", "APPLI", "MTC997")
    os.makedirs(d)
    prog = os.path.join(d, "MTC997.MTC")
    open(prog, "wb").close()
    hexp = os.path.join(d, "MTC997.HEX")
    with open(hexp, "wb") as f:
        f.write(b":00000001FF\r\n")
    os.utime(hexp, (1_000_000_000, 1_000_000_000))

    class FakeTc:
        def __init__(self, *a, **k):
            pass
        def session(self):
            pass
        def dos_path_of(self, folder):
            return "C:\\X"
        def run_dos(self, lines, cwd):
            os.remove(hexp)                       # « del mtc997.hex », puis le compilateur échoue
            with open(hexp, "wb"):
                pass                              # .HEX vide laissé par OH86
            return 1
        def close(self):
            pass
        def cancel(self):
            pass
    saved = mc.Toolchain
    mc.Toolchain = FakeTc
    try:
        proc = mc.Procedure("custom", "test", mc.ENV_DOS, ["del mtc997.hex"])
        res = mc.CompileJob(prog, tmp, "86", proc).run()
    finally:
        mc.Toolchain = saved
    with open(hexp, "rb") as f:
        back = f.read()
    if res.success or back != b":00000001FF\r\n" or abs(os.path.getmtime(hexp) - 1_000_000_000) > 2 \
            or [os.path.basename(p).upper() for p in (res.restored or [])] != ["MTC997.HEX"]:
        raise AssertionError(f"compilation ratée : .HEX non remis en place {res.restored} {back!r}")


def t_eprom():
    """Barre d'état : EPROM et adresse de début d'après le .HEX (série 80 / 86), remplissage."""
    import eprom
    tmp = tempfile.mkdtemp(prefix="mtc_ep_")
    cases = [("mtc80", b":020000020800F4", "27C512", "8000H"), ("mtc86", b":020000020000FC\r\n:020000040008F2", "27C010", "80000H"),
             ("mtc86", b":02000002C0003C", "27C512", "C0000H")]
    for i, (ser, ext, want, start) in enumerate(cases):
        d = os.path.join(tmp, ser, "APPLI", f"MTC9{i}")
        os.makedirs(d)
        prog = os.path.join(d, f"MTC9{i}.MTC")
        open(prog, "wb").close()
        hp = os.path.join(d, f"MTC9{i}.HEX")
        with open(hp, "wb") as f:
            f.write(ext + b"\r\n:10000000FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF00\r\n:00000001FF\r\n")
        info = eprom.eprom_info(prog, hp)
        if not info or info["type"] != want or eprom.fmt_addr(info["start"]) != start or info["used"] != 16 \
                or not info["fits"]:
            raise AssertionError(f"EPROM {ser} : {info}")
    if eprom.eprom_info(os.path.join(tmp, "mtc90", "APPLI", "X", "X.MTC"), hp) is not None:
        raise AssertionError("EPROM : un MTC90 n'a pas d'EPROM")


def t_forcing_bar():
    """Forçage dessiné comme une transition : barre au-dessus de l'étape, une condition par forçage, à droite."""
    import mtc_grafcet as mg
    from grafcet_place import place_conditions
    prog = "//\nL0\t1T0\n\\L0 & SQ9\t1T0\n1T0 & A\t1T1\n1T1 & B\t1T0\n\t\\1T1\n"
    g = mg.extract_grafcets(prog, ["1T\tseq\n"])[1]
    lay = mg.layout(g, actions=True)
    fb = [b for b in lay["bars"] if b.get("forced")]
    if len(fb) != 1 or fb[0]["parts"] != ["L0", "\\L0 & SQ9"] or fb[0]["dst"] != "1T0":
        raise AssertionError(f"forçage : barre attendue {fb}")
    st = next(x for x in lay["steps"] if x["name"] == "1T0")
    if not fb[0]["bar"][1] < st["y"] or not lay["notes"][0]["text"].startswith("↯"):
        raise AssertionError("forçage : barre ou libellé mal placés")
    for b in lay["bars"]:
        b["label"] = mg.display_receptivity(b["recept"], b.get("src", ""))
    pos = place_conditions(lay, lambda t, w: mg.wrap_condition(t, w), lambda ls: (max(len(x) for x in ls) * 6, 13 * len(ls)),
                           lambda t: (len(t) * 5, 13))
    k = lay["bars"].index(fb[0])
    cx, top, lines, _r = pos[k]
    if lines != ["L0", "\\L0 & SQ9"] or cx < fb[0]["bar"][2] or abs(top + 6.5 - fb[0]["bar"][1]) > 1 \
            or top + 13 * len(lines) > st["y"]:
        raise AssertionError(f"forçage : conditions mal placées {cx, top, lines, fb[0]['bar'], st['y']}")


def t_grafcet_coverage():
    """Tout ce qui touche le grafcet est dessiné : action sur des étapes en OU répétée sur chaque étape, actions
    conditionnées seulement par des étapes non actives dans le cadre « Hors étapes », bulle d'action sur une ligne."""
    import mtc_grafcet as mg
    prog = ("//\nL0\t1T0\n1T0 & A\t1T1\n\t\\1T0\n1T1 & B\t1T15\n\t\\1T1\n1T15 & C\t1T0\n\t\\1T15\n"
            "(1T1 # 1T15) & L103\tL102\n\\1T0 & \\1T1 & LT16\tE201\n")
    g = mg.extract_grafcets(prog, ["1T\tseq\n"])[1]
    for n in (1, 15):
        acts = g.steps[n]["actions"]
        if [(a["text"], a["cond"]) for a in acts] != [("L102", "L103")]:
            raise AssertionError(f"grafcet : action en OU absente de 1T{n} : {acts}")
    lay = mg.layout(g, actions=True)
    fr = lay.get("free")
    if not fr or fr["items"][0]["text"] != "\\1T0 & \\1T1 & LT16 ⇒ E201" or fr["y"] + fr["h"] > lay["height"]:
        raise AssertionError(f"grafcet : cadre Hors étapes {fr}")
    item = next(a for a in lay["actions"] if a["step"] == "1T15")["items"][0]
    if item.get("eqs") != [("(1T1 # 1T15) & L103", "L102")]:
        raise AssertionError(f"grafcet : équation complète de l'action {item}")


def t_batch_0411():
    """Lot du 04/11 : tri naturel des mnémoniques, « =& » dans un calcul, commentaire proposé après une action."""
    from mtc_tools import natural_key
    from mtc_checker import check_mtc
    names = ["DT25/LT25", "DT3/LT3", "DT2/LT2", "R10", "R9"]
    if sorted(names, key=natural_key) != ["DT2/LT2", "DT3/LT3", "DT25/LT25", "R9", "R10"]:
        raise AssertionError(f"mnémoniques : tri {sorted(names, key=natural_key)}")
    keys = [p["key"] for p in check_mtc(["", "", "//\n1T1 & A\tR10=&5\n"])]
    if "chk.expr_bad_char" not in keys:
        raise AssertionError(f"problèmes : « =& » dans un calcul non signalé {keys}")
    keys = [p["key"] for p in check_mtc(["", "", "//\n1T1 & A\tR10=R10+5\n\tCALLI_X(1,2;R5)\n"])]
    if "chk.expr_bad_char" in keys:
        raise AssertionError(f"problèmes : calcul correct signalé {keys}")
    from ui_editor import EditorMixin

    class _Fake(EditorMixin):
        _decl_index = {"YV12": "'Vanne amont"}
        _decl_info = {"YV12": {"comment": "'Vanne amont"}}
    fk = _Fake()
    cases = [("\tYV12", "Vanne amont"), ("1T1 & B\tYV12", "Vanne amont"), ("\t\\YV12", "Vanne amont"),
             ("\tYV12\tdéjà", None), ("\tYV13", None), ("\t1T5", None), ("/ \tYV12", None), ("1T1 & YV12", None)]
    for text, want in cases:
        got = fk.action_comment_for(text, len(text))
        if got != want:
            raise AssertionError(f"aide à l'écriture : {text!r} -> {got!r} (attendu {want!r})")


def t_step0_end():
    """1.15.0 : étape 0 sans transition de sortie, séquence lancée par forçage : étape de fin, dessinée en bas."""
    import mtc_grafcet as mg
    prog = ("//\nL0 & SB1\t1T1\n1T1 & SQ1\t1T2\n1T2 & SQ2\t1T0\n"
            "2T0 & SB2\t2T1\n2T1 & SQ4\t2T0\n//\n")
    gs = mg.extract_grafcets(prog, [""])
    for seq, top in ((1, False), (2, True)):
        if mg.initial_zero_on_top(gs[seq]) != top:
            raise AssertionError(f"séquence {seq} : étape 0 {'de départ' if top else 'de fin'} mal reconnue")
        ys = {s["n"]: s["y"] for s in mg.layout(gs[seq], False, True)["steps"]}
        highest, lowest = min(ys, key=ys.get), max(ys, key=ys.get)
        if (top and highest != 0) or (not top and lowest != 0):
            raise AssertionError(f"séquence {seq} : étape 0 mal placée {sorted(ys, key=ys.get)}")


def t_forcing_branch():
    """1.15.2 : forçage d'une étape déjà atteinte par le haut (3T0 de MTC515) : branche à gauche, réunie au tronc
    au-dessus de l'étape, barre à la hauteur de celle de la transition précédente (réceptivités côte à côte)."""
    import mtc_grafcet as mg
    prog = "//\nL0\t1T0\n\\L0 & SQ9\t1T0\nL5\t1T1\n1T1 & A\t1T2\n1T2 & B\t1T0\n"
    g = mg.extract_grafcets(prog, ["1T\tseq\n"])[1]
    lay = mg.layout(g, actions=True)
    st = next(x for x in lay["steps"] if x["name"] == "1T0")
    fb = next(b for b in lay["bars"] if b.get("forced"))
    tb = next(b for b in lay["bars"] if b.get("src") == "1T2" and b["dst"] == "1T0")
    note = next(n for n in lay["notes"] if n["dst"] == 0)
    xf, xt = (fb["bar"][0] + fb["bar"][2]) / 2, (tb["bar"][0] + tb["bar"][2]) / 2
    if not xf < xt - 20 or not note.get("left") or not fb.get("tag_left") or fb["bar"][1] != tb["bar"][1]:
        raise AssertionError(f"forçage : branche à gauche attendue {fb['bar']} {tb['bar']}")
    if any(abs(ax - xf) < 1 for ax, _ay in lay["arrows"]) or not any(abs(ax - xt) < 1 and abs(ay - st["y"]) < 1
                                                                       for ax, ay in lay["arrows"]):
        raise AssertionError(f"forçage : flèche seulement sur le tronc attendue {lay['arrows']}")
    pts = note["points"]
    if len(pts) != 4 or abs(pts[-1][0] - xt) > 0.5 or not pts[1][1] < st["y"] or pts[-1][1] != st["y"]:
        raise AssertionError(f"forçage : jonction au tronc incorrecte {pts}")


def t_double_space():
    """1.15.3 : double espace hors commentaires = avertissement (condition, action, nom déclaré) ; libellés,
    commentaires « / », texte après l'action et lignes d'espaces ignorés."""
    import mtc_checker as mc
    hist = "//\n"
    decl = "L1\t\t'Libelle  avec  espaces'\nL2\nE1  [1]\t'x'\n  \n//\n"
    prog = ("/ commentaire  libre\n"
            "L1 &  L2\tE1\tTexte  apres  l action\n"
            "L2\tR1=R1 +  1\n"
            "L1 & \\L2\tE1\n"
            "//\n")
    probs = [p for p in mc.check_mtc([hist, decl, prog]) if p["key"] == "chk.double_space"]
    got = sorted((p["tab"], p["line"], p["col"], p["length"], p["sev"]) for p in probs)
    want = [(1, 2, 2, 2, "warning"), (2, 1, 4, 2, "warning"), (2, 2, 10, 2, "warning")]
    if got != want:
        raise AssertionError(f"double espace : {got}")


def t_free_card():
    """1.16.0 : table des mnémoniques, adresses libres BI / BO de /00 à la fin de la carte (MTC80/86 : /31,
    MTC90 : /23, série inconnue : groupe de 8 entamé) ; séparations conservées dans l'export Excel."""
    import tempfile, zipfile
    import mtc_tools as t
    rows = [{"name": "SQ1", "addr": "32/BI/05"}, {"name": "SQ2", "addr": "32/BI/08"}, {"name": "S9", "addr": "1/BI/03"}]

    def span(series):
        out = {}
        for r in t.free_addresses(rows, True, series):
            card, bit = r["addr"].rsplit("/", 1)
            out.setdefault(card, []).append(bit)
        return {k: (v[0], v[-1], len(v)) for k, v in out.items()}
    got = {s: span(s) for s in ("86", "90", None)}
    want = {"86": {"32/BI": ("00", "31", 30), "1/BI": ("00", "31", 31)},
            "90": {"32/BI": ("00", "15", 14), "1/BI": ("00", "23", 23)},
            None: {"32/BI": ("00", "15", 14), "1/BI": ("00", "07", 7)}}
    if got != want:
        raise AssertionError(f"adresses libres par carte : {got}")
    if [r["addr"] for r in t.free_addresses(rows)] != ["32/BI/06", "32/BI/07"]:
        raise AssertionError("adresses libres hors table des mnémoniques modifiées")
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "sep.xlsx")
        t.write_xlsx(path, "M", ["A", "B", "C"], [{"title": "ENTREES"}, ["1", "x", "y"], {"title": "SORTIES"}],
                     (10, 10, 10))
        with zipfile.ZipFile(path) as z:
            sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
        if 'mergeCell ref="A2:C2"' not in sheet or 'mergeCell ref="A4:C4"' not in sheet or "ENTREES" not in sheet:
            raise AssertionError("export Excel : séparations absentes")


def t_io_plans():
    """1.16.0 : Outils > Plans de câblage BI / BO (MTC80/86), comme les scripts MTC_BI / MTC-BO : une feuille par
    carte déclarée, titre, nom de chaque E/S à sa broche, E/S libre vide, une étiquette par carte BI."""
    import re, tempfile, zipfile
    import io_plans
    decl = ("SQ128\t34/BI/27\t'a'\nSQ7\t34/BI/00\t'b'\nSQ1\t33/BI/00\t'hors liste'\n"
            "YV1\t132/BO/00\t'v'\nYV2/YV3\t132/BO/05\t'v'\nHL1\t135/BO/00\t'hors liste'\n")
    texts = ["//\n", decl, "//\nSQ7\tYV1\n"]
    # nom trop long pour sa case : taille de police d'Excel immédiatement inférieure, jusqu'à ce qu'il tienne
    if io_plans.fit_size("SQ7", 20, 13.43) != 20 or not io_plans.fit_size("YV101B/YV101C", 20, 13.43) < 20 \
            or io_plans.fit_size("YV101B/YV101C", 20, 13.43) not in io_plans.FONT_SIZES \
            or io_plans.text_width_pt("YV101B/YV101C", io_plans.fit_size("YV101B/YV101C", 20, 13.43)) \
            > io_plans.column_width_pt(13.43):
        raise AssertionError("plans : réduction de la police d'un nom trop long")
    odd = ["//\n", "S1\t1/BI/03\nS2\t7/BI/04\nS3\t34/BI/5\nS4\t1234/BI/01\nK1\t6/BO/02\n", "//\n"]
    if io_plans.io_names(odd, "BI") or io_plans.io_names(odd, "BO"):
        raise AssertionError("plans : adresse hors format xx/BI/xx ou xxx/BI/xx traitée")
    with tempfile.TemporaryDirectory() as d:
        bi = os.path.join(d, "bi.xlsx")
        if io_plans.write_plans(bi, texts, "BI") != ["BI33", "BI34"]:
            raise AssertionError("plans BI : cartes")
        with zipfile.ZipFile(bi) as z:
            wb = z.read("xl/workbook.xml").decode()
            s1 = z.read("xl/worksheets/sheet2.xml").decode()
            s2 = z.read("xl/worksheets/sheet3.xml").decode()
            if "xl/drawings/drawing1.xml" not in z.namelist():
                raise AssertionError("plans BI : tracé des cavaliers absent")
        cell = lambda xml, ref: (re.search(rf'<c r="{ref}"[^>]*>(?:<is><t[^>]*>([^<]*)</t></is>|<v>([^<]*)</v>)', xml)
                                 or [None, None, None])
        if re.findall(r'<sheet name="([^"]+)"', wb) != ["BI33", "BI34", "Afficheur"] or cell(s1, "O2")[1] != "BI34" \
                or cell(s1, "B21")[1] != "SQ128" or cell(s1, "B36")[1] != "SQ7" or cell(s1, "F21")[1]:
            raise AssertionError("plans BI : titre ou noms aux broches")
        if "Entrée en 33 BI" not in s2 or "Entrée en 34 BI" not in s2 or "Entrée en 31 BI" in s2 or "SQ128" not in s2 or "C2" in s1 + s2 and "Internal" in s1 + s2:
            raise AssertionError("plans BI : étiquettes")
        bo = os.path.join(d, "bo.xlsx")
        if io_plans.write_plans(bo, texts, "BO") != ["132BO", "135BO"]:
            raise AssertionError("plans BO : cartes")
        with zipfile.ZipFile(bo) as z:
            s1 = z.read("xl/worksheets/sheet1.xml").decode()
        if cell(s1, "F11")[1] != "132BO" or cell(s1, "J15")[1] != "YV1" or cell(s1, "B18")[1] != "YV2/YV3" \
                or cell(s1, "B2")[1] != "N° sortie":
            raise AssertionError("plans BO : titre, en-têtes ou noms aux broches")


def t_dos_dirname():
    """1.15.1 : dossier au nom non DOS (« MTC515 - Copie ») vu par les outils en 8.3 (MTC515-C), comme DOSBox."""
    import tempfile
    from mtc_toolchain import Toolchain
    from mtc_dosemu import DosMachine
    with tempfile.TemporaryDirectory() as root:
        d = os.path.join(root, "mtc90", "APPLI", "MTC515 - Copie")
        os.makedirs(d)
        open(os.path.join(d, "MTC515.MTC"), "w").close()
        tc = Toolchain.__new__(Toolchain)
        tc.mounts = {"C:\\V30_ROOT": root}
        p = tc.dos_path_of(d)
        if p != "C:\\V30_ROOT\\MTC90\\APPLI\\MTC515-C":
            raise AssertionError(f"chemin DOS : {p}")
        m = DosMachine.__new__(DosMachine)
        m.drives, m.mounts, m.cur_drive = {"C": root}, [("C:\\V30_ROOT", root)], "C"
        m.cwd = {"C": p[2:]}
        if os.path.normcase(m.host_path("MTC515.MTC", True)) != os.path.normcase(os.path.join(d, "MTC515.MTC")):
            raise AssertionError("dossier réel non retrouvé depuis le nom 8.3")


def t_mtc90_sio24():
    """MTC90 : 24 E/S par carte, sorties SIO (carte 6) de 0 à 23 (MTC515 en déclare 24)."""
    import mtc_series as ms
    decls = [(0, "BO623", "6/BO/23", 1), (1, "BO624", "6/BO/24", 1), (2, "BI723", "7/BI/23", 1)]
    keys = [p["args"].get("addr") for p in ms._mtc90_io(decls)]
    if keys != ["6/BO/24"]:
        raise AssertionError(f"MTC90 SIO : erreurs {keys} au lieu de ['6/BO/24']")
    if not ms.wiring("90", "6/BO/23") or ms.wiring("90", "6/BO/24"):
        raise AssertionError("MTC90 SIO : raccordement de 6/BO/23 ou 6/BO/24 incorrect")


def t_archive_compile():
    """1.15.0 : archive MTC515_020926.000.MTC : compilation standard par défaut, nom DOS provisoire, .HEX à son nom."""
    import tempfile
    import mtc_compile as mc
    if not mc.is_dos_name("MTC515.MTC") or mc.is_dos_name("MTC515_020926.000.MTC"):
        raise AssertionError("nom DOS mal reconnu")
    script = mc.Procedure("script:GEN515.CSD", "Script", mc.ENV_UDI, ["SUBMIT GEN515"],
                          note="del mtc515.hex\nMCO86 mtc515.mtc M512_014\nOH86 mtc515.obj")
    std = mc.Procedure("standard", "Standard", mc.ENV_UDI, ["MCO86 MTC515_020926.000.MTC T", "OH86 MTC515_020926.000.OBJ"])
    if mc.script_program(script) != "MTC515":
        raise AssertionError(f"programme du script : {mc.script_program(script)}")
    if mc.default_procedure_key([script, std], "C:/x/MTC515_020926.000.MTC") != "standard":
        raise AssertionError("archive : compilation standard non choisie par défaut")
    if mc.default_procedure_key([script, std], "C:/x/MTC515.MTC") is not None:
        raise AssertionError("programme du script : choix habituel non conservé")
    with tempfile.TemporaryDirectory() as tmp:
        for n in ("CMPTMP01.MTC", "CMPTMP01.OBJ", "CMPTMP01.HEX", "MTC515.HEX"):
            with open(os.path.join(tmp, n), "w") as f:
                f.write(n)
        mc.CompileJob._rename_alias_outputs(tmp, "CMPTMP01", "MTC515_020926.000", os.path.join(tmp, "CMPTMP01.MTC"), {})
        got = sorted(os.listdir(tmp))
        if got != ["MTC515.HEX", "MTC515_020926.000.HEX", "MTC515_020926.000.OBJ"]:
            raise AssertionError(f"archive : fichiers produits mal renommés {got}")
        with open(os.path.join(tmp, "MTC515.HEX")) as f:
            if f.read() != "MTC515.HEX":
                raise AssertionError("archive : .HEX du programme courant modifié")


def t_compile_history():
    """1.14.2 : historique des compilations (10 dernières, la plus récente en tête) et EPROM à utiliser."""
    import tempfile, datetime
    import compile_history as ch
    from compile_dialog import eprom_text
    import translations
    with tempfile.TemporaryDirectory() as tmp:
        folder = os.path.join(tmp, "MTC86", "APPLI", "MTC415")
        os.makedirs(folder)
        mtc = os.path.join(folder, "MTC415.MTC")
        open(mtc, "w").close()
        hexp = os.path.join(folder, "MTC415.HEX")
        b = bytes([2, 0, 0, 2, 0x80, 0x00])
        lines = [":" + (b + bytes([(-sum(b)) & 255])).hex().upper()]               # segment 8000H -> 80000H
        d = bytes([16, 0, 0, 0]) + bytes(range(16))
        lines += [":" + (d + bytes([(-sum(d)) & 255])).hex().upper(), ":00000001FF"]
        with open(hexp, "w") as f:
            f.write("\n".join(lines) + "\n")
        if ch.find_hex(mtc) != hexp:
            raise AssertionError("historique : .HEX du programme non trouvé")
        e = ch.make_entry(mtc, "86", hexp, datetime.datetime(2026, 11, 20, 10, 0))
        if e["program"] != "MTC415" or e["eprom"]["type"] != "27C010" or e["eprom"]["start"] != 0x80000:
            raise AssertionError(f"historique : entrée incorrecte {e}")
        body, full, bad = eprom_text(e)
        if "27C010" not in body or "80000H" not in body or bad or body not in full:
            raise AssertionError(f"historique : EPROM à utiliser incorrecte ({full})")
        if "MTC90" not in eprom_text({"series": "90", "eprom": None})[0]:
            raise AssertionError("historique : MTC90 sans mention de l'injection")
        if ch.load(tmp) != []:
            raise AssertionError("historique : non vide au départ")
        for i in range(12):
            e = ch.make_entry(mtc, "86", hexp, datetime.datetime(2026, 11, 1 + i, 8, 0))
            if not ch.add(e, tmp):
                raise AssertionError("historique : écriture impossible")
        got = ch.load(tmp)
        if len(got) != 10 or not got[0]["date"].startswith("2026-11-12") or not got[-1]["date"].startswith("2026-11-03"):
            raise AssertionError(f"historique : {len(got)} entrées, ordre {[g['date'][:10] for g in got]}")
        with open(ch.history_path(tmp), "w") as f:
            f.write("{pas du json")
        if ch.load(tmp) != []:
            raise AssertionError("historique : fichier illisible non toléré")
    if translations.tr("bld.history") == "bld.history":
        raise AssertionError("historique : texte du bouton manquant")


def t_batch_1140():
    """1.14.0 : .HEX hors FLASH du MTC90 refusé, version du moniteur, vérifications par série, conflit de .HEX."""
    import tempfile
    import mtc_inject as mi
    import mtc_series as ms
    import eprom

    def seg(sv):
        b = bytes([2, 0, 0, 2, sv >> 8, sv & 255])
        return ":" + (b + bytes([(-sum(b)) & 255])).hex().upper()

    def rec(addr, data):
        b = bytes([len(data), addr >> 8 & 255, addr & 255, 0]) + data
        return ":" + (b + bytes([(-sum(b)) & 255])).hex().upper()
    with tempfile.TemporaryDirectory() as d:
        ok = os.path.join(d, "OK.HEX")
        with open(ok, "w") as f:
            f.write("\n".join([seg(0x6000), rec(0, b"\x01\x02"), ":00000001FF"]))
        bad = os.path.join(d, "BAD.HEX")
        with open(bad, "w") as f:
            f.write("\n".join([seg(0xC000), rec(0, b"\x01\x02"), ":00000001FF"]))
        big = os.path.join(d, "BIG.HEX")
        with open(big, "w") as f:
            f.write("\n".join([seg(0x6000), rec(0, b"\x01"), seg(0x8000), rec(0, b"\x02"), ":00000001FF"]))
        if mi.check_mtc90_memory(ok) is not None or "MTC86" not in (mi.check_mtc90_memory(bad) or "") \
                or "dépasse" not in (mi.check_mtc90_memory(big) or ""):
            raise AssertionError("injection : contrôle de la FLASH du MTC90")
        mtc = os.path.join(d, "MTC1.MTC")
        open(mtc, "w").close()
        if mi.last_version(mtc) is not None:
            raise AssertionError("injection : version sans journal")
        mi.log_injection(mtc, ok, "COM1", "OK", 10, user="t", version="2.3a")
        if mi.last_version(mtc) != "2.3a" or (mi.last_injection(mtc) or {}).get("version") != "2.3a":
            raise AssertionError("injection : version notée dans le journal")
        if mi.monitor_version("MTC System monitor Version 2.3a\r\nPress any") != "2.3a":
            raise AssertionError("injection : version du moniteur non lue")
        # conflit : le programme MTC déborde sur les routines GEM du dossier
        with open(os.path.join(d, "MTC2.HEX"), "w") as f:
            f.write("\n".join([seg(0xC000), rec(0, b"\x00"), seg(0xD500), rec(0, b"\x01\x02"), ":00000001FF"]))
        with open(os.path.join(d, "GEM2.HEX"), "w") as f:
            f.write("\n".join([seg(0xD500), rec(0, b"\x09\x09"), ":00000001FF"]))
        if [c[0] for c in eprom.hex_conflicts(os.path.join(d, "MTC2.HEX"))] != ["GEM2.HEX"]:
            raise AssertionError("EPROM : débordement sur GEM non vu")
    keys = [p["key"] for p in ms.check_series(["", "//\nL100/AUTO\t\t'x\n",
                                               "//\n1T1 & \\2T3 & (R1>5)\tR10=R11*2\n\\(SQ1 # SQ2)\tCALLI_X(R1;R2)\n"],
                                              "80")]
    for k in ("chk80.not_step", "chk80.compare", "chk80.muldiv", "chk80.not_paren", "chk80.call", "chk80.literal"):
        if k not in keys:
            raise AssertionError(f"série MTC80 : {k} non signalé ({keys})")
    if ms.check_series(["", "//\nL100/AUTO\t\t'x\n", "//\n1T1 & \\2T3 & (R1>5)\tR10=R11*2\n"], "86"):
        raise AssertionError("série MTC86 : écritures 16 bits signalées à tort")
    keys = [p["key"] for p in ms.check_series(["", "//\nSQ1\t1/BI/24\t'x\nYV1\t6/BO/15\t'y\n", "//\n"], "90")]
    if keys != ["chk90.index"]:
        raise AssertionError(f"série MTC90 : entrées / sorties {keys}")
    if ms.series_of(r"C:\V30_root\mtc90\APPLI\MTC1\MTC1.MTC") != "90":
        raise AssertionError("série : dossier mtc90")
    from translations import tr
    if ms.wiring("90", "1/BI/09") != tr("wire.x", x="X2", pin=3) or not ms.wiring("86", "32/BI/12"):
        raise AssertionError("raccordement des entrées / sorties")
    import mtc_grafcet as mg
    prog = ("//\n4T1 & 5T0\t4T2\n4T2 & 5T0\t4T3\n5T0 & 4T1\t5T1\n5T1 & SQ1\t5T0\n"
            "1T4\tL150\n1T4 & SQ2\t1T5\n2T4 & L150\t2T5\n")
    links = mg.sequence_links(mg.extract_grafcets(prog, [""]))
    kinds = {(l["kind"], l["src"], l["dst"]) for l in links}
    if ("call", (4, 1), (5, 0)) not in kinds or ("flag", (1, 4), (2, 4)) not in kinds:
        raise AssertionError(f"liens entre séquences : {kinds}")
    import mtc_menus
    if mtc_menus.shown_text("'Length-slide' in 'out'er 'pos'ition") != "Length-slide out pos":
        raise AssertionError("menus : texte affiché")


def t_batch_0311():
    """Lot du 03/11 (1.12.0) : commentaires d'étape, actions regroupées sans coupure, bulle d'action."""
    import mtc_grafcet as mg
    prog = ("//\n/ 1T1 : Attente depart cycle\n1T0 & A\t1T1\n1T1 & B\tYV1\n\tYV2\n\tL5\n"
            "1T1 & B & C\tR10=R10+1\n1T1\tYV3\n1T1 & D\t1T0\n")
    g = mg.extract_grafcets(prog, ["1T\tseq\n"])[1]
    if g.steps[1].get("comment") != "Attente depart cycle":
        raise AssertionError(f"commentaire d'étape : {g.steps[1]}")
    items = mg.action_items(g.steps[1]["actions"], g.steps[1]["comment"], g.steps[1]["comment_line"])
    texts = [i["text"] for i in items]
    if texts != ["« Attente depart cycle »", "B ⇒ YV1, YV2, L5", "B & C ⇒ R10=R10+1", "YV3"]:
        raise AssertionError(f"actions regroupées : {texts}")
    long_acts = [{"text": f"YV{k:03d}", "cond": "SQ1 & SQ2", "comment": "", "line": k} for k in range(20)]
    texts = [i["text"] for i in mg.action_items(long_acts)]
    if any("…" in x for x in texts) or len(texts) < 2 or sum(x.count("YV") for x in texts) != 20:
        raise AssertionError(f"actions : ligne coupée au lieu de continuer {texts}")


# 1.17.0 : programmes de GME (GME2, GME2+)
GME_DEC = ("/ Fichier de declaration\r\n"
           "MJ0\t2/MP/0\tMeasurement job trigger 0\r\n"
           "DMJ0/LMJ0\t2/MP/16\tMeas job nr of triggers/completion flag 0\r\n"
           "baudrate[baud=9600]\t4/CUSEQ/00\tdefault 9600\r\n"
           "0T\t\tStep sequence 0\r\n"
           "L45\t\tErrorflag GME adjustm.\r\n")
GME_PROG = ("/GME2+ Programme de test\r\n/\r\n"
            "//\t\t\t / DECLARATIONS\r\n"
            "SQ1\t0/GIO/01\tDemande mesure\r\n"
            "R255\t\t'Revision\r\n"
            "$include TEST.DEC\r\n"
            "USER:ASSIGNMEASJOB(S,N;L)\t\tAssign meas job\r\n"
            "//\t\t\t / PROGRAM BEGINNING\r\n"
            "L0\tR255=010126\r\n"
            "\tASSIGNMEASJOB('Cal3_D1m',0;L45)\r\n"
            "\tASSIGNMEASJOB('MJobB', 1, L45)\r\n"
            "\t\\MJ0\r\n"
            "\t0T1\r\n"
            "0T1 & SQ1\tR255=ABS(R255)\r\n"
            "\tDMJ0=4\r\n"
            "\t0T0\r\n"
            "//\r\n")


def t_gme():
    import mtc_gme
    from mtc_checker import check_mtc
    from mtc_parser import split_sections, parse_mtc_file
    # détection : dossier GME…, dossier mtc86 prioritaire, en-tête
    if not mtc_gme.is_gme(r"D:\SKF\GME\GME2+\GME021\GME021B\GME2\GME021B.MTC"):
        raise AssertionError("GME : dossier GME non reconnu")
    if mtc_gme.is_gme(r"C:\V30_root\mtc86\GME2\MTC352.MTC", GME_PROG):
        raise AssertionError("GME : un programme d'un dossier mtc86 n'est pas un GME")
    if not mtc_gme.is_gme(r"C:\Travail\M0000000.MTC", GME_PROG):
        raise AssertionError("GME : « GME » dans l'en-tête non reconnu")
    if mtc_gme.is_gme(r"C:\Travail\MTC352.MTC", SAMPLE):
        raise AssertionError("GME : programme MTC ordinaire pris pour un GME")
    if mtc_gme.is_gme(r"C:\Travail\MTC352.MTC", "/ Machine reliee au GME 024\n" + SAMPLE):
        raise AssertionError("GME : programme MTC citant un GME dans son historique pris pour un GME")
    # découpage : séparateurs suivis d'un commentaire, sans perte ; inchangé hors GME
    h, d, p = split_sections(GME_PROG, gme=True)
    if "".join((h, d, p)) != GME_PROG or not p.startswith("//\t\t\t / PROGRAM") or "$include" not in h:
        raise AssertionError("GME : découpage des sections")
    if split_sections(GME_PROG)[2]:
        raise AssertionError("GME : découpage d'un programme ordinaire modifié")
    texts = [h, d, p]
    inc = [("TEST.DEC", GME_DEC)]
    keys = lambda probs: sorted(x["key"] for x in probs if x["sev"] != "info")  # noqa: E731
    got = keys(check_mtc(texts, gme=True, include_texts=inc))
    if got:
        raise AssertionError(f"GME : programme correct signalé : {got}")
    # sans le fichier $include : avertissement à la ligne $include, variables inconnues
    probs = check_mtc(texts, gme=True, include_texts=[("TEST.DEC", None)])
    if "chk.gme_include_missing" not in keys(probs) or "chk.undeclared" not in keys(probs):
        raise AssertionError(f"GME : fichier $include absent : {keys(probs)}")
    # appel mal formé, mauvais type, fonction inconnue
    bad = p.replace("ASSIGNMEASJOB('Cal3_D1m',0;L45)", "ASSIGNMEASJOB('Cal3_D1m';L45)") \
           .replace("ASSIGNMEASJOB('MJobB', 1, L45)", "ASSIGNMEASJOB('MJobB', 1, R45)").replace("ABS(", "ABZ(")
    got = keys(check_mtc([h, d, bad], gme=True, include_texts=inc))
    for key in ("chk.routine_args", "chk.routine_argtype", "chk.routine_unknown"):
        if key not in got:
            raise AssertionError(f"GME : {key} non signalé : {got}")
    # fichier de déclarations ouvert seul
    if not mtc_gme.is_declaration_file(r"D:\GME2\TEST.DEC", GME_DEC) or mtc_gme.is_declaration_file(r"D:\GME2\T.MTC", GME_DEC):
        raise AssertionError("GME : fichier de déclarations")
    got = keys(check_mtc([GME_DEC, "", ""], gme=True, decl_only=True))
    if got:
        raise AssertionError(f"GME : fichier de déclarations seul signalé : {got}")
    # registre de révision d'un GME : trouvé par le commentaire de sa déclaration (R199, R240…)
    import re
    from translations import tr
    from mtc_parser import revision_register, extract_revision
    prog199 = GME_PROG.replace("R255\t\t'Revision\r\n", "R199\t\t'Date dernière compilation\r\nR255\t\tCompteur\r\n") \
                      .replace("L0\tR255=010126", "L0\tR199=211226\r\n\tR255=7")
    if revision_register(prog199, gme=True) != "R199" or extract_revision(prog199, "R199")[1] != "211226":
        raise AssertionError("GME : registre de révision R199 non trouvé")
    if revision_register(prog199, gme=False) != "R255":
        raise AssertionError("GME : registre de révision changé pour un programme ordinaire")
    if revision_register(GME_PROG.replace("'Revision", "'Date du programme").replace("R255", "R240"), gme=True) != "R240":
        raise AssertionError("GME : registre de révision R240 (« Date du programme ») non trouvé")
    if revision_register(GME_PROG, gme=True) != "R255":
        raise AssertionError("GME : registre de révision par défaut")
    # 1.17.2 : l'exécutable n'embarque pas unicodedata (« No module named 'unicodedata' » à l'ouverture en 1.17.1)
    import ast
    for mod in ("mtc_parser.py", "mtc_gme.py", "mtc_checker.py", "mtc_tools.py", "mtc_diff.py"):
        tree = ast.parse(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), mod), encoding="utf-8").read())
        names = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} \
            | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        if "unicodedata" in names:
            raise AssertionError(f"{mod} : unicodedata n'est pas dans l'exécutable")
    h2, d2, p2 = split_sections(prog199, gme=True)
    probs = check_mtc([h2, d2, p2], gme=True, include_texts=inc, rev_pattern=re.compile(r'\d{6}(?:\.\d{3})?'))
    if any(x["key"] in ("chk.no_r255", "chk.bad_r255") for x in probs):
        raise AssertionError("GME : révision R199 signalée")
    bad199 = prog199.replace("R199=211226", "R199=2112")
    probs = check_mtc(list(split_sections(bad199, gme=True)), gme=True, include_texts=inc,
                      rev_pattern=re.compile(r'\d{6}(?:\.\d{3})?'))
    hit = [x for x in probs if x["key"] == "chk.bad_r255"]
    if not hit or hit[0]["args"].get("reg") != "R199" or "R199" not in tr(hit[0]["key"], **hit[0]["args"]):
        raise AssertionError(f"GME : mauvaise révision R199 non signalée : {[x['key'] for x in probs]}")
    # 1.17.1 : table des mnémoniques, adresse des entrées / sorties GIO affichée (colonne adresse + colonne nom)
    import mtc_tools
    import tools_view
    entries = {e["name"]: e for e in tools_view.mnemonic_entries(texts, mtc_tools.variable_table(texts), {}, False)
               if e["kind"] == "var"}
    sq1 = entries.get("SQ1")
    if not sq1 or sq1["type"] != "GIO" or sq1["addr"] != "0/GIO/01" or sq1["type"] not in tools_view.ADDR_TYPES:
        raise AssertionError(f"GME : adresse GIO dans la table des mnémoniques : {sq1}")
    # lecture depuis le disque : $include cherché sans tenir compte de la casse
    with tempfile.TemporaryDirectory() as tmp:
        folder = os.path.join(tmp, "GME2")
        os.makedirs(folder)
        path = os.path.join(folder, "TEST.MTC")
        with open(path, "wb") as f:
            f.write(GME_PROG.encode("cp1252"))
        with open(os.path.join(folder, "test.dec"), "wb") as f:
            f.write(GME_DEC.encode("cp1252"))
        data = parse_mtc_file(path)
        if not data["gme"] or not data["programme"].startswith("//\t\t\t / PROGRAM"):
            raise AssertionError("GME : ouverture du fichier")
        read = mtc_gme.read_includes(path, [data["history"], data["declarations"], data["programme"]])
        if read != [("TEST.DEC", GME_DEC)]:
            raise AssertionError(f"GME : lecture du fichier $include : {read}")



def t_own_declarations():
    """1.17.1 : en comparaison, chaque programme est décrit par ses propres déclarations."""
    from test_sheet import build_sheet, OLD_BG
    from mtc_diff import change_report
    from mtc_parser import split_sections
    old = list(split_sections(SAMPLE))
    new = list(old)
    new[1] = old[1].replace("'Capteur 2", "'Capteur 2 modifie").replace("'Capteur 1", "'Capteur 1 nouveau")
    new[2] = old[2].replace("1T1\tSQ2\tYV1", "1T1\tSQ1\tYV1")
    html, _n, _d = build_sheet(old, new, ("X", "010125", "01/01/2025"), "ref")
    # SQ2 ne figure que dans l'ancienne ligne : ancienne déclaration, fond « avant » ; SQ1 : déclaration actuelle
    if "Capteur 2 modifie" in html or f"<tr bgcolor='{OLD_BG}'><td style=" not in html \
            or "Capteur 1 nouveau" not in html:
        raise AssertionError("fiche de tests : déclarations de chaque version")
    # SQ1 dans les deux versions avec une déclaration changée : ses deux lignes
    new[2] = old[2].replace("1T1\tSQ2\tYV1", "1T1\tSQ1 & SQ2\tYV1")
    old2 = list(old)
    old2[2] = old[2].replace("1T1\tSQ2\tYV1", "1T1\tSQ1 & SQ2 & YV1\tYV1")
    html, _n, _d = build_sheet(old2, new, ("X", "010125", "01/01/2025"), "ref")
    if "Capteur 1 nouveau" not in html or ">Capteur 1<" not in html:
        raise AssertionError("fiche de tests : déclaration changée montrée dans les deux versions")
    # révision : chaque version lue dans son propre registre
    o = [old[0], old[1], "L0\tR240=010125\n"]
    n = [new[0], new[1], "L0\tR199=020125\n"]
    rev = [r for r in change_report(o, n, "R199", "R240") if r[0] == "rev"]
    if not rev or rev[0][1] != "R240 → R199" or rev[0][2] != "010125 → 020125":
        raise AssertionError(f"rapport : révision de chaque version {rev}")



def t_search_steps():
    """1.17.2 : la recherche d'une séquence (0T) trouve aussi ses étapes, classées par étape."""
    from mtc_tools import occurrence_regex, occurrence_hits
    lines = ["0T\t\t'Sequence", "L0\t0T1", "0T1 & SQ1\t0T2", "\t\\0T1", "0T2\t10T1", "0T12\tYV1", "20T1\tX"]
    regex, by_step = occurrence_regex("0T")
    got = [(st, n) for st, n, _m in occurrence_hits(lines, regex, by_step)]
    if not by_step or got != [(-1, 0), (1, 1), (1, 2), (1, 3), (2, 2), (2, 4), (12, 5)]:
        raise AssertionError(f"recherche 0T : étapes et ordre {got}")
    regex, by_step = occurrence_regex("0t")                    # minuscules : même résultat
    if not by_step or len(occurrence_hits(lines, regex, by_step)) != 7:
        raise AssertionError("recherche 0t : majuscules / minuscules")
    regex, by_step = occurrence_regex("SQ1")
    if by_step or [n for _s, n, _m in occurrence_hits(lines, regex, by_step)] != [2]:
        raise AssertionError("recherche SQ1 : inchangée")
    regex, _b = occurrence_regex("SA1")
    if regex.search("SA1:0") or not regex.search("SA1 & X"):
        raise AssertionError("recherche SA1 : SA1:0 exclu")


def t_perf_caches():
    """1.17.5 : exclusions compilées (même résultat que fnmatchcase) ; calculs partagés refaits dès que le texte
    change ; chaque appel à Usage.counts reçoit sa copie."""
    import random
    from fnmatch import fnmatchcase
    from mtc_checker import exclusion_matcher, BUILTIN_NAMES
    from mtc_parser import split_sections
    import mtc_tools
    pats = {"R2*", "L1?", "SA[1-3]", "EN0*1", "*X", "[!A]T", "A.B", "(X)", "Q+"} | set(BUILTIN_NAMES)
    match = exclusion_matcher(pats)
    rnd = random.Random(0)
    names = ["R2", "R21", "L12", "SA4", "AX", "BT", "AT", "A.B", "AXB", "(X)", "Q+", "QQ", ""]
    names += ["".join(rnd.choice("RLSAENOX0125T?*.[]_") for _ in range(rnd.randint(1, 6))) for _ in range(3000)]
    bad = [n for n in names if match(n) != any(fnmatchcase(n, p) for p in pats)]
    if bad:
        raise AssertionError(f"exclusions compilées : {bad[:5]}")
    t1 = list(split_sections(SAMPLE))
    t2 = list(t1)
    t2[2] = t1[2].replace("SQ1", "SQ9")
    u1, u2 = mtc_tools.usage_for(t1), mtc_tools.usage_for(t2)
    if u1 is u2 or "SQ9" not in u2.counts() or "SQ9" in mtc_tools.usage_for(t1).counts():
        raise AssertionError("usage_for : texte modifié non pris en compte")
    c = mtc_tools.usage_for(t1).counts()
    c["SQ1"][0] += 100
    if mtc_tools.usage_for(t1).counts()["SQ1"][0] == c["SQ1"][0]:
        raise AssertionError("Usage.counts : copie non protégée")
    g1 = mtc_tools.grafcets_for(t1[2], [t1[1]])
    g2 = mtc_tools.grafcets_for(t2[2], [t2[1]])
    if g1 is g2 or mtc_tools.grafcets_for(t1[2], [t1[1]]) is not mtc_tools.grafcets_for(t1[2], [t1[1]]):
        raise AssertionError("grafcets_for : partage ou rafraîchissement")

LOGIC_TESTS = [("imports", t_imports), ("traductions", t_translations), ("lecture/écriture", t_parser_roundtrip),
               ("contrôles", t_checker), ("outils", t_tools), ("grafcets", t_grafcet), ("ouverture par numéro", t_locate), ("association .mtc", t_assoc),
               ("rechercher/remplacer", t_replace_core), ("rapport de modifications", t_change_report), ("fiche de tests", t_line_map_sheet), ("alignement", t_alignment), ("placement des conditions", t_place_conditions), ("forçage en transition", t_forcing_bar), ("grafcet complet", t_grafcet_coverage), ("lot du 04/11", t_batch_0411), ("1.14.0 : MTC90, séries, EPROM", t_batch_1140), ("1.14.2 : historique des compilations", t_compile_history), ("1.15.0 : compilation d'une archive", t_archive_compile), ("1.15.0 : étape 0 de fin", t_step0_end), ("MTC90 : 24 sorties SIO", t_mtc90_sio24), ("1.15.1 : dossier au nom non DOS", t_dos_dirname), ("1.15.2 : forçage en branche", t_forcing_branch), ("1.15.3 : double espace", t_double_space), ("1.16.0 : adresses libres par carte, export des séparations", t_free_card), ("1.16.0 : plans de câblage BI / BO", t_io_plans), ("1.17.0 : programmes de GME", t_gme), ("1.17.1 : déclarations propres à chaque version", t_own_declarations), ("1.17.2 : recherche des étapes d'une séquence", t_search_steps), ("1.17.5 : calculs partagés et exclusions", t_perf_caches),
               ("aide", t_help), ("envoi vers V30_root", t_v30_send), ("dossier utilisateur", t_user_dir_recovery), ("compilation sans DOSBox", t_compile), ("éditeur PL/M (.P86)", t_p86),
               ("fichiers du projet", t_project_files), ("menu de l'exec", t_exec_menu), ("menus de l'exec (MTC358)", t_exec_menus_358), ("équations (recherche)", t_equations), ("opérateurs et flags", t_spaced_and_flags), ("bloc-notes", t_notes), ("R255 automatique", t_next_revision), ("grafcet : divergences", t_grafcet_divergence), ("grafcet : conditions lisibles", t_grafcet_receptivity), ("grafcet : alignement, transitions, coudes", t_grafcet_layout_rules), ("contrôles de logique", t_logic_checks), ("lot du 02/11", t_batch_0211), ("injection MTC90", t_inject), ("compilation ratée : .HEX remis", t_compile_restore), ("EPROM (barre d'état)", t_eprom), ("lot du 03/11", t_batch_0311),
               ("fichiers du dossier tests", t_user_files)]


# ---------------------------------------------------------------- test d'interface (sans écran)
def _inject_window(win, tmp):
    """Fenêtre « Injecter dans le MTC90 » : ouverte puis fermée sans ouvrir de port (si Qt a le port série)."""
    from inject_dialog import InjectDialog, serial_available
    ok, why = serial_available()
    print(f"      port série Qt : {'disponible' if ok else 'ABSENT (' + why + ')'}")
    if not ok:
        return
    d = os.path.join(tmp, "mtc90", "APPLI", "MTC998")
    os.makedirs(d, exist_ok=True)
    prog = os.path.join(d, "MTC998.MTC")
    open(prog, "wb").close()
    with open(os.path.join(d, "MTC998.HEX"), "wb") as f:
        # dans la FLASH du MTC90 (segment 6000H) : sinon refusé depuis 1.14.0
        f.write(b":0200000260009C\r\n:10000700FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF9\r\n:00000001FF\r\n")
    dlg = InjectDialog(win, prog, win.settings)
    if not dlg.check["ok"] or dlg.steps.count() != 10 or dlg.port.isOpen():
        raise AssertionError("fenêtre d'injection : contrôle du .HEX ou étapes")
    dlg.close()


def _window_1140(win, tmp):
    """1.14.0 : menus de l'automate (fenêtre ouverte puis fermée)."""
    from tools_view import OperatorMenusDialog
    texts = ["", "//\n/'POSITIONS'\nR100\t\t'Start pos'ition\nSQ1\t32/BI/00\t'capteur\n//\n",
             "//\n1T1 & SQ1\t1T2\n//\n"]
    dlg = OperatorMenusDialog(win, lambda: texts, lambda *_a: None, lambda: os.path.join(tmp, "mtc86", "P.MTC"))
    tops = [dlg.tree.topLevelItem(i).text(0) for i in range(dlg.tree.topLevelItemCount())]
    if len(tops) != 4:
        raise AssertionError(f"menus de l'automate : {tops}")
    pos = dlg.tree.topLevelItem(0).child(0)
    if pos.text(0) != "POSITIONS" or pos.child(0).text(1) != "Start pos":
        raise AssertionError("menus de l'automate : groupe POSITIONS")
    dlg.close()


def _compile_window(win):
    """Ouvre puis ferme la fenêtre Compiler (sans compiler) si l'émulateur est installé."""
    from ui_compile import compile_available
    import translations
    if win.action_compile in win.toolbar.actions():
        raise AssertionError("Compiler : le bouton ne doit plus être dans la barre d'outils")
    titles = [a.text().replace("&", "") for a in win.menuBar().actions()]
    if translations.tr("menu.compile").replace("&", "") not in titles or (
            translations.current_language() == "fr" and "Outils" not in titles):
        raise AssertionError(f"menu Outils absent : {titles}")
    if not compile_available()[0]:
        return
    # programme du réseau (simulé) : bouton masqué, pas de fenêtre
    win.compile_allowed = lambda path=None: False
    try:
        win.update_compile_action()
        if win.action_compile.isVisible():
            raise AssertionError("Compiler : bouton affiché pour un programme du réseau")
        win.open_compile_dialog()
        if win._compile_dlg is not None:
            raise AssertionError("Compiler : fenêtre ouverte pour un programme du réseau")
    finally:
        del win.compile_allowed
    # programme local hors de V30_root (dossier temporaire) : bouton affiché, fenêtre ouverte
    win.update_compile_action()
    if win.in_compile_root() or not win.action_compile.isVisible():
        raise AssertionError("Compiler : bouton masqué pour un programme local hors de V30_root")
    saved = win.check_enabled
    win.check_enabled = False
    try:
        win.open_compile_dialog()
    finally:
        win.check_enabled = saved
    dlg = win._compile_dlg
    if dlg is None or not dlg.procedures:
        raise AssertionError("fenêtre Compiler : aucune procédure proposée")
    dlg.close()


def _p86_window(win, tmp):
    """Ouvre l'éditeur .P86 sur un exemple : analyse, aperçu, infobulle, mode Édition, puis fermeture."""
    path = os.path.join(tmp, "VISTEST.P86")
    with open(path, "w", encoding="latin-1", newline="") as f:
        f.write(SAMPLE_P86.replace("\n", "\r\n"))
    w = win.open_p86(path)
    if w is None or w.model is None or not w.model.trees:
        raise AssertionError("éditeur .P86 : fichier non analysé")
    if w.screen_view.screen is None:
        raise AssertionError("éditeur .P86 : aperçu vide")
    w.tip_at(14, 2)
    w.toggle_flag("L380", True)
    w.set_edit_mode(True)
    w.editor.insertAt("/* essai */\r\n", 1, 0)
    w.analyse()
    w.editor.setModified(False)
    w.goto_definition(16, 2)
    w.close()
    if win.gem_usage_text("R999") != "":
        raise AssertionError("usage GEM : variable inconnue trouvée")


def _project_files(win, tmp):
    """Panneau des fichiers du projet et visionneuse texte."""
    with open(os.path.join(tmp, "GEN.CSD"), "w", newline="") as f:
        f.write("UDISIS\r\nMCO TEST.MTC EX\r\n")
    with open(os.path.join(tmp, "TEST.HEX"), "w", newline="") as f:
        f.write(":0300000002000BF0\r\n:00000001FF\r\n")
    win.update_project_files()
    tree = win.project_files
    names = [tree.topLevelItem(i).child(j).text(0) for i in range(tree.topLevelItemCount())
             for j in range(tree.topLevelItem(i).childCount())]
    if "GEN.CSD" not in names or "TEST.MTC" in names:      # le .MTC est dans l'arborescence, pas ici
        raise AssertionError(f"fichiers du projet : {names}")
    for n in ("GEN.CSD", "TEST.HEX"):
        w = win.open_text_file(os.path.join(tmp, n))
        if w is None or "MCO" not in w.editor.text() and n == "GEN.CSD":
            raise AssertionError("visionneuse : fichier non chargé")
        w.set_edit_mode(True)
        w.editor.setModified(False)
        w.close()


def _filter_restore(win):
    """« Lignes modifiées seulement » puis enregistrement / désactivation : aucune ligne ne doit rester masquée
    dans le volet de gauche (bug : numéros de ligne non consécutifs jusqu'au redémarrage)."""
    win.on_toggle_edit_triggered(True)
    win.toggle_original(True)
    ed = win.editors_top[2]
    ed.insertAt("/ essai filtre\n", 0, 0)
    win.refresh_diff()
    win.toggle_only_changes(True)
    win.set_baseline(list(win.program_texts()))      # comme après un enregistrement
    win.toggle_only_changes(False)
    for e in list(win.editors_top) + list(win.original_editors):
        if not e.SendScintilla(2236):                  # SCI_GETALLLINESVISIBLE
            raise AssertionError("lignes restées masquées après désactivation du filtre")
    win.toggle_original(False)
    ed.undo()


def _watch_minimap(win):
    """1.17.4 : une variable surveillée repère ses lignes dans la minimap, dans sa couleur."""
    import re
    from ui_common import WATCH_COLORS
    from PyQt6.QtGui import QColor
    win.clear_watch()
    win.toggle_watch("SQ1")
    ed = win.editors_top[2]
    lines = {i for i in range(ed.lines()) if re.search(r"(?<![A-Za-z0-9_])SQ1(?![A-Za-z0-9_])", ed.text(i))}
    marks = ed.minimap._watch_marks
    color = QColor(WATCH_COLORS[win.watch_slot["SQ1"]])
    if not lines or set(marks) != lines or any(c != color for c in marks.values()):
        raise AssertionError(f"surveillance : lignes de SQ1 dans la minimap {sorted(marks)} au lieu de {sorted(lines)}")
    if win.editors_bottom and set(win.editors_bottom[2].minimap._watch_marks) != lines:
        raise AssertionError("surveillance : minimap du volet bas")
    win.toggle_watch("YV1")                         # ligne commune : couleur de la plus récente
    both = [i for i in lines if "YV1" in ed.text(i)]
    if both and ed.minimap._watch_marks[both[0]] != QColor(WATCH_COLORS[win.watch_slot["YV1"]]):
        raise AssertionError("surveillance : couleur de la variable la plus récente")
    win.clear_watch()
    if ed.minimap._watch_marks:
        raise AssertionError("surveillance effacée : minimap non effacée")


def _original_declarations(win):
    """1.17.1 : dans le volet Original, infobulle et « aller à la déclaration » utilisent les déclarations du
    programme comparé, pas celles du programme affiché."""
    from mtc_parser import split_sections
    win.toggle_original(True)
    other = list(split_sections(SAMPLE.replace("'Capteur 1", "'Capteur compare")))
    win.set_baseline(other)
    orig = win.original_editors[2]
    if "Capteur compare" not in (win.find_variable_declaration("SQ1", orig) or "") \
            or "Capteur compare" in (win.find_variable_declaration("SQ1") or ""):
        raise AssertionError("volet Original : déclarations du programme comparé")
    if "Capteur compare" not in win.declaration_line("SQ1", orig):
        raise AssertionError("volet Original : ligne de déclaration du programme comparé")
    if not win.goto_declaration("SQ1", orig) or win.original_tabs.currentIndex() != 1:
        raise AssertionError("volet Original : aller à la déclaration dans le programme comparé")
    win.set_baseline(list(win.disk_sections or win.program_texts()))
    win.toggle_original(False)


def _save_after_edit(win):
    """Programme modifié puis sortie du mode Édition : Enregistrer reste actif ; sans modification, il est grisé."""
    win.on_toggle_edit_triggered(True)
    ed = win.editors_top[2]
    ed.insertAt("/ essai enregistrer\n", 0, 0)
    win.on_toggle_edit_triggered(False)
    try:
        if not win.action_save.isEnabled():
            raise AssertionError("Enregistrer grisé alors que le programme est modifié (mode Visualisation)")
    finally:
        win.on_toggle_edit_triggered(True)
        ed.undo()
        for e in win.editors_top:
            e.setModified(False)
        win.on_toggle_edit_triggered(False)
    if win.action_save.isEnabled():
        raise AssertionError("Enregistrer actif sans modification en mode Visualisation")


def _compile_history_window(win):
    """Fenêtre Historique des compilations : 4 colonnes, une ligne par entrée."""
    import datetime
    from compile_dialog import CompileHistoryDialog
    entries = [{"date": "2026-11-20 10:00:00", "program": "MTC415", "path": "C:/x/MTC415.MTC", "series": "86",
                "hex": "MTC415.HEX", "eprom": {"type": "27C010", "count": 2, "start": 0x80000, "end": 0x8FFFF,
                                               "used": 65536, "capacity": 262144, "pct": 25, "fits": True}},
               {"date": "2026-11-19 09:00:00", "program": "MTC499", "path": "C:/x/MTC499.MTC", "series": "90",
                "hex": "MTC499.HEX", "eprom": None}]
    dlg = CompileHistoryDialog(win, entries)
    try:
        t = dlg.table
        if t.rowCount() != 2 or t.columnCount() != 4:
            raise AssertionError("historique : tableau incorrect")
        if t.item(0, 0).text() != "20/11/2026 10:00" or t.item(0, 2).text() != "MTC86" or "27C010" not in t.item(0, 3).text():
            raise AssertionError(f"historique : ligne 1 incorrecte {[t.item(0, c).text() for c in range(4)]}")
    finally:
        dlg.close()


def _grafcet_print(win, tmp):
    """1.15.3 : bouton Imprimer… (plus de bouton PNG) ; mise en page d'impression vérifiée sur un PDF : séquence
    affichée seule, puis tous les grafcets."""
    from PyQt6.QtGui import QPdfWriter, QPageSize
    from PyQt6.QtWidgets import QPushButton
    from translations import tr
    win.show_grafcets()
    dlg = win._grafcet_dlg
    texts = [b.text() for b in dlg.findChildren(QPushButton)]
    if tr("graf.print") not in texts or "PNG" in " ".join(texts) or hasattr(dlg, "export_png"):
        raise AssertionError(f"fenêtre grafcet : boutons {texts}")
    if not dlg._scenes:
        return
    cur = dlg._current_scene_index()
    for pages in ([cur if cur is not None else 0], range(len(dlg._scenes))):
        path = os.path.join(tmp, "impression_grafcet.pdf")
        w = QPdfWriter(path)
        w.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        if not dlg._paint_pages(w, pages):
            raise AssertionError("impression grafcet : peinture impossible")
        del w
        if os.path.getsize(path) < 1000:
            raise AssertionError("impression grafcet : document vide")
    dlg.hide()


def _grafcet_lazy(win):
    """1.17.5 : la fenêtre des grafcets ne dessine que la séquence affichée ; les autres à leur ouverture, et
    toutes pour le PDF."""
    import tempfile
    win.show_grafcets()
    dlg = win._grafcet_dlg
    dlg.var_edit.setText("")
    dlg.refresh()
    n = len(dlg._scenes)
    if n == 0:
        dlg.hide()
        return
    built = [i for i, sc in enumerate(dlg._scenes) if sc]
    if built != [dlg.tabs.currentIndex()]:
        raise AssertionError(f"grafcets : séquences dessinées {built} (attendu : la seule affichée)")
    if n > 1:
        other = (dlg.tabs.currentIndex() + 1) % n
        dlg.tabs.setCurrentIndex(other)
        if not dlg._scenes[other] or dlg.tabs.widget(other).scene() is not dlg._scenes[other]:
            raise AssertionError("grafcets : séquence non dessinée à son ouverture")
    path = os.path.join(tempfile.mkdtemp(), "g.pdf")
    if dlg.write_pdf(path) != n or not all(dlg._scenes):
        raise AssertionError("grafcets : PDF incomplet")
    dlg.hide()


def _save_as(win, tmp):
    """1.17.6 : Enregistrer sous : copie écrite (même encodage), original intact, la copie devient le fichier
    ouvert (mode Édition conservé) ; refus d'un lecteur réseau ; Ctrl+Maj+S."""
    from PyQt6.QtWidgets import QFileDialog
    from PyQt6.QtGui import QKeySequence
    import ui_files
    src = win.current_file_path
    with open(src, "rb") as f:
        before = f.read()
    flags = (win.warn_rev_unchanged, win.warn_problems_on_save, win.show_save_message)
    win.warn_rev_unchanged = win.warn_problems_on_save = win.show_save_message = False
    real_dialog, real_net = QFileDialog.getSaveFileName, ui_files.is_network_path
    copy = os.path.join(tmp, "COPIE_SAVE_AS.MTC")
    try:
        if win.action_save_as.shortcut() != QKeySequence(QKeySequence.StandardKey.SaveAs) \
                or not win.action_save_as.isEnabled():
            raise AssertionError("Enregistrer sous : raccourci ou état")
        edit_mode = win.is_edit_mode
        win.editors_top[2].setReadOnly(False)
        win.editors_top[2].append("\r\n/ ajout save as")
        QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (copy, ""))
        ui_files.is_network_path = lambda p: os.path.normcase(os.path.abspath(p or "")) == os.path.normcase(copy)
        if win.save_file_as() or os.path.exists(copy):
            raise AssertionError("Enregistrer sous : lecteur réseau non refusé")
        ui_files.is_network_path = real_net
        if not win.save_file_as() or not os.path.exists(copy):
            raise AssertionError("Enregistrer sous : copie non écrite")
        with open(src, "rb") as f:
            if f.read() != before:
                raise AssertionError("Enregistrer sous : l'original a été modifié")
        with open(copy, "rb") as f:
            data = f.read().decode(win.parse_meta["encoding"])
        if "/ ajout save as" not in data or os.path.normcase(win.current_file_path) != os.path.normcase(copy):
            raise AssertionError("Enregistrer sous : contenu ou fichier ouvert")
        if win.has_unsaved_changes() or win.is_edit_mode != edit_mode:
            raise AssertionError("Enregistrer sous : état après la copie")
    finally:
        QFileDialog.getSaveFileName, ui_files.is_network_path = real_dialog, real_net
        win.warn_rev_unchanged, win.warn_problems_on_save, win.show_save_message = flags
    win.load_file(src, quiet=True)


def _load_bar(win):
    """1.17.7 : barre de chargement : visible à chaque étape (texte de l'étape), cachée à la fin ; aucune minuterie
    exécutée pendant le chargement."""
    from PyQt6.QtCore import QTimer
    seen, fired = [], []
    real = win.load_progress

    def spy(step, key=None):
        real(step, key)
        if step is not None:
            seen.append((step, not win.load_bar.isHidden(), win.load_bar.text()))
    win.load_progress = spy
    QTimer.singleShot(0, lambda: fired.append(1))
    try:
        win.load_file(win.current_file_path, quiet=True)
    finally:
        del win.load_progress
    if [st for st, _v, _t in seen] != list(range(win.LOAD_STEPS)) or not all(v and t for _s, v, t in seen):
        raise AssertionError(f"barre de chargement : étapes {seen}")
    if not win.load_bar.isHidden() or fired:
        raise AssertionError("barre de chargement : visible après, ou minuterie exécutée pendant le chargement")


def _no_early_show(win):
    """1.17.7 : fenêtre mémorisée agrandie : elle n'est plus affichée (vide, blanche) pendant sa construction ;
    elle s'ouvre agrandie au show() de main.py, dessinée avant le chargement (show_painted)."""
    import time
    import ui_main
    import main as main_mod
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import Qt
    win.settings.setValue("window/maximized", True)
    try:
        other = ui_main.MTCNotepad()
        try:
            if other.isVisible():
                raise AssertionError("fenêtre affichée pendant sa construction (écran blanc)")
            if not other.windowState() & Qt.WindowState.WindowMaximized:
                raise AssertionError("état agrandi non mémorisé")
            other.secondary = True
            other.show()
            t0 = time.monotonic()
            main_mod.show_painted(QApplication.instance(), other, timeout=2.0)
            if time.monotonic() - t0 > 2.5 or not other.isVisible():
                raise AssertionError("show_painted")
        finally:
            other.secondary = True
            other.close()
            other.deleteLater()
    finally:
        win.settings.setValue("window/maximized", False)


def _splash_fade(win):
    """1.17.7 : écran d'attente (logo du filigrane + version) et apparition en fondu de la fenêtre ; le filigrane
    (même dessin, logo_paint) est toujours dessiné au centre quand aucun programme n'est ouvert."""
    import main as main_mod
    import ui_main
    from PyQt6.QtWidgets import QApplication, QWidget
    from PyQt6.QtGui import QImage, QPainter, QColor
    from logo_paint import paint_logo, paint_splash, SPLASH_W, SPLASH_H, SPLASH_BG
    app = QApplication.instance()

    def drawn(img, bg):
        bgc = QColor(bg).rgb()
        return sum(1 for x in range(0, img.width(), 4) for y in range(0, img.height(), 4)
                   if img.pixel(x, y) != bgc)

    img = QImage(SPLASH_W, SPLASH_H, QImage.Format.Format_RGB32)
    p = QPainter(img)
    paint_splash(p, "MTC Notepad 0.0.0")
    p.end()
    if drawn(img, SPLASH_BG) < 200:
        raise AssertionError("écran d'attente vide")
    img2 = QImage(470, 300, QImage.Format.Format_RGB32)
    img2.fill(QColor("#ffffff"))
    p = QPainter(img2)
    paint_logo(p, 470, 300)
    p.end()
    if drawn(img2, "#ffffff") < 100:
        raise AssertionError("filigrane non dessiné")
    splash = main_mod.show_splash(app)
    if splash is None or not splash.isVisible():
        raise AssertionError("écran d'attente non affiché")
    w = QWidget()
    try:
        w.setWindowOpacity(0.0)
        w.show()
        main_mod.fade_in(app, w, ms=60, steps=4, splash=splash)
        if abs(w.windowOpacity() - 1.0) > 0.01:
            raise AssertionError(f"opacité finale {w.windowOpacity()}")
        app.processEvents()
        if splash.isVisible():
            raise AssertionError("écran d'attente non fermé")
    finally:
        splash.close()
        w.close()
        w.deleteLater()
    if not hasattr(ui_main, "MTCNotepad"):
        raise AssertionError("ui_main")


def _scroll_refresh(win):
    """1.17.8 : le cadre de la minimap suit les défilements sans valueChanged (occurrence suivante, touches,
    zoom) ; le volet comparé suit l'éditeur actif ; l'aperçu du grafcet suit le zoom normal."""
    from PyQt6.QtWidgets import QApplication, QWidget, QHBoxLayout
    from PyQt6.Qsci import QsciScintilla
    from ui_widgets import MiniMap
    from ui_diff import DiffMixin
    app = QApplication.instance()
    host = QWidget()
    lay = QHBoxLayout(host)
    ed, other = QsciScintilla(), QsciScintilla()
    text = "\n".join(f"L{i} SQ1" for i in range(1500))
    ed.setText(text)
    other.setText(text)
    mm = MiniMap(ed, "#FF0000")
    for w in (ed, mm, other):
        lay.addWidget(w)
    host.resize(900, 400)
    host.show()
    try:
        app.processEvents()
        mm.rebuild()
        app.processEvents()
        for line in (700, 1300, 20):
            ed.setSelection(line, 0, line, 3)                  # comme « occurrence suivante »
            ed.ensureLineVisible(line)
            for _ in range(3):
                app.processEvents()
            first = ed.SendScintilla(QsciScintilla.SCI_GETFIRSTVISIBLELINE)
            if mm._view_key is None or mm._view_key[0] != first:
                raise AssertionError(f"minimap : cadre non déplacé (ligne {line}, {mm._view_key} / {first})")
        ed.zoomIn(4)
        for _ in range(3):
            app.processEvents()
        if mm._view_key[1] != ed.SendScintilla(QsciScintilla.SCI_LINESONSCREEN):
            raise AssertionError("minimap : cadre non redimensionné au zoom")

        class Fake:
            _syncing_scroll = False
            sync_scroll_enabled = True
            original_tabs = host
            sync_scroll_to = DiffMixin.sync_scroll_to
            sync_scroll_from = DiffMixin.sync_scroll_from
        fake = Fake()
        host.activateWindow()
        ed.setFocus()
        app.processEvents()
        ed.ensureLineVisible(1000)
        app.processEvents()
        if ed.hasFocus() or ed.viewport().hasFocus():     # le focus peut être refusé sans affichage réel
            fake.sync_scroll_from(ed, other, 0x4)
            if other.verticalScrollBar().value() != ed.verticalScrollBar().value():
                raise AssertionError("comparaison : le volet comparé ne suit pas")
        other.verticalScrollBar().setValue(50)
        before = ed.verticalScrollBar().value()
        fake.sync_scroll_from(other, ed, 0x4)                  # volet sans focus : n'entraîne rien
        if ed.verticalScrollBar().value() != before:
            raise AssertionError("comparaison : aller-retour entre les volets")
    finally:
        host.close()
        host.deleteLater()


def _readings_copy(win):
    """1.16.0 : relevé SA / R, Ctrl+A puis Ctrl+C copie tout le tableau (avec titres) ; une sélection partielle,
    ses seules cellules."""
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtTest import QTest
    from PyQt6.QtCore import Qt
    from translations import tr
    win.show_readings()
    dlg = win._readings_dlg
    t = dlg.table
    if not dlg._rows:
        dlg.hide()
        return
    QApplication.clipboard().setText("")
    t.setFocus()
    t.selectAll()
    QTest.keyClick(t, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
    QApplication.processEvents()
    text = QApplication.clipboard().text()
    lines = text.split("\n")
    if not text or lines[0].split("\t")[0] != tr("read.col_value") or len(lines) != len(dlg._rows) + 1:
        raise AssertionError(f"relevé : Ctrl+A / Ctrl+C n'a pas copié le tableau ({len(lines)} lignes)")
    t.clearSelection()
    t.setCurrentCell(0, 1)
    if dlg.selection_text() != dlg._rows[0]["name"]:
        raise AssertionError(f"relevé : copie d'une cellule {dlg.selection_text()!r}")
    dlg.hide()


def _step_comment(win):
    """Grafcet, clic droit sur une étape : ajout, modification puis suppression du commentaire d'étape."""
    import mtc_grafcet as mg
    prog, decl = win.grafcet_texts()
    graphs = mg.extract_grafcets(prog, decl)
    if not graphs:
        return
    g = next(iter(graphs.values()))
    n = next(iter(g.steps))
    win.on_toggle_edit_triggered(False)
    if win.set_step_comment(g.seq, n, "essai"):
        raise AssertionError("commentaire d'étape écrit hors du mode Édition")
    win.on_toggle_edit_triggered(True)
    ed = win.editors_top[2]
    before = ed.text()
    try:
        if not win.set_step_comment(g.seq, n, "essai commentaire", None, g.steps[n].get("line")):
            raise AssertionError("commentaire d'étape non ajouté")
        s = mg.extract_grafcets(*win.grafcet_texts())[g.seq].steps[n]
        if s.get("comment") != "essai commentaire":
            raise AssertionError(f"commentaire d'étape non relu : {s.get('comment')!r}")
        win.set_step_comment(g.seq, n, "modifié", s["comment_line"])
        s = mg.extract_grafcets(*win.grafcet_texts())[g.seq].steps[n]
        if s.get("comment") != "modifié":
            raise AssertionError("commentaire d'étape non modifié")
        win.set_step_comment(g.seq, n, "", s["comment_line"])
        if ed.text() != before:
            raise AssertionError("commentaire d'étape : programme différent après suppression")
    finally:
        ed.setText(before)
        for e in win.editors_top:
            e.setModified(False)
        win.on_toggle_edit_triggered(False)


def _compare_hint(win):
    """Bouton Comparer : bulle « Glisser ici un projet pour comparer » affichée puis masquée en le refermant."""
    from PyQt6.QtWidgets import QApplication
    import translations
    if win.action_toggle_original.text() != translations.tr("act.original"):
        raise AssertionError("bouton Comparer : libellé")
    win.toggle_original(True)
    QApplication.processEvents()
    win.show_compare_hint()
    try:
        lbl = getattr(win, "_compare_hint", None)
        if lbl is None or lbl.isHidden() or lbl.text() != translations.tr("diff.drop_hint"):
            raise AssertionError("bulle « Glisser ici un projet pour comparer » non affichée")
        left = getattr(win, "_open_hint", None)
        if left is None or left.isHidden() or left.text() != translations.tr("diff.drop_hint_open"):
            raise AssertionError("bulle « Glisser ici un projet pour ouvrir » non affichée")
        if left.geometry().center().x() >= lbl.geometry().center().x():
            raise AssertionError("bulles : « ouvrir » doit être à gauche de « comparer »")
    finally:
        win.toggle_original(False)
    if not win._compare_hint.isHidden() or not win._open_hint.isHidden():
        raise AssertionError("bulles de comparaison restées affichées")
    # deuxième ouverture de la comparaison dans la même session : pas de bulle
    win._compare_hint_shown = True
    win.toggle_original(True)
    QApplication.processEvents()
    try:
        if not win._compare_hint.isHidden() or not win._open_hint.isHidden():
            raise AssertionError("bulles réaffichées à la deuxième ouverture de la comparaison")
    finally:
        win.toggle_original(False)


def _drop_hint(win, tmp):
    """Bulle du glisser-déposer : rien hors comparaison ; « Comparer » sur le volet de droite, « Ouvrir » à gauche."""
    from PyQt6.QtCore import QUrl
    from PyQt6.QtWidgets import QApplication
    import translations
    path = os.path.join(tmp, "DROP.MTC")
    with open(path, "w", encoding="cp1252") as f:
        f.write("//\n//\n//\n")
    urls = [QUrl.fromLocalFile(path)]
    win.toggle_original(False)
    if win.drop_hint_text(urls, win.mapToGlobal(win.rect().center())):
        raise AssertionError("bulle de dépôt affichée hors du mode comparaison")
    win.toggle_original(True)
    QApplication.processEvents()
    try:
        right = win.original_tabs.mapToGlobal(win.original_tabs.rect().center())
        left = win.tabs.mapToGlobal(win.tabs.rect().center())
        if not win.original_tabs.isVisibleTo(win):
            raise AssertionError("bulle de dépôt : volet Original non affiché après toggle_original(True)")
        got = (win.drop_hint_text(urls, right), win.drop_hint_text(urls, left))
        want = (translations.tr("drop.compare"), translations.tr("drop.open"))
        if got != want:
            raise AssertionError(f"bulle de dépôt : {got} au lieu de {want}")
        win.show_drop_hint(urls, right)
        if win._drop_hint.isHidden() or win._drop_hint.text() != want[0]:
            raise AssertionError("bulle de dépôt non affichée")
        win.hide_drop_hint()
        if not win._drop_hint.isHidden():
            raise AssertionError("bulle de dépôt restée affichée")
    finally:
        win.toggle_original(False)


def _exec_screens(win):
    """Écrans de l'exec : fenêtre séparée (bouton Exec)."""
    w = win.open_exec_screens()
    if w is None:
        raise AssertionError("écrans de l'exec non ouverts")
    # clavier : entrer dans Registres/SA, remonter, chercher une variable, touche invalide
    for key in ("EX", "DOWN", "UP", "EX", "MENU", "MENU", "R", "1", "CORR", "ENVOI", "F1", "Q", "RIGHT", "LEFT"):
        w.press(key)
    if w.menu_key != "main" and w.menu_key not in ("regs", "group"):
        raise AssertionError(f"clavier de l'exec : menu inattendu {w.menu_key}")
    # clavier dessiné : le rond gris (seule zone tactile) renvoie sa touche, le libellé sérigraphié non
    from PyQt6.QtCore import QPointF
    import exec_menu as _xm
    kb = w.keyboard
    kb.resize(900, 360)
    s, ox, oy = kb._frame()
    for key, _t, cx, cy, frame, _m in _xm.KEYBOARD:
        got = kb.key_at(QPointF(ox + cx * s, oy + cy * s))
        if got != (None if key.startswith("BLANK") else key):
            raise AssertionError(f"clavier de l'exec : rond de {key!r} -> {got!r}")
        if frame and kb.key_at(QPointF(ox + (frame[0] + 4) * s, oy + cy * s)) is not None:
            raise AssertionError(f"clavier de l'exec : le libellé de {key!r} ne doit pas être tactile")
    kb.grab()                                          # dessin sans erreur
    w.close()


def _occurrences(win):
    import re
    # 1.17.3 : le champ n'accepte que des majuscules ; la recherche (casse ignorée) trouve aussi les minuscules
    win.search_input.setText("sequence de")
    if win.search_input.text() != "SEQUENCE DE":
        raise AssertionError(f"recherche : champ en majuscules {win.search_input.text()!r}")
    win.perform_occurrence_search()
    if win.results_list.topLevelItemCount() == 0:
        raise AssertionError("recherche en majuscules : « Sequence de test » non trouvé")
    win.search_input.setText("SQ1")
    win.perform_occurrence_search()
    # 1.17.2 : historique déroulant des recherches de la session, la plus récente en haut, sans doublon
    win.search_input.setText("1T")
    win.perform_occurrence_search()
    win.search_input.setText("SQ1")
    win.perform_occurrence_search()
    box = win.search_box
    if [box.itemText(i) for i in range(box.count())][:2] != ["SQ1", "1T"] or box.count() > 20:
        raise AssertionError("recherche d'occurrences : historique des recherches")
    # séquence : 1T, puis les lignes de 1T0, puis celles de 1T1 (programme)
    win.search_input.setText("1T")
    win.perform_occurrence_search()
    tree = win.results_list
    prog = [tree.topLevelItem(i) for i in range(tree.topLevelItemCount())][-1]
    from PyQt6.QtCore import Qt as _Qt
    steps = []
    for j in range(prog.childCount()):
        it = prog.child(j)
        d = it.data(0, _Qt.ItemDataRole.UserRole)
        if not it.text(1) or not d:
            continue                                   # ligne d'équation sans la valeur cherchée
        token = win.editors_top[d[0]].text(d[1])[d[2]:d[2] + d[3]]
        m = re.fullmatch(r"1T(\d*)", token, re.I)
        steps.append(int(m.group(1)) if m and m.group(1) else -1)
    if not steps or steps != sorted(steps) or 0 not in steps or 1 not in steps:
        raise AssertionError(f"recherche 1T : étapes classées attendues {steps}")
    # un titre par étape au-dessus de ses lignes (« 1T0 (n) », « 1T1 (n) »), imprimé aussi
    from ui_check import STEP_ROLE
    heads = [prog.child(j).text(0) for j in range(prog.childCount()) if prog.child(j).data(0, STEP_ROLE)]
    if [h.split(" ")[0] for h in heads] != ["1T0", "1T1"] or not all(re.fullmatch(r"1T\d \(\d+\)", h) for h in heads):
        raise AssertionError(f"recherche 1T : titres des étapes {heads}")
    win.search_input.setText("SQ1")
    win.perform_occurrence_search()
    tree = win.results_list
    if tree.topLevelItemCount() < 1 or tree.topLevelItem(0).childCount() < 1:
        raise AssertionError("recherche d'occurrences : résultats non rangés par onglet")
    if not tree.topLevelItem(0).isFirstColumnSpanned() or not set(tree.topLevelItem(0).child(0).text(1).split()) <= {"D", "L", "E", "C"}:
        raise AssertionError("recherche d'occurrences : onglet sur toute la largeur et usage en lettre (D/L/E/C)")
    from PyQt6.QtCore import Qt as _Qt
    for i in range(tree.topLevelItemCount()):
        g = tree.topLevelItem(i)
        for j in range(g.childCount()):
            it = g.child(j)
            d = it.data(0, _Qt.ItemDataRole.UserRole)
            if it.flags() != _Qt.ItemFlag.NoItemFlags and (not d or d[3] <= 0):
                raise AssertionError(f"recherche d'occurrences : la ligne {it.text(0)} ne mène pas à la valeur cherchée")
    tree.viewport().grab()                       # dessin : valeur cherchée en gras (délégué), sans planter
    if any(tree.topLevelItem(i).child(j).font(2).bold() for i in range(tree.topLevelItemCount())
           for j in range(tree.topLevelItem(i).childCount())):
        raise AssertionError("recherche d'occurrences : seule la valeur cherchée doit être en gras, pas la ligne")
    if "SQ1" not in win.variable_tip_html("SQ1"):
        raise AssertionError("recherche d'occurrences : infobulle de déclaration")
    win.results_word_tip(tree.visualItemRect(tree.topLevelItem(0).child(0)).center())     # ne doit pas planter
    win.show_occurrences_dock()
    if not win.occurrences_dock.isFloating():
        raise AssertionError("recherche d'occurrences : fenêtre flottante par défaut")
    win.jump_to_occurrence(tree.topLevelItem(0).child(0))


def gui_smoke():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication, QDialog, QFileDialog, QMessageBox
    tmp = tempfile.mkdtemp(prefix="mtc_selftest_")

    # aucune boîte de dialogue bloquante, et les réglages réels de l'utilisateur ne sont pas touchés
    for cls, names in ((QMessageBox, ("information", "warning", "critical", "question")),):
        for nm in names:
            setattr(cls, nm, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Ok))
    QMessageBox.exec = lambda self: 0
    QDialog.exec = lambda self: 0
    for nm in ("getOpenFileName", "getSaveFileName"):
        setattr(QFileDialog, nm, staticmethod(lambda *a, **k: ("", "")))
    QFileDialog.getExistingDirectory = staticmethod(lambda *a, **k: "")

    app = QApplication.instance() or QApplication(sys.argv[:1])
    import version
    # fonctions d'origine retenues AVANT de remplacer celles du module version : sinon les modules parcourus après
    # lui ne sont plus reconnus et les vrais réglages de l'utilisateur (fichiers récents…) sont modifiés
    real_app_dir, real_user_dir = version.app_dir, version.user_dir
    for mod in list(sys.modules.values()):
        if getattr(mod, "app_dir", None) is real_app_dir:
            mod.app_dir = lambda: tmp
        if getattr(mod, "user_dir", None) is real_user_dir:
            mod.user_dir = lambda: tmp
    from translations import set_language
    set_language("fr")
    import ui_main
    import ui_files
    for ev in ("closeEvent", "dragEnterEvent", "dropEvent"):
        if getattr(ui_main.MTCNotepad, ev) is not getattr(ui_files.FileMixin, ev):
            raise AssertionError(f"{ev} : la méthode de QMainWindow masque celle de FileMixin (ordre des classes de base)")
    import ui_common
    ini = ui_common.get_settings().fileName()
    if os.path.normcase(os.path.normpath(os.path.dirname(ini))) != os.path.normcase(os.path.normpath(tmp)):
        raise AssertionError(f"auto-test : les réglages réels de l'utilisateur seraient modifiés ({ini})")
    win = ui_main.MTCNotepad()
    sample = os.path.join(tmp, "TEST.MTC")
    with open(sample, "w", encoding="latin-1", newline="") as f:
        f.write(SAMPLE)
    win.load_file(sample)
    app.processEvents()
    # plan glissé en onglet derrière l'espace de travail : le bouton Plan le remet dessous
    win.show()
    app.processEvents()
    win.tabifyDockWidget(win.workspace_dock, win.outline_dock)
    app.processEvents()
    if win.tabifiedDockWidgets(win.outline_dock):          # (sinon la plateforme ne gère pas les onglets : rien à tester)
        win.toggle_outline(True)
        app.processEvents()
        if win.tabifiedDockWidgets(win.outline_dock) or win.outline_dock.isFloating():
            raise AssertionError("plan du programme : pas remis sous l'espace de travail "
                                 f"(onglets {len(win.tabifiedDockWidgets(win.outline_dock))}, "
                                 f"détaché {win.outline_dock.isFloating()}, "
                                 f"espace de travail caché {win.workspace_dock.isHidden()})")
    win.hide()
    steps = [
        ("contrôle", win.run_check),
        ("plan", win.refresh_outline),
        ("mnémoniques", win.show_mnemonics),
        ("relevé", win.show_readings),
        ("grafcets", win.show_grafcets),
        ("aide", win.show_help),
        ("rechercher/remplacer", win.show_replace),
        ("paramètres", lambda: _check_settings(win)),
        ("filigrane et barre d'outils", lambda: (win.update_watermark(), win.apply_toolbar_style())),
        ("fenêtre Ouvrir (numéro)", lambda: __import__("open_dialog").OpenDialog("", win).close()),
        ("notification", lambda: __import__("toast").notify(win, "test")),
        ("filtre puis enregistrement", lambda: _filter_restore(win)),
        ("1.17.1 : déclarations du volet Original", lambda: _original_declarations(win)),
        ("1.17.4 : surveillance dans la minimap", lambda: _watch_minimap(win)),
        ("glisser-déposer : bulle Ouvrir / Comparer", lambda: _drop_hint(win, tmp)),
        ("bouton Comparer : bulle d'invitation", lambda: _compare_hint(win)),
        ("grafcet : commentaire d'étape", lambda: _step_comment(win)),
        ("grafcet : bouton Imprimer", lambda: _grafcet_print(win, tmp)),
        ("1.17.5 : grafcets dessinés à la demande", lambda: _grafcet_lazy(win)),
        ("1.17.6 : enregistrer sous", lambda: _save_as(win, tmp)),
        ("1.17.7 : barre de chargement", lambda: _load_bar(win)),
        ("1.17.7 : pas de fenêtre blanche à l'ouverture", lambda: _no_early_show(win)),
        ("1.17.7 : écran d'attente et fondu", lambda: _splash_fade(win)),
        ("1.17.8 : actualisation après défilement", lambda: _scroll_refresh(win)),
        ("relevé SA / R : Ctrl+C", lambda: _readings_copy(win)),
        ("Enregistrer actif après sortie du mode Édition", lambda: _save_after_edit(win)),
        ("historique des compilations (fenêtre)", lambda: _compile_history_window(win)),
        ("alignement et filtre", lambda: (win.apply_alignment(), win.apply_filter(), win.update_change_counter())),
        ("navigation modifications / signets", lambda: (win.goto_change(1, original=True), win.toggle_bookmark(),
                                                         win.update_bookmark_buttons(), win.goto_revision_line(),
                                                         win.update_report_button(), win.clear_bookmarks())),
        ("rapport de modifications", lambda: __import__("change_report_dialog").ChangeReportDialog(
            win, list(win.program_texts()), "test").close()),

        ("compilation (fenêtre)", lambda: _compile_window(win)),
        ("injection MTC90 (fenêtre)", lambda: _inject_window(win, tmp)),
        ("1.14.0 : menus de l'automate (fenêtre)", lambda: _window_1140(win, tmp)),
        ("éditeur PL/M (.P86)", lambda: _p86_window(win, tmp)),
        ("fichiers du projet", lambda: _project_files(win, tmp)),
        ("occurrences par onglet", lambda: _occurrences(win)),
        ("écrans de l'exec", lambda: _exec_screens(win)),
    ]
    for name, func in steps:
        try:
            func()
            app.processEvents()
        except Exception:
            raise AssertionError(f"étape « {name} » :\n{traceback.format_exc()}")
    # remplacement dans l'éditeur
    dlg = win._replace_dlg
    win.on_toggle_edit_triggered(True)            # vrai passage en mode Édition (éditeurs en écriture)
    dlg.scope.setCurrentIndex(1)                 # tous les onglets (SQ1 n'est pas dans l'onglet courant)
    dlg.find_edit.setText("SQ1")
    dlg.repl_edit.setText("SQ9")
    dlg.replace_everything()
    if "SQ9" not in "".join(ed.text() for ed in win.editors_top):
        raise AssertionError("Rechercher/Remplacer : aucun remplacement effectué (éditeurs en lecture seule : %s)"
                             % win.editors_top[1].isReadOnly())
    # table des mnémoniques : DT/LT sur une ligne, séparations, modification d'une déclaration
    import tools_view
    texts = ["//\n", "/ ***** DECLARATIONS *****\n/' FLAGS\nL105\t'flag\nDT8/LT8\t'tempo\n", "//\nL105\tDT8\nLT8\tYV1\n"]
    import mtc_tools as _mt
    ents = tools_view.mnemonic_entries(texts, _mt.variable_table(texts), _mt.Usage(texts).counts(), True)
    names = [e.get("name") or e.get("title") for e in ents]
    if names != ["FLAGS", "L105", "DT8/LT8"] or ents[2]["counts"] != (1, 1):
        raise AssertionError(f"mnémoniques : {names} {[e.get('counts') for e in ents]}")
    # 1.16.0 : séparations affichées, adresses libres comprises, placées dans leur carte
    t3 = ["//\n", "/ ENTREES\nSQ1\t32/BI/05\t'a'\nSQ2\t32/BI/08\t'b'\n/ SORTIES\nYV1\t128/BO/02\t'c'\n", "SQ1\tYV1\n"]
    seq = [e["title"] if e["kind"] == "sep" else e["addr"] + ("*" if e["free"] else "")
           for e in tools_view.mnemonic_entries(t3, _mt.variable_table(t3, True, True, "86"), {}, True)]
    if seq[:8] != ["ENTREES", "32/BI/00*", "32/BI/01*", "32/BI/02*", "32/BI/03*", "32/BI/04*", "32/BI/05", "32/BI/06*"] \
            or seq[seq.index("SORTIES") - 1] != "32/BI/31*" or seq[seq.index("SORTIES") + 3] != "128/BO/02" \
            or len(seq) != 2 + 32 + 32:
        raise AssertionError(f"mnémoniques : adresses libres avec séparations {seq}")
    import grafcet_view as _gv
    if _gv.best_page_layout(2000, 300, 210, 297)[0] is not True or _gv.best_page_layout(300, 2000, 210, 297)[0]:
        raise AssertionError("impression des grafcets : orientation de la page")
    tip = _gv.recept_tip("t", "SQ1&\\SQ2#L5", lambda n: {"SQ1": "34/BI/00\t'capteur"}.get(n.upper(), ""))
    if "SQ1&nbsp;&amp;&nbsp;\\SQ2" not in tip or "capteur" not in tip:
        raise AssertionError(f"bulle d'une condition : {tip}")
    # déclarations en colonnes alignées (adresse, commentaire, Num), sans retour à la ligne
    if _gv.decl_fields("34/BI/08\t'CONTROLE BASCULEUR\t\tNum 208") != ("34/BI/08", "CONTROLE BASCULEUR", "Num 208") \
            or _gv.decl_fields("CYCLE PRINCIPAL") != ("", "CYCLE PRINCIPAL", "") or "<table" not in tip:
        raise AssertionError("bulle d'une condition : déclarations en colonnes")
    t2 = ["//\n", "DT8/LT8\t'tempo\nR450/LR450\t'reg\nR10\t'r\nDT1/LT1\t16/TM/00\t'tm\n", "//\nSQ1\tYV1\n"]
    types = {e["name"]: e["type"] for e in tools_view.mnemonic_entries(t2, _mt.variable_table(t2), {}, False)}
    if types != {"DT8/LT8": "DT/LT", "LR450/R450": "LR/R", "R10": "R", "DT1/LT1": "TM"} \
            or tools_view.type_label("DT/LT") != "DT/LT" or tools_view.ADDR_TYPES != ("BI", "BO", "TM", "GIO"):
        raise AssertionError(f"mnémoniques : types DT/LT, R/LR, R et TM séparés {types}")
    yv_line = next(i for i in range(win.editors_top[1].lines()) if win.editors_top[1].text(i).startswith("YV1"))
    if not win.edit_declaration_field(1, yv_line, "comment", "Vanne 1", "Vanne un") \
            or "Vanne un" not in win.editors_top[1].text(yv_line):
        raise AssertionError("mnémoniques : modification du commentaire dans la table")
    # repère DECLARATIONS supprimé puis remis : onglets redécoupés sans enregistrer
    h, d = win.editors_top[0].text(), win.editors_top[1].text()
    win.editors_top[0].setText(h + d.replace("/ ***** DECLARATIONS *****", "/ ancien repere", 1))
    win.editors_top[1].setText("")
    win.resplit_decl_tabs()
    win.editors_top[0].setText(h + d)
    if not win.resplit_decl_tabs() or not win.editors_top[1].text().startswith("/ ***** DECLARATIONS"):
        raise AssertionError("redécoupage Historique / Déclarations sans enregistrer")
    if win.editors_top[0].text() != h:
        raise AssertionError("redécoupage : historique modifié")
    # PDF du programme et dossier machine
    import printing
    from PyQt6.QtGui import QPageSize, QPdfWriter
    pdf = os.path.join(tmp, "programme.pdf")
    writer = QPdfWriter(pdf)
    writer.setResolution(150)
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    pages = printing.paint_program(writer, printing.program_sections(win), printing.title_info(win), win.font_family)
    del writer
    if pages < 1 or not os.path.getsize(pdf):
        raise AssertionError("PDF du programme vide")
    win.close_file()
    win.save_window_state()
    for name in ("_grafcet_dlg", "_mnemonics_dlg", "_readings_dlg", "_help_dlg", "_replace_dlg"):
        d = getattr(win, name, None)
        if d is not None:
            d.close()
    win.close()


def main():
    no_gui = "--no-gui" in sys.argv
    for name, func in LOGIC_TESTS:
        check(name, func)
    logic_fail = [(n, e) for n, e in results if e]
    for n, e in results:
        print(f"  [{'OK' if not e else 'ÉCHEC'}] {n}")
        if e:
            print("      " + e.strip().replace("\n", "\n      "))
    gui_fail = None
    if not no_gui:
        try:
            import PyQt6  # noqa: F401
        except ImportError:
            print("  [IGNORÉ] interface : PyQt6 absent")
        else:
            try:
                gui_smoke()
                print("  [OK] interface (démarrage, ouverture, fenêtres, remplacement, PDF, fermeture)")
            except Exception:
                gui_fail = traceback.format_exc()
                print("  [ÉCHEC] interface")
                print("      " + gui_fail.strip().replace("\n", "\n      "))
    if logic_fail:
        print("\nAUTO-TEST : ÉCHEC (tests logiques)")
        return 1
    if gui_fail:
        print("\nAUTO-TEST : AVERTISSEMENT (test d'interface)")
        return 2
    print("\nAUTO-TEST : OK")
    return 0


if __name__ == "__main__":
    code = main()
    faulthandler.cancel_dump_traceback_later()
    sys.exit(code)
