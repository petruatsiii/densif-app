"""Page « Données » : chaque pièce désignée par ses conditions (code entre parenthèses) ; mesure (couleur) et
prévision C++ depuis les seules conditions initiales (noir), calibration de référence. Affichage seulement."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QListWidget, QSplitter, QVBoxLayout, QWidget

from .. import moteurs


class PageDonnees(QWidget):
    def __init__(self, essais=None):
        super().__init__()
        self._essais = essais
        self.visibles = []
        lay = QHBoxLayout(self)
        sp = QSplitter(Qt.Horizontal)
        gauche = QWidget()
        lg = QVBoxLayout(gauche)
        self.phase = QComboBox()
        self.phase.addItems(["toutes les phases", "phase A", "phase B", "phase C"])
        self.phase.currentIndexChanged.connect(self.filtrer)
        self.liste = QListWidget()
        self.liste.currentRowChanged.connect(self.afficher)
        lg.addWidget(self.phase)
        lg.addWidget(self.liste, 1)
        sp.addWidget(gauche)
        droite = QWidget()
        ld = QVBoxLayout(droite)
        self.info = QLabel("")
        self.info.setWordWrap(True)
        self.info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        ld.addWidget(self.info)
        import pyqtgraph as pg
        from ..theme import options_graphes; options_graphes()
        self.g_charge = pg.PlotWidget(title="Charge : contrainte et déformation du bois")
        self.g_charge.setLabel("bottom", "ε (déformation nominale du bois)")
        self.g_charge.setLabel("left", "σ (MPa)")
        self.g_charge.addLegend()
        self.g_maintien = pg.PlotWidget(title="Maintien : relaxation r(t) = σ(t) / σ(fin de charge)")
        self.g_maintien.setLabel("bottom", "temps depuis la fin de la charge (s)")
        self.g_maintien.setLabel("left", "r")
        self.g_maintien.addLegend()
        for g in (self.g_charge, self.g_maintien):
            g.getAxis("bottom").enableAutoSIPrefix(False)
            g.getAxis("left").enableAutoSIPrefix(False)
        ld.addWidget(self.g_charge, 3)
        ld.addWidget(self.g_maintien, 2)
        sp.addWidget(droite)
        sp.setSizes([470, 730])
        lay.addWidget(sp)

    def showEvent(self, ev):
        super().showEvent(ev)
        if self.liste.count() == 0:
            self.remplir()

    def remplir(self) -> None:
        if self._essais is None:
            self._essais = sorted(moteurs.essais(), key=lambda e: (e.phase, e.H, e.T_plateaux_C, e.v_mm_min,
                                                                    e.t_maintien_min, e.code))
        self.filtrer()

    def filtrer(self) -> None:
        if self._essais is None:
            return
        ph = {0: None, 1: "A", 2: "B", 3: "C"}[self.phase.currentIndex()]
        self.visibles = [e for e in self._essais if ph is None or e.phase == ph]
        self.liste.clear()
        for e in self.visibles:
            self.liste.addItem((f"{e.phase} · " if ph is None else "") + moteurs.libelle_essai(e))
            self.liste.item(self.liste.count() - 1).setToolTip(moteurs.libelle_essai(e))
        if self.visibles:
            from ..piece_active import piece_active
            codes = [e.code for e in self.visibles]
            c = piece_active().essai().code
            self.liste.setCurrentRow(codes.index(c) if c in codes else 0)

    def piece_changee(self, _e=None) -> None:
        if self._essais is not None:
            self.filtrer()

    def afficher(self, i: int) -> None:
        if not 0 <= i < len(self.visibles):
            return
        import pyqtgraph as pg
        e = self.visibles[i]
        m, p = moteurs.mesures(e), moteurs.prediction(e)
        for g in (self.g_charge, self.g_maintien):
            g.clear()
        bleu, noir = pg.mkPen("#1f77b4", width=2), pg.mkPen("k", width=2, style=Qt.DashLine)
        if m is not None:
            self.g_charge.plot(m["eps"], m["sigma_MPa"], pen=bleu, name="mesure")
            if m["r_maintien"] is not None:
                self.g_maintien.plot(m["t_maintien_s"], m["r_maintien"], pen=bleu, name="mesure")
        self.g_charge.plot(p["eps"], p["sigma_MPa"], pen=noir, name="prévision C++")
        if p["r_maintien"] is not None:
            self.g_maintien.plot(p["t_maintien_s"], p["r_maintien"], pen=noir, name="prévision C++")
        lignes = [f"<b>{moteurs.libelle_essai(e)}</b> — phase {e.phase}",
                  f"M0 = {e.M0_pct:.1f} % · ρ0 = {e.rho0:.0f} kg/m³ · e0 = {e.e0_mm:.2f} mm · plateaux "
                  f"{e.T_plateaux_C:.0f} °C · pièce à {e.T_initiale_C:.0f} °C · {e.v_mm_min:g} mm/min · maintien "
                  f"{e.t_maintien_min:g} min",
                  f"Épaisseur après sortie : prévue {p['e_apres_mm']:.2f} mm"
                  + (f", mesurée {m['e_apres_mm']:.2f} mm" if m is not None and m["e_apres_mm"] is not None else "")]
        if m is None:
            lignes.append("Pas de courbe de presse pour cette pièce : prévision seule.")
        lignes.append("<i>Prévision depuis les seules conditions initiales, calibration de référence (E14) ; la pièce "
                      "a pu servir à cette calibration (prévision honnête : page Validation, J6).</i>")
        self.info.setText("<br>".join(lignes))
