"""Outils communs aux animations : paramètres du moteur C++, curseur réel, minuteur d'animation, schéma de pièce.
Aucun calcul physique ici : les valeurs dessinées viennent toutes du moteur C++ (densif_core)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView, QHBoxLayout, QLabel, QSlider, QWidget

from .. import moteurs


def parametres_reference():
    """Paramètres typés du moteur C++ (configuration de référence)."""
    import densif_core
    cfg = moteurs.configuration()
    return densif_core.parametres(cfg["materiau"], cfg["modele"])


def valeur_materiau(chemin: str) -> float:
    """Valeur d'une constante de materiau_peuplier.json (lecture de la configuration de référence)."""
    d = moteurs.configuration()["materiau"]
    for k in chemin.split("."):
        d = d[k]
    return float(d["valeur"])


def graphe(titre: str, x: str, y: str, log_y: bool = False):
    import pyqtgraph as pg
    pg.setConfigOptions(background="w", foreground="k", antialias=True)
    g = pg.PlotWidget(title=titre)
    g.setLabel("bottom", x)
    g.setLabel("left", y)
    for axe in ("bottom", "left"):
        g.getAxis(axe).enableAutoSIPrefix(False)
    if log_y:
        g.setLogMode(x=False, y=True)
    g.addLegend(offset=(5, 5))
    return g


class Curseur(QWidget):
    """Curseur à valeur réelle avec son libellé : bas..haut, n pas."""

    def __init__(self, libelle: str, unite: str, bas: float, haut: float, valeur: float, n: int = 200, rappel=None,
                 decimales: int = 1):
        super().__init__()
        self.bas, self.haut, self.n, self.libelle, self.unite, self.decimales = bas, haut, n, libelle, unite, decimales
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.etiquette = QLabel()
        self.etiquette.setMinimumWidth(260)
        self.s = QSlider(Qt.Horizontal)
        self.s.setRange(0, n)
        lay.addWidget(self.etiquette)
        lay.addWidget(self.s, 1)
        self.s.valueChanged.connect(self._maj)
        self._rappel = rappel
        self.regler(valeur)

    def valeur(self) -> float:
        return self.bas + (self.haut - self.bas) * self.s.value() / self.n

    def regler(self, v: float) -> None:
        self.s.setValue(int(round((min(max(v, self.bas), self.haut) - self.bas) / (self.haut - self.bas) * self.n)))
        self._maj()

    def _maj(self, *_):
        self.etiquette.setText(f"{self.libelle} : {self.valeur():.{self.decimales}f} {self.unite}".rstrip())
        if self._rappel:
            self._rappel()


class VueAjustee(QGraphicsView):
    """Vue d'une scène toujours ajustée à la fenêtre (rectangle de la scène entier visible)."""

    def __init__(self, parent=None, largeur_min: int = 220, largeur_max: int = 320):
        super().__init__(QGraphicsScene(parent))
        self.setMinimumWidth(largeur_min)
        self.setMaximumWidth(largeur_max)
        self.setRenderHint(QPainter.Antialiasing)

    def ajuster(self) -> None:
        self.fitInView(self.scene().sceneRect(), Qt.KeepAspectRatio)

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        self.ajuster()

    def showEvent(self, ev):
        super().showEvent(ev)
        self.ajuster()
