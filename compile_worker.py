"""Compilation dans un processus séparé.

L'émulateur (Unicorn / QEMU, code natif) peut planter ou appeler exit() sans que Python puisse l'intercepter :
dans le même processus, MTC Notepad se fermait alors brutalement (constaté avec l'exe sur GEN352.CSD).
La compilation est donc lancée dans un processus fils (le même exe, ou python main.py, avec --compile-job) :
  * l'application principale ne peut plus être emportée ;
  * un arrêt brutal est rapporté dans la fenêtre Compiler avec son code Windows et les messages natifs
    (sortie d'erreur du fils redirigée dans un fichier, faulthandler).

Échanges par fichiers dans un dossier temporaire : job.json (demande), log.txt (journal en direct),
result.json (résultat), stderr.txt (messages natifs), cancel (demande d'arrêt).
"""
import dataclasses
import json
import os
import subprocess
import sys
import tempfile
import threading
import time

ARG = "--compile-job"
STACK_SIZE = 64 * 1024 * 1024


# ---------------------------------------------------------------------- côté processus fils
def _redirect_native_std(path):
    """Envoie stdout/stderr natifs (printf de la DLL Unicorn, messages fatals) dans un fichier, AVANT de charger
    la DLL : sa bibliothèque C lit les handles standard à son chargement."""
    f = open(path, "ab", buffering=0)
    try:
        os.dup2(f.fileno(), 1)
        os.dup2(f.fileno(), 2)
    except OSError:
        pass
    if sys.platform == "win32":
        try:
            import ctypes
            import msvcrt
            h = msvcrt.get_osfhandle(f.fileno())
            ctypes.windll.kernel32.SetStdHandle(-11, h)   # STD_OUTPUT_HANDLE
            ctypes.windll.kernel32.SetStdHandle(-12, h)   # STD_ERROR_HANDLE
        except Exception:
            pass
    sys.stdout = sys.stderr = open(path, "a", encoding="utf-8", errors="replace", buffering=1)
    return f


def child_main(job_dir):
    """Point d'entrée du fils (main.py --compile-job <dossier>). Ne renvoie pas : os._exit."""
    keep = _redirect_native_std(os.path.join(job_dir, "stderr.txt"))   # noqa: F841 (gardé ouvert)
    try:
        import faulthandler
        faulthandler.enable(sys.stderr, all_threads=True)
    except Exception:
        pass
    code = 0
    try:
        with open(os.path.join(job_dir, "job.json"), encoding="utf-8") as f:
            spec = json.load(f)
        import mtc_compile as mc
        proc = mc.Procedure(**spec["procedure"])
        log = open(os.path.join(job_dir, "log.txt"), "a", encoding="utf-8", newline="")

        def echo(s):
            log.write(s)
            log.flush()

        job = mc.CompileJob(spec["mtc_path"], spec["v30_root"], spec["series"], proc, echo=echo,
                            timeout=float(spec.get("timeout", 900.0)))
        cancel_path = os.path.join(job_dir, "cancel")
        box = {}

        def work():
            try:
                box["res"] = job.run()
            except BaseException as e:      # noqa: BLE001
                import traceback
                box["err"] = f"{e}\n{traceback.format_exc()}"

        threading.stack_size(STACK_SIZE)    # programmes imbriqués de l'émulateur : pile native généreuse
        t = threading.Thread(target=work, name="CompileJob", daemon=True)
        t.start()
        while t.is_alive():
            t.join(0.2)
            if os.path.exists(cancel_path):
                job.cancel()
        if "res" in box:
            data = dataclasses.asdict(box["res"])
        else:
            msg = box.get("err", "?")
            data = {"returncode": 255, "log": f"\n*** Erreur interne : {msg}\n", "outputs": [],
                    "diagnostics": [{"severity": "error", "message": "Erreur interne : " + msg.splitlines()[0]}],
                    "duration": 0.0, "cancelled": False}
        tmp = os.path.join(job_dir, "result.json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(tmp, os.path.join(job_dir, "result.json"))
        log.close()
    except BaseException as e:              # noqa: BLE001
        import traceback
        sys.stderr.write(f"compile_worker : {e}\n{traceback.format_exc()}")
        code = 3
    try:
        sys.stderr.flush()
    except Exception:
        pass
    os._exit(code)


# ---------------------------------------------------------------------- côté application
def child_command(job_dir):
    if getattr(sys, "frozen", False):
        return [sys.executable, ARG, job_dir]
    main_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")
    return [sys.executable, main_py, ARG, job_dir]


def describe_exit(code):
    """Texte d'un code de sortie Windows (0xC0000005...)."""
    if code is None:
        return "?"
    u = code & 0xFFFFFFFF
    known = {0xC0000005: "violation d'accès mémoire", 0xC00000FD: "dépassement de pile",
             0xC0000409: "arrêt d'urgence (pile corrompue)", 0xC0000374: "tas mémoire corrompu",
             0xC000001D: "instruction illégale", 0x40000015: "arrêt anormal (abort)", 3: "arrêt anormal (abort)"}
    txt = known.get(u, "")
    return f"{code} (0x{u:08X}{', ' + txt if txt else ''})"


class ProcessJob:
    """Même interface que mtc_compile.CompileJob (run / cancel / echo), exécution dans un processus fils."""

    def __init__(self, mtc_path, v30_root, series, procedure, echo=None, timeout=900.0):
        self.spec = {"mtc_path": os.path.abspath(mtc_path), "v30_root": os.path.abspath(v30_root),
                     "series": series, "procedure": dataclasses.asdict(procedure), "timeout": timeout}
        self.echo = echo or (lambda s: None)
        self.timeout = timeout
        self.job_dir = None
        self._cancel = False
        self._proc = None

    def cancel(self):
        self._cancel = True
        if self.job_dir:
            try:
                open(os.path.join(self.job_dir, "cancel"), "w").close()
            except OSError:
                pass

    def run(self):
        import shutil
        import mtc_compile as mc
        self.job_dir = tempfile.mkdtemp(prefix="mtc_compile_job_")
        try:
            with open(os.path.join(self.job_dir, "job.json"), "w", encoding="utf-8") as f:
                json.dump(self.spec, f)
            if self._cancel:
                self.cancel()
            flags = 0x08000000 if sys.platform == "win32" else 0        # CREATE_NO_WINDOW
            t0 = time.time()
            self._proc = subprocess.Popen(child_command(self.job_dir), stdin=subprocess.DEVNULL,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                          creationflags=flags, cwd=os.path.dirname(self.spec["mtc_path"]))
            log_path = os.path.join(self.job_dir, "log.txt")
            pos = 0
            parts = []
            cancel_t = None

            def pump():
                nonlocal pos
                try:
                    with open(log_path, "rb") as f:
                        f.seek(pos)
                        data = f.read()
                except OSError:
                    return
                if data:
                    # coupe sur une fin de caractère UTF-8 complète
                    cut = len(data)
                    while cut > 0 and (data[cut - 1] & 0xC0) == 0x80:
                        cut -= 1
                    if cut > 0 and data[cut - 1] >= 0xC0:
                        cut -= 1
                    if cut == 0:
                        cut = len(data)
                    text = data[:cut].decode("utf-8", "replace")
                    pos += cut
                    parts.append(text)
                    self.echo(text)

            while self._proc.poll() is None:
                time.sleep(0.1)
                pump()
                if self._cancel and cancel_t is None:
                    cancel_t = time.time()
                if (cancel_t is not None and time.time() - cancel_t > 10) or time.time() - t0 > self.timeout + 120:
                    self._proc.kill()
            pump()
            res_path = os.path.join(self.job_dir, "result.json")
            if os.path.exists(res_path):
                with open(res_path, encoding="utf-8") as f:
                    d = json.load(f)
                d["diagnostics"] = [mc.Diagnostic(**x) for x in d.get("diagnostics", [])]
                return mc.CompileResult(**d)
            # arrêt brutal du fils : on le dit, avec ce qu'il a pu écrire
            err = ""
            try:
                with open(os.path.join(self.job_dir, "stderr.txt"), encoding="utf-8", errors="replace") as f:
                    err = f.read()
            except OSError:
                pass
            err_tail = "\n".join(err.strip().splitlines()[-60:])
            code = describe_exit(self._proc.returncode)
            msg = f"Le compilateur s'est arrêté brutalement (code {code})."
            text = f"\n*** {msg}\n" + (f"--- messages du processus de compilation ---\n{err_tail}\n" if err_tail else "")
            self.echo(text)
            self._save_crash_report(err, code)
            return mc.CompileResult(self._proc.returncode or 255, "".join(parts) + text, [],
                                    [mc.Diagnostic("error", msg)], time.time() - t0, cancelled=self._cancel)
        finally:
            shutil.rmtree(self.job_dir, ignore_errors=True)

    def _save_crash_report(self, err, code):
        """Copie les messages natifs dans le dossier utilisateur (mtc_notepad_plantage.log)."""
        try:
            from version import user_dir, __version__
            import datetime
            with open(os.path.join(user_dir(), "mtc_notepad_plantage.log"), "a", encoding="utf-8") as f:
                f.write(f"\n=== {datetime.datetime.now():%Y-%m-%d %H:%M:%S} — compilation {__version__} — "
                        f"{self.spec['mtc_path']} ({self.spec['procedure'].get('key')}) — code {code} ===\n")
                f.write(err[-200_000:])
        except Exception:
            pass
