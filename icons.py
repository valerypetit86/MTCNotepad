"""
Icônes de la barre d'outils : pictogrammes blancs sur pastille colorée, dessinés par le code
(aucun fichier image). Chaque pictogramme est une liste d'opérations sur une grille de 64 x 64 :
  ("line", [(x, y), ...], largeur)            trait (extrémités arrondies)
  ("curve", [p0, c1, c2, p1], largeur)         courbe de Bézier
  ("rect", x, y, l, h, largeur)                rectangle (contour)
  ("frect", x, y, l, h, rayon)                 rectangle plein, coins arrondis
  ("poly", [(x, y), ...])                      polygone plein
  ("dot", x, y, rayon)                         disque plein
Les mêmes opérations avec le suffixe « _bg » sont tracées dans la couleur du fond (évidements).
Un dernier élément « #RRGGBB » dans une opération impose sa couleur (crayon bicolore) ; sinon : couleur de l'icône.
Style : cadre fin de la couleur de l'icône sur fond blanc, pictogramme de la même couleur.
"""
import math

GRID = 64
TILE = (3, 3, 58, 58, 12)          # x, y, largeur, hauteur, rayon
FRAME_WIDTH = 3.0                  # épaisseur du cadre
GLYPH_SCALE = 0.88                 # réduction du pictogramme dans le cadre
LINE_SCALE = 0.85                  # finesse des traits

COLORS = {
    "undo": "#546E7A", "redo": "#546E7A", "decl": "#1565C0", "pencil": "#C62828",
    "grafcet": "#283593", "table": "#2E7D32", "readings": "#EF6C00", "outline": "#00695C",
    "mark": "#6A1B9A", "mark2": "#6A1B9A", "bm_next": "#1E88E5", "bm_prev": "#1E88E5", "report": "#00838F", "split": "#0277BD", "original": "#6D4C41",
    "compile": "#558B2F", "screen": "#5E35B1", "group": "#B35C00", "exec": "#B35C00", "note": "#F9A825", "schema": "#D84315",
}


def _mirror(ops):
    """Symétrie gauche-droite (la « rétablir » est l'image de « annuler »)."""
    out = []
    for op in ops:
        kind = op[0]
        if kind in ("line", "poly", "curve", "line_bg", "poly_bg"):
            pts = [(GRID - x, y) for x, y in op[1]]
            out.append((kind, pts) + tuple(op[2:]))
        elif kind in ("rect", "frect"):
            _k, x, y, w, h, extra = op
            out.append((kind, GRID - x - w, y, w, h, extra))
        elif kind == "dot":
            out.append(("dot", GRID - op[1], op[2], op[3]))
        else:
            out.append(op)
    return out


def _rot(points, degrees, cx=32.0, cy=32.0):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in points]


PENCIL_BODY = "#F5A623"      # corps : jaune orangé
PENCIL_RED = "#C62828"       # gomme et pointe : rouge


def _pencil():
    body = _rot([(-6, -17), (6, -17), (6, 8), (-6, 8)], 45)
    eraser = _rot([(-6, -26), (6, -26), (6, -20), (-6, -20)], 45)
    tip = _rot([(-6, 8), (6, 8), (0, 22)], 45)
    return [("poly", body, PENCIL_BODY), ("poly", eraser, PENCIL_RED), ("poly", tip, PENCIL_RED),
            ("line_bg", _rot([(-6, -18.5), (6, -18.5)], 45), 2.4),
            ("line_bg", _rot([(-6, 8), (6, 8)], 45), 2.0)]


def _letter_d():
    return [("line", [(19, 13), (19, 51)], 6), ("line", [(19, 13), (30, 13)], 6),
            ("curve", [(30, 13), (50, 13), (50, 51), (30, 51)], 6), ("line", [(30, 51), (19, 51)], 6)]


def _letter_r():
    return [("line", [(18, 13), (18, 51)], 6), ("line", [(18, 13), (30, 13)], 6),
            ("curve", [(30, 13), (46, 13), (46, 33), (30, 33)], 6), ("line", [(30, 33), (18, 33)], 6),
            ("line", [(30, 33), (46, 51)], 6)]


_UNDO = [
    ("line", [(22, 30), (38, 30)], 5.5),
    ("curve", [(38, 30), (53, 30), (53, 50), (38, 50)], 5.5),
    ("line", [(38, 50), (26, 50)], 5.5),
    ("poly", [(8, 30), (25, 16), (25, 44)]),
]

GLYPHS = {
    "exec": [("rect", 8, 10, 48, 34, 4),                                   # écran ambre de l'exec : menu
             ("line", [(16, 20), (40, 20)], 4), ("line", [(16, 28), (46, 28)], 4), ("line", [(16, 36), (34, 36)], 4),
             ("line", [(22, 50), (42, 50)], 5)],
    "group": [("curve", [(47, 20), (40, 10), (17, 10), (17, 32)], 6),       # lettre G : groupe /' de l'exec
              ("curve", [(17, 32), (17, 55), (42, 56), (47, 44)], 6),
              ("line", [(47, 44), (47, 34)], 6), ("line", [(47, 34), (34, 34)], 6)],
    "undo": _UNDO,
    "redo": _mirror(_UNDO),
    "pencil": _pencil(),
    "decl": _letter_d(),
    "grafcet": [
        ("rect", 21, 7, 22, 13, 3.5),
        ("line", [(32, 20), (32, 29)], 3.5),
        ("line", [(23, 29), (41, 29)], 5.5),
        ("line", [(32, 29), (32, 38)], 3.5),
        ("rect", 21, 38, 22, 13, 3.5),
    ],
    "table": [
        ("frect", 10, 13, 44, 11, 3),
        ("rect", 10, 13, 44, 38, 3.5),
        ("line", [(10, 33), (54, 33)], 3),
        ("line", [(28, 24), (28, 51)], 3),
    ],
    "readings": [
        ("rect", 14, 12, 36, 44, 4),
        ("frect", 24, 6, 16, 11, 3),
        ("line", [(22, 36), (29, 43), (42, 27)], 5),
    ],
    "note": [
        ("poly", [(14, 10), (50, 10), (50, 40), (38, 54), (14, 54)]),
        ("poly_bg", [(38, 54), (38, 40), (50, 40)]),
        ("line", [(21, 21), (43, 21)], 3.2, "#FFFFFF"), ("line", [(21, 30), (43, 30)], 3.2, "#FFFFFF"),
        ("line", [(21, 39), (32, 39)], 3.2, "#FFFFFF"),
    ],
    "schema": [                                      # bobine de contacteur (A1 / A2) : schémas électriques
        ("rect", 14, 21, 36, 22, 4.5),
        ("line", [(19, 38), (45, 26)], 3.5),
        ("line", [(32, 9), (32, 21)], 4.5), ("line", [(32, 43), (32, 55)], 4.5),
    ],
    "outline": [
        ("dot", 14, 17, 3.8), ("line", [(24, 17), (52, 17)], 4),
        ("dot", 22, 32, 3.2), ("line", [(31, 32), (52, 32)], 3.6),
        ("dot", 22, 47, 3.2), ("line", [(31, 47), (52, 47)], 3.6),
    ],
    "mark": _letter_r(),
    "mark2": [("line", [(23, 22), (23, 51)], 6), ("curve", [(23, 36), (25, 25), (36, 21), (45, 26)], 6)],
    "bm_next": [("poly", [(18, 8), (46, 8), (46, 36), (32, 27), (18, 36)]),
                ("line", [(20, 46), (32, 57), (44, 46)], 5)],
    "bm_prev": [("poly", [(18, 28), (46, 28), (46, 56), (32, 47), (18, 56)]),
                ("line", [(20, 18), (32, 7), (44, 18)], 5)],
    "report": [("rect", 14, 8, 36, 48, 4),
               ("line", [(22, 20), (42, 20)], 3.5), ("line", [(22, 31), (42, 31)], 3.5),
               ("line", [(22, 42), (34, 42)], 3.5)],
    "split": [
        ("rect", 10, 10, 44, 44, 4),
        ("line", [(10, 32), (54, 32)], 4),
        ("frect", 14, 36, 36, 14, 2),
    ],
    "original": [
        ("rect", 8, 12, 48, 40, 4),
        ("line", [(32, 12), (32, 52)], 4),
        ("frect", 12, 16, 16, 32, 2),
    ],
    # compilation : boîtier d'EPROM (pattes de chaque côté) marqué d'un triangle « lecture »
    "compile": [
        ("frect", 19, 10, 26, 44, 4),
        ("line", [(10, 18), (19, 18)], 4), ("line", [(10, 28), (19, 28)], 4),
        ("line", [(10, 38), (19, 38)], 4), ("line", [(10, 48), (19, 48)], 4),
        ("line", [(45, 18), (54, 18)], 4), ("line", [(45, 28), (54, 28)], 4),
        ("line", [(45, 38), (54, 38)], 4), ("line", [(45, 48), (54, 48)], 4),
        ("poly_bg", [(27, 22), (27, 42), (40, 32)]),
    ],
    # écrans GEM / source PL/M : moniteur avec deux lignes de texte
    "screen": [
        ("rect", 8, 12, 48, 32, 4),
        ("line", [(16, 22), (40, 22)], 4), ("line", [(16, 32), (32, 32)], 4),
        ("line", [(32, 44), (32, 52)], 4), ("line", [(22, 54), (42, 54)], 4),
    ],
}


LOCKED_GREY = "#9E9E9E"          # crayon d'un fichier non modifiable (réseau)


def make_icon(kind, size=96, color=None):
    """QIcon du pictogramme `kind` (dessiné à `size` px, réduit par Qt selon la barre d'outils).
    `color` remplace la couleur de l'icône (ex. gris pour un crayon verrouillé)."""
    from PyQt6.QtCore import Qt, QPointF, QRectF
    from PyQt6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap, QPolygonF

    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / GRID, size / GRID)
    override = color
    accent = QColor(override or COLORS.get(kind, "#455A64"))
    white = QColor("#FFFFFF")

    # cadre : fond blanc, fine bordure de la couleur de l'icône
    frame = QPen(accent, FRAME_WIDTH)
    p.setPen(frame)
    p.setBrush(white)
    x, y, w, h, r = TILE
    half = FRAME_WIDTH / 2.0
    p.drawRoundedRect(QRectF(x + half, y + half, w - FRAME_WIDTH, h - FRAME_WIDTH), r, r)

    # pictogramme légèrement réduit, centré
    p.translate(GRID / 2, GRID / 2)
    p.scale(GLYPH_SCALE, GLYPH_SCALE)
    p.translate(-GRID / 2, -GRID / 2)

    def pen(color, width):
        q = QPen(color, width * LINE_SCALE)
        q.setCapStyle(Qt.PenCapStyle.RoundCap)
        q.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        return q

    for op in GLYPHS.get(kind, []):
        name = op[0]
        color = white if name.endswith("_bg") else accent
        if isinstance(op[-1], str) and op[-1].startswith("#") and not override:
            color = QColor(op[-1])
        name = name.replace("_bg", "")
        if name == "line":
            p.setPen(pen(color, op[2]))
            p.setBrush(Qt.BrushStyle.NoBrush)
            path = QPainterPath(QPointF(*op[1][0]))
            for pt in op[1][1:]:
                path.lineTo(QPointF(*pt))
            p.drawPath(path)
        elif name == "curve":
            p.setPen(pen(color, op[2]))
            p.setBrush(Qt.BrushStyle.NoBrush)
            a, b, c, d = op[1]
            path = QPainterPath(QPointF(*a))
            path.cubicTo(QPointF(*b), QPointF(*c), QPointF(*d))
            p.drawPath(path)
        elif name == "rect":
            p.setPen(pen(color, op[5]))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(op[1], op[2], op[3], op[4]), 3, 3)
        elif name == "frect":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color)
            p.drawRoundedRect(QRectF(op[1], op[2], op[3], op[4]), op[5], op[5])
        elif name == "poly":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color)
            p.drawPolygon(QPolygonF([QPointF(*pt) for pt in op[1]]))
        elif name == "dot":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color)
            p.drawEllipse(QPointF(op[1], op[2]), op[3], op[3])
    p.end()
    return QIcon(pm)
