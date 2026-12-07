"""Animations (J8) : ce que modélise chaque équation, réglable par curseurs. Chaque valeur affichée est calculée par le
moteur C++ (densif_core) avec les constantes de la configuration de référence ; l'interface ne fait que dessiner.
Animations disponibles : transition vitreuse (les autres arrivent au fil de J8, voir PLAN.md)."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QPushButton, QSlider, QStackedWidget, QVBoxLayout,
                               QWidget)

from .. import moteurs


def parametres_reference():
    """Paramètres typés du moteur C++ (configuration de référence)."""
    import densif_core
    cfg = moteurs.configuration()
    return densif_core.parametres(cfg["materiau"], cfg["modele"])


class Curseur(QWidget):
    """Curseur à valeur réelle avec son libellé : bas..haut, n pas."""

    def __init__(self, libelle: str, unite: str, bas: float, haut: float, valeur: float, n: int = 200, rappel=None):
        super().__init__()
        self.bas, self.haut, self.n, self.libelle, self.unite = bas, haut, n, libelle, unite
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.etiquette = QLabel()
        self.etiquette.setMinimumWidth(230)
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
        self.etiquette.setText(f"{self.libelle} : {self.valeur():.1f} {self.unite}")
        if self._rappel:
            self._rappel()


class AnimationTransitionVitreuse(QWidget):
    """Tg(M) de la paroi (Kwei, lignine en place) : un point (T, M) passe de l'état vitreux (sous la courbe) à l'état
    caoutchoutique (au-dessus) ; à droite, le module de la paroi Es(T) à cette humidité (loi en place) et le point."""
    titre = "Transition vitreuse et module de la paroi"
    bloc = "tg"

    def __init__(self):
        super().__init__()
        import pyqtgraph as pg
        pg.setConfigOptions(background="w", foreground="k", antialias=True)
        self.p = parametres_reference()
        lay = QVBoxLayout(self)
        exp = QLabel("La paroi est vitreuse (raide) quand T < Tg(M) et caoutchoutique (molle) au-dessus. L'eau abaisse "
                     "Tg (loi de Kwei) : à humidité élevée, la paroi devient molle à plus basse température. "
                     "Toutes les valeurs sont calculées par le moteur C++ (constantes de référence).")
        exp.setWordWrap(True)
        lay.addWidget(exp)
        g = QHBoxLayout()
        self.g_tg = pg.PlotWidget(title="Tg(M) de la paroi et point (M, T)")
        self.g_tg.setLabel("bottom", "humidité M (%)")
        self.g_tg.setLabel("left", "température (°C)")
        self.g_es = pg.PlotWidget(title="Module de la paroi Es(T) à l'humidité choisie")
        self.g_es.setLabel("bottom", "température T (°C)")
        self.g_es.setLabel("left", "Es (MPa)")
        self.g_es.setLogMode(x=False, y=True)
        g.addWidget(self.g_tg)
        g.addWidget(self.g_es)
        lay.addLayout(g, 1)
        self.c_T = Curseur("température T", "°C", 0.0, 240.0, 20.0, 240, self.dessiner)
        self.c_M = Curseur("humidité M", "%", 0.0, 30.0, 12.0, 300, self.dessiner)
        lay.addWidget(self.c_T)
        lay.addWidget(self.c_M)
        b = QHBoxLayout()
        self.b_animer = QPushButton("Animer : chauffer de 20 à 170 °C")
        self.b_animer.clicked.connect(self.animer)
        self.info = QLabel("")
        self.info.setWordWrap(True)
        b.addWidget(self.b_animer)
        b.addWidget(self.info, 1)
        lay.addLayout(b)
        self.minuteur = QTimer(self)
        self.minuteur.setInterval(30)
        self.minuteur.timeout.connect(self._tic)
        self.dessiner()

    def valeurs(self, T: float, M: float) -> dict:
        """Grandeurs affichées, toutes calculées par le moteur C++."""
        import densif_core
        Tg = float(densif_core.Tg_paroi(M, self.p))
        return {"Tg_C": Tg, "T_etoile_C": T - Tg, "Es_MPa": float(densif_core.module_paroi_en_place(T, M, self.p))}

    def dessiner(self) -> None:
        if not hasattr(self, "c_M"):
            return
        import densif_core
        import pyqtgraph as pg
        T, M = self.c_T.valeur(), self.c_M.valeur()
        Mg = np.linspace(0.0, 30.0, 301)
        Tg = densif_core.Tg_paroi(Mg, self.p)
        self.g_tg.clear()
        self.g_tg.plot(Mg, Tg, pen=pg.mkPen("k", width=2))
        v = self.valeurs(T, M)
        vitreux = v["T_etoile_C"] < 0
        coul = "#1f77b4" if vitreux else "#c0392b"
        self.g_tg.plot([M], [T], pen=None, symbol="o", symbolSize=14, symbolBrush=coul)
        self.g_tg.setYRange(-20, 260)
        Tg_ = np.linspace(0.0, 240.0, 241)
        self.g_es.clear()
        self.g_es.plot(Tg_, densif_core.module_paroi_en_place(Tg_, np.full_like(Tg_, M), self.p),
                       pen=pg.mkPen("k", width=2))
        self.g_es.plot([T], [v["Es_MPa"]], pen=None, symbol="o", symbolSize=14, symbolBrush=coul)
        self.dernier = v
        self.info.setText(f"Tg = {v['Tg_C']:.1f} °C ; T* = T − Tg = {v['T_etoile_C']:+.1f} °C → "
                          f"<b>{'vitreux' if vitreux else 'caoutchoutique'}</b> ; Es = {v['Es_MPa']:.0f} MPa.")

    def animer(self) -> None:
        self.c_T.regler(20.0)
        self.minuteur.start()

    def _tic(self) -> None:
        T = self.c_T.valeur() + 1.0
        if T > 170.0:
            self.minuteur.stop()
            return
        self.c_T.regler(T)

    def arreter(self) -> None:
        self.minuteur.stop()


ANIMATIONS = [AnimationTransitionVitreuse]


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
        """Ouvre l'animation attachée au bloc du grand schéma ; False s'il n'y en a pas."""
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
