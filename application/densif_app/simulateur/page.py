"""Simulateur : une pièce de départ (réelle) dont on change les conditions, un protocole (standard ou libre : suite
de segments), un calcul C++ hors du fil de l'interface, les courbes σ(t), épaisseur(t) et σ(ε). Affichage seulement."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton,
                               QRadioButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from .. import moteurs

PLAGES = {"M0_pct": (0.0, 60.0, 2), "rho0": (150.0, 900.0, 1), "e0_mm": (1.0, 100.0, 2), "W0_mm": (5.0, 300.0, 2),
          "L0_mm": (5.0, 600.0, 2), "T_initiale_C": (-10.0, 200.0, 1), "T_plateaux_C": (20.0, 260.0, 1),
          "v_mm_min": (0.01, 2000.0, 2), "taux_compression": (0.01, 0.95, 3), "t_maintien_min": (0.0, 600.0, 2)}


class _Calcul(QThread):
    fini = Signal(object)
    erreur = Signal(str)

    def __init__(self, essai, segments):
        super().__init__()
        self.essai, self.segments = essai, segments

    def run(self):
        try:
            self.fini.emit(moteurs.simuler_protocole(self.essai, self.segments))
        except Exception as exc:                            # message du moteur (segments invalides…)
            self.erreur.emit(str(exc))


class PageSimulateur(QWidget):
    def __init__(self, essais=None):
        super().__init__()
        self._essais = essais
        self._calcul = None
        self.resultat = None
        lay = QHBoxLayout(self)
        sp = QSplitter(Qt.Horizontal)
        gauche = QWidget()
        lg = QVBoxLayout(gauche)
        self.base = QComboBox()
        self.base.currentIndexChanged.connect(self.reprendre_base)
        lg.addWidget(QLabel("Pièce de départ (ses conditions sont recopiées, puis modifiables) :"))
        lg.addWidget(self.base)
        g = QGroupBox("Conditions initiales")
        f = QFormLayout(g)
        self.champs = {}
        for k, lib, u in moteurs.CONDITIONS:
            lo, hi, dec = PLAGES[k]
            w = QDoubleSpinBox()
            w.setRange(lo, hi)
            w.setDecimals(dec)
            w.valueChanged.connect(self._standard_si_besoin)
            self.champs[k] = w
            f.addRow(lib if u == "—" else f"{lib} ({u})", w)
        lg.addWidget(g)
        gp = QGroupBox("Protocole")
        lp = QVBoxLayout(gp)
        self.r_standard = QRadioButton("standard (charge, maintien, décharge à 200 N, suivi 60 s, sortie 10 s)")
        self.r_libre = QRadioButton("libre (segments modifiables ci-dessous)")
        self.r_standard.setChecked(True)
        self.r_standard.toggled.connect(self._standard_si_besoin)
        lp.addWidget(self.r_standard)
        lp.addWidget(self.r_libre)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["segment", "valeur", "vitesse (mm/min)"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setToolTip("valeur : taux (charge), durée en s (maintien, maintien_force), force en N (decharge), "
                              "délai en s (sortie) ; vitesse : charge seulement")
        lp.addWidget(self.table)
        bl = QHBoxLayout()
        for texte, f_ in (("Ajouter", self.ajouter), ("Retirer", self.retirer)):
            b = QPushButton(texte)
            b.clicked.connect(f_)
            bl.addWidget(b)
        lp.addLayout(bl)
        lg.addWidget(gp, 1)
        self.b_calculer = QPushButton("Calculer (moteur C++)")
        self.b_calculer.clicked.connect(self.calculer)
        lg.addWidget(self.b_calculer)
        self.message = QLabel("")
        self.message.setWordWrap(True)
        lg.addWidget(self.message)
        sp.addWidget(gauche)
        import pyqtgraph as pg
        from ..theme import options_graphes; options_graphes()
        droite = QWidget()
        ld = QVBoxLayout(droite)
        self.g_sigma = pg.PlotWidget(title="Contrainte")
        self.g_sigma.setLabel("bottom", "temps (s)")
        self.g_sigma.setLabel("left", "σ (MPa)")
        self.g_ep = pg.PlotWidget(title="Épaisseur du bois")
        self.g_ep.setLabel("bottom", "temps (s)")
        self.g_ep.setLabel("left", "épaisseur (mm)")
        self.g_se = pg.PlotWidget(title="Contrainte et déformation du bois")
        self.g_se.setLabel("bottom", "ε (écrasement / e0)")
        self.g_se.setLabel("left", "σ (MPa)")
        self.g_se.addLegend()
        for g_ in (self.g_sigma, self.g_ep, self.g_se):
            g_.getAxis("bottom").enableAutoSIPrefix(False)
            ld.addWidget(g_)
        sp.addWidget(droite)
        sp.setSizes([470, 730])
        lay.addWidget(sp)

    # -- pièce de départ et protocole ---------------------------------------------------------------------------
    def showEvent(self, ev):
        super().showEvent(ev)
        if self.base.count() == 0:
            self.remplir()
        if self.resultat is None and self._calcul is None:
            self.piece_changee()

    def piece_changee(self, _e=None) -> None:
        """Pièce suivie (refonte R1) : reprise comme pièce de départ et calculée dès l'ouverture."""
        from ..piece_active import piece_active
        if self.base.count() == 0:
            return
        codes = [e.code for e in self._essais]
        c = piece_active().essai().code
        if c in codes and self.base.currentIndex() != codes.index(c):
            self.base.setCurrentIndex(codes.index(c))
        self.resultat = None
        if self.isVisible():
            self.calculer()

    def remplir(self) -> None:
        if self._essais is None:
            self._essais = [e for e in moteurs.essais() if e.phase == "A"] or moteurs.essais()
        self.base.blockSignals(True)
        self.base.clear()
        for e in self._essais:
            self.base.addItem(moteurs.libelle_essai(e))
        self.base.blockSignals(False)
        self.reprendre_base()

    def reprendre_base(self) -> None:
        e = self._essais[self.base.currentIndex()]
        for k, v in moteurs.conditions_de(e).items():
            self.champs[k].blockSignals(True)
            self.champs[k].setValue(float(v))
            self.champs[k].blockSignals(False)
        self._standard_si_besoin(force=True)

    def conditions(self) -> dict:
        """Valeurs des champs ; un champ non modifié garde la valeur EXACTE de la pièce de départ (les champs
        arrondissent à l'affichage)."""
        base = moteurs.conditions_de(self._essais[self.base.currentIndex()])
        out = {}
        for k, w in self.champs.items():
            b = float(base[k])
            out[k] = b if abs(w.value() - round(b, w.decimals())) < 0.5 * 10 ** -w.decimals() else w.value()
        return out

    def essai(self):
        base = self._essais[self.base.currentIndex()]
        c = self.conditions()
        if all(abs(c[k] - float(v)) < 1e-12 for k, v in moteurs.conditions_de(base).items()):
            return base                                   # pièce réelle inchangée : la mesure peut être superposée
        return moteurs.essai_libre(base, **c)

    def _standard_si_besoin(self, *_, force: bool = False) -> None:
        """En protocole standard, la table suit les conditions (taux, vitesse, maintien)."""
        if self.r_standard.isChecked() or force:
            self.ecrire_segments(moteurs.protocole_standard(moteurs.essai_libre(
                self._essais[self.base.currentIndex()], **self.conditions())))
        self.table.setEnabled(self.r_libre.isChecked())

    def ecrire_segments(self, segments: list[dict]) -> None:
        self.table.setRowCount(0)
        for s in segments:
            self.ajouter(s)

    def ajouter(self, s: dict | None = None) -> None:
        s = s if isinstance(s, dict) else {"type": "maintien", "duree_s": 60.0}
        i = self.table.rowCount()
        self.table.insertRow(i)
        c = QComboBox()
        c.addItems(list(moteurs.SEGMENTS))
        c.setCurrentText(s["type"])
        self.table.setCellWidget(i, 0, c)
        cles = moteurs.SEGMENTS[s["type"]]
        self.table.setItem(i, 1, QTableWidgetItem(f"{s.get(cles[0][0], 0.0):g}"))
        self.table.setItem(i, 2, QTableWidgetItem(f"{s['vitesse_mm_min']:g}" if "vitesse_mm_min" in s else ""))

    def retirer(self) -> None:
        if self.table.rowCount():
            self.table.removeRow(self.table.currentRow() if self.table.currentRow() >= 0 else self.table.rowCount() - 1)

    def segments(self) -> list[dict]:
        out = []
        for i in range(self.table.rowCount()):
            t = self.table.cellWidget(i, 0).currentText()
            cles = moteurs.SEGMENTS[t]
            s = {"type": t}
            try:
                s[cles[0][0]] = float(self.table.item(i, 1).text().replace(",", "."))
            except (AttributeError, ValueError):
                raise ValueError(f"segment {i + 1} ({t}) : {cles[0][1]} ({cles[0][2]}) à donner (nombre, point décimal)")
            v = self.table.item(i, 2).text().strip() if self.table.item(i, 2) else ""
            if t == "charge" and v:
                s["vitesse_mm_min"] = float(v.replace(",", "."))
            out.append(s)
        return out

    # -- calcul -------------------------------------------------------------------------------------------------
    def calculer(self) -> None:
        if self._calcul is not None:
            return
        try:
            e, seg = self.essai(), self.segments()
        except ValueError as exc:
            self.message.setText(f"<span style='color:#b00'>{exc}</span>")
            return
        self.message.setText("Calcul en cours (moteur C++)…")
        self.b_calculer.setEnabled(False)
        self._essai_calcule = e
        self._calcul = _Calcul(e, seg)
        self._calcul.fini.connect(self._fini)
        self._calcul.erreur.connect(self._erreur)
        self._calcul.start()

    def _liberer(self) -> None:
        self._calcul.wait()
        self._calcul = None
        self.b_calculer.setEnabled(True)

    def _erreur(self, texte: str) -> None:
        self._liberer()
        self.message.setText(f"<span style='color:#b00'>Le moteur refuse ce protocole : {texte}</span>")

    def _fini(self, r: dict) -> None:
        self._liberer()
        self.resultat = r
        import pyqtgraph as pg
        e = self._essai_calcule
        bleu, noir = pg.mkPen("#1f77b4", width=2), pg.mkPen("k", width=2)
        for g in (self.g_sigma, self.g_ep, self.g_se):
            g.clear()
        ep = r["e0_mm"] - np.asarray(r["ecrasement_mm"])
        self.g_sigma.plot(r["t_s"], r["sigma_MPa"], pen=noir)
        self.g_ep.plot(r["t_s"], ep, pen=noir)
        self.g_se.plot(np.asarray(r["ecrasement_mm"]) / r["e0_mm"], r["sigma_MPa"], pen=noir, name="prévision C++")
        lignes = [f"Calcul terminé : {len(r['t_s'])} instants, σ max {np.max(r['sigma_MPa']):.2f} MPa."]
        if r["epaisseur_finale_mm"] is not None:
            lignes.append(f"Épaisseur après sortie prévue : {r['epaisseur_finale_mm']:.2f} mm (e0 = {r['e0_mm']:.2f} mm).")
        m = moteurs.mesures(e) if e.code != "libre" else None
        if m is not None:
            self.g_se.plot(m["eps"], m["sigma_MPa"], pen=bleu, name="mesure (charge)")
            if m["e_apres_mm"] is not None:
                lignes.append(f"Épaisseur après sortie mesurée : {m['e_apres_mm']:.2f} mm.")
        elif e.code == "libre":
            lignes.append("Conditions modifiées : prévision sans mesure correspondante.")
        self.hors = moteurs.hors_domaine(e)
        if self.hors:
            lignes.append("<span style='color:#b00'>⚠ hors du domaine des essais (extrapolation) : "
                          + " ; ".join(self.hors) + "</span>")
        self.message.setText("<br>".join(lignes))

    def fermer(self) -> None:
        if self._calcul is not None:
            self._calcul.wait()
