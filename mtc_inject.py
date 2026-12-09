"""Injection d'un programme compilé (.HEX) dans un MTC90 par liaison série : partie logique (sans Qt, testable).

Procédure du service (« Transfert de programme sur MTC90 avec Hyperterminal », 17/03/09), faite d'habitude avec
Tera Term (Fichier > Envoyer un fichier) :
  Entrée                 -> « Mon> »
  ST + Entrée            -> « Are you sure to stopped MTC (Y/N)? »    Y  -> « MTC STOPPED » puis « Mon> »
  LO + Entrée            -> « 1.NVR(Défaut)  2.Flash Memory »         2
                         -> « Erase flash memory (Y/N)? »             Y
                         -> « Are you sure (Y/N)? »                   Y  -> effacement, puis « Waiting »
  envoi du .HEX (texte)  -> « Download started » … « Download finished »
  puis : débrancher le PC de l'automate et redémarrer le MTC.
Liaison : 9600 bauds, 8 bits, sans parité, 1 bit d'arrêt, sans contrôle de flux (RTS et DTR actifs).
"""
import datetime
import os
import re

BAUD = 9600
SERIAL_TEXT = "9600 bauds, 8 bits, sans parité, 1 bit d'arrêt, sans contrôle de flux"
BYTES_PER_SECOND = BAUD / 10.0          # 1 bit de départ + 8 bits + 1 bit d'arrêt

FILE = object()                          # marqueur : envoyer le fichier .HEX

# Question oui / non du moniteur : « (Y/N) » ou « ( Y / [N] ) » selon la version (vu sur MTC955, 04/11/2026)
YN = r"\(\s*\[?\s*Y\s*\]?\s*/\s*\[?\s*N\s*\]?\s*\)"

# (identifiant, texte envoyé, réponse attendue, délai maximal en s, relances, texte d'une relance)
# Les choix (2, Y) sont pris dès la touche ; ST et LO sont suivis d'Entrée.
SCRIPT = [
    ("prompt", "\r", r"Mon>", 4.0, 3, "\r"),
    ("stop", "ST\r", YN, 10.0, 0, ""),
    # « MTC STOPPED » ; automate déjà arrêté : le moniteur redémarre (« Press any terminal key for monitor mode »)
    ("stop_yes", "Y", r"STOP|Press any|monitor mode", 15.0, 0, ""),
    ("prompt2", "\r", r"Mon>", 6.0, 2, "\r"),
    ("load", "LO\r", r"Flash|NVR", 10.0, 0, ""),
    ("flash", "2", YN, 10.0, 0, ""),
    ("erase", "Y", YN, 10.0, 0, ""),
    ("erase_yes", "Y", r"Waiting", 240.0, 0, ""),
    ("send", FILE, r"Download\s+started", 30.0, 0, ""),
    ("finish", None, r"Download\s+finished", None, 0, ""),
]
STEP_IDS = [s[0] for s in SCRIPT]


def bytes_received(text):
    """Nombre d'octets annoncé par le moniteur après « Download finished » (« 31997 bytes received »), sinon None."""
    m = None
    for m in re.finditer(r"(\d+)\s*bytes\s+received", text or "", re.I):
        pass
    return int(m.group(1)) if m else None


def hex_path_for(mtc_path):
    """Fichier .HEX du programme (même dossier, même nom, casse indifférente) ou None."""
    folder = os.path.dirname(os.path.abspath(mtc_path))
    stem = os.path.splitext(os.path.basename(mtc_path))[0].upper()
    try:
        names = os.listdir(folder)
    except OSError:
        return None
    for n in names:
        base, ext = os.path.splitext(n)
        if ext.upper() == ".HEX" and base.upper() == stem:
            return os.path.join(folder, n)
    return None


def is_mtc90(path):
    """Programme d'un MTC90 : un dossier du chemin s'appelle MTC90 (…\\V30_root\\mtc90\\APPLI\\MTCxxx\\…)."""
    parts = re.split(r"[\\/]", os.path.abspath(path or "").upper())
    return "MTC90" in parts[:-1]


def check_hex(path):
    """Contrôle du format Intel HEX : {ok, errors [(ligne, texte)], records, data_bytes, size}.
    Chaque enregistrement : « : », longueur, adresse, type (00 à 05), données, somme de contrôle ; fin par 01."""
    out = {"ok": False, "errors": [], "records": 0, "data_bytes": 0, "size": 0}
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        out["errors"].append((0, str(e)))
        return out
    out["size"] = len(raw)
    eof_line = None
    for n, line in enumerate(raw.splitlines(), 1):
        s = line.strip()
        if not s or s == b"\x1a":
            continue
        if eof_line is not None:
            out["errors"].append((n, "données après l'enregistrement de fin"))
            break
        if not s.startswith(b":"):
            out["errors"].append((n, "la ligne ne commence pas par « : »"))
            continue
        try:
            data = bytes.fromhex(s[1:].decode("ascii"))
        except (ValueError, UnicodeDecodeError):
            out["errors"].append((n, "caractère non hexadécimal"))
            continue
        if len(data) < 5 or len(data) != data[0] + 5:
            out["errors"].append((n, "longueur incorrecte"))
            continue
        if sum(data) & 0xFF:
            out["errors"].append((n, "somme de contrôle fausse"))
            continue
        rtype = data[3]
        if rtype > 5:
            out["errors"].append((n, f"type d'enregistrement inconnu ({rtype:02X})"))
            continue
        out["records"] += 1
        if rtype == 0:
            out["data_bytes"] += data[0]
        elif rtype == 1:
            eof_line = n
        if len(out["errors"]) >= 20:
            break
    if eof_line is None and not out["errors"]:
        out["errors"].append((0, "enregistrement de fin (:00000001FF) absent"))
    out["ok"] = not out["errors"] and out["data_bytes"] > 0
    if not out["errors"] and not out["data_bytes"]:
        out["errors"].append((0, "aucune donnée"))
    return out


def transfer_seconds(size):
    """Durée de l'envoi d'un fichier de `size` octets à 9600 bauds."""
    return size / BYTES_PER_SECOND


class Injector:
    """Dialogue avec le moniteur du MTC90, sans port : on lui donne le temps et le texte reçu, il rend des actions.
    Actions : ("send", bytes), ("send_file",), ("step", identifiant), ("done",), ("fail", identifiant, détail).
    Après ("send_file",), appeler file_sent(t) quand le dernier octet est parti."""

    def __init__(self, file_size):
        self.file_size = file_size
        self.i = -1
        self.buf = ""
        self.deadline = None
        self.retries = 0
        self.state = "idle"                  # idle, run, done, fail
        self.sending = False

    def _enter(self, i, now):
        self.i = i
        sid, send, _exp, timeout, retries, _again = SCRIPT[i]
        self.retries = retries
        acts = [("step", sid)]
        if send is FILE:
            self.sending = True
            acts.append(("send_file",))
            # « Download started » arrive dès les premières lignes
            self.deadline = now + timeout
        elif send is None:
            # fin attendue : durée restante de l'envoi + marge (fixée à file_sent)
            self.deadline = None
        else:
            if send:
                acts.append(("send", send.encode("ascii")))
            self.deadline = now + timeout
        return acts + self._match(now)

    def start(self, now):
        self.state = "run"
        self.buf = ""
        return self._enter(0, now)

    def file_sent(self, now):
        """Dernier octet du .HEX parti : « Download finished » attendu sous peu."""
        self.sending = False
        if self.state == "run" and SCRIPT[self.i][0] == "finish":
            self.deadline = now + 60.0
        return []

    def _match(self, now):
        if self.state != "run":
            return []
        pattern = SCRIPT[self.i][2]
        m = re.search(pattern, self.buf, re.I | re.S)
        if not m:
            return []
        self.buf = self.buf[m.end():]
        if self.i + 1 >= len(SCRIPT):
            self.state = "done"
            return [("done",)]
        acts = self._enter(self.i + 1, now)
        if SCRIPT[self.i][0] == "finish" and not self.sending:
            self.deadline = now + 60.0
        return acts

    def feed(self, text, now):
        if self.state != "run":
            return []
        self.buf += text
        if len(self.buf) > 20000:
            self.buf = self.buf[-20000:]
        return self._match(now)

    def tick(self, now):
        if self.state != "run" or self.deadline is None or now < self.deadline:
            return []
        sid, _send, _exp, timeout, _r, again = SCRIPT[self.i]
        if self.retries > 0 and again:
            self.retries -= 1
            self.deadline = now + timeout
            return [("send", again.encode("ascii"))]
        self.state = "fail"
        return [("fail", sid, self.buf[-200:])]

    def abort(self):
        self.state = "fail"


# Mémoire FLASH du MTC90 pour le programme MTC et les routines : 6000:0H – 7FFF:FH (manuel MTC90 §3.8)
FLASH_LO, FLASH_HI = 0x60000, 0x7FFFF


def check_mtc90_memory(path):
    """Le .HEX tient-il dans la FLASH du MTC90 ? None si oui (ou si le fichier n'a pas de données), sinon le texte
    de l'erreur (adresses hors zone, .HEX compilé pour un MTC80 ou un MTC86)."""
    import eprom
    rng = eprom.hex_range(path)
    if rng is None:
        return None
    lo, hi, _n = rng
    if FLASH_LO <= lo and hi <= FLASH_HI:
        return None
    where = f"{lo:X}H – {hi:X}H"
    if lo in (0x8000, 0x80000, 0xC0000):
        return f"adresses {where} : ce .HEX est celui d'un MTC80 ou d'un MTC86, pas d'un MTC90"
    if lo >= FLASH_LO and hi > FLASH_HI:
        return (f"adresses {where} : le programme dépasse la mémoire FLASH du MTC90 "
                f"(60000H – 7FFFFH, 128 Ko) de {hi - FLASH_HI} octets")
    return f"adresses {where} : hors de la mémoire FLASH du MTC90 (60000H – 7FFFFH)"


def monitor_version(text):
    """Version annoncée par le moniteur (« MTC System monitor Version 2.3a ») dans le texte reçu, sinon None."""
    m = None
    for m in re.finditer(r"monitor\s+version\s+([0-9][0-9A-Za-z.]*)", text or "", re.I):
        pass
    return m.group(1) if m else None


def journal_path(mtc_path):
    folder = os.path.dirname(os.path.abspath(mtc_path))
    stem = os.path.splitext(os.path.basename(mtc_path))[0]
    return os.path.join(folder, f"{stem}_injections.txt")


def last_injection(mtc_path):
    """Dernière injection réussie notée dans le journal du programme : {date, version, poste} ou None.
    La version est celle du moniteur quand elle a été vue (colonne ajoutée en 1.14.0)."""
    try:
        with open(journal_path(mtc_path), encoding="utf-8") as f:
            lines = f.read().splitlines()[1:]
    except OSError:
        return None
    for line in reversed(lines):
        cols = line.split("\t")
        if len(cols) >= 2 and cols[1].startswith("OK"):
            return {"date": cols[0], "poste": cols[4] if len(cols) > 4 else "",
                    "version": cols[6].strip() if len(cols) > 6 else ""}
    return None


def last_version(mtc_path):
    """Dernière version de moniteur notée dans le journal du programme (injection réussie ou non), sinon None."""
    try:
        with open(journal_path(mtc_path), encoding="utf-8") as f:
            lines = f.read().splitlines()[1:]
    except OSError:
        return None
    for line in reversed(lines):
        cols = line.split("\t")
        if len(cols) > 6 and cols[6].strip():
            return cols[6].strip()
    return None


def log_injection(mtc_path, hex_path, port, result, seconds, user=None, version=None):
    """Ligne ajoutée au journal d'injection du projet (<MTC>_injections.txt, dans le dossier du programme).
    Retourne le chemin du journal, ou None s'il n'a pas pu être écrit."""
    path = journal_path(mtc_path)
    try:
        hex_date = datetime.datetime.fromtimestamp(os.path.getmtime(hex_path)).strftime("%d/%m/%Y %H:%M")
    except OSError:
        hex_date = "?"
    who = user or os.environ.get("USERNAME") or os.environ.get("USER") or "?"
    poste = os.environ.get("COMPUTERNAME", "?")
    line = (f"{datetime.datetime.now():%d/%m/%Y %H:%M:%S}\t{result}\t{os.path.basename(hex_path)} ({hex_date})"
            f"\t{port}\t{who}@{poste}\t{seconds:.0f} s\t{version or ''}")
    try:
        new = not os.path.exists(path)
        with open(path, "a", encoding="utf-8") as f:
            if new:
                f.write("Date\tRésultat\tFichier (date du fichier)\tPort\tUtilisateur@poste\tDurée\tMoniteur\n")
            f.write(line + "\n")
        return path
    except OSError:
        return None
