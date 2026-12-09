"""Retire l'indicateur « Control Flow Guard » (CFG) de l'exe produit par PyInstaller.

Pourquoi : quand l'exe principal d'un processus est marqué CFG, Windows vérifie chaque appel indirect des DLL
compilées avec CFG. L'émulateur Unicorn (unicorn.dll) exécute du code machine qu'il génère lui-même (JIT) :
ses appels vers ce code ne sont pas déclarés à Windows, qui arrête alors le processus
(code 0xC0000409, « arrêt d'urgence »). python.exe n'étant pas marqué CFG, la compilation passe avec
`python main.py` mais pas avec l'exe. Le chargeur de PyInstaller, lui, est compilé avec CFG.

Usage : python pe_no_cfg.py <fichier.exe> [--check]
Modifie seulement l'en-tête PE (DllCharacteristics) et recalcule la somme de contrôle de l'en-tête.
"""
import struct
import sys

GUARD_CF = 0x4000


def _pe_offsets(data):
    if data[:2] != b"MZ":
        raise ValueError("pas un exécutable Windows (MZ)")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        raise ValueError("en-tête PE introuvable")
    opt = pe + 24
    return opt + 70, opt + 64          # DllCharacteristics, CheckSum


def pe_checksum(data, checksum_offset):
    """Somme de contrôle PE (algorithme de CheckSumMappedFile)."""
    total = 0
    n = len(data)
    padded = data + (b"\0" if n % 2 else b"")
    for i in range(0, len(padded), 2):
        if i == checksum_offset or i == checksum_offset + 2:
            continue
        total += padded[i] | (padded[i + 1] << 8)
        total = (total & 0xFFFF) + (total >> 16)
    total = (total & 0xFFFF) + (total >> 16)
    return (total + n) & 0xFFFFFFFF


def has_cfg(path):
    with open(path, "rb") as f:
        data = f.read(4096)
    off, _c = _pe_offsets(data)
    return bool(struct.unpack_from("<H", data, off)[0] & GUARD_CF)


def remove_cfg(path):
    """True si l'indicateur a été retiré, False s'il était déjà absent."""
    with open(path, "rb") as f:
        data = bytearray(f.read())
    off, ck = _pe_offsets(data)
    flags = struct.unpack_from("<H", data, off)[0]
    if not flags & GUARD_CF:
        return False
    struct.pack_into("<H", data, off, flags & ~GUARD_CF)
    struct.pack_into("<I", data, ck, 0)
    struct.pack_into("<I", data, ck, pe_checksum(bytes(data), ck))
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    import os
    os.replace(tmp, path)
    return True


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    exe = sys.argv[1]
    if "--check" in sys.argv:
        print(f"{exe} : CFG {'actif' if has_cfg(exe) else 'absent'}")
        sys.exit(0)
    changed = remove_cfg(exe)
    print(f"{exe} : indicateur CFG {'retiré' if changed else 'déjà absent'}")
