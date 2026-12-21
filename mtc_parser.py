import os
import re
import codecs

from translations import tr
import mtc_gme

# Ligne ne contenant que "//" (suivie éventuellement d'espaces / tabulations)
RE_SEPARATOR = re.compile(r'^//[ \t]*\r?$', re.MULTILINE)
# Balise de début des déclarations : "/ ***** DECLARATIONS *****"
RE_DECL = re.compile(r'^/[ \t]*\*+[ \t]*DECLARATIONS[ \t]*\*+', re.MULTILINE | re.IGNORECASE)

DEFAULT_ORDER = ["history", "declarations", "programme"]

# Lettres accentuées françaises servant à départager cp1252 et cp850
FRENCH_LETTERS = set("àâäçéèêëîïôöùûüÿÀÇÉÈ")


def extract_r255_revision(content):
    """
    Analyse un texte MTC et extrait la révision R255 au format 'R255 = xxxxx'.
    Seule la valeur est conservée : le commentaire éventuel qui la suit est ignoré.
    """
    rev_match = re.search(r'\bR255\s*([=–\-])\s*([^\r\n]+)', content, re.IGNORECASE)
    if rev_match:
        sep = rev_match.group(1)
        raw_val = rev_match.group(2).strip()
        m = re.match(r'\d+(?:\.\d+)?', raw_val) or re.match(r'\S+', raw_val)
        val = m.group(0) if m else raw_val
        return f"R255 {sep} {val}", val
    else:
        rev_fallback = re.search(r'\b(R\d+[-]?\d+)\b', content)
        if rev_fallback:
            val_full = rev_fallback.group(1)
            parts = re.split(r'[-=]', val_full)
            val = parts[1] if len(parts) > 1 else val_full
            return val_full, val
    return "N/A", ""


def detect_eol(content):
    """Retourne la fin de ligne dominante du fichier ('\\r\\n', '\\n' ou '\\r')."""
    crlf = content.count("\r\n")
    lf = content.count("\n") - crlf
    cr = content.count("\r") - crlf
    if crlf > 0 and crlf >= lf and crlf >= cr:
        return "\r\n"
    if lf > 0 and lf >= cr:
        return "\n"
    if cr > 0:
        return "\r"
    return "\r\n"


def _french_score(text):
    return sum(1 for c in text if c in FRENCH_LETTERS)


def decode_content(raw, forced=None):
    """
    Décode les octets du fichier. Retourne (texte, encodage).
    - forced : encodage imposé par l'utilisateur.
    - sinon : UTF-8 strict, puis choix entre cp1252 et cp850 d'après le nombre
      de lettres accentuées françaises obtenues.
    Dans tous les cas, le décodage doit être parfaitement réversible.
    """
    if forced:
        try:
            text = raw.decode(forced)
        except UnicodeDecodeError as e:
            raise IOError(tr("err.enc_forced_invalid", enc=forced, pos=e.start))
        if text.encode(forced) != raw:
            raise IOError(tr("err.enc_not_reversible", enc=forced))
        return text, forced

    try:
        return raw.decode('utf-8'), 'utf-8'
    except UnicodeDecodeError:
        pass

    best = None
    for enc in ("cp1252", "cp850"):
        try:
            text = raw.decode(enc)
        except UnicodeDecodeError:
            continue
        if text.encode(enc) != raw:
            continue
        score = _french_score(text)
        if best is None or score > best[0]:
            best = (score, text, enc)

    if best is None:
        raise IOError(tr("err.enc_unknown"))
    return best[1], best[2]


def split_sections(content, gme=False):
    """
    Découpe le contenu SANS PERTE en trois sections consécutives :
      - historique    : du début (premier '//') jusqu'à la balise DECLARATIONS
                        si elle existe, sinon jusqu'au second '//'
      - déclarations  : de la balise '/ ***** DECLARATIONS *****' jusqu'au
                        second '//' (vide si la balise est absente)
      - programme     : à partir du second '//'
    history + declarations + programme == content
    gme : programme de GME, dont les séparateurs peuvent être suivis d'un commentaire
    (« //<TAB><TAB><TAB> / PROGRAM BEGINNING »).
    """
    if gme:
        separators = mtc_gme.separators(content)
    else:
        separators = [m.start() for m in RE_SEPARATOR.finditer(content)]

    pos_prog = separators[1] if len(separators) >= 2 else -1
    limit = pos_prog if pos_prog != -1 else len(content)

    decl_match = RE_DECL.search(content, 0, limit)
    pos_decl = decl_match.start() if decl_match else -1

    if pos_decl != -1:
        history = content[:pos_decl]
        declarations = content[pos_decl:limit]
    else:
        history = content[:limit]
        declarations = ""

    programme = content[pos_prog:] if pos_prog != -1 else ""

    return history, declarations, programme


def parse_mtc_file(file_path, forced_encoding=None):
    """
    Lit un fichier .mtc (encodage détecté ou imposé, fins de ligne conservées)
    et le découpe SANS PERTE en trois sections (voir split_sections).
    """
    try:
        with open(file_path, 'rb') as f:
            raw = f.read()
    except Exception as e:
        raise IOError(tr("err.read", err=str(e)))

    has_bom = False
    if raw.startswith(codecs.BOM_UTF8) and forced_encoding in (None, 'utf-8'):
        has_bom = True
        raw = raw[len(codecs.BOM_UTF8):]

    content, encoding = decode_content(raw, forced_encoding)

    if "\x00" in content:
        raise IOError(tr("err.null_bytes"))

    revision_value, _ = extract_r255_revision(content)
    gme = mtc_gme.is_gme(file_path, content)
    history, declarations, programme = split_sections(content, gme)

    # Sécurité : la découpe ne doit jamais perdre un seul caractère
    if history + declarations + programme != content:
        raise IOError(tr("err.split"))

    return {
        'revision': revision_value,
        'history': history,
        'declarations': declarations,
        'programme': programme,
        'raw_content': content,
        'order': list(DEFAULT_ORDER),
        'bom': has_bom,
        'eol': detect_eol(content),
        'encoding': encoding,
        'gme': gme,
    }


def save_mtc_file(file_path, history_content, declarations_content, programme_content, meta=None):
    """
    Réassemble les trois sections dans leur ordre d'origine (sans rien ajouter),
    les encode avec l'encodage d'origine et écrit le fichier de façon atomique,
    avec relecture de contrôle.
    """
    meta = meta or {}
    order = meta.get('order') or DEFAULT_ORDER
    has_bom = bool(meta.get('bom', False))
    encoding = meta.get('encoding') or 'utf-8'

    parts = {
        'history': history_content,
        'declarations': declarations_content,
        'programme': programme_content,
    }
    full_content = "".join(parts[key] for key in order)

    try:
        data = full_content.encode(encoding)
    except UnicodeEncodeError as e:
        bad = full_content[e.start:e.end]
        raise IOError(tr("err.char_unencodable", char=bad, enc=encoding))

    if has_bom:
        data = codecs.BOM_UTF8 + data

    tmp_path = file_path + ".tmp"
    try:
        with open(tmp_path, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())

        with open(tmp_path, 'rb') as f:
            if f.read() != data:
                raise IOError(tr("err.reread"))

        os.replace(tmp_path, file_path)
        return True
    except Exception as e:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise IOError(tr("err.save", err=str(e)))
