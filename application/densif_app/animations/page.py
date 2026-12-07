"""Animations (J8) : ce que modélise chaque équation, réglable par curseurs (cahier des charges, point 11). Chaque
valeur affichée est calculée par le moteur C++ (densif_core) avec les constantes de la configuration de référence ;
l'interface ne fait que dessiner. Chaque animation est rattachée à un bloc (attribut « bloc ») ; les stations du parcours
du modèle l'ouvrent par ce bloc (clé « animation » de contenu/parcours/stations.json)."""
from __future__ import annotations

from PySide6.QtWidgets import QHBoxLayout, QListWidget, QStackedWidget, QWidget

from .commun import Curseur, parametres_reference  # noqa: F401  (utilisés par les tests et d'autres pages)
from .materiau import AnimationCellules, AnimationModulesParoi, AnimationTransitionVitreuse
from .ouverture import AnimationOuverture
from .piece import AnimationCouchesSerie, AnimationSechage, AnimationThermique, AnimationViscosite


ANIMATIONS = [AnimationThermique, AnimationSechage, AnimationTransitionVitreuse, AnimationModulesParoi,
              AnimationCellules, AnimationCouchesSerie, AnimationViscosite, AnimationOuverture]


class PageAnimations(QWidget):
    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        self.liste = QListWidget()
        self.liste.setFixedWidth(260)
        self.pile = QStackedWidget()
        self.animations = []
        for cls in ANIMATIONS:
            self.liste.addItem(cls.titre)
            self.animations.append(None)
            self.pile.addWidget(QWidget())                  # construite à la première ouverture
        self.liste.currentRowChanged.connect(self.montrer)
        lay.addWidget(self.liste)
        lay.addWidget(self.pile, 1)

    def montrer(self, i: int) -> None:
        if not 0 <= i < len(ANIMATIONS):
            return
        for a in self.animations:
            if a is not None:
                a.arreter()
        if self.animations[i] is None:
            a = ANIMATIONS[i]()
            old = self.pile.widget(i)
            self.pile.removeWidget(old)
            self.pile.insertWidget(i, a)
            self.animations[i] = a
        self.pile.setCurrentIndex(i)
        if self.liste.currentRow() != i:
            self.liste.setCurrentRow(i)

    def montrer_bloc(self, bloc: str) -> bool:
        """Ouvre l'animation attachée au bloc (station du parcours) ; False s'il n'y en a pas."""
        for i, cls in enumerate(ANIMATIONS):
            if cls.bloc == bloc:
                self.montrer(i)
                return True
        return False

    def showEvent(self, ev):
        super().showEvent(ev)
        if self.liste.currentRow() < 0:
            self.montrer(0)

    def fermer(self) -> None:
        for a in self.animations:
            if a is not None:
                a.arreter()
