"""Animation de l'ouverture : à la remontée du plateau, les parois écrasées se décollent ; une part de la recouvrance
est instantanée (pendant la remontée), l'autre différée (pendant le suivi et à l'air). Le maintien réduit les deux.
Valeurs : moteur C++ (etat_ouverture, ouverture_complete), constantes de référence. Affichage seulement."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, \
    QWidget

from .. import moteurs
from .commun import Curseur, VueAjustee, graphe
from .piece import REGLAGES, piece_de_base

MAINTIENS_MIN = (0.0, 1.0, 2.0, 4.0, 7.0, 10.0, 15.0, 20.0)     # durées comparées (graphique de droite)


class AnimationOuverture(QWidget):
    titre = "Ouverture : part instantanée et part différée"
    bloc = "ouverture"

    def __init__(self):
        super().__init__()
        import pyqtgraph as pg
        self.base = piece_de_base()
        lay = QVBoxLayout(self)
        exp = QLabel("À l'ouverture, le plateau remonte : les parois écrasées se décollent et la pièce regagne une "
                     "partie de son épaisseur, d'abord tout de suite (part instantanée, pendant la remontée), puis "
                     "lentement (part différée, pendant le suivi à 200 N et à l'air avant la mesure). Plus le "
                     "maintien est long, plus la contrainte a relaxé et moins la pièce reprend. Valeurs calculées par "
                     "le moteur C++ (état à l'ouverture et courbes d'ouverture), constantes de référence.")
        exp.setWordWrap(True)
        lay.addWidget(exp)
        g = QHBoxLayout()
        self.vue = VueAjustee(self, 220, 300)
        self.g_suivi = graphe("Épaisseur reprise après la fermeture", "temps du suivi (s)", "Δ (mm)")
        self.c_suivi = self.g_suivi.plot(pen=pg.mkPen("k", width=3), name="Δ(t) : instantanée + différée")
        self.c_inst = self.g_suivi.plot(pen=pg.mkPen("#1f77b4", width=1, style=Qt.DashLine), name="part instantanée")
        self.p_suivi = self.g_suivi.plot(pen=None, symbol="o", symbolSize=12, symbolBrush="#c0392b")
        self.g_parts = graphe("Effet du maintien", "durée du maintien (min)", "mm")
        self.c_pi = self.g_parts.plot(pen=pg.mkPen("#1f77b4", width=2), symbol="o", symbolSize=6,
                                      name="part instantanée")
        self.c_pd = self.g_parts.plot(pen=pg.mkPen("#e67e22", width=2), symbol="o", symbolSize=6,
                                      name="part différée (fin du suivi)")
        self.ligne_m = pg.InfiniteLine(angle=90, pen=pg.mkPen("k", style=Qt.DotLine))
        self.g_parts.addItem(self.ligne_m)
        g.addWidget(self.vue)
        g.addWidget(self.g_suivi, 1)
        g.addWidget(self.g_parts, 1)
        lay.addLayout(g, 1)
        self.curseurs = {}
        for cle, v0 in (("t_maintien_min", 0.0), ("M0_pct", None), ("T_plateaux_C", None)):
            lib, u, bas, haut, n = REGLAGES[cle]
            v = moteurs.conditions_de(self.base)[cle] if v0 is None else v0
            self.curseurs[cle] = Curseur(lib, u, bas, haut, v, n, self._plus_tard)
            lay.addWidget(self.curseurs[cle])
        b = QHBoxLayout()
        self.b_lire = QPushButton("▶ Ouvrir")
        self.b_lire.setCheckable(True)
        self.b_lire.toggled.connect(self._lecture)
        self.temps = QSlider(Qt.Horizontal)
        self.temps.setRange(0, 120)                     # 0 = presse fermée ; 1..120 : instants du suivi
        self.temps.valueChanged.connect(self.dessiner)
        self.info = QLabel("")
        self.info.setWordWrap(True)
        self.info.setMinimumWidth(420)
        b.addWidget(self.b_lire)
        b.addWidget(self.temps, 1)
        b.addWidget(self.info)
        lay.addLayout(b)
        self.attente = QTimer(self)
        self.attente.setSingleShot(True)
        self.attente.setInterval(300)
        self.attente.timeout.connect(self.calculer)
        self.minuteur = QTimer(self)
        self.minuteur.setInterval(40)
        self.minuteur.timeout.connect(self._suivant)
        self.calculer()

    def _plus_tard(self) -> None:
        if hasattr(self, "attente"):
            self.attente.start()

    def essai(self, t_maintien_min: float | None = None):
        c = {k: s.valeur() for k, s in self.curseurs.items()}
        if t_maintien_min is not None:
            c["t_maintien_min"] = t_maintien_min
        return moteurs.essai_libre(self.base, **c)

    @staticmethod
    def ouverture(essai) -> tuple[dict, dict]:
        """État à l'ouverture et courbes d'ouverture (moteur C++)."""
        import densif_core
        cfg = moteurs.configuration()
        et = densif_core.etat_ouverture(essai, cfg)
        return et, densif_core.ouverture_complete(essai, et, cfg)

    def calculer(self) -> None:
        self.e = self.essai()
        self.et, self.oc = self.ouverture(self.e)
        self.c_suivi.setData(self.oc["suivi_t_s"], self.oc["suivi_delta_mm"])
        self.c_inst.setData([0.0, float(self.oc["suivi_t_s"][-1])], [self.oc["instantane_mm"]] * 2)
        pi, pd = [], []
        for m in MAINTIENS_MIN:
            _, oc = self.ouverture(self.essai(m))
            pi.append(oc["instantane_mm"])
            pd.append(oc["differe_suivi_mm"])
        self.parts = {"maintien_min": np.array(MAINTIENS_MIN), "instantane_mm": np.array(pi),
                      "differe_mm": np.array(pd)}
        self.c_pi.setData(self.parts["maintien_min"], self.parts["instantane_mm"])
        self.c_pd.setData(self.parts["maintien_min"], self.parts["differe_mm"])
        self.ligne_m.setValue(self.curseurs["t_maintien_min"].valeur())
        self.dessiner()

    def dessiner(self, *_) -> None:
        k = self.temps.value()
        e0, u = float(self.e.e0_mm), float(self.et["u_bois_mm"])
        if k == 0:
            delta, t, etape = 0.0, None, "presse fermée (fin du maintien)"
        else:
            t = float(self.oc["suivi_t_s"][k])
            delta = float(self.oc["suivi_delta_mm"][k])
            etape = f"suivi à 200 N, t = {t:.1f} s"
        if t is None:
            self.p_suivi.setData([], [])
        else:
            self.p_suivi.setData([t], [delta])
        epaisseur = e0 - u + delta
        self.dernier = {"delta_mm": delta, "epaisseur_mm": epaisseur, "instantane_mm": self.oc["instantane_mm"],
                        "differe_mm": self.oc["differe_suivi_mm"], "e_apres_mm": self.oc["epaisseur_apres_mm"]}
        self._piece(e0, e0 - u, epaisseur)
        self.info.setText(f"{etape} · épaisseur {epaisseur:.2f} mm (fermée {e0 - u:.2f} mm, initiale {e0:.2f} mm)"
                          f"<br>part instantanée {self.oc['instantane_mm']:.2f} mm · part différée au bout du suivi "
                          f"{self.oc['differe_suivi_mm']:.2f} mm · épaisseur mesurée après sortie (prévue) "
                          f"{self.oc['epaisseur_apres_mm']:.2f} mm · r à l'ouverture {self.et['r_ouv']:.3f}")

    def _piece(self, e0: float, fermee: float, actuelle: float) -> None:
        """Pièce dessinée à l'échelle : parois écrasées (traits) qui s'écartent à mesure que l'épaisseur revient."""
        sc = self.vue.scene()
        sc.clear()
        ech = 160.0 / e0
        n = 14
        h = actuelle * ech
        sc.addRect(0.0, -h, 160.0, h, QPen(Qt.NoPen), QBrush(QColor("#f3e5c8")))
        for k in range(1, n):
            y = -h * k / n
            sc.addLine(0.0, y, 160.0, y, QPen(QColor("#8d6e63"), 2))
        sc.addRect(0.0, -fermee * ech, 160.0, fermee * ech, QPen(QColor("#1f77b4"), 1, Qt.DashLine))
        sc.addRect(0.0, -160.0, 160.0, 160.0, QPen(QColor("#888888"), 1, Qt.DashLine))
        gris = QBrush(QColor("#7f8c8d"))
        sc.addRect(-10.0, 0.0, 180.0, 8.0, QPen(Qt.NoPen), gris)
        sc.setSceneRect(-15, -170, 190, 185)
        self.vue.ajuster()

    def _lecture(self, actif: bool) -> None:
        if actif:
            if self.temps.value() >= self.temps.maximum():
                self.temps.setValue(0)
            self.minuteur.start()
        else:
            self.minuteur.stop()

    def _suivant(self) -> None:
        if self.temps.value() >= self.temps.maximum():
            self.b_lire.setChecked(False)
        else:
            self.temps.setValue(self.temps.value() + 1)

    def arreter(self) -> None:
        self.minuteur.stop()
        self.attente.stop()
        self.b_lire.setChecked(False)
