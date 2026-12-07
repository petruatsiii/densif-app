"""Équations mises en forme (refonte, à la demande de l'utilisateur) : rendu mathtext de matplotlib en image, gardé en
mémoire. Chaque équation affichée a sa source : la ligne de reference_python/documentation/ où elle est écrite,
montrée telle quelle à côté du rendu."""
from __future__ import annotations

import io

from . import theme

_CACHE: dict = {}


def image(latex: str, taille_pt: float = 15.0, couleur: str | None = None, echelle: float = 2.0):
    """QPixmap de l'expression (sans les $), nette sur les écrans haute densité (échelle 2)."""
    cle = (latex, taille_pt, couleur, echelle)
    if cle in _CACHE:
        return _CACHE[cle]
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import mathtext
    from matplotlib.font_manager import FontProperties
    from PySide6.QtGui import QPixmap
    tampon = io.BytesIO()
    mathtext.math_to_image(f"${latex}$", tampon, prop=FontProperties(size=taille_pt), dpi=72 * echelle,
                           format="png", color=couleur or theme.ENCRE)
    pm = QPixmap()
    pm.loadFromData(tampon.getvalue(), "PNG")
    pm.setDevicePixelRatio(echelle)
    _CACHE[cle] = pm
    return pm
