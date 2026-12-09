"""
mtc_compile.py - Préparation et exécution d'une compilation MTC (sans Qt).

Pour un fichier .MTC, propose les « procédures » possibles :
  * les scripts présents dans le dossier du programme (GENxxx.CSD sous UDI,
    xxx.BAT sous DOS) : c'est exactement ce que l'on lançait dans DOSBox ;
  * une compilation standard selon la série (compilateur + convertisseur HEX) ;
  * des commandes personnalisées.

Chaque procédure est une liste de lignes de commande et un environnement
(« udi » ou « dos »), affichée et modifiable avant le lancement.
"""
from __future__ import annotations

import glob
import os
import re
import shutil
import time
from dataclasses import dataclass, field

from mtc_toolchain import Toolchain, ToolchainError, UDI_WORK_FILES

# ----------------------------------------------------------------------
# Séries d'automates
# ----------------------------------------------------------------------
SERIES = {
    "80": {
        "label": "MTC série 80",
        "folder": "MTC80",
        "attach": "ATTACH80.CSD",
        "compiler": "MCO80",
        "converter": "OH80",
        "table_note": "MCO80 <programme>.MTC <exec>  (l'exec doit avoir sa table <exec>.TAB)",
    },
    "86": {
        "label": "MTC série 86",
        "folder": "MTC86",
        "attach": "ATTACH86.CSD",
        "compiler": "MCO86",
        "converter": "OH86",
        "table_note": "MCO86 <programme>.MTC <table>",
    },
    "90": {
        "label": "MTC série 90",
        "folder": "MTC90",
        "attach": "ATTACH86.CSD",
        "compiler": "MCO",
        "converter": "OH86",
        "table_note": "MCO <programme>.MTC <table>  (MCO.EXE et OH86.EXE dans le dossier du programme)",
    },
}
SERIES_ORDER = ("80", "86", "90")

ENV_UDI = "udi"
ENV_DOS = "dos"

# Lignes de journal signalant une erreur
RE_ERROR_LINE = re.compile(
    r"(\*\*\*\s*ERROR|\bERROR\s+\d+\s*:|^Error\s|^Fatal error|Internal compiler error|"
    r"\*\*\*\s*Erreur|Commande ou nom de fichier incorrect|RTCS/UDI Error|"
    r"Délai d'exécution dépassé)", re.IGNORECASE | re.MULTILINE)
# « mco: 1 error, 2 warnings » / « End of compilation, 6 error(s) found »
RE_ERROR_COUNT = re.compile(r"(\d+)\s+error(?:\(s\)|s)?\b", re.IGNORECASE)
# MCO.EXE : « Error mtc459.mtc 2354: parse error near ... »
RE_MCO_LINE = re.compile(r"^(Error|Warning|Fatal error|Internal compiler error)\s+(\S+)\s+(\d+):\s*(.*)$",
                         re.IGNORECASE)
# MCO80/MCO86 : ligne source puis « *** ERROR n : message »
RE_MCO86_ERR = re.compile(r"^\*\*\*\s*ERROR\s+\d+\s*:\s*(.*)$", re.IGNORECASE)


@dataclass
class Procedure:
    key: str                 # identifiant (script:GEN377.CSD, standard, custom)
    label: str               # texte affiché
    env: str                 # ENV_UDI ou ENV_DOS
    lines: list = field(default_factory=list)
    note: str = ""


@dataclass
class Diagnostic:
    severity: str            # "error" | "warning"
    message: str
    line: int | None = None  # ligne du fichier source (1 = première), si connue
    source_text: str = ""    # texte de la ligne fautive (MCO80/86), si connu


@dataclass
class CompileResult:
    returncode: int
    log: str
    outputs: list            # fichiers .HEX créés ou mis à jour
    diagnostics: list
    duration: float
    cancelled: bool = False
    restored: list = None     # .HEX remis tels qu'avant la compilation (échec)

    @property
    def errors(self):
        return [d for d in self.diagnostics if d.severity == "error"]

    @property
    def success(self):
        return bool(self.outputs) and not self.errors and not self.cancelled


# ----------------------------------------------------------------------
# Repérage de V30_root et de la série
# ----------------------------------------------------------------------
def is_v30_root(folder):
    """Un dossier V30_root contient UDI.EXE (RTCS/UDI) à sa racine."""
    if not folder or not os.path.isdir(folder):
        return False
    try:
        return any(n.upper() == "UDI.EXE" for n in os.listdir(folder))
    except OSError:
        return False


def find_v30_root(start_path, fallbacks=()):
    """Remonte depuis le fichier jusqu'à un dossier contenant UDI.EXE."""
    if start_path:
        d = os.path.dirname(os.path.abspath(start_path)) if os.path.isfile(start_path) \
            else os.path.abspath(start_path)
        while True:
            if is_v30_root(d):
                return d
            parent = os.path.dirname(d)
            if parent == d:
                break
            d = parent
    for f in fallbacks:
        if f and is_v30_root(f):
            return os.path.abspath(f)
    return None


def detect_series(mtc_path, v30_root):
    """Série déduite du chemin (…\\V30_root\\mtc86\\appli\\…)."""
    try:
        rel = os.path.relpath(os.path.abspath(mtc_path), v30_root)
    except ValueError:
        rel = mtc_path
    for part in re.split(r"[\\/]", rel.upper()):
        for key, s in SERIES.items():
            if part == s["folder"]:
                return key
    return None


def _ci_path(base, *parts):
    """Chemin insensible à la casse (utile hors Windows)."""
    cur = base
    for p in parts:
        nxt = os.path.join(cur, p)
        if not os.path.exists(nxt) and os.path.isdir(cur):
            for n in os.listdir(cur):
                if n.upper() == p.upper():
                    nxt = os.path.join(cur, n)
                    break
        cur = nxt
    return cur


# ----------------------------------------------------------------------
# Construction des procédures
# ----------------------------------------------------------------------
def attach_lines(v30_root, series):
    """Lignes PREFIX/ATTACH du fichier ATTACHxx.CSD de V30_root, avec un
    dossier d'outils (prefix) qui existe réellement."""
    s = SERIES[series]
    path = _ci_path(v30_root, s["attach"])
    lines = []
    if os.path.isfile(path):
        with open(path, "rb") as f:
            for raw in f.read().decode("cp437", "replace").splitlines():
                line = raw.replace("\x1a", "").strip()     # Ctrl-Z = fin de fichier DOS
                if not line or line.upper().startswith("CD"):
                    continue
                lines.append(line)
    else:
        lines = [f"attach :exc:=c:/v30_root/{s['folder'].lower()}/exc/",
                 f"attach :sys:=c:/v30_root/{s['folder'].lower()}/sys/"]
    # prefix : dossier où UDI cherche les programmes (MCO80, OH86...)
    candidates = [f"{s['folder']}/UTIL", "UTIL"]
    prefix = None
    for c in candidates:
        if os.path.isdir(_ci_path(v30_root, *c.split("/"))):
            prefix = "prefix=c:/v30_root/" + c.lower() + "/"
            break
    out = []
    for line in lines:
        if line.lower().startswith("prefix"):
            m = re.match(r"prefix\s*=\s*\w:/v30_root/(.+?)/?$", line, re.I)
            ok = m and os.path.isdir(_ci_path(v30_root, *m.group(1).split("/")))
            out.append(line if ok else (prefix or line))
        else:
            out.append(line)
    if not any(l.lower().startswith("prefix") for l in out) and prefix:
        out.insert(0, prefix)
    return out


def list_scripts(folder):
    """Scripts de compilation présents dans le dossier du programme :
    [(nom, environnement)], les GEN*.* d'abord."""
    out = []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for name in names:
        up = name.upper()
        if not os.path.isfile(os.path.join(folder, name)) or up.startswith(SUBMIT_PREFIX):
            continue
        if up.endswith(".CSD"):
            out.append((name, ENV_UDI))
        elif up.endswith(".BAT"):
            out.append((name, ENV_DOS))
    out.sort(key=lambda t: (not t[0].upper().startswith("GEN"), t[1] != ENV_UDI, t[0].upper()))
    return out


SUBMIT_PREFIX = "MTCNPTMP"


def _tables_in(folder, series):
    """Tables d'exec (.TAB) utilisables par le compilateur."""
    res = []
    if folder and os.path.isdir(folder):
        for n in sorted(os.listdir(folder)):
            if n.upper().endswith(".TAB"):
                res.append(n[:-4])
    return res


def table_candidates(mtc_path, v30_root, series):
    """(nom à passer au compilateur, description) : dossier du programme puis EXC."""
    folder = os.path.dirname(os.path.abspath(mtc_path))
    out = []
    for t in _tables_in(folder, series):
        out.append((t, f"{t}  (dossier du programme)"))
    exc = _ci_path(v30_root, SERIES[series]["folder"], "EXC")
    for t in _tables_in(exc, series):
        out.append((f":EXC:{t}", f"{t}  ({SERIES[series]['folder']}\\EXC)"))
    return out


def standard_procedure(mtc_path, v30_root, series, table=None, sco=None):
    s = SERIES[series]
    folder = os.path.dirname(os.path.abspath(mtc_path))
    name = os.path.splitext(os.path.basename(mtc_path))[0]
    src = os.path.basename(mtc_path)
    has_local_mco = os.path.isfile(_ci_path(folder, "MCO.EXE"))
    note = s["table_note"]
    if table is None:
        cands = table_candidates(mtc_path, v30_root, series)
        table = cands[0][0] if cands else "<table>"
    if series == "90" or (series == "86" and has_local_mco):
        # Compilateur DOS MCO.EXE (série 90 et génération récente de la 86)
        tab = table.replace(":EXC:", "..\\..\\EXC\\")
        lines = [f"MCO {src} {tab}", f"OH86 {name}.OBJ"]
        return Procedure("standard", "Compilation standard (MCO.EXE + OH86, DOS)", ENV_DOS, lines, note)
    comp = s["compiler"]
    extra = f" SCO({sco})" if sco else ""
    lines = [f"{comp} {src} {table}{extra}", f"{s['converter']} {name}.OBJ"]
    return Procedure("standard", f"Compilation standard ({comp} + {s['converter']}, UDI)",
                     ENV_UDI, lines, note)


def script_procedure(folder, script_name, env):
    path = os.path.join(folder, script_name)
    with open(path, "rb") as f:
        content = f.read().decode("cp437", "replace").replace("\x1a", "")
    base = os.path.splitext(script_name)[0]
    if env == ENV_UDI:
        lines = [f"SUBMIT {base}"]
        label = f"Script {script_name} (UDI)"
    else:
        lines = [script_name]
        label = f"Script {script_name} (DOS)"
    return Procedure(f"script:{script_name.upper()}", label, env, lines,
                     note=content.strip())


_DOS_CHARS = re.compile(r"^[A-Z0-9_$~!#%&'()@^`{}\-]+$")


def is_dos_name(filename):
    """Nom utilisable tel quel par les outils DOS : 8 caractères au plus, une seule extension de 3 caractères au plus.
    « MTC515_020926.000.MTC » (archive) ne l'est pas."""
    n = filename.upper()
    base, dot, ext = n.partition(".")
    if not base or len(base) > 8 or "." in ext or len(ext) > 3:
        return False
    return bool(_DOS_CHARS.match(base)) and (not ext or bool(_DOS_CHARS.match(ext)))


def script_program(proc):
    """Programme compilé par un script du dossier (« MTC515 »), d'après son contenu ; None si introuvable."""
    if not proc.key.startswith("script:"):
        return None
    text = (proc.note or "").upper()
    m = re.search(r"(?<![A-Z0-9_$~\\:.])([A-Z0-9_$~\-]{1,8})\.MTC\b", text)
    if not m:
        m = re.search(r"\bMCO(?:80|86)?(?:\.EXE)?\s+([A-Z0-9_$~\-]{1,8})\b", text)
    return m.group(1) if m else None


def script_compiles_other(proc, mtc_path):
    """Nom du programme compilé par le script quand ce n'est pas le programme ouvert (archive
    « MTC515_020926.000.MTC » ouverte, script qui compile MTC515.MTC) ; None sinon."""
    prog = script_program(proc)
    stem = os.path.splitext(os.path.basename(mtc_path))[0].upper()
    return prog if prog and prog != stem else None


def default_procedure_key(procs, mtc_path):
    """« standard » quand tous les scripts du dossier compilent un autre programme que celui ouvert, sinon None
    (choix habituel : script du dossier ou dernier choix mémorisé)."""
    scripts = [p for p in procs if p.key.startswith("script:")]
    if scripts and all(script_compiles_other(p, mtc_path) for p in scripts):
        return "standard"
    return None


def procedures_for(mtc_path, v30_root, series):
    folder = os.path.dirname(os.path.abspath(mtc_path))
    procs = []
    for name, env in list_scripts(folder):
        try:
            procs.append(script_procedure(folder, name, env))
        except OSError:
            pass
    procs.append(standard_procedure(mtc_path, v30_root, series))
    procs.append(Procedure("custom", "Commandes personnalisées", ENV_UDI, [], ""))
    return procs


# ----------------------------------------------------------------------
# Analyse du journal
# ----------------------------------------------------------------------
def parse_diagnostics(log, mtc_path=None):
    diags = []
    lines = log.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    src_name = re.split(r"[\\/]", mtc_path)[-1].upper() if mtc_path else None
    for i, line in enumerate(lines):
        s = line.strip()
        m = RE_MCO_LINE.match(s)
        if m:
            kind = m.group(1).lower()
            sev = "warning" if kind == "warning" else "error"
            ln = int(m.group(3))
            same = src_name is None or m.group(2).upper() == src_name
            diags.append(Diagnostic(sev, s, ln if (same and ln > 0) else None))
            continue
        m = RE_MCO86_ERR.match(s)
        if m:
            prev = ""
            for j in range(i - 1, max(-1, i - 4), -1):
                if lines[j].strip() and not lines[j].strip().startswith("***"):
                    prev = lines[j].rstrip()
                    break
            diags.append(Diagnostic("error", s, None, prev))
            continue
        if RE_ERROR_LINE.search(s):
            diags.append(Diagnostic("error", s))
            continue
        if re.search(r"\bWARNING\s+\d+\s*:", s):
            diags.append(Diagnostic("warning", s))
    # Totaux annoncés par le compilateur (« 3 error(s) found ») sans détail
    if not any(d.severity == "error" for d in diags):
        for m in RE_ERROR_COUNT.finditer(log):
            if int(m.group(1)) > 0:
                diags.append(Diagnostic("error", m.group(0)))
                break
    return diags


def locate_source_line(text_lines, fragment):
    """Numéro (1 = première) de la ligne source contenant le fragment cité."""
    frag = fragment.strip()
    if not frag:
        return None
    for i, l in enumerate(text_lines):
        if l.strip() == frag:
            return i + 1
    for i, l in enumerate(text_lines):
        if frag in l:
            return i + 1
    return None


# ----------------------------------------------------------------------
# Exécution
# ----------------------------------------------------------------------
def _snapshot(folder):
    snap = {}
    for p in glob.glob(os.path.join(folder, "*")):
        if os.path.isfile(p):
            try:
                st = os.stat(p)
                snap[os.path.normcase(p)] = (st.st_mtime, st.st_size)
            except OSError:
                pass
    return snap


class CompileJob:
    """Une compilation : à exécuter dans un thread (run) ; cancel() pour arrêter."""

    def __init__(self, mtc_path, v30_root, series, procedure, echo=None, timeout=900.0,
                 fixed_time=None):
        self.mtc_path = os.path.abspath(mtc_path)
        self.v30_root = os.path.abspath(v30_root)
        self.series = series
        self.procedure = procedure
        self.echo = echo or (lambda s: None)
        self.timeout = timeout
        self.fixed_time = fixed_time      # tests : horloge DOS figée
        self._tc = None
        self._cancel_requested = False

    def cancel(self):
        self._cancel_requested = True
        if self._tc is not None:
            self._tc.cancel()

    @staticmethod
    def _rename_alias_outputs(folder, alias, stem, alias_path, before):
        """Fichiers produits sous le nom provisoire (CMPTMP01.OBJ, .HEX, .LST…) renommés au nom du programme ;
        copie provisoire du programme supprimée."""
        for name in os.listdir(folder):
            base, dot, ext = name.partition(".")
            p = os.path.join(folder, name)
            if base.upper() != alias or os.path.normcase(p) == os.path.normcase(alias_path):
                continue
            try:
                os.replace(p, os.path.join(folder, stem + dot + ext.upper()))
            except OSError:
                pass
        try:
            os.remove(alias_path)
        except OSError:
            pass

    def run(self) -> CompileResult:
        folder = os.path.dirname(self.mtc_path)
        log_parts = []

        def echo(s):
            log_parts.append(s)
            self.echo(s)

        t0 = time.time()
        before = _snapshot(folder)
        # .HEX existants mis de côté : un script commence souvent par « del mtcxxx.hex » ; si la compilation échoue,
        # l'ancien .HEX est remis en place (avec sa date) au lieu d'être perdu
        saved_hex = {}
        for p in glob.glob(os.path.join(folder, "*")):          # noms réels (affichage), pas la forme normcase
            if p.upper().endswith(".HEX") and os.path.isfile(p):
                try:
                    with open(p, "rb") as f:
                        saved_hex[p] = (f.read(), os.path.getmtime(p))
                except OSError:
                    pass
        # Nom de fichier non DOS (archive « MTC515_020926.000.MTC ») : le programme est compilé sous un nom 8.3
        # provisoire, puis les fichiers produits sont renommés au nom du programme (MTC515_020926.000.HEX…) ;
        # le .HEX du programme courant (MTC515.HEX) n'est pas touché.
        alias, alias_path, procedure = None, None, self.procedure
        src = os.path.basename(self.mtc_path)
        stem = os.path.splitext(src)[0]
        if not is_dos_name(src) and not procedure.key.startswith("script:"):
            names = {n.upper() for n in os.listdir(folder)}
            for i in range(1, 100):
                cand = f"CMPTMP{i:02d}"
                if not any(n.split(".")[0] == cand for n in names):
                    alias = cand
                    break
            if alias:
                alias_path = os.path.join(folder, alias + ".MTC")
                shutil.copy2(self.mtc_path, alias_path)
                lines = [l.replace(src, alias + ".MTC").replace(stem, alias) for l in procedure.lines]
                procedure = Procedure(procedure.key, procedure.label, procedure.env, lines, procedure.note)
                echo(f"Nom de fichier trop long pour les outils DOS : compilé sous {alias}.MTC, "
                     f"fichiers produits renommés en {stem}.*\r\n")
        extra = {}
        # Programme hors de V30_root : son dossier est monté à l'emplacement
        # habituel (…\MTCxx\APPLI\<dossier>) pour que les chemins relatifs
        # des scripts (..\..\UTIL, ..\..\EXC) restent valables.
        inside = os.path.normcase(folder).startswith(os.path.normcase(self.v30_root) + os.sep)
        if not inside:
            sub = re.sub(r"[^A-Za-z0-9_]", "", os.path.basename(folder))[:8] or "PROG"
            dos_dir = f"C:\\V30_ROOT\\{SERIES[self.series]['folder']}\\APPLI\\{sub.upper()}"
            extra[dos_dir] = folder
        code = 255
        try:
            tc = Toolchain(self.v30_root, echo=echo, timeout=self.timeout,
                           extra_mounts=extra, fixed_time=self.fixed_time)
            self._tc = tc
            if self._cancel_requested:
                tc.cancel()
            try:
                tc.session()
                cwd = dos_dir if not inside else tc.dos_path_of(folder)
                lines = [l for l in procedure.lines if l.strip()]
                echo(f"Dossier : {folder}\r\nV30_root : {self.v30_root}\r\n"
                     f"Procédure : {procedure.label}\r\n\r\n")
                if procedure.env == ENV_UDI:
                    code = tc.run_udi(attach_lines(self.v30_root, self.series) + lines, cwd)
                else:
                    code = tc.run_dos(lines, cwd)
            finally:
                tc.close()
        except ToolchainError as e:
            echo(f"\r\n*** Erreur : {e}\r\n")
        if alias:
            self._rename_alias_outputs(folder, alias, stem, alias_path, before)
        after = _snapshot(folder)
        outputs = []
        for p, sig in after.items():
            if p.upper().endswith(".HEX") and before.get(p) != sig and sig[1] > 0:   # .HEX vide : pas un résultat
                outputs.append(p)
        # Fichiers de travail UDI éventuellement restés
        for name in UDI_WORK_FILES:
            p = os.path.join(folder, name)
            if os.path.isfile(p) and os.path.normcase(p) not in before:
                try:
                    os.remove(p)
                except OSError:
                    pass
        log = "".join(log_parts)
        diags = parse_diagnostics(log, alias_path or self.mtc_path)
        failed = not outputs or self._cancel_requested or any(d.severity == "error" for d in diags)
        restored = []
        if failed:
            for p, (data, mtime) in saved_hex.items():
                try:
                    with open(p, "rb") as f:
                        same = f.read() == data
                except OSError:
                    same = False
                if same:
                    continue
                try:
                    with open(p, "wb") as f:
                        f.write(data)
                    os.utime(p, (mtime, mtime))
                    restored.append(p)
                except OSError:
                    pass
            if restored:
                names = ", ".join(os.path.basename(p) for p in restored)
                echo(f"\r\n*** Échec : ancien fichier remis en place (non modifié) : {names}\r\n")
                log = "".join(log_parts)
                back = {os.path.normcase(p) for p in restored}
                outputs = [p for p in outputs if os.path.normcase(p) not in back]
        return CompileResult(code, log, sorted(outputs), diags, time.time() - t0,
                             cancelled=self._cancel_requested, restored=restored)


# ----------------------------------------------------------------------
# Utilisation en ligne de commande (tests, scripts) :
#   python mtc_compile.py MTC377.MTC [--root C:\V30_root] [--series 86]
#                         [--proc script:GEN377.CSD|standard] [--list]
# ----------------------------------------------------------------------
def _main(argv=None):
    import argparse
    import sys
    ap = argparse.ArgumentParser(description="Compilation MTC sans DOSBox")
    ap.add_argument("mtc", help="programme .MTC à compiler")
    ap.add_argument("--root", help="dossier V30_root (sinon recherché au-dessus du fichier)")
    ap.add_argument("--series", choices=SERIES_ORDER)
    ap.add_argument("--proc", help="procédure (voir --list), par défaut la première")
    ap.add_argument("--cmd", action="append", help="commande personnalisée (répétable)")
    ap.add_argument("--dos", action="store_true", help="commandes personnalisées sous DOS (sinon UDI)")
    ap.add_argument("--list", action="store_true", help="affiche les procédures disponibles")
    a = ap.parse_args(argv)
    root = a.root or find_v30_root(a.mtc, (r"C:\V30_root",))
    if not root:
        print("Dossier V30_root introuvable (option --root)")
        return 2
    series = a.series or detect_series(a.mtc, root) or "86"
    procs = procedures_for(a.mtc, root, series)
    if a.list:
        for p in procs:
            print(f"{p.key:30s} {p.env:4s} {p.label}  ->  {' | '.join(p.lines)}")
        return 0
    if a.cmd:
        proc = Procedure("custom", "Commandes personnalisées", ENV_DOS if a.dos else ENV_UDI, a.cmd)
    else:
        byk = {p.key.upper(): p for p in procs}
        proc = byk.get(a.proc.upper()) if a.proc else procs[0]
        if proc is None:
            print(f"Procédure inconnue : {a.proc}")
            return 2
    res = CompileJob(a.mtc, root, series, proc,
                     echo=lambda s: (sys.stdout.write(s), sys.stdout.flush())).run()
    print()
    print("=" * 60)
    print("RÉUSSITE" if res.success else "ÉCHEC", f"({res.duration:.1f} s)")
    for o in res.outputs:
        print("  généré :", o)
    for d in res.diagnostics:
        print(f"  {d.severity:7s} {('ligne %d : ' % d.line) if d.line else ''}{d.message}")
    return 0 if res.success else 1


if __name__ == "__main__":
    raise SystemExit(_main())
