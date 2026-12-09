"""Envoi du projet en cours vers C:\\V30_root\\mtcNN\\appli\\<projet> (logique pure, sans Qt)."""
import os
import shutil

FAMILIES = ("mtc90", "mtc80", "mtc86")


def _same_dir(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def find_project_folders(file_path, root, families=FAMILIES):
    """Dossiers « root\\mtcNN\\appli\\<nom du projet> » dont le nom est celui du fichier (sans extension), sans
    tenir compte de la casse, hors le dossier où l'on travaille déjà (ou l'un de ses sous-dossiers)."""
    if not file_path:
        return []
    stem = os.path.splitext(os.path.basename(file_path))[0].lower()
    here = os.path.dirname(os.path.abspath(file_path))
    found = []
    for family in families:
        appli = os.path.join(root, family, "appli")
        try:
            names = os.listdir(appli)
        except OSError:
            continue
        for name in sorted(names):
            folder = os.path.join(appli, name)
            if name.lower() != stem or not os.path.isdir(folder):
                continue
            inside = _same_dir(here, folder) or os.path.normcase(here).startswith(os.path.normcase(folder) + os.sep)
            if not inside:
                found.append(folder)
    return found


def mtc_files(folder):
    """Fichiers .mtc situés directement dans le dossier."""
    try:
        return sorted(os.path.join(folder, n) for n in os.listdir(folder)
                      if n.lower().endswith(".mtc") and os.path.isfile(os.path.join(folder, n)))
    except OSError:
        return []


def default_destination(file_path, folder):
    """Fichier .mtc à remplacer dans le dossier : celui qui porte le même nom, sinon l'unique .mtc ; dossier sans
    .mtc : le fichier sera créé sous son nom actuel ; None s'il y a plusieurs candidats sans homonyme (le choix
    est alors laissé à l'utilisateur)."""
    files = mtc_files(folder)
    if not files:
        return os.path.join(folder, os.path.basename(file_path))
    name = os.path.basename(file_path).lower()
    for f in files:
        if os.path.basename(f).lower() == name:
            return f
    return files[0] if len(files) == 1 else None


def send_file(source, destination):
    """Remplace `destination` par une copie exacte de `source` (écriture dans un fichier temporaire, puis
    remplacement : le fichier de destination n'est jamais laissé à moitié écrit)."""
    tmp = destination + ".tmp_envoi"
    try:
        shutil.copy2(source, tmp)
        os.replace(tmp, destination)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
