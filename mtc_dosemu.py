"""
mtc_dosemu.py - Mini-émulateur MS-DOS 16 bits pour MTC Notepad.

Permet d'exécuter, sans DOSBox, les outils de compilation d'origine des
automates MTC (RTCS/UDI.EXE, MCO.EXE, MCOVML.EXE, OH86.EXE, LINK86.EXE,
GENTAB.EXE ...). Le processeur 8086 est émulé par Unicorn ; les services
DOS (INT 21h) et BIOS strictement nécessaires sont implémentés ici.

Seules les fonctions utilisées par des outils en ligne de commande sont
supportées (fichiers, mémoire, console, date/heure). Pas de vidéo, pas
de son, pas de matériel.

Points délicats (validés sur les outils MTC) :
  * ligne A20 désactivée (alias 1 Mo -> 0) : nécessaire à UDI.EXE (EXEPACK) ;
  * pas d'interruption asynchrone d'Unicorn pendant l'exécution (elle
    corrompt l'état quand elle tombe dans un hook) ;
  * vidage du cache de traduction d'Unicorn à chaque appel UDI (INT C3h),
    à chaque instruction flottante émulée (INT 34h-3Eh) et après chaque
    lecture de fichier en mémoire : la détection du code auto-modifié
    d'Unicorn n'est pas fiable en mode réel (overlays, émulateur 8087).

Variable d'environnement MTC_DOSEMU_TRACE=1 : trace des interruptions.
"""
from __future__ import annotations

import ctypes
import mmap
import datetime as _dt
import os
import struct
import sys
import time

from unicorn import (Uc, UcError, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INTR,
                     UC_HOOK_MEM_UNMAPPED, UC_PROT_ALL)
from unicorn.x86_const import (
    UC_X86_REG_AX, UC_X86_REG_BX, UC_X86_REG_CX, UC_X86_REG_DX,
    UC_X86_REG_SI, UC_X86_REG_DI, UC_X86_REG_SP,
    UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_SS,
    UC_X86_REG_IP, UC_X86_REG_FLAGS, UC_X86_REG_AL, UC_X86_REG_AH,
    UC_X86_REG_DL, UC_X86_REG_DH, UC_X86_REG_CL, UC_X86_REG_CH,
    UC_X86_REG_BL, UC_X86_REG_BH)

MEM_SIZE = 0x110000          # 1 Mo + HMA
CONV_TOP = 0xA000            # 640 Ko (segment)
STUB_SEG = 0xF000            # BIOS : stubs d'interruption
FIRST_MCB = 0x0070          # premier bloc mémoire DOS (DOS 'chargé en HMA')
CF = 0x0001
ZF = 0x0040

DOS_ERR = {
    'ENOENT': 2, 'EPATH': 3, 'EMFILE': 4, 'EACCES': 5, 'EBADF': 6,
    'ENOMEM': 8, 'EBADBLK': 9, 'EFUNC': 1, 'ENOMORE': 18, 'EEXIST': 80,
}


class DosExit(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class DosError(Exception):
    pass


class _Handle:
    def __init__(self, kind, fobj=None, path=None):
        self.kind = kind          # 'con_in', 'con_out', 'null', 'file'
        self.f = fobj
        self.path = path


class DosMachine:
    """Une machine DOS isolée pour une exécution de programme."""

    def __init__(self, drives: dict, cwd: str = "C:\\", stdin: bytes = b"",
                 env: dict | None = None, echo=None,
                 timeout: float = 600.0, mounts: dict | None = None,
                 exec_hook=None, fixed_time: "_dt.datetime | None" = None,
                 cancel_check=None):
        """
        drives : {'C': '/chemin/hote', ...}
        cwd    : répertoire DOS courant, ex. 'C:\\V30_ROOT\\MTC80\\APPLI'
        stdin  : octets fournis au programme comme saisie clavier
        echo   : fonction(str) appelée avec la sortie console (temps réel)
        mounts : {'C:\\V30_ROOT': '/chemin/hote'} points de montage
        exec_hook : fonction(machine, programme, arguments) -> code retour,
                 appelée pour INT 21h/4Bh (lancement d'un programme fils)
        """
        self.drives = {k.upper(): v for k, v in drives.items()}
        # Points de montage : préfixe DOS -> dossier hôte (ex. C:\V30_ROOT)
        self.mounts = sorted(((self.dos_norm(k), v) for k, v in (mounts or {}).items()),
                             key=lambda kv: -len(kv[0]))
        self.exec_hook = exec_hook
        self.fixed_time = fixed_time      # horloge figée (tests de reproductibilité)
        self.cancel_check = cancel_check  # fonction() -> True pour interrompre
        self.child_code = 0
        drv, path = self._split_drive(cwd)
        self.cur_drive = drv
        self.cwd = {d: "\\" for d in self.drives}
        self.cwd[drv] = path if path.startswith("\\") else "\\" + path
        self.stdin = bytearray(stdin)
        self.env = env or {}
        self.echo = echo
        self.output = bytearray()
        self.timeout = timeout
        self.exit_code = None
        self.handles: dict[int, _Handle] = {
            0: _Handle('con_in'), 1: _Handle('con_out'),
            2: _Handle('con_out'), 3: _Handle('null'), 4: _Handle('null')}
        self.dta = 0
        self.flush_vectors = {0xC3}
        self.temp_files = []
        self.find_state = {}
        self.ctrl_break = 0
        self.verify = 0
        self.mu = Uc(UC_ARCH_X86, UC_MODE_16)
        # 1 Mo + une zone 1 Mo..1 Mo+64 Ko qui est un ALIAS du début de la
        # mémoire : ligne A20 désactivée comme sur un PC réel (indispensable
        # pour les programmes compressés EXEPACK comme UDI.EXE).
        # Mémoire alignée sur une page (mmap anonyme = VirtualAlloc sous Windows) : Unicorn/QEMU attend un
        # bloc hôte aligné ; un tampon ctypes ordinaire ne l'est qu'à 16 octets.
        self._ram = mmap.mmap(-1, 0x100000)
        self._ram_view = ctypes.c_char.from_buffer(self._ram)
        addr = ctypes.addressof(self._ram_view)
        self.mu.mem_map_ptr(0, 0x100000, UC_PROT_ALL, addr)
        self.mu.mem_map_ptr(0x100000, 0x10000, UC_PROT_ALL, addr)
        self.mu.hook_add(UC_HOOK_INTR, lambda uc, n, d: self._on_intr(uc, n, d))
        self.mu.hook_add(UC_HOOK_MEM_UNMAPPED, self._on_unmapped)
        self._t0 = 0.0
        self._setup_bios()
        self._init_mcb()
        self.trace_int = bool(os.environ.get("MTC_DOSEMU_TRACE"))

    # ------------------------------------------------------------------
    # Mémoire / registres
    # ------------------------------------------------------------------
    def rd(self, addr, n):
        return bytes(self.mu.mem_read(addr, n))

    def wr(self, addr, data):
        self.mu.mem_write(addr, bytes(data))

    def r8(self, a):
        return self.rd(a, 1)[0]

    def r16(self, a):
        return struct.unpack('<H', self.rd(a, 2))[0]

    def w16(self, a, v):
        self.wr(a, struct.pack('<H', v & 0xFFFF))

    def reg(self, r):
        return self.mu.reg_read(r)

    def setreg(self, r, v):
        self.mu.reg_write(r, v)

    def asciiz(self, seg, off, maxlen=260):
        a = (seg << 4) + off
        data = self.rd(a, maxlen)
        i = data.find(b'\0')
        return data[:i if i >= 0 else maxlen]

    def _set_cf(self, on):
        fl = self.reg(UC_X86_REG_FLAGS)
        self.setreg(UC_X86_REG_FLAGS, (fl | CF) if on else (fl & ~CF))

    def _ok(self, ax=None):
        if ax is not None:
            self.setreg(UC_X86_REG_AX, ax & 0xFFFF)
        self._set_cf(False)

    def _err(self, code):
        self.setreg(UC_X86_REG_AX, code)
        self._set_cf(True)

    # ------------------------------------------------------------------
    # BIOS / IVT
    # ------------------------------------------------------------------
    def _setup_bios(self):
        # Chaque vecteur pointe sur F000:(n*4) qui contient "INT n ; IRET".
        # Si le programme ne détourne pas le vecteur, l'INT exécuté dans
        # le stub est traité par Python (voir _on_intr).
        for n in range(256):
            off = n * 4
            self.wr((STUB_SEG << 4) + off, bytes([0xCD, n, 0xCF, 0x90]))
            self.w16(n * 4, off)
            self.w16(n * 4 + 2, STUB_SEG)
        # Zone BIOS (0040:xxxx)
        self.w16(0x413, 640)            # mémoire conventionnelle Ko
        self.w16(0x410, 0x0021)         # équipement
        self.wr(0x449, bytes([3]))      # mode vidéo 3
        self.w16(0x44A, 80)
        self.wr(0x484, bytes([24]))
        # Signature BIOS / date
        self.wr(0xFFFF5, b"01/01/90")
        self.wr(0xFFFFE, bytes([0xFC]))

    # ------------------------------------------------------------------
    # Gestion mémoire DOS (chaîne de MCB réelle)
    # ------------------------------------------------------------------
    def _write_mcb(self, seg, kind, owner, size):
        a = seg << 4
        self.wr(a, bytes([kind]))
        self.w16(a + 1, owner)
        self.w16(a + 3, size)

    def _init_mcb(self):
        self._write_mcb(FIRST_MCB, ord('Z'), 0, CONV_TOP - FIRST_MCB - 1)

    def _mcbs(self):
        seg = FIRST_MCB
        while True:
            a = seg << 4
            kind = self.r8(a)
            owner = self.r16(a + 1)
            size = self.r16(a + 3)
            yield seg, kind, owner, size
            if kind == ord('Z'):
                return
            if kind != ord('M'):
                raise DosError("Chaîne MCB corrompue")
            seg = seg + size + 1

    def _merge_free(self):
        changed = True
        while changed:
            changed = False
            for seg, kind, owner, size in self._mcbs():
                if kind == ord('Z'):
                    break
                nxt = seg + size + 1
                na = nxt << 4
                nkind, nowner, nsize = self.r8(na), self.r16(na + 1), self.r16(na + 3)
                if owner == 0 and nowner == 0:
                    self._write_mcb(seg, nkind, 0, size + nsize + 1)
                    changed = True
                    break

    def dos_alloc(self, paras, owner):
        self._merge_free()
        best = None
        largest = 0
        for seg, kind, own, size in self._mcbs():
            if own == 0:
                largest = max(largest, size)
                if size >= paras and best is None:
                    best = (seg, kind, size)
        if best is None:
            return None, largest
        seg, kind, size = best
        if size > paras:
            self._write_mcb(seg + paras + 1, kind, 0, size - paras - 1)
            self._write_mcb(seg, ord('M'), owner, paras)
        else:
            self._write_mcb(seg, kind, owner, size)
        return seg + 1, largest

    def dos_free(self, block):
        seg = block - 1
        a = seg << 4
        if self.r8(a) not in (ord('M'), ord('Z')):
            return False
        self.w16(a + 1, 0)
        self._merge_free()
        return True

    def dos_resize(self, block, paras):
        seg = block - 1
        a = seg << 4
        kind, size = self.r8(a), self.r16(a + 3)
        if kind not in (ord('M'), ord('Z')):
            return False, 0
        owner = self.r16(a + 1)
        if paras <= size:
            if paras < size:
                self._write_mcb(seg + paras + 1, kind, 0, size - paras - 1)
                self._write_mcb(seg, ord('M'), owner, paras)
                self._merge_free()
            return True, paras
        # agrandissement : bloc suivant libre ?
        avail = size
        if kind == ord('M'):
            na = (seg + size + 1) << 4
            if self.r16(na + 1) == 0:
                avail = size + 1 + self.r16(na + 3)
                nkind = self.r8(na)
                if paras <= avail:
                    if avail > paras:
                        self._write_mcb(seg + paras + 1, nkind, 0, avail - paras - 1)
                        self._write_mcb(seg, ord('M'), owner, paras)
                    else:
                        self._write_mcb(seg, nkind, owner, avail)
                    return True, paras
        return False, avail

    # ------------------------------------------------------------------
    # Chemins DOS -> hôte
    # ------------------------------------------------------------------
    @staticmethod
    def _split_drive(p):
        p = p.replace('/', '\\')
        if len(p) >= 2 and p[1] == ':':
            return p[0].upper(), p[2:]
        return None, p

    def dos_full(self, p: str) -> str:
        drv, rest = self._split_drive(p)
        drv = drv or self.cur_drive
        if not rest.startswith('\\'):
            base = self.cwd.get(drv, '\\')
            rest = base.rstrip('\\') + '\\' + rest
        parts = []
        for comp in rest.split('\\'):
            if comp in ('', '.'):
                continue
            if comp == '..':
                if parts:
                    parts.pop()
                continue
            parts.append(comp)
        return drv + ':\\' + '\\'.join(parts)

    @staticmethod
    def dos83(name: str) -> str:
        """Nom tel que DOS le voit : MAJUSCULES, 8 caractères + extension 3."""
        n = name.upper().rstrip('.')
        if n in ('.', '..'):
            return n
        base, dot, ext = n.rpartition('.')
        if not dot:
            base, ext = n, ''
        base = base.replace(' ', '')[:8]
        ext = ext.replace(' ', '')[:3]
        return base + ('.' + ext if ext else '')

    @staticmethod
    def dos_norm(p: str) -> str:
        p = p.replace('/', '\\').upper().rstrip('\\')
        return p

    def host_path(self, p: str, must_exist=False) -> str:
        full = self.dos_full(p)
        drv = full[0]
        if drv not in self.drives:
            raise DosError('EPATH')
        cur = self.drives[drv]
        rest = full[3:]
        ufull = full.upper()
        for pre, hdir in self.mounts:
            if ufull == pre or ufull.startswith(pre + '\\'):
                cur = hdir
                rest = full[len(pre) + 1:]
                break
        comps = [c for c in rest.split('\\') if c]
        for i, comp in enumerate(comps):
            # DOS : insensible à la casse, noms tronqués en 8.3
            target = self.dos83(comp)
            found = None
            try:
                names = os.listdir(cur)
                for name in names:
                    if name.upper() == comp.upper():
                        found = name
                        break
                else:
                    for name in names:
                        if self.dos83(name) == target:
                            found = name
                            break
            except (FileNotFoundError, NotADirectoryError):
                raise DosError('EPATH')
            if found is None:
                if i < len(comps) - 1:
                    raise DosError('EPATH')
                if must_exist:
                    raise DosError('ENOENT')
                found = target
            cur = os.path.join(cur, found)
        return cur

    # ------------------------------------------------------------------
    # Chargement de programme
    # ------------------------------------------------------------------
    def _build_env(self, prog_dos_path):
        env = bytearray()
        for k, v in self.env.items():
            env += f"{k}={v}".encode('latin-1') + b'\0'
        env += b'\0' + struct.pack('<H', 1) + prog_dos_path.encode('latin-1') + b'\0'
        return bytes(env)

    def load(self, prog: str, args: str = ""):
        """Charge un .EXE/.COM DOS. prog = chemin DOS."""
        host = self.host_path(prog, must_exist=True)
        data = open(host, 'rb').read()
        full = self.dos_full(prog)
        env = self._build_env(full.upper())
        env_paras = (len(env) + 15) // 16 + 1
        env_seg, _ = self.dos_alloc(env_paras, 0x0008)
        self.wr(env_seg << 4, env)
        # PSP + programme : tout le reste de la mémoire (comme DOS)
        largest = max(s for _, _, o, s in self._mcbs() if o == 0)
        psp, _ = self.dos_alloc(largest, 0xFFFF)
        self.w16(((psp - 1) << 4) + 1, psp)
        self.w16(((env_seg - 1) << 4) + 1, psp)
        self.psp = psp
        top = psp + largest
        a = psp << 4
        self.wr(a, bytes(256))
        self.wr(a, b'\xCD\x20')
        self.w16(a + 2, top)
        self.wr(a + 5, b'\x9A\xF0\xFE\x1D\xF0')      # CALL FAR (CP/M)
        self.w16(a + 0x2C, env_seg)
        self.w16(a + 0x32, 20)
        self.w16(a + 0x34, 0x18)
        self.w16(a + 0x36, psp)
        jft = bytes([0, 1, 2, 3, 4] + [0xFF] * 15)
        self.wr(a + 0x18, jft)
        self.w16(a + 0x16, psp)
        self.wr(a + 0x50, b'\xCD\x21\xCB')
        tail = (" " + args.strip()) if args.strip() else ""
        tail = tail.encode('latin-1')[:126]
        self.wr(a + 0x80, bytes([len(tail)]) + tail + b'\r')
        self._fcb_parse(a + 0x5C, args.split()[0] if args.split() else "")
        self._fcb_parse(a + 0x6C, args.split()[1] if len(args.split()) > 1 else "")
        self.dta = (psp << 4) + 0x80
        self.dta_seg, self.dta_off = psp, 0x80

        if data[:2] in (b'MZ', b'ZM'):
            last, pages, nrel, hdr, minalloc, maxalloc, ss, sp, _cs, ip, cs, relo = \
                struct.unpack('<HHHHHHHHHHHH', data[2:26])
            img_size = pages * 512 - (512 - last if last else 0) - hdr * 16
            img = data[hdr * 16: hdr * 16 + img_size]
            load_seg = psp + 0x10
            self.wr(load_seg << 4, img)
            for i in range(nrel):
                o, s = struct.unpack('<HH', data[relo + i * 4: relo + i * 4 + 4])
                ra = ((load_seg + s) << 4) + o
                self.w16(ra, self.r16(ra) + load_seg)
            self.setreg(UC_X86_REG_SS, (ss + load_seg) & 0xFFFF)
            self.setreg(UC_X86_REG_SP, sp)
            self.setreg(UC_X86_REG_CS, (cs + load_seg) & 0xFFFF)
            self.setreg(UC_X86_REG_IP, ip)
        else:
            self.wr((psp << 4) + 0x100, data)
            self.setreg(UC_X86_REG_SS, psp)
            self.setreg(UC_X86_REG_SP, 0xFFFE)
            self.w16((psp << 4) + 0xFFFE, 0)
            self.setreg(UC_X86_REG_CS, psp)
            self.setreg(UC_X86_REG_IP, 0x100)
        self.setreg(UC_X86_REG_DS, psp)
        self.setreg(UC_X86_REG_ES, psp)
        self.setreg(UC_X86_REG_AX, 0)
        self.setreg(UC_X86_REG_BX, 0)
        self.setreg(UC_X86_REG_CX, 0xFF)
        self.setreg(UC_X86_REG_DX, psp)
        self.setreg(UC_X86_REG_FLAGS, 0x0202)

    def _fcb_parse(self, addr, name):
        drv, rest = self._split_drive(name)
        base, _, ext = rest.rpartition('.') if '.' in rest else (rest, '', '')
        if not base:
            base, ext = ext, ''
        self.wr(addr, bytes([(ord(drv) - 64) if drv else 0]) +
                base.upper().encode('latin-1')[:8].ljust(8) +
                ext.upper().encode('latin-1')[:3].ljust(3))

    # ------------------------------------------------------------------
    # Exécution
    # ------------------------------------------------------------------
    def run(self) -> int:
        self._t0 = time.time()
        while self.exit_code is None:
            cs, ip = self.reg(UC_X86_REG_CS), self.reg(UC_X86_REG_IP)
            begin = (cs << 4) + ip
            self._tick_bios()
            if time.time() - self._t0 > self.timeout:
                raise DosError(f"Délai d'exécution dépassé (programme bloqué à {cs:04X}:{ip:04X})")
            try:
                # Exécution d'un seul tenant : interrompre Unicorn de façon
                # asynchrone (timeout) corromprait l'état en cours de hook.
                # Le délai n'est qu'un garde-fou en cas de blocage.
                remaining = max(0.5, self.timeout - (time.time() - self._t0))
                self.mu.emu_start(begin, MEM_SIZE + 0x1000,
                                  timeout=int(remaining * 1e6), count=0)
            except UcError as e:
                if self.exit_code is not None:
                    break
                cs2, ip2 = self.reg(UC_X86_REG_CS), self.reg(UC_X86_REG_IP)
                if (cs2, ip2) != getattr(self, '_last_fault', None):
                    # première fois : cache de traduction peut-être périmé
                    self._last_fault = (cs2, ip2)
                    self._flush_tb()
                    continue
                raise DosError(f"Erreur CPU {e} à {cs2:04X}:{ip2:04X}")
            if self.exit_code is None and self.cancel_check is not None and self.cancel_check():
                raise DosError("Compilation interrompue par l'utilisateur")
        self._close_all()
        return self.exit_code

    def _flush_tb(self):
        """Vide tout le cache de traduction d'Unicorn."""
        self.mu.ctl_remove_cache(0, MEM_SIZE)

    def now(self):
        return self.fixed_time or _dt.datetime.now()

    def _tick_bios(self):
        """Compteur d'horloge BIOS 0040:006C (18,2 Hz) depuis minuit."""
        now = self.now()
        secs = now.hour * 3600 + now.minute * 60 + now.second + now.microsecond / 1e6
        self.wr(0x46C, struct.pack('<I', int(secs * 18.2065)))

    def _close_all(self):
        for h in list(self.handles.values()):
            if h.kind == 'file' and h.f:
                try:
                    h.f.close()
                except Exception:
                    pass
        self.handles = {}

    def _on_unmapped(self, uc, access, address, size, value, data):
        return False

    def request_stop(self):
        """Peut être appelé depuis un autre thread (bouton « Arrêter »)."""
        try:
            self.mu.emu_stop()
        except Exception:
            pass

    def _stop(self, code):
        self.exit_code = code & 0xFF
        self.mu.emu_stop()

    def _on_intr(self, uc, intno, data):
        cs, ip = self.reg(UC_X86_REG_CS), self.reg(UC_X86_REG_IP)
        in_stub = (cs == STUB_SEG and ip < 0x400)
        lin = (cs << 4) + ip
        prev = self.rd(lin - 2, 2)
        is_soft = (prev[0] == 0xCD and prev[1] == intno) or \
                  (intno == 3 and prev[1] == 0xCC) or (intno == 4 and prev[1] == 0xCE)
        if not is_soft and intno >= 0x10:
            # Code auto-modifié (ex. émulateur 8087 de Microsoft C qui remplace
            # "INT 3xh" par la vraie instruction FPU) : Unicorn a exécuté une
            # traduction périmée. On vide le cache et on ré-exécute.
            self.mu.ctl_remove_cache(lin - 16, lin + 16)
            self.setreg(UC_X86_REG_IP, (ip - 2) & 0xFFFF)
            return
        if not in_stub:
            vec_off, vec_seg = self.r16(intno * 4), self.r16(intno * 4 + 2)
            hooked = not (vec_seg == STUB_SEG and vec_off == intno * 4)
            if not is_soft and not hooked:
                # Exception processeur (division par zéro...) non gérée par le
                # programme : DOS afficherait un message et arrêterait tout.
                msg = "Divide overflow" if intno == 0 else f"Exception processeur {intno:02X}h"
                self._out(f"\r\n*** {msg} à {cs:04X}:{ip:04X} ***\r\n".encode('cp437', 'replace'))
                self._stop(255)
                return
            if hooked:
                # Vecteur détourné par le programme : simuler INT réel
                sp = self.reg(UC_X86_REG_SP)
                ss = self.reg(UC_X86_REG_SS)
                fl = self.reg(UC_X86_REG_FLAGS)
                sp = (sp - 6) & 0xFFFF
                base = ss << 4
                self.w16(base + sp, ip)
                self.w16(base + ((sp + 2) & 0xFFFF), cs)
                self.w16(base + ((sp + 4) & 0xFFFF), fl)
                self.setreg(UC_X86_REG_SP, sp)
                self.setreg(UC_X86_REG_FLAGS, fl & ~0x0300)
                # La détection de code auto-modifié d'Unicorn n'est pas fiable
                # en mode réel (overlays recopiés par UDI, émulateur 8087 de
                # Microsoft C...) : on vide le cache de traduction à chaque
                # appel au moniteur UDI (INT C3h, chargement d'overlays) et à
                # chaque instruction flottante émulée (INT 34h-3Eh).
                if 0x34 <= intno <= 0x3E or intno in self.flush_vectors:
                    self._flush_tb()
                # Écriture CS:IP dans le hook : Unicorn reprend à la nouvelle
                # adresse (ne pas appeler emu_stop : l'exception serait rejouée).
                self.setreg(UC_X86_REG_CS, vec_seg)
                self.setreg(UC_X86_REG_IP, vec_off)
                return
        if time.time() - self._t0 > self.timeout:
            self._out("\r\n*** Délai d'exécution dépassé ***\r\n".encode('cp437', 'replace'))
            self._stop(255)
            return
        if self.cancel_check is not None and self.cancel_check():
            self._out("\r\n*** Compilation interrompue par l'utilisateur ***\r\n".encode('cp437', 'replace'))
            self._stop(254)
            return
        if intno in (0x1A, 0x21, 0x16, 0x28):
            self._tick_bios()
        handler = getattr(self, f"_int{intno:02x}", None)
        if self.trace_int:
            ah = self.reg(UC_X86_REG_AH)
            sys.stderr.write(f"INT {intno:02X} AH={ah:02X} @{cs:04X}:{ip:04X}\n")
        if handler is None:
            return            # ignoré (IRET du stub)
        try:
            handler()
        except DosExit as e:
            self._stop(e.code)
        except DosError as e:
            code = DOS_ERR.get(str(e), 5)
            self._err(code)
        if in_stub:
            # Appel enchaîné par un programme qui a détourné le vecteur (PUSHF ; CALL FAR vers le vecteur d'origine,
            # ex. MCOvml) : l'IRET du stub reprend les drapeaux empilés par l'appelant. Comme le vrai DOS, on reporte
            # dans ces drapeaux empilés le résultat de la fonction (CF = erreur, ZF), sinon une erreur passe pour un
            # succès (ouverture de SCO.MCO ratée prise pour le handle 3 : « First separator not found »).
            ss, sp = self.reg(UC_X86_REG_SS), self.reg(UC_X86_REG_SP)
            a = (ss << 4) + ((sp + 4) & 0xFFFF)
            fl = self.reg(UC_X86_REG_FLAGS)
            self.w16(a, (self.r16(a) & ~0x0041) | (fl & 0x0041))
        # Si on est hors stub (INT intercepté directement), IP est déjà après INT.

    # ------------------------------------------------------------------
    # Console
    # ------------------------------------------------------------------
    def _out(self, b: bytes):
        self.output += b
        if self.echo:
            try:
                self.echo(b.decode('cp437', errors='replace'))
            except Exception:
                pass

    def _getch(self):
        if self.stdin:
            return self.stdin.pop(0)
        self._input_starved()
        return None

    def _input_starved(self):
        """Le programme attend une saisie clavier alors qu'il n'y en a plus :
        en mode automatique, on l'arrête au lieu de boucler indéfiniment."""
        self._starved = getattr(self, '_starved', 0) + 1
        if self._starved > 200:
            self._out("\r\n*** Le programme attend une saisie clavier : arrêt ***\r\n"
                      .encode('cp437', 'replace'))
            raise DosExit(253)

    # ------------------------------------------------------------------
    # Interruptions BIOS
    # ------------------------------------------------------------------
    def _int10(self):
        ah = self.reg(UC_X86_REG_AH)
        if ah == 0x0E:
            self._out(bytes([self.reg(UC_X86_REG_AL)]))
        elif ah == 0x0F:
            self.setreg(UC_X86_REG_AX, 0x5003)
            self.setreg(UC_X86_REG_BH, 0)
        elif ah == 0x03:
            self.setreg(UC_X86_REG_DX, 0)
            self.setreg(UC_X86_REG_CX, 0x0607)
        elif ah == 0x09 or ah == 0x0A:
            ch = bytes([self.reg(UC_X86_REG_AL)]) * max(1, self.reg(UC_X86_REG_CX))
            self._out(ch)
        elif ah == 0x08:
            self.setreg(UC_X86_REG_AX, 0x0720)
        elif ah == 0x12:
            self.setreg(UC_X86_REG_BL, 0x10)

    def _int11(self):
        self.setreg(UC_X86_REG_AX, 0x0021)

    def _int12(self):
        self.setreg(UC_X86_REG_AX, 640)

    def _int15(self):
        ah = self.reg(UC_X86_REG_AH)
        if ah == 0x88:
            self.setreg(UC_X86_REG_AX, 0)
            self._set_cf(False)
        else:
            self.setreg(UC_X86_REG_AH, 0x86)
            self._set_cf(True)

    def _int16(self):
        ah = self.reg(UC_X86_REG_AH) & 0xEF
        if ah == 0x00:
            c = self._getch()
            if c is None:
                c = 0x1B  # ESC si plus de saisie
            if c == 0x0A:
                c = 0x0D
            self.setreg(UC_X86_REG_AX, (0x1C << 8 | c) if c == 13 else c)
        elif ah == 0x01:
            fl = self.reg(UC_X86_REG_FLAGS)
            if self.stdin:
                c = self.stdin[0]
                self.setreg(UC_X86_REG_AX, c)
                self.setreg(UC_X86_REG_FLAGS, fl & ~ZF)
            else:
                self.setreg(UC_X86_REG_FLAGS, fl | ZF)
        elif ah == 0x02:
            self.setreg(UC_X86_REG_AL, 0)

    def _int1a(self):
        ah = self.reg(UC_X86_REG_AH)
        if ah == 0:
            now = self.now()
            secs = now.hour * 3600 + now.minute * 60 + now.second + now.microsecond / 1e6
            ticks = int(secs * 18.2065)
            self.setreg(UC_X86_REG_CX, ticks >> 16)
            self.setreg(UC_X86_REG_DX, ticks & 0xFFFF)
            self.setreg(UC_X86_REG_AL, 0)

    def _int20(self):
        raise DosExit(0)

    def _int2f(self):
        ax = self.reg(UC_X86_REG_AX)
        if ax == 0x4300:     # XMS absent
            self.setreg(UC_X86_REG_AL, 0)

    def _int33(self):
        self.setreg(UC_X86_REG_AX, 0)

    def _int67(self):
        self.setreg(UC_X86_REG_AH, 0x84)

    # ------------------------------------------------------------------
    # INT 21h
    # ------------------------------------------------------------------
    def _int21(self):
        ah = self.reg(UC_X86_REG_AH)
        fn = getattr(self, f"_dos{ah:02x}", None)
        if fn is None:
            if self.trace_int:
                sys.stderr.write(f"  DOS fonction {ah:02X}h non gérée\n")
            self._err(1)
            return
        fn()

    def _ds_dx(self):
        return self.reg(UC_X86_REG_DS), self.reg(UC_X86_REG_DX)

    def _dos00(self):
        raise DosExit(0)

    def _dos01(self):
        c = self._getch()
        c = 0x0D if c in (None, 0x0A) else c
        self._out(bytes([c]))
        self.setreg(UC_X86_REG_AL, c)

    def _dos02(self):
        self._out(bytes([self.reg(UC_X86_REG_DL)]))

    def _dos06(self):
        dl = self.reg(UC_X86_REG_DL)
        if dl != 0xFF:
            self._out(bytes([dl]))
        else:
            fl = self.reg(UC_X86_REG_FLAGS)
            c = self._getch()
            if c is None:
                self.setreg(UC_X86_REG_AL, 0)
                self.setreg(UC_X86_REG_FLAGS, fl | ZF)
            else:
                self.setreg(UC_X86_REG_AL, 0x0D if c == 0x0A else c)
                self.setreg(UC_X86_REG_FLAGS, fl & ~ZF)

    def _dos07(self):
        c = self._getch()
        self.setreg(UC_X86_REG_AL, 0x0D if c in (None, 0x0A) else c)

    _dos08 = _dos07

    def _dos09(self):
        ds, dx = self._ds_dx()
        a = (ds << 4) + dx
        data = self.rd(a, 4096)
        i = data.find(b'$')
        self._out(data[:i if i >= 0 else 0])
        self.setreg(UC_X86_REG_AL, 0x24)

    def _dos0a(self):
        ds, dx = self._ds_dx()
        a = (ds << 4) + dx
        maxc = self.r8(a)
        line = self._readline()[:max(0, maxc - 1)]
        self._out(line + b'\r\n')
        self.wr(a + 1, bytes([len(line)]) + line + b'\r')

    def _readline(self):
        if not self.stdin:
            self._input_starved()
        out = bytearray()
        while self.stdin:
            c = self.stdin.pop(0)
            if c == 0x0D:
                if self.stdin[:1] == b'\n':
                    self.stdin.pop(0)
                break
            if c == 0x0A:
                break
            out.append(c)
        return bytes(out)

    def _dos0b(self):
        # Mode batch : jamais de touche « en attente » (sinon les programmes
        # croient à un Ctrl-C / une interruption utilisateur).
        self.setreg(UC_X86_REG_AL, 0)

    def _dos0c(self):
        al = self.reg(UC_X86_REG_AL)       # vide le tampon clavier puis appelle AL
        if al in (1, 6, 7, 8, 0x0A):
            self.setreg(UC_X86_REG_AH, al)
            self._int21()

    def _dos0d(self):
        pass

    def _dos0e(self):
        dl = self.reg(UC_X86_REG_DL)
        letter = chr(65 + dl)
        if letter in self.drives:
            self.cur_drive = letter
        self.setreg(UC_X86_REG_AL, 26)

    def _dos19(self):
        self.setreg(UC_X86_REG_AL, ord(self.cur_drive) - 65)

    def _dos1a(self):
        ds, dx = self._ds_dx()
        self.dta_seg, self.dta_off = ds, dx
        self.dta = (ds << 4) + dx

    def _dos25(self):
        al = self.reg(UC_X86_REG_AL)
        ds, dx = self._ds_dx()
        self.w16(al * 4, dx)
        self.w16(al * 4 + 2, ds)

    def _dos29(self):
        # Parse filename en FCB (simplifié)
        ds, si = self.reg(UC_X86_REG_DS), self.reg(UC_X86_REG_SI)
        es, di = self.reg(UC_X86_REG_ES), self.reg(UC_X86_REG_DI)
        s = self.rd((ds << 4) + si, 128)
        i = 0
        while i < len(s) and s[i] in b' \t':
            i += 1
        j = i
        while j < len(s) and s[j] not in b' \t\r\0,;=+/"[]|<>':
            j += 1
        name = s[i:j].decode('latin-1')
        self._fcb_parse((es << 4) + di, name)
        self.setreg(UC_X86_REG_SI, (si + j) & 0xFFFF)
        self.setreg(UC_X86_REG_AL, 0)

    def _dos2a(self):
        d = self.now().date()
        self.setreg(UC_X86_REG_CX, d.year)
        self.setreg(UC_X86_REG_DH, d.month)
        self.setreg(UC_X86_REG_DL, d.day)
        self.setreg(UC_X86_REG_AL, d.isoweekday() % 7)

    def _dos2b(self):
        self.setreg(UC_X86_REG_AL, 0)

    def _dos2c(self):
        t = self.now()
        self.setreg(UC_X86_REG_CH, t.hour)
        self.setreg(UC_X86_REG_CL, t.minute)
        self.setreg(UC_X86_REG_DH, t.second)
        self.setreg(UC_X86_REG_DL, t.microsecond // 10000)

    def _dos2d(self):
        self.setreg(UC_X86_REG_AL, 0)

    def _dos2e(self):
        self.verify = self.reg(UC_X86_REG_AL)

    def _dos2f(self):
        self.setreg(UC_X86_REG_ES, self.dta_seg)
        self.setreg(UC_X86_REG_BX, self.dta_off)

    def _dos30(self):
        self.setreg(UC_X86_REG_AX, 0x1E03)   # DOS 3.30
        self.setreg(UC_X86_REG_BX, 0)
        self.setreg(UC_X86_REG_CX, 0)

    def _dos33(self):
        al = self.reg(UC_X86_REG_AL)
        if al == 0:
            self.setreg(UC_X86_REG_DL, self.ctrl_break)
        elif al == 1:
            self.ctrl_break = self.reg(UC_X86_REG_DL)
        elif al == 5:
            self.setreg(UC_X86_REG_DL, 3)

    def _dos35(self):
        al = self.reg(UC_X86_REG_AL)
        self.setreg(UC_X86_REG_BX, self.r16(al * 4))
        self.setreg(UC_X86_REG_ES, self.r16(al * 4 + 2))

    def _dos36(self):
        self.setreg(UC_X86_REG_AX, 64)       # secteurs/cluster
        self.setreg(UC_X86_REG_BX, 0x7FFF)   # clusters libres
        self.setreg(UC_X86_REG_CX, 512)
        self.setreg(UC_X86_REG_DX, 0xFFFF)

    def _dos37(self):
        if self.reg(UC_X86_REG_AL) == 0:
            self.setreg(UC_X86_REG_DL, ord('/'))
            self.setreg(UC_X86_REG_AL, 0)
        else:
            self.setreg(UC_X86_REG_AL, 0)

    def _dos38(self):
        ds, dx = self._ds_dx()
        info = bytearray(34)
        struct.pack_into('<H', info, 0, 1)        # format date européen
        info[2:4] = b'$\0'
        info[7:9] = b'.\0'
        info[9:11] = b',\0'
        info[11:13] = b'/\0'
        info[13:15] = b':\0'
        self.wr((ds << 4) + dx, info)
        self.setreg(UC_X86_REG_BX, 33)
        self._ok()

    def _dos39(self):
        p = self.asciiz(*self._ds_dx()).decode('latin-1')
        os.makedirs(self.host_path(p), exist_ok=True)
        self._ok()

    def _dos3a(self):
        p = self.asciiz(*self._ds_dx()).decode('latin-1')
        try:
            os.rmdir(self.host_path(p, True))
            self._ok()
        except OSError:
            self._err(5)

    def _dos3b(self):
        p = self.asciiz(*self._ds_dx()).decode('latin-1')
        full = self.dos_full(p)
        hp = self.host_path(full, True)
        if not os.path.isdir(hp):
            self._err(3)
            return
        comps = [self.dos83(c) for c in full[3:].split('\\') if c]
        self.cwd[full[0]] = '\\' + '\\'.join(comps)
        self._ok()

    def _new_handle(self, h):
        n = 5
        while n in self.handles:
            n += 1
        if n > 254:
            raise DosError('EMFILE')
        self.handles[n] = h
        return n

    def _open_special(self, name):
        base = name.upper().rstrip(':')
        base = base.rsplit('\\', 1)[-1]
        if base in ('CON',):
            return _Handle('con_out')
        if base in ('NUL',):
            return _Handle('null')
        if base in ('PRN', 'LPT1', 'LPT2', 'AUX', 'COM1', 'COM2'):
            return _Handle('null')
        return None

    def _dos3c(self):
        p = self.asciiz(*self._ds_dx()).decode('latin-1')
        sp = self._open_special(p)
        if sp:
            self._ok(self._new_handle(sp))
            return
        hp = self.host_path(p)
        try:
            f = open(hp, 'w+b')
        except OSError:
            self._err(5)
            return
        self._ok(self._new_handle(_Handle('file', f, hp)))

    def _dos3d(self):
        p = self.asciiz(*self._ds_dx()).decode('latin-1')
        mode = self.reg(UC_X86_REG_AL) & 3
        sp = self._open_special(p)
        if sp:
            if sp.kind == 'con_out' and mode == 0:
                sp = _Handle('con_in')
            self._ok(self._new_handle(sp))
            return
        try:
            hp = self.host_path(p, must_exist=True)
        except DosError as e:
            self._err(DOS_ERR[str(e)])
            return
        if os.path.isdir(hp):
            self._err(5)
            return
        try:
            f = open(hp, 'rb' if mode == 0 else 'r+b')
        except OSError:
            self._err(5)
            return
        self._ok(self._new_handle(_Handle('file', f, hp)))

    def _dos3e(self):
        bx = self.reg(UC_X86_REG_BX)
        h = self.handles.pop(bx, None)
        if h is None:
            self._err(6)
            return
        if h.kind == 'file' and h.f:
            still = any(o.f is h.f for o in self.handles.values())
            if not still:
                h.f.close()
        self._ok()

    def _dos3f(self):
        bx, cx = self.reg(UC_X86_REG_BX), self.reg(UC_X86_REG_CX)
        h = self.handles.get(bx)
        if h is None:
            self._err(6)
            return
        ds, dx = self._ds_dx()
        if h.kind == 'file':
            data = h.f.read(cx)
        elif h.kind == 'con_in' or (h.kind == 'con_out' and bx == 0):
            line = self._readline()
            data = (line + b'\r\n')[:cx] if (line or self.stdin) else b''
            if data:
                self._out(data)
        else:
            data = b''
        a = (ds << 4) + dx
        self.wr(a, data)
        if data:
            # Les données lues peuvent être du code (overlays) : invalider
            # les traductions Unicorn de cette zone.
            self.mu.ctl_remove_cache(a & ~0xFFF, (a + len(data) + 0xFFF) & ~0xFFF)
            if h.kind == 'file' and str(h.path or '').upper().endswith(('.EXE', '.OVL', '.COM')):
                # Overlay lu dans un tampon puis recopié ailleurs (mémoire virtuelle de MCOvml) : la recopie n'est
                # pas vue par Unicorn, qui exécuterait l'ancien code (« run-time error R6003 ») : tout le cache.
                self._flush_tb()
        self._ok(len(data))

    def _dos40(self):
        bx, cx = self.reg(UC_X86_REG_BX), self.reg(UC_X86_REG_CX)
        h = self.handles.get(bx)
        if h is None:
            self._err(6)
            return
        ds, dx = self._ds_dx()
        data = self.rd((ds << 4) + dx, cx)
        if h.kind == 'file':
            if cx == 0:
                h.f.truncate()
            else:
                h.f.write(data)
        elif h.kind == 'con_out':
            self._out(data)
        self._ok(cx)

    def _dos41(self):
        p = self.asciiz(*self._ds_dx()).decode('latin-1')
        try:
            hp = self.host_path(p, must_exist=True)
            os.remove(hp)
            self._ok()
        except DosError as e:
            self._err(DOS_ERR[str(e)])
        except OSError:
            self._err(5)

    def _dos42(self):
        bx = self.reg(UC_X86_REG_BX)
        h = self.handles.get(bx)
        if h is None:
            self._err(6)
            return
        off = (self.reg(UC_X86_REG_CX) << 16) | self.reg(UC_X86_REG_DX)
        if off & 0x80000000:
            off -= 1 << 32
        whence = self.reg(UC_X86_REG_AL)
        if h.kind != 'file':
            self.setreg(UC_X86_REG_DX, 0)
            self._ok(0)
            return
        h.f.seek(off, whence)
        pos = h.f.tell()
        self.setreg(UC_X86_REG_DX, pos >> 16)
        self._ok(pos & 0xFFFF)

    def _dos43(self):
        p = self.asciiz(*self._ds_dx()).decode('latin-1')
        try:
            hp = self.host_path(p, must_exist=True)
        except DosError as e:
            self._err(DOS_ERR[str(e)])
            return
        if self.reg(UC_X86_REG_AL) == 0:
            self.setreg(UC_X86_REG_CX, 0x10 if os.path.isdir(hp) else 0x20)
        self._ok()

    def _dos44(self):
        al, bx = self.reg(UC_X86_REG_AL), self.reg(UC_X86_REG_BX)
        if al == 0:
            h = self.handles.get(bx)
            if h is None:
                self._err(6)
                return
            if h.kind == 'file':
                info = 0x0002
            elif h.kind == 'null':
                info = 0x8084
            else:
                info = 0x80D3 if bx != 0 else 0x80D3
            self.setreg(UC_X86_REG_DX, info)
            self._ok(info)
        elif al == 1:
            self._ok()
        elif al in (6, 7):
            self.setreg(UC_X86_REG_AL, 0xFF)
            self._set_cf(False)
        elif al == 8:
            self._ok(1)
        elif al == 9:
            self.setreg(UC_X86_REG_DX, 0)
            self._ok()
        else:
            self._err(1)

    def _dos45(self):
        bx = self.reg(UC_X86_REG_BX)
        h = self.handles.get(bx)
        if h is None:
            self._err(6)
            return
        self._ok(self._new_handle(h))

    def _dos46(self):
        bx, cx = self.reg(UC_X86_REG_BX), self.reg(UC_X86_REG_CX)
        h = self.handles.get(bx)
        if h is None:
            self._err(6)
            return
        self.handles[cx] = h
        self._ok()

    def _dos47(self):
        dl = self.reg(UC_X86_REG_DL)
        drv = self.cur_drive if dl == 0 else chr(64 + dl)
        p = '\\'.join(self.dos83(c) for c in self.cwd.get(drv, '\\').split('\\') if c).encode('latin-1')
        ds, si = self.reg(UC_X86_REG_DS), self.reg(UC_X86_REG_SI)
        self.wr((ds << 4) + si, p + b'\0')
        self._ok(0x0100)

    def _dos48(self):
        bx = self.reg(UC_X86_REG_BX)
        seg, largest = self.dos_alloc(bx, self.psp)
        if seg is None:
            self.setreg(UC_X86_REG_BX, largest)
            self._err(8)
        else:
            self._ok(seg)

    def _dos49(self):
        if self.dos_free(self.reg(UC_X86_REG_ES)):
            self._ok()
        else:
            self._err(9)

    def _dos4a(self):
        ok, avail = self.dos_resize(self.reg(UC_X86_REG_ES), self.reg(UC_X86_REG_BX))
        if ok:
            self._ok()
        else:
            self.setreg(UC_X86_REG_BX, avail)
            self._err(8)

    def _dos4b(self):
        """EXEC : délégué à exec_hook (COMMAND.COM interne ou programme fils)."""
        if self.reg(UC_X86_REG_AL) != 0 or self.exec_hook is None:
            self._err(1)
            return
        prog = self.asciiz(*self._ds_dx()).decode('latin-1')
        es, bx = self.reg(UC_X86_REG_ES), self.reg(UC_X86_REG_BX)
        pb = (es << 4) + bx
        toff, tseg = self.r16(pb + 2), self.r16(pb + 4)
        ta = (tseg << 4) + toff
        n = self.r8(ta)
        tail = self.rd(ta + 1, n).decode('latin-1')
        try:
            code = self.exec_hook(self, prog, tail)
        except DosError as e:
            self._err(DOS_ERR.get(str(e), 2))
            return
        self.child_code = code & 0xFF
        self._ok(0)

    def _dos4c(self):
        raise DosExit(self.reg(UC_X86_REG_AL))

    def _dos4d(self):
        self._ok(self.child_code)

    def _dos4e(self):
        import fnmatch
        pat = self.asciiz(*self._ds_dx()).decode('latin-1')
        full = self.dos_full(pat)
        d, _, mask = full.rpartition('\\')
        try:
            hd = self.host_path(d + '\\', True) if len(d) > 2 else self.drives[d[0]]
        except DosError:
            self._err(3)
            return
        attr = self.reg(UC_X86_REG_CX)
        m = mask.upper()
        if '.' not in m:
            m += '.'
        entries = []
        try:
            names = sorted(os.listdir(hd))
        except OSError:
            names = []
        for n in names:
            un = n.upper()
            cmp = un if '.' in un else un + '.'
            if fnmatch.fnmatch(cmp, m.replace('????????', '*').replace('???', '*')) or \
                    fnmatch.fnmatch(cmp, m):
                p = os.path.join(hd, n)
                isdir = os.path.isdir(p)
                if isdir and not (attr & 0x10):
                    continue
                entries.append((un, p, isdir))
        self.find_state[self.dta] = entries
        self._find_next()

    def _find_next(self):
        entries = self.find_state.get(self.dta) or []
        if not entries:
            self._err(18)
            return
        un, p, isdir = entries.pop(0)
        st = os.stat(p)
        t = _dt.datetime.fromtimestamp(st.st_mtime)
        ftime = (t.hour << 11) | (t.minute << 5) | (t.second // 2)
        fdate = ((t.year - 1980) << 9) | (t.month << 5) | t.day
        rec = bytearray(43)
        rec[21] = 0x10 if isdir else 0x20
        struct.pack_into('<HHI', rec, 22, ftime, fdate, min(st.st_size, 0xFFFFFFFF))
        nm = un.encode('latin-1')[:12]
        rec[30:30 + len(nm)] = nm
        self.wr(self.dta, rec)
        self._ok(0)

    def _dos4f(self):
        self._find_next()

    def _dos50(self):
        self.psp = self.reg(UC_X86_REG_BX)

    def _dos51(self):
        self.setreg(UC_X86_REG_BX, self.psp)

    _dos62 = _dos51

    def _dos54(self):
        self.setreg(UC_X86_REG_AL, self.verify)

    def _dos56(self):
        src = self.asciiz(*self._ds_dx()).decode('latin-1')
        dst = self.asciiz(self.reg(UC_X86_REG_ES), self.reg(UC_X86_REG_DI)).decode('latin-1')
        try:
            hs = self.host_path(src, True)
            hd = self.host_path(dst)
            if os.path.exists(hd):
                self._err(5)
                return
            os.rename(hs, hd)
            self._ok()
        except DosError as e:
            self._err(DOS_ERR[str(e)])

    def _dos57(self):
        bx = self.reg(UC_X86_REG_BX)
        h = self.handles.get(bx)
        if h is None or h.kind != 'file':
            self.setreg(UC_X86_REG_CX, 0)
            self.setreg(UC_X86_REG_DX, 0x21)
            self._ok()
            return
        if self.reg(UC_X86_REG_AL) == 0:
            h.f.flush()
            t = _dt.datetime.fromtimestamp(os.fstat(h.f.fileno()).st_mtime)
            self.setreg(UC_X86_REG_CX, (t.hour << 11) | (t.minute << 5) | (t.second // 2))
            self.setreg(UC_X86_REG_DX, ((t.year - 1980) << 9) | (t.month << 5) | t.day)
        self._ok()

    def _dos58(self):
        al = self.reg(UC_X86_REG_AL)
        if al == 0:
            self._ok(0)
        else:
            self._ok()

    def _dos59(self):
        self.setreg(UC_X86_REG_AX, 2)
        self.setreg(UC_X86_REG_BX, 0x0101)
        self.setreg(UC_X86_REG_CH, 1)

    def _dos5a(self):
        """Création d'un fichier temporaire unique (le nom est ajouté au chemin)."""
        ds, dx = self._ds_dx()
        base = self.asciiz(ds, dx).decode('latin-1')
        if base and not base.endswith('\\'):
            base += '\\'
        n = 0
        while True:
            name = f"MTC{os.getpid() % 1000:03d}{n:02d}.TMP"[-12:]
            hp = self.host_path(base + name)
            if not os.path.exists(hp):
                break
            n += 1
        f = open(hp, 'w+b')
        self.wr((ds << 4) + dx + len(base), (base + name).encode('latin-1')[len(base):] + b'\0')
        self.temp_files.append(hp)
        self._ok(self._new_handle(_Handle('file', f, hp)))

    def _dos5b(self):
        p = self.asciiz(*self._ds_dx()).decode('latin-1')
        hp = self.host_path(p)
        if os.path.exists(hp):
            self._err(80)
            return
        self._dos3c()

    def _dos60(self):
        p = self.asciiz(self.reg(UC_X86_REG_DS), self.reg(UC_X86_REG_SI)).decode('latin-1')
        full = self.dos_full(p).upper().encode('latin-1')
        self.wr((self.reg(UC_X86_REG_ES) << 4) + self.reg(UC_X86_REG_DI), full + b'\0')
        self._ok()

    def _dos63(self):
        self._err(1)

    def _dos66(self):
        self.setreg(UC_X86_REG_BX, 437)
        self.setreg(UC_X86_REG_DX, 437)
        self._ok()

    def _dos67(self):
        self._ok()

    def _dos68(self):
        h = self.handles.get(self.reg(UC_X86_REG_BX))
        if h and h.kind == 'file':
            h.f.flush()
        self._ok()


def run_dos(drives, cwd, prog, args="", stdin=b"", env=None, echo=None, timeout=600.0,
            mounts=None, exec_hook=None):
    """Exécute un programme DOS et renvoie (code_retour, sortie_console)."""
    m = DosMachine(drives, cwd=cwd, stdin=stdin, env=env, echo=echo, timeout=timeout,
                   mounts=mounts, exec_hook=exec_hook)
    m.load(prog, args)
    code = m.run()
    return code, m.output.decode('cp437', errors='replace')
