"""Intérieur de la pièce : ce qui se passe dans l'épaisseur, couche par couche, au cours de l'essai.
Les grandeurs viennent de Simulation.etat() du moteur C++, relevées après chaque pas (moteurs.releve_interieur).
Affichage seulement."""
from __future__ import annotations

import threading

import numpy as np
from PySide6.QtCore import QRectF, QThread, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import (QCheckBox, QComboBox, QGraphicsScene, QGraphicsView, QHBoxLayout, QLabel, QPushButton,
                               QSlider, QSplitter, QVBoxLayout, QWidget)

from .. import moteurs


class _Calcul(QThread):
    avance = Signal(float, str)
    fini = Signal(object)
    erreur = Signal(str)

    def __init__(self, essai, avec_maintien):
        super().__init__()
        self.essai, self.avec_maintien = essai, avec_maintien
        self.stop = threading.Event()

    def run(self):
        try:
            d = moteurs.releve_interieur(self.essai, self.avec_maintien, lambda t, p: self.avance.emit(t, p),
                                         self.stop.is_set)
            if d is not None:
                self.fini.emit(d)
        except Exception as exc:                             # pragma: no cover
            self.erreur.emit(str(exc))


def couleurs(v: np.ndarray, lo: float, hi: float) -> list[QColor]:
    """Même échelle que la carte (viridis) pour le schéma ; gris si la valeur manque."""
    import pyqtgraph as pg
    cm = pg.colormap.get("viridis")
    out = []
    for x in v:
        if not np.isfinite(x):
            out.append(QColor("#bbbbbb"))
            continue
        a = 0.0 if hi <= lo else min(max((x - lo) / (hi - lo), 0.0), 1.0)
        out.append(cm.map(a, mode="qcolor"))
    return out


class PageInterieur(QWidget):
    def __init__(self, essais=None):
        super().__init__()
        self._essais = essais
        self._calcul = None
        self.d = None
        lay = QVBoxLayout(self)
        haut = QHBoxLayout()
        self.choix = QComboBox()
        self.choix.setMinimumWidth(380)
        self.maintien = QCheckBox("avec le maintien")
        self.maintien.setChecked(True)
        self.b_calculer = QPushButton("Calculer (moteur C++)")
        self.b_calculer.clicked.connect(self.calculer)
        self.grandeur = QComboBox()
        for k, lib, u in moteurs.GRANDEURS_COUCHES:
            self.grandeur.addItem(lib if u == "—" else f"{lib} ({u})", k)
        self.grandeur.currentIndexChanged.connect(self.dessiner)
        self.etat = QLabel("")
        for w in (QLabel("Pièce :"), self.choix, self.maintien, self.b_calculer, QLabel("Grandeur :"), self.grandeur,
                  self.etat):
            haut.addWidget(w)
        haut.addStretch(1)
        lay.addLayout(haut)

        import pyqtgraph as pg
        from ..theme import options_graphes; options_graphes()
        sp = QSplitter(Qt.Horizontal)
        gauche = QWidget()
        lg = QVBoxLayout(gauche)
        self.carte = pg.PlotWidget(title="Carte espace-temps")
        self.carte.setLabel("bottom", "temps (s)")
        self.carte.setLabel("left", "position initiale dans l'épaisseur z0 (mm)")
        self.image = pg.ImageItem()
        self.carte.addItem(self.image)
        self.barre = pg.ColorBarItem(colorMap=pg.colormap.get("viridis"), interactive=False)
        self.barre.setImageItem(self.image, insert_in=self.carte.getPlotItem())
        self.ligne_t = pg.InfiniteLine(angle=90, pen=pg.mkPen("r", width=1))
        self.carte.addItem(self.ligne_t)
        self.sigma = pg.PlotWidget(title="Contrainte")
        self.sigma.setLabel("bottom", "temps (s)")
        self.sigma.setLabel("left", "σ (MPa)")
        self.courbe_s = self.sigma.plot([], [], pen=pg.mkPen("k", width=2))
        self.ligne_s = pg.InfiniteLine(angle=90, pen=pg.mkPen("r", width=1))
        self.sigma.addItem(self.ligne_s)
        lg.addWidget(self.carte, 3)
        lg.addWidget(self.sigma, 1)
        sp.addWidget(gauche)
        droite = QWidget()
        ld = QVBoxLayout(droite)
        self.profil = pg.PlotWidget(title="Profil dans l'épaisseur")
        self.profil.setLabel("left", "position initiale z0 (mm)")
        self.courbe_p = self.profil.plot([], [], pen=pg.mkPen("#1f5fa8", width=2), symbol="o", symbolSize=4)
        ld.addWidget(self.profil, 3)
        self.scene = QGraphicsScene(self)               # gardée : sinon libérée par Python
        self.vue = QGraphicsView(self.scene)
        self.vue.setMinimumHeight(160)
        ld.addWidget(QLabel("La pièce (couches à l'échelle de leur épaisseur actuelle, couleur = grandeur choisie) :"))
        ld.addWidget(self.vue, 2)
        sp.addWidget(droite)
        sp.setSizes([700, 500])
        lay.addWidget(sp, 1)
        bas = QHBoxLayout()
        self.b_lire = QPushButton("Lecture")
        self.b_lire.setCheckable(True)
        self.b_lire.toggled.connect(self._lecture)
        self.curseur = QSlider(Qt.Horizontal)
        self.curseur.valueChanged.connect(self.instant)
        self.texte_t = QLabel("")
        for w in (self.b_lire, self.curseur, self.texte_t):
            bas.addWidget(w)
        bas.setStretch(1, 1)
        lay.addLayout(bas)
        self.minuteur = QTimer(self)
        self.minuteur.timeout.connect(self._suivant)

    # -- données ---------------------------------------------------------------------------------------------
    def showEvent(self, ev):
        super().showEvent(ev)
        if self.choix.count() == 0:
            self.remplir()
        if self.d is None and self._calcul is None:
            self._depuis_piece_active()

    def _depuis_piece_active(self) -> None:
        """Pièce suivie (refonte R1) : même relevé C++ que le parcours, partagé ; calculé s'il manque."""
        from ..piece_active import piece_active
        pa = piece_active()
        codes = [e.code for e in self._essais]
        if pa.essai().code in codes:
            self.choix.setCurrentIndex(codes.index(pa.essai().code))
        self.maintien.setChecked(True)
        d = pa.releve()
        if d is not None:
            self._fini(d)
        else:
            self.etat.setText("calcul de la pièce suivie (moteur C++)…")
            pa.releve_pret.connect(self._releve_partage)

    def _releve_partage(self, d) -> None:
        from ..piece_active import piece_active
        try:
            piece_active().releve_pret.disconnect(self._releve_partage)
        except (RuntimeError, TypeError):
            pass
        if self._calcul is None:
            self._fini(d)

    def piece_changee(self, _e=None) -> None:
        self.d = None
        if self.isVisible():
            self._depuis_piece_active()

    def remplir(self) -> None:
        if self._essais is None:
            self._essais = [e for e in moteurs.essais() if e.phase == "A"] or moteurs.essais()
        self.choix.clear()
        for e in self._essais:
            self.choix.addItem(moteurs.libelle_essai(e))

    def calculer(self) -> None:
        if self._calcul is not None:
            return
        if self.choix.count() == 0:
            self.remplir()
        e = self._essais[self.choix.currentIndex()]
        self.b_calculer.setEnabled(False)
        self.etat.setText("calcul en cours…")
        self._calcul = _Calcul(e, self.maintien.isChecked())
        self._calcul.avance.connect(lambda t, p: self.etat.setText(f"calcul en cours… {p}, t = {t:.0f} s"))
        self._calcul.fini.connect(self._fini)
        self._calcul.erreur.connect(lambda t: (self._liberer(), self.etat.setText(f"erreur : {t}")))
        self._calcul.start()

    def _liberer(self) -> None:
        if self._calcul is not None:
            self._calcul.wait()
        self._calcul = None
        self.b_calculer.setEnabled(True)

    def _fini(self, d: dict) -> None:
        if self._calcul is not None:
            self._liberer()
        self.d = d
        self.etat.setText(f"{len(d['t_s'])} instants × {d['T_C'].shape[1]} couches")
        self.courbe_s.setData(d["t_s"], d["sigma_MPa"])
        self.curseur.blockSignals(True)
        self.curseur.setRange(0, len(d["t_s"]) - 1)
        self.curseur.setValue(len(d["t_s"]) - 1)
        self.curseur.blockSignals(False)
        self.dessiner()

    # -- affichage -------------------------------------------------------------------------------------------
    def cle(self) -> str:
        return self.grandeur.currentData()

    def dessiner(self) -> None:
        if self.d is None:
            return
        v, t, z = self.d[self.cle()], self.d["t_s"], self.d["z0_mm"]
        fini = v[np.isfinite(v)]
        self.lo, self.hi = (float(fini.min()), float(fini.max())) if fini.size else (0.0, 1.0)
        if self.hi <= self.lo:
            self.hi = self.lo + 1e-9
        # grille de temps régulière (les pas du maintien s'allongent) : instant relevé le plus proche
        g = np.linspace(float(t[0]), float(t[-1]), 600)
        j = np.clip(np.searchsorted(t, g), 0, len(t) - 1)
        self.image.setImage(np.nan_to_num(v[j], nan=self.lo), autoLevels=False)
        self.image.setRect(QRectF(float(t[0]), 0.0, float(t[-1] - t[0]) or 1.0, float(self.d["e0_mm"])))
        self.barre.setLevels((self.lo, self.hi))
        lib = self.grandeur.currentText()
        self.carte.setTitle(f"Carte espace-temps : {lib}")
        self.profil.setLabel("bottom", lib)
        self.instant(self.curseur.value())

    def instant(self, i: int) -> None:
        """Profil, schéma et repère de temps à l'instant d'indice i."""
        if self.d is None or not 0 <= i < len(self.d["t_s"]):
            return
        t = float(self.d["t_s"][i])
        self.ligne_t.setValue(t)
        self.ligne_s.setValue(t)
        v = self.d[self.cle()][i]
        self.courbe_p.setData(v, self.d["z0_mm"])
        self.profil.setXRange(self.lo, self.hi, padding=0.05)
        self.texte_t.setText(f"t = {t:.2f} s · {self.d['phase'][i]} · σ = {self.d['sigma_MPa'][i]:.3f} MPa · "
                             f"épaisseur du bois {float(np.sum(self.d['h_mm'][i])):.2f} mm")
        self._schema(i, v)

    def _schema(self, i: int, v: np.ndarray) -> None:
        sc = self.vue.scene()
        sc.clear()
        h = self.d["h_mm"][i]
        echelle = 140.0 / float(self.d["e0_mm"])               # pixels par mm (pièce initiale : 140 px)
        y = 0.0
        stylo = QPen(Qt.NoPen)
        for hk, c in zip(h, couleurs(v, self.lo, self.hi)):    # couche 1 (face inférieure) en bas
            hp = float(hk) * echelle
            sc.addRect(0.0, -y - hp, 300.0, hp, stylo, QBrush(c))
            y += hp
        sc.addRect(0.0, -140.0, 300.0, 140.0, QPen(QColor("#888888"), 1, Qt.DashLine))   # épaisseur initiale
        sc.setSceneRect(-10, -150, 320, 160)

    def _lecture(self, actif: bool) -> None:
        if actif and self.d is not None:
            if self.curseur.value() >= self.curseur.maximum():
                self.curseur.setValue(0)
            self.minuteur.start(30)
        else:
            self.minuteur.stop()
            self.b_lire.setChecked(False)

    def _suivant(self) -> None:
        pas = max(1, len(self.d["t_s"]) // 300)
        if self.curseur.value() >= self.curseur.maximum():
            self._lecture(False)
        else:
            self.curseur.setValue(min(self.curseur.value() + pas, self.curseur.maximum()))

    def fermer(self) -> None:
        self.minuteur.stop()
        if self._calcul is not None:
            self._calcul.stop.set()
            self._calcul.wait()
            self._calcul = None
