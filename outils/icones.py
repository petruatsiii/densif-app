"""Icône de l'application en .ico (Windows), .icns (macOS) et .png (Linux), dessinée comme ressources/icones/densif.svg.

    python outils/icones.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

R = Path(__file__).resolve().parent.parent / "application6" / "ressources"


def dessiner(n: int = 1024) -> Image.Image:
    k = n / 256
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, n - 1, n - 1], radius=56 * k, fill="#c2410c")
    for y in (58, 180):
        d.rounded_rectangle([52 * k, y * k, 204 * k, (y + 18) * k], radius=6 * k, fill=(255, 255, 255, 235))
    for y, h, a in ((88, 10, 255), (104, 8, 217), (118, 6, 191), (130, 6, 191), (142, 8, 217), (156, 10, 255)):
        d.rounded_rectangle([62 * k, y * k, 194 * k, (y + h) * k], radius=3 * k, fill=(253, 228, 211, a))
    return im


if __name__ == "__main__":
    im = dessiner()
    im.resize((256, 256), Image.LANCZOS).save(R / "densif.png")
    im.save(R / "densif.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    im.save(R / "densif.icns")
    print("icônes écrites dans", R)
