"""Placement des conditions de passage (réceptivités) à côté des transitions, sans chevauchement (logique pure).

Pour chaque barre de transition, on essaie plusieurs positions (à droite / à gauche, décalées verticalement, avec
une coupure de ligne de plus en plus étroite) et on garde la moins coûteuse : le coût est la surface recouverte
sur les étapes, actions, traits, autres textes et conditions déjà placées, plus une petite pénalité d'éloignement."""

BOX_WEIGHT = 8.0          # un texte sur une étape ou une action est pire qu'un texte sur un trait voisin
PATH_WEIGHT = 25.0        # un texte posé sur un trait coûte beaucoup plus qu'un simple frôlement
WRAPS = (40, 30, 22)      # largeurs de coupure essayées (caractères) : le moins de lignes possible d'abord


def _area(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def _segments(points, pad=2.0):
    out = []
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        out.append((min(x1, x2) - pad, min(y1, y2) - pad, max(x1, x2) + pad, max(y1, y2) + pad))
    return out


def obstacles(lay, measure_small, ignore_tags=False):
    """[(rect, poids)] : tout ce que les conditions ne doivent pas recouvrir."""
    obs = []
    for st in lay["steps"]:
        size = st.get("size", 34)
        obs.append(((st["x"] - 2, st["y"] - 2, st["x"] + size + 2, st["y"] + size + 2), BOX_WEIGHT))
    for ab in lay["actions"]:
        obs.append(((ab["x"], ab["y"], ab["x"] + ab["w"], ab["y"] + ab["h"]), BOX_WEIGHT))
    for pts in list(lay["paths"]) + list(lay["return_paths"]):
        obs += [(r, PATH_WEIGHT) for r in _segments(pts)]
    for b in lay["bars"]:
        x1, y1, x2, _y2 = b["bar"]
        obs.append(((x1 - 3, y1 - 5, x2 + 3, y1 + 5), PATH_WEIGHT))
        for xa, xb, yy in b.get("double", []):
            obs.append(((xa, yy - 2, xb, yy + 2), PATH_WEIGHT))
        if b.get("tags") and not ignore_tags:
            w, h = measure_small("  ".join(b["tags"]))
            tx, ty = b["tag_pos"]
            if b.get("tag_left"):
                tx -= w
            obs.append(((tx, ty, tx + w, ty + h), 1.0))
    for lb in lay["labels"]:
        w, h = measure_small(lb["text"])
        x = lb["x"] - (w if lb.get("left") else 0)
        obs.append(((x, lb["y"] - h / 2, x + w, lb["y"] + h / 2), 1.0))
    for n in lay["notes"]:
        w, h = measure_small(n["text"])
        x = n["x"] - (w if n.get("left") else 0)
        obs.append(((x, n["y"] - h / 2, x + w, n["y"] + h / 2), 1.0))
    return obs


AMBIG_COST = 400.0        # condition plus proche d'une autre barre que de la sienne : elle se lirait comme la sienne


def _hgap(rect, xa, xb):
    """Écart horizontal entre le rectangle et le segment [xa, xb] (0 s'ils se recouvrent)."""
    return max(0.0, rect[0] - xb, xa - rect[2])


def place_conditions(lay, lines_for, measure, measure_small, oneline=False, ignore_tags=True, empty_text="=1"):
    """Retourne {indice de barre : (x, y_haut, lignes, rect)}.
    lines_for(recept, largeur) -> liste de lignes ; measure(lignes) -> (largeur, hauteur)."""
    obs = obstacles(lay, measure_small, ignore_tags)
    placed = []
    result = {}
    order = sorted(range(len(lay["bars"])), key=lambda i: (lay["bars"][i]["bar"][1], lay["bars"][i]["bar"][0]))
    for i in order:
        b = lay["bars"][i]
        recept = " ".join(b.get("label", b["recept"]).split()) or empty_text      # transition sans condition : « =1 »
        if not recept:
            continue
        x1, y1, x2, _y2 = b["bar"]
        parts = b.get("parts")                   # forçage : une condition par forçage, toutes affichées
        wraps = (0,) if oneline else (WRAPS[0],) if parts else WRAPS
        best = None
        for level, width in enumerate(wraps):
            if parts:
                lines = list(parts) if oneline else [x for p in parts for x in lines_for(p, width)]
            else:
                lines = [recept] if oneline else lines_for(recept, width)
            w, h = measure(lines)
            # forçage : première ligne en face de la barre, les suivantes en dessous (place réservée au-dessus de l'étape)
            base = (h - measure(lines[:1])[1]) / 2 if parts else 0.0
            near = [(r, k) for r, k in obs + [(p, 1.0) for p in placed] if r[3] > y1 - 12 * h and r[1] < y1 + 12 * h]
            right_first = not b.get("tag_left")         # retour parti à gauche : sa condition à gauche (côté libre)
            sides = [x2 + 5, x1 - 5 - w] if right_first else [x1 - 5 - w, x2 + 5]
            for step in range(0, 13):
                for dy in ((0,) if step == 0 else (step * h / 2, -step * h / 2)):
                    for si, cx0 in enumerate(sides):
                        for kx in range(0, 6):                       # glissement horizontal : plus proche qu'un grand saut vertical
                            cx = cx0 + (kx * 28 if si == 0 else -kx * 28)
                            rect = (cx - 1, y1 - h / 2 + base + dy - 1, cx + w + 1, y1 + h / 2 + base + dy + 1)
                            cost = sum(_area(rect, r) * k for r, k in near)
                            own = _hgap(rect, x1, x2)
                            for j, ob in enumerate(lay["bars"]):          # barre voisine plus proche du texte
                                if j != i and rect[1] - 4 <= ob["bar"][1] <= rect[3] + 4 \
                                        and _hgap(rect, ob["bar"][0], ob["bar"][2]) < own + 2:
                                    cost += AMBIG_COST
                                    break
                            if rect[0] < 4:                      # hors du dessin à gauche : texte coupé
                                cost += (4 - rect[0]) * h * 4
                            cost += 1.2 * abs(dy) + 0.6 * 28 * kx + 6 * si + 40 * level + (25 if dy < 0 else 0)      # au plus près de la barre ; au-dessus : se lirait comme la transition précédente
                            if best is None or cost < best[0]:
                                best = (cost, cx, y1 - h / 2 + base + dy, lines, rect)
                if best and best[0] < 1.0 and level == 0:
                    break
            if best and best[0] < 60:
                break                                   # position propre trouvée : inutile de rétrécir davantage
        if best:
            _c, cx, top, lines, rect = best
            placed.append(rect)
            result[i] = (cx, top, lines, rect)
    return result
