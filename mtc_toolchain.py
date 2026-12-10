"""
mtc_toolchain.py - Exécution des chaînes de compilation MTC d'origine, sans DOSBox.

Fournit, au-dessus de l'émulateur DOS (mtc_dosemu) :
  * un « COMMAND.COM » interne : DEL, COPY, REN, TYPE, PAUSE, ECHO, CD, MD, SET ;
  * le lancement des programmes DOS (.EXE / .COM) trouvés dans le PATH ;
  * l'exécution de fichiers de commandes .BAT (DOS) ;
  * l'exécution de commandes sous RTCS/UDI (UDI.EXE), fichiers .CSD compris.

Le disque C: est virtuel : C:\\V30_ROOT (et H:, M: utilisés par d'anciens
scripts) pointe sur le dossier V30_root choisi, quel que soit son
emplacement réel sur le PC. Rien n'est écrit en dehors des dossiers montés.
"""
from __future__ import annotations

import fnmatch
import os
import re
import shutil
import tempfile
import threading
import time

from mtc_dosemu import DosMachine, DosError

VIRTUAL_DRIVES = ('C', 'H', 'M')
SUBMIT_NAME = 'MTCNPTMP'            # fichier de commandes temporaire (8 car. max)
UDI_WORK_FILES = ('$TEMP$.000', SUBMIT_NAME + '.CSD', SUBMIT_NAME + '.CS')


class ToolchainError(Exception):
    pass


class Toolchain:
    """Environnement DOS/UDI pour une session de compilation."""

    def __init__(self, v30_root: str, echo=None, timeout: float = 900.0,
                 extra_mounts: dict | None = None, fixed_time=None):
        if not os.path.isdir(v30_root):
            raise ToolchainError(f"Dossier V30_root introuvable : {v30_root}")
        self.v30_root = os.path.abspath(v30_root)
        self.echo = echo or (lambda s: None)
        self.timeout = timeout
        self.fixed_time = fixed_time
        self._cancel = threading.Event()
        self._current = None
        self._t_start = None

        self._tmp = tempfile.mkdtemp(prefix="mtcdos_")
        self.drives = {}
        for d in VIRTUAL_DRIVES + ('Z',):
            p = os.path.join(self._tmp, d)
            os.makedirs(p, exist_ok=True)
            self.drives[d] = p
        # COMMAND.COM factice : UDI.EXE vérifie sa présence avant d'exécuter
        # une commande DOS (DEL, COPY...) ; la commande est traitée ici.
        with open(os.path.join(self.drives['Z'], 'COMMAND.COM'), 'wb') as f:
            f.write(b'\xCD\x20')

        self.mounts = {f'{d}:\\V30_ROOT': self.v30_root for d in VIRTUAL_DRIVES}
        if extra_mounts:
            self.mounts.update(extra_mounts)
        self.env = {
            'COMSPEC': 'Z:\\COMMAND.COM',
            'PATH': 'C:\\BAT;C:\\V30_ROOT;C:\\V30_ROOT\\UTIL',
            'PROMPT': '$P$G',
        }

    # ------------------------------------------------------------------
    def close(self):
        shutil.rmtree(self._tmp, ignore_errors=True)

    def cancel(self):
        """Demande l'arrêt (appelable depuis un autre thread)."""
        self._cancel.set()
        m = self._current
        if m is not None:
            m.request_stop()

    @property
    def cancelled(self):
        return self._cancel.is_set()

    def dos_path_of(self, host_dir: str) -> str:
        """Chemin DOS d'un dossier situé sous V30_root ou sous un montage."""
        h = os.path.normcase(os.path.abspath(host_dir))
        best = None
        for pre, hd in self.mounts.items():
            if pre[0] != 'C':
                continue
            hd_n = os.path.normcase(os.path.abspath(hd))
            if h == hd_n or h.startswith(hd_n.rstrip(os.sep) + os.sep):
                rel = os.path.relpath(h, hd_n)
                # Noms vus par les outils DOS : 8.3, sans espace (« MTC515 - Copie » -> MTC515-C),
                # comme DOSBox ; host_path() retrouve le dossier réel par la même règle.
                comps = [DosMachine.dos83(c) for c in rel.split(os.sep) if c not in ('', '.')]
                cand = pre if not comps else pre + '\\' + '\\'.join(comps)
                if best is None or len(hd_n) > best[1]:
                    best = (cand.upper(), len(hd_n))
        if best is None:
            raise ToolchainError(f"Le dossier {host_dir} n'est pas accessible "
                                 "depuis l'environnement DOS")
        return best[0]

    # ------------------------------------------------------------------
    def _remaining(self):
        if self._t_start is None:
            return self.timeout
        return max(1.0, self.timeout - (time.time() - self._t_start))

    def _machine(self, cwd, stdin=b''):
        return DosMachine(self.drives, cwd=cwd, stdin=stdin, env=self.env,
                          echo=self.echo, timeout=self._remaining(),
                          mounts=self.mounts, exec_hook=self._exec_hook,
                          fixed_time=self.fixed_time,
                          cancel_check=self._cancel.is_set)

    def find_program(self, m: DosMachine, name: str):
        """Cherche un programme comme COMMAND.COM : dossier courant puis PATH."""
        name = name.strip().strip('"')
        has_dir = ('\\' in name or '/' in name or ':' in name)
        last = name.replace('/', '\\').rsplit('\\', 1)[-1]
        exts = [''] if '.' in last else ['.COM', '.EXE', '.BAT']
        dirs = [''] if has_dir else ['.'] + [d for d in self.env.get('PATH', '').split(';') if d]
        for d in dirs:
            for e in exts:
                p = name + e if d in ('', '.') else d.rstrip('\\') + '\\' + name + e
                try:
                    hp = m.host_path(p, must_exist=True)
                except DosError:
                    continue
                if os.path.isfile(hp):
                    return m.dos_full(p), hp
        return None, None

    def _exec_hook(self, parent: DosMachine, prog: str, tail: str) -> int:
        """INT 21h/4Bh : lancement d'un programme fils ou d'une commande DOS."""
        cwd = parent.cur_drive + ':' + parent.cwd[parent.cur_drive]
        base = prog.replace('/', '\\').rsplit('\\', 1)[-1].upper()
        saved = self._current
        try:
            if base == 'COMMAND.COM':
                t = tail.strip()
                if t[:2].upper() == '/C':
                    t = t[2:].strip()
                code, _cwd = self.run_command(t, cwd, show_prompt=False)
                return code
            dos, host = self.find_program(parent, prog)
            if dos is None:
                raise DosError('ENOENT')
            return self._run_program(dos, host, tail, cwd)
        finally:
            self._current = saved

    def _run_program(self, dos, host, args, cwd, stdin=b''):
        if self.cancelled:
            return 254
        if host.upper().endswith('.BAT'):
            return self.run_batch(host, args.split(), cwd)
        m = self._machine(cwd, stdin)
        m.load(dos, args)
        self._current = m
        try:
            return m.run()
        except DosError as e:
            self.echo(f"\r\n*** Erreur d'émulation : {e}\r\n")
            return 255

    # ------------------------------------------------------------------
    # Interpréteur de commandes DOS minimal
    # ------------------------------------------------------------------
    def run_command(self, line: str, cwd: str, stdin=b'', show_prompt=True):
        """Exécute une ligne de commande DOS. Renvoie (code, nouveau_cwd)."""
        line = line.replace('\x1a', '').strip()
        if line.startswith('@'):
            line = line[1:].strip()
        if (not line or line.startswith(':') or line.startswith('::')
                or re.match(r'^REM(\s|$)', line, re.I)):
            return 0, cwd
        if self.cancelled:
            return 254, cwd
        m = self._machine(cwd)
        mcd = re.match(r'^(CD|CHDIR)([\\.].*)$', line, re.I)        # « CD\ », « CD.. »
        if mcd:
            line = 'CD ' + mcd.group(2)
        if re.match(r'^[A-Za-z]:$', line):
            d = line[0].upper()
            return 0, d + ':' + m.cwd.get(d, '\\')
        parts = line.split(None, 1)
        cmd = parts[0].upper()
        arg = parts[1].strip() if len(parts) > 1 else ''
        if show_prompt:
            self.echo(f"{cwd}>{line}\r\n")
        try:
            if cmd in ('DEL', 'ERASE'):
                for f in self._glob(m, arg.split()[0] if arg else ''):
                    try:
                        os.remove(f)
                    except OSError:
                        pass
                return 0, cwd
            if cmd == 'COPY':
                a = [x for x in arg.split() if not x.startswith('/')]
                if not a:
                    return 1, cwd
                srcs = self._glob(m, a[0])
                if not srcs:
                    alt = self._util_fallback(m, a[0])
                    if alt:
                        srcs = self._glob(m, alt)
                        if srcs:
                            self.echo(f"        (dossier absent : {a[0]} pris dans {alt})\r\n")
                dhost = m.host_path(a[1] if len(a) > 1 else '.')
                n = 0
                for s in srcs:
                    t = os.path.join(dhost, os.path.basename(s)) if os.path.isdir(dhost) else dhost
                    if os.path.normcase(os.path.abspath(t)) != os.path.normcase(os.path.abspath(s)):
                        shutil.copyfile(s, t)
                    n += 1
                self.echo(f"        {n} fichier(s) copié(s)\r\n")
                return (0 if n else 1), cwd
            if cmd in ('REN', 'RENAME'):
                a = arg.split()
                src = m.host_path(a[0], True)
                os.replace(src, os.path.join(os.path.dirname(src), a[1].upper()))
                return 0, cwd
            if cmd == 'TYPE':
                with open(m.host_path(arg, True), 'rb') as f:
                    self.echo(f.read().decode('cp437', 'replace'))
                return 0, cwd
            if cmd == 'ECHO' or cmd.startswith('ECHO.'):
                if arg.upper() not in ('ON', 'OFF'):
                    self.echo(arg + '\r\n')
                return 0, cwd
            if cmd in ('PAUSE', 'CLS', 'TIME', 'DATE', 'VER', 'BREAK', 'VERIFY',
                       'EXIT', 'GOTO', 'IF', 'FOR', 'SHIFT', 'CHOICE'):
                return 0, cwd            # sans effet en mode automatique
            if cmd == 'CALL':
                return self.run_command(arg, cwd, stdin, show_prompt=False)
            if cmd in ('CD', 'CHDIR'):
                if not arg:
                    self.echo(cwd + '\r\n')
                    return 0, cwd
                full = m.dos_full(arg)
                if not os.path.isdir(m.host_path(full, True)):
                    self.echo("Chemin d'accès non valide\r\n")
                    return 1, cwd
                return 0, full
            if cmd in ('MD', 'MKDIR'):
                os.makedirs(m.host_path(arg), exist_ok=True)
                return 0, cwd
            if cmd in ('SET', 'PATH'):
                if cmd == 'PATH':
                    arg = 'PATH=' + arg.lstrip('=').strip()
                if '=' in arg:
                    k, v = arg.split('=', 1)
                    self.env[k.strip().upper()] = v.strip()
                return 0, cwd
        except DosError as e:
            self.echo(f"Fichier introuvable ({e})\r\n")
            return 1, cwd
        except OSError as e:
            self.echo(f"Erreur : {e}\r\n")
            return 1, cwd
        dos, host = self.find_program(m, parts[0])
        if dos is None:
            self.echo(f"Commande ou nom de fichier incorrect : {parts[0]}\r\n")
            return 1, cwd
        return self._run_program(dos, host, arg, cwd, stdin), cwd

    def _util_fallback(self, m: DosMachine, pattern: str):
        """Les anciens scripts copient les outils depuis des dossiers UTIL qui
        n'existent plus (..\\UTIL, ..\\..\\..\\UTIL, C:\\V30_ROOT\\MTC80\\UTIL...) :
        les outils sont désormais rangés dans C:\\V30_ROOT\\UTIL."""
        try:
            full = m.dos_full(pattern)
        except DosError:
            return None
        d, _, mask = full.rpartition('\\')
        if d.rsplit('\\', 1)[-1].upper() != 'UTIL':
            return None
        alt = 'C:\\V30_ROOT\\UTIL\\' + mask
        if alt.upper() == full.upper():
            return None
        return alt

    def _glob(self, m: DosMachine, pattern: str):
        if not pattern:
            return []
        full = m.dos_full(pattern)
        d, _, mask = full.rpartition('\\')
        try:
            hd = m.host_path(d + '\\', True)
        except DosError:
            return []
        mk = mask.upper()
        mk2 = mk if '.' in mk else mk + '.'
        out = []
        for n in os.listdir(hd):
            p = os.path.join(hd, n)
            if not os.path.isfile(p):
                continue
            n83 = DosMachine.dos83(n)
            cmp_name = n83 if '.' in n83 else n83 + '.'
            if fnmatch.fnmatch(cmp_name, mk2) or fnmatch.fnmatch(n83, mk):
                out.append(p)
        return out

    def run_batch(self, host_bat: str, args, cwd: str):
        """Exécute un fichier .BAT (lignes simples, paramètres %1..%9)."""
        with open(host_bat, 'rb') as f:
            text = f.read().decode('cp437', 'replace')
        code = 0
        for raw in text.splitlines():
            line = raw.replace('\x1a', '').strip()
            for i, a in enumerate(args[:9], 1):
                line = line.replace(f'%{i}', a)
            line = re.sub(r'%\d', '', line)
            if line.upper() == 'EXIT':
                break
            if self.cancelled:
                return 254
            code, cwd = self.run_command(line, cwd)
        return code

    # ------------------------------------------------------------------
    # RTCS/UDI
    # ------------------------------------------------------------------
    def run_udi(self, lines, cwd: str):
        """Exécute des commandes sous RTCS/UDI (UDI.EXE du dossier V30_root).
        Les commandes passent par un fichier SUBMIT temporaire."""
        m = self._machine(cwd)
        work = m.host_path(cwd, True)
        udi_dos, _udi_host = self.find_program(m, 'C:\\V30_ROOT\\UDI.EXE')
        if udi_dos is None:
            raise ToolchainError("UDI.EXE introuvable à la racine de V30_root")
        path = os.path.join(work, SUBMIT_NAME + '.CSD')
        # « SUBMIT script » de premier niveau : le contenu du script est recopié
        # tel quel, comme s'il avait été tapé au clavier. (Imbriqué, il serait
        # interrompu par les « DEL *.CS » que contiennent certains scripts.)
        expanded = []
        for l in lines:
            mm = re.match(r'^\s*SUBMIT\s+([^\s(]+)\s*$', l, re.I)
            if mm:
                try:
                    name = mm.group(1)
                    if '.' not in name.replace('/', '\\').rsplit('\\', 1)[-1]:
                        name += '.CSD'
                    with open(m.host_path(name, True), 'rb') as f:
                        expanded.extend(f.read().decode('cp437', 'replace').splitlines())
                    continue
                except (DosError, OSError):
                    pass
            expanded.append(l)
        # Un Ctrl-Z (fin de fichier DOS) arrêterait UDI au milieu du script
        lines = [l.replace('\x1a', '').rstrip() for l in expanded]
        body = '\r\n'.join([l for l in lines if l.strip()] + ['EXIT']) + '\r\n'
        with open(path, 'wb') as f:
            f.write(body.encode('cp437', 'replace'))
        try:
            mm = self._machine(cwd)
            mm.load(udi_dos, cwd.rstrip('\\') + '\\' + SUBMIT_NAME)
            self._current = mm
            try:
                return mm.run()
            except DosError as e:
                self.echo(f"\r\n*** Erreur d'émulation : {e}\r\n")
                return 255
        finally:
            for name in UDI_WORK_FILES:
                p = os.path.join(work, name)
                try:
                    if os.path.isfile(p) and (name != '$TEMP$.000' or os.path.getsize(p) == 0):
                        os.remove(p)
                except OSError:
                    pass

    def run_dos(self, lines, cwd: str):
        """Exécute des lignes de commande DOS (comme un .BAT)."""
        code = 0
        for line in lines:
            if self.cancelled:
                return 254
            if line.strip().upper() == 'EXIT':
                break
            code, cwd = self.run_command(line, cwd)
        return code

    def session(self):
        """Démarre le chronomètre global (délai maximal de la compilation)."""
        self._t_start = time.time()
        self._cancel.clear()
        return self
