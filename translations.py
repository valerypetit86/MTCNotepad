"""
Traductions de l'interface (français, anglais, suédois).

Les textes sont dans translations.csv (séparateur « ; », UTF-8) :
    key;fr;en;sv
Pour ajouter une langue : ajouter une colonne (code de langue en en-tête) et
renseigner la ligne « lang.name » (nom affiché dans les paramètres).
Un fichier translations.csv placé à côté de l'exécutable complète et remplace celui qui est
embarqué : les textes peuvent donc être corrigés sans recompiler, et un fichier externe plus
ancien que le programme ne fait perdre aucun texte.

Une clé absente dans la langue choisie est lue en français, puis la clé elle-même
est affichée (jamais d'erreur).
"""
import csv

from version import app_dir, resource_path
import os

DEFAULT_LANGUAGE = "fr"
CSV_NAME = "translations.csv"

_table = {}          # {code_langue: {clé: texte}}
_names = {}          # {code_langue: nom affiché}
_current = DEFAULT_LANGUAGE
_loaded = False


def _csv_paths():
    """Fichier embarqué, puis fichier placé à côté de l'exe : le second complète et remplace le premier."""
    paths = []
    for path in (resource_path(CSV_NAME), os.path.join(app_dir(), CSV_NAME)):
        if os.path.exists(path) and os.path.abspath(path) not in [os.path.abspath(p) for p in paths]:
            paths.append(path)
    return paths


def _read_csv(path):
    """{langue: {clé: texte}} dans l'ordre des colonnes ; {} si le fichier est illisible."""
    table = {}
    try:
        with open(path, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, delimiter=";")
            header = next(reader, None)
            if not header or len(header) < 2:
                return {}
            langs = [h.strip().lower() for h in header[1:]]
            for lang in langs:
                table[lang] = {}
            for row in reader:
                if not row or not row[0].strip():
                    continue
                key = row[0].strip()
                for i, lang in enumerate(langs, start=1):
                    if i < len(row) and row[i] != "":
                        table[lang][key] = row[i].replace("\\n", "\n")
    except (OSError, csv.Error, UnicodeDecodeError):
        return {}
    return table


def _load():
    """Charge le fichier embarqué, puis celui placé à côté de l'exe. Un fichier externe plus ancien que le programme
    ne fait donc perdre aucun texte : les clés qu'il ne contient pas viennent du fichier embarqué."""
    global _loaded
    _loaded = True
    _table.clear()
    _names.clear()
    for path in _csv_paths():
        for lang, texts in _read_csv(path).items():
            _table.setdefault(lang, {}).update(texts)
    for lang in _table:
        _names[lang] = _table[lang].get("lang.name", lang)


def available_languages():
    """Liste [(code, nom affiché)], dans l'ordre des colonnes du CSV."""
    if not _loaded:
        _load()
    if not _table:
        return [(DEFAULT_LANGUAGE, "Français")]
    return [(code, _names.get(code, code)) for code in _table]


def set_language(code):
    """Choisit la langue (code inconnu : français)."""
    global _current
    if not _loaded:
        _load()
    code = str(code or "").strip().lower()
    _current = code if code in _table else DEFAULT_LANGUAGE


def current_language():
    return _current


def tr_in(lang, key, **fmt):
    """Traduit une clé dans la langue donnée (repli : français, puis la clé)."""
    if not _loaded:
        _load()
    text = _table.get(lang, {}).get(key)
    if text is None:
        text = _table.get(DEFAULT_LANGUAGE, {}).get(key, key)
    if fmt:
        try:
            return text.format(**fmt)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def tr(key, **fmt):
    """Traduit une clé dans la langue courante."""
    return tr_in(_current, key, **fmt)
