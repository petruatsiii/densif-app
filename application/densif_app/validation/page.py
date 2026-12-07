"""Validation croisée par réplicat : chaque pièce prévue par un modèle calibré SANS sa planche. Le calcul (calibration
de chaque pli, prévisions) est fait par le moteur C++ (densif_core.validation) dans un fil séparé ; cette page affiche
les erreurs de prédiction, la stabilité des constantes entre plis et les courbes. Affichage seulement."""
from __future__ import annotations

import math
import threading

from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QPushButton, QSplitter, QTableWidget,
                               QTableWidgetItem, QTabWidget, QTextBrowser, QVBoxLayout, QWidget)

from .. import moteurs


class _Calcul(QThread):
    journal = Signal(str)
    fini = Signal(object)
    erreur = Signal(str)

    def __init__(self, plis=None, max_evaluations=None):
        super().__init__()
        self.plis, self.max_evaluations = plis, max_evaluations
        self.stop = threading.Event()

    def run(self):
        try:
            self.fini.emit(moteurs.valider(self.journal.emit, self.plis, self.max_evaluations, self.stop.is_set))
        except Exception as exc:                             # pragma: no cover
            self.erreur.emit(str(exc))


def _item(x) -> QTableWidgetItem:
    if isinstance(x, float):
        x = "—" if not math.isfinite(x) else f"{x:.4g}"
    return QTableWidgetItem(str(x))


class PageValidation(QWidget):
    def __init__(self, plis=None, max_evaluations=None):
        super().__init__()
        self._plis, self._max = plis, max_evaluations          # (tests : calcul réduit)
        self._calcul = None
        self.r = None
        lay = QVBoxLayout(self)
        haut = QHBoxLayout()
        self.b_lancer = QPushButton("Lancer la validation croisée (moteur C++, ≈ 8 min sur 2 cœurs)")
        self.b_lancer.clicked.connect(self.lancer)
        self.b_arreter = QPushButton("Arrêter après le pli en cours")
        self.b_arreter.setEnabled(False)
        self.b_arreter.clicked.connect(self.arreter)
        self.etat = QLabel("")
        for w in (self.b_lancer, self.b_arreter, self.etat):
            haut.addWidget(w)
        haut.addStretch(1)
        lay.addLayout(haut)
        self.onglets = QTabWidget()
        self.journal = QTextBrowser()
        self.onglets.addTab(self.journal, "Avancement")
        self.t_plis = QTableWidget(0, 9)
        self.t_plis.setHorizontalHeaderLabels(["pli", "pièces cal. / test", "RMS courbe test (log10)",
                                               "biais (log10)", "maintiens RMS r", "e_après RMS (mm)",
                                               "λ", "M_c (%)", "durée (s)"])
        self.synthese = QLabel("")
        self.synthese.setWordWrap(True)
        w1 = QWidget()
        l1 = QVBoxLayout(w1)
        l1.addWidget(self.t_plis, 1)
        l1.addWidget(self.synthese)
        self.onglets.addTab(w1, "Erreurs de prédiction")
        self.t_const = QTableWidget(0, 1)
        self.onglets.addTab(self.t_const, "Constantes par pli")
        w3 = QWidget()
        l3 = QHBoxLayout(w3)
        sp = QSplitter(Qt.Horizontal)
        self.pieces = QComboBox()
        self.pieces.currentIndexChanged.connect(self.courbe)
        g = QWidget()
        lg = QVBoxLayout(g)
        lg.addWidget(QLabel("Pièce (prévue par le modèle d'un pli qui n'a pas vu sa planche) :"))
        lg.addWidget(self.pieces)
        self.info_piece = QLabel("")
        self.info_piece.setWordWrap(True)
        lg.addWidget(self.info_piece)
        lg.addStretch(1)
        sp.addWidget(g)
        import pyqtgraph as pg
        pg.setConfigOptions(background="w", foreground="k", antialias=True)
        self.g = pg.PlotWidget(title="Charge : mesure (bleu) et prévision (noir)")
        self.g.setLabel("bottom", "ε")
        self.g.setLabel("left", "σ (MPa)")
        self.g.getAxis("bottom").enableAutoSIPrefix(False)
        sp.addWidget(self.g)
        sp.setSizes([380, 820])
        l3.addWidget(sp)
        self.onglets.addTab(w3, "Courbes")
        lay.addWidget(self.onglets, 1)

    # -- calcul -------------------------------------------------------------------------------------------------
    def lancer(self) -> None:
        if self._calcul is not None:
            return
        self.journal.clear()
        self.onglets.setCurrentIndex(0)
        self.b_lancer.setEnabled(False)
        self.b_arreter.setEnabled(True)
        self.etat.setText("calcul en cours…")
        self._calcul = _Calcul(self._plis, self._max)
        self._calcul.journal.connect(self.journal.append)
        self._calcul.fini.connect(self._fini)
        self._calcul.erreur.connect(lambda t: (self._liberer(), self.etat.setText(f"erreur : {t}")))
        self._calcul.start()

    def arreter(self) -> None:
        if self._calcul is not None:
            self._calcul.stop.set()
            self.etat.setText("arrêt demandé : fin du pli en cours…")

    def _liberer(self) -> None:
        if self._calcul is not None:
            self._calcul.wait()
        self._calcul = None
        self.b_lancer.setEnabled(True)
        self.b_arreter.setEnabled(False)

    def _fini(self, r: dict) -> None:
        self._liberer()
        self.r = r
        self.etat.setText(f"{len(r['plis'])} pli(s) calculé(s) en {r['duree_s']:.0f} s")
        self.afficher()
        self.onglets.setCurrentIndex(1)

    # -- affichage -------------------------------------------------------------------------------------------
    def afficher(self) -> None:
        plis = self.r["plis"]
        self.t_plis.setRowCount(len(plis))
        for i, (nom, cal, ev) in enumerate(plis):
            o = ev["ouverture"]
            for j, x in enumerate((nom, f"{cal['n_pieces']} / {len(ev['lignes'])}", ev["rms_log_moyen"],
                                   ev["biais_log_moyen"], ev["maintiens"]["rms_moyen"], o["rms_mm"], o["lambda"],
                                   o["M_c_pct"], cal.get("duree_s", float("nan")))):
                self.t_plis.setItem(i, j, _item(x))
        self.t_plis.resizeColumnsToContents()
        inc = self.r.get("incertitudes") or {}
        if inc:
            pl = next((ev["ouverture"].get("plancher_mm") for _, _, ev in plis), float("nan"))
            self.synthese.setText(
                f"Plis « réplicat » : erreur de prédiction sur la courbe (RMS log10) {inc['courbe_log10']:.4f} "
                f"(moyenne par pièce {inc['courbe_log10_moyenne']:.4f}) → intervalle à 95 % ± "
                f"{1.96 * inc['courbe_log10']:.3f} en log10 ; maintiens {inc['maintien_r']:.4f} ; épaisseur après "
                f"sortie {inc['e_apres_mm']:.3f} mm (± {1.96 * inc['e_apres_mm']:.2f} mm à 95 %), dispersion entre "
                f"planches à conditions identiques (plancher) {pl:.2f} mm.")
        # constantes : une colonne par pli, intervalle à 95 % (± 1.96 σ relatif, en ln), rapport max / min
        noms = sorted({k for _, cal, _ in plis for k in cal["params"]})
        self.t_const.setColumnCount(len(plis) + 1)
        self.t_const.setHorizontalHeaderLabels([n for n, _, _ in plis] + ["max / min entre plis"])
        self.t_const.setRowCount(len(noms))
        self.t_const.setVerticalHeaderLabels(noms)
        for i, k in enumerate(noms):
            vals = []
            for j, (_, cal, _) in enumerate(plis):
                v, s = cal["params"].get(k), cal["incertitude_rel"].get(k, float("nan"))
                if v is None:
                    continue
                vals.append(v)
                t = f"{v:.4g}" + (f"  [{v * math.exp(-1.96 * s):.4g} ; {v * math.exp(1.96 * s):.4g}]"
                                  if math.isfinite(s) else "")
                self.t_const.setItem(i, j, QTableWidgetItem(t + (" (sur borne)" if k in cal["sur_borne"] else "")))
            if len(vals) > 1 and min(vals) > 0:
                self.t_const.setItem(i, len(plis), _item(max(vals) / min(vals)))
        self.t_const.resizeColumnsToContents()
        self.lignes = [(nom, o) for nom, _, ev in plis for o in ev["lignes"]]
        self.pieces.blockSignals(True)
        self.pieces.clear()
        for nom, o in self.lignes:
            self.pieces.addItem(f"{o['conditions'].split(' — ')[0]} ({o['code']}) — pli {nom}")
        self.pieces.blockSignals(False)
        self.courbe(0)

    def courbe(self, i: int) -> None:
        if not 0 <= i < len(getattr(self, "lignes", [])):
            return
        import pyqtgraph as pg
        nom, o = self.lignes[i]
        self.g.clear()
        self.g.plot(o["eps_mes"], o["sig_mes"], pen=pg.mkPen("#1f77b4", width=2))
        self.g.plot(o["eps_bois"], o["sigma_MPa"], pen=pg.mkPen("k", width=2, style=Qt.DashLine))
        self.info_piece.setText(f"RMS log10 {o['rms_log']:.4f}, biais {o['biais_log']:+.4f} ; "
                                f"modèle calibré sans la planche de cette pièce (pli {nom}).")

    def fermer(self) -> None:
        if self._calcul is not None:
            self._calcul.stop.set()
            self._calcul.wait()
