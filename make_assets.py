import os
from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import QImage, QPainter, QColor, QPen, QPolygonF

import version

HERE = os.path.dirname(os.path.abspath(__file__))


def make_icon(size=256):
    """Icône de l'application : crayon sur fond bleu (dessin original)."""
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 32.0, size / 32.0)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#1565c0"))
    p.drawRoundedRect(QRectF(0.5, 0.5, 31, 31), 6, 6)

    p.translate(16, 16)
    p.rotate(45)
    p.setPen(QPen(QColor("#263238"), 0.7))
    p.setBrush(QColor("#f5b942"))
    p.drawRect(QRectF(-4, -13, 8, 18))
    p.setBrush(QColor("#e57373"))
    p.drawRect(QRectF(-4, -17, 8, 4))
    p.setBrush(QColor("#f1d9b5"))
    p.drawPolygon(QPolygonF([QPointF(-4, 5), QPointF(4, 5), QPointF(0, 13)]))
    p.setBrush(QColor("#263238"))
    p.drawPolygon(QPolygonF([QPointF(-1.5, 10), QPointF(1.5, 10), QPointF(0, 13)]))
    p.end()
    return img


def make_version_info():
    """Ressource de version Windows (Propriétés > Détails de l'exe)."""
    nums = [int(n) for n in version.__version__.split(".")[:4]]
    nums += [0] * (4 - len(nums))
    tup = ", ".join(str(n) for n in nums)
    company = f"{version.COMPANY} - {version.DEPARTMENT}"
    description = f"{version.APP_NAME} Portable"
    legal = f"{version.AUTHOR}, {version.CREDITS}"
    content = f"""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({tup}),
    prodvers=({tup}),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('040C04B0', [
        StringStruct('CompanyName', '{company}'),
        StringStruct('FileDescription', '{description}'),
        StringStruct('FileVersion', '{version.__version__}'),
        StringStruct('InternalName', 'MTCNotepad'),
        StringStruct('LegalCopyright', '{legal}'),
        StringStruct('OriginalFilename', 'MTCNotepad.exe'),
        StringStruct('ProductName', '{version.APP_NAME}'),
        StringStruct('ProductVersion', '{version.__version__}')
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1036, 1200])])
  ]
)
"""
    with open(os.path.join(HERE, "version_info.txt"), "w", encoding="utf-8") as f:
        f.write(content)


if __name__ == "__main__":
    icon = make_icon(256)
    ok_png = icon.save(os.path.join(HERE, "icon.png"))
    ok_ico = icon.save(os.path.join(HERE, "icon.ico"))
    make_version_info()
    print(f"icon.png : {'OK' if ok_png else 'ECHEC'} | icon.ico : {'OK' if ok_ico else 'ECHEC'} | version_info.txt : OK")