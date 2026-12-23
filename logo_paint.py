"""Logo « notepad / FOR MTC » avec un motif de grafcet, en relief léger (1.17.7).

Dessiné par le code (pas d'image) : filigrane des éditeurs vides (ui_widgets.Watermark), écran d'attente au démarrage
(main.py) et image splash.png de l'exécutable (make_assets.py). Ce module n'importe que QtCore / QtGui : main.py
l'utilise avant de charger le reste de l'application.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen

DRAW_W, DRAW_H = 470.0, 170.0                       # dessin en 470 x 170, mis à l'échelle


def _text(text, px, weight, italic=False, spacing=0.0):
    font = QFont("Segoe UI")
    font.setPixelSize(max(6, int(px)))
    font.setWeight(weight)
    font.setItalic(italic)
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    path = QPainterPath()
    path.addText(0, 0, font, text)
    return path


def logo_shapes():
    """[(chemin, rempli ?, épaisseur du trait)] du logo dans un repère de DRAW_W x DRAW_H."""
    shapes = []
    for y in (0, 124):                                    # étapes 1 et 2
        r = QPainterPath()
        r.addRect(0, y, 46, 46)
        shapes.append((r, False, 4))
    liaison = QPainterPath()
    liaison.moveTo(23, 46)
    liaison.lineTo(23, 124)
    shapes.append((liaison, False, 4))
    barre = QPainterPath()                                # barre de transition
    barre.moveTo(6, 85)
    barre.lineTo(40, 85)
    shapes.append((barre, False, 7))
    for txt, cy in (("1", 23), ("2", 147)):
        chiffre = _text(txt, 24, QFont.Weight.DemiBold)
        box = chiffre.boundingRect()
        chiffre.translate(23 - box.center().x(), cy - box.center().y())
        shapes.append((chiffre, True, 0))
    note = _text("notepad", 74, QFont.Weight.Light, True, -1)
    note.translate(76, 80)
    fortil = _text("FOR MTC", 28, QFont.Weight.Black, False, 8)
    fortil.translate(80, 132)
    for path in (note, fortil):
        shapes.append((path, True, 0))
    return shapes


def paint_logo(p, w, h, fill_w=0.58, fill_h=0.46):
    """Dessine le logo centré dans un rectangle w x h (au plus fill_w de la largeur et fill_h de la hauteur)."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    sc = min(w * fill_w / DRAW_W, h * fill_h / DRAW_H)
    p.translate(w / 2 - DRAW_W / 2 * sc, h / 2 - DRAW_H / 2 * sc)
    p.scale(sc, sc)
    shapes = logo_shapes()
    for dx, dy, color in ((-1.1, -1.1, QColor(255, 255, 255, 230)),      # lumière en haut à gauche
                          (1.1, 1.1, QColor(0, 0, 0, 55)),               # ombre en bas à droite
                          (0, 0, QColor(120, 130, 140, 40))):            # face
        p.save()
        p.translate(dx, dy)
        for path, filled, lw in shapes:
            if filled:
                p.fillPath(path, color)
            else:
                p.setPen(QPen(color, lw))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPath(path)
        p.restore()
    p.restore()


SPLASH_W, SPLASH_H = 620, 300
SPLASH_BG = QColor("#f0f0f0")                       # gris de la fenêtre (thème clair de main.py)


def paint_splash(p, version_text=""):
    """Écran d'attente : fond gris de la fenêtre, cadre fin, logo, version en bas à droite."""
    p.fillRect(0, 0, SPLASH_W, SPLASH_H, SPLASH_BG)
    p.setPen(QPen(QColor("#B8B8B8"), 1))
    p.drawRect(0, 0, SPLASH_W - 1, SPLASH_H - 1)
    paint_logo(p, SPLASH_W, SPLASH_H - 24, fill_w=0.80, fill_h=0.62)
    if version_text:
        font = QFont("Segoe UI")
        font.setPixelSize(12)
        p.setFont(font)
        p.setPen(QColor("#8A8A8A"))
        p.drawText(0, 0, SPLASH_W - 14, SPLASH_H - 10,
                   int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignBottom), version_text)
