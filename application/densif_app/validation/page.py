"""Validation croisée par réplicat : chaque pièce prévue par un modèle calibré SANS sa planche. Le calcul (calibration
de chaque pli, prévisions) est fait par le moteur C++ (densif_core.validation) dans un fil séparé ; cette page affiche
les erreurs de prédiction, les critères de forme et leurs planchers, la stabilité des constantes entre plis, les
courbes (entières et début de courbe) et les maintiens. Le dernier résultat est gardé dans le dossier utilisateur.
Affichage seulement."""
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
        self.g_debut = pg.PlotWidget(title="Début de courbe (ε ≤ 0.12) : partie élastique et coude")
        self.g_debut.setLabel("bottom", "ε")
        self.g_debut.setLabel("left", "σ (MPa)")
        self.g_debut.getAxis("bottom").enableAutoSIPrefix(False)
        dr = QSplitter(Qt.Vertical)
        dr.addWidget(self.g)
        dr.addWidget(self.g_debut)
        sp.addWidget(dr)
        sp.setSizes([380, 820])
        l3.addWidget(sp)
        self.onglets.addTab(w3, "Courbes")
        self.t_forme = QTableWidget(0, 6)
        self.t_forme.setHorizontalHeaderLabels(["critère", "RMS (pièces jamais vues)", "plancher (dispersion entre "
                                                "planches)", "rapport", "biais (prévu − mesuré)", "n"])
        wf = QWidget()
        lf = QVBoxLayout(wf)
        lf.addWidget(self.t_forme, 1)
        nf = QLabel("Plancher : écart d'une pièce à la moyenne des pièces des autres planches de son groupe, sur les "
                    "seules mesures (densif5.analyse.forme.plancher) ; aucun modèle piloté par les conditions "
                    "initiales ne peut faire mieux. Plis « réplicat » seulement.")
        nf.setWordWrap(True)
        lf.addWidget(nf)
        self.onglets.addTab(wf, "Forme")
        w4 = QWidget()
        l4 = QHBoxLayout(w4)
        sp4 = QSplitter(Qt.Horizontal)
        g4 = QWidget()
        lg4 = QVBoxLayout(g4)
        lg4.addWidget(QLabel("Maintien (pièce prévue sans sa planche) :"))
        self.maintiens = QComboBox()
        self.maintiens.currentIndexChanged.connect(self.maintien)
        lg4.addWidget(self.maintiens)
        self.info_maintien = QLabel("")
        self.info_maintien.setWordWrap(True)
        lg4.addWidget(self.info_maintien)
        lg4.addStretch(1)
        sp4.addWidget(g4)
        self.g_maintien = pg.PlotWidget(title="Maintien : r(t) = σ(t)/σ(fin de charge), mesure (bleu) et prévision (noir)")
        self.g_maintien.setLabel("bottom", "t depuis la fin de la charge (s)")
        self.g_maintien.setLabel("left", "r")
        self.g_maintien.setLogMode(x=True, y=False)
        sp4.addWidget(self.g_maintien)
        sp4.setSizes([380, 820])
        l4.addWidget(sp4)
        self.onglets.addTab(w4, "Maintiens")
        lay.addWidget(self.onglets, 1)
        self.charger_derniere()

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
        texte = f"{len(r['plis'])} pli(s) calculé(s) en {r['duree_s']:.0f} s"
        if r["plis"]:
            try:
                moteurs.sauver_validation(r)
                texte += " ; résultat gardé (dossier utilisateur)"
            except OSError as exc:                           # pragma: no cover
                texte += f" ; résultat non gardé : {exc}"
        self.etat.setText(texte)
        self.afficher()
        self.onglets.setCurrentIndex(1)

    def charger_derniere(self) -> None:
        """Affiche la dernière validation sauvée (même modèle C++, même configuration), sans recalculer."""
        d = moteurs.derniere_validation()
        if d is None or not d["resultat"].get("plis"):
            return
        self.r = d["resultat"]
        self.etat.setText(f"dernière validation du {d['date']} ({len(self.r['plis'])} pli(s), "
                          f"{self.r['duree_s']:.0f} s de calcul) : relancer pour la refaire")
        self.afficher()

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
        # forme : RMS et planchers (plis « réplicat »)
        fo = moteurs.forme_validation(self.r)
        self.t_forme.setRowCount(len(fo))
        for i, (k, d) in enumerate(fo.items()):
            rap = d["rms"] / d["plancher"] if d["plancher"] and math.isfinite(d["plancher"]) else float("nan")
            for j, x in enumerate((moteurs.NOMS_FORME.get(k, k), d["rms"], d["plancher"],
                                   f"×{rap:.1f}" if math.isfinite(rap) else "—", f"{d['biais']:+.3f}", d["n"])):
                self.t_forme.setItem(i, j, _item(x))
        self.t_forme.resizeColumnsToContents()
        # maintiens
        self.lignes_maintien = [(nom, o) for nom, _, ev in plis for o in (ev.get("maintiens") or {}).get("lignes", [])]
        self.maintiens.blockSignals(True)
        self.maintiens.clear()
        for nom, o in self.lignes_maintien:
            self.maintiens.addItem(f"{o['conditions'].split(' — ')[0]} ({o['code']}) — pli {nom}")
        self.maintiens.blockSignals(False)
        self.maintien(0)

    def courbe(self, i: int) -> None:
        if not 0 <= i < len(getattr(self, "lignes", [])):
            return
        import pyqtgraph as pg
        nom, o = self.lignes[i]
        self.g.clear()
        self.g.plot(o["eps_mes"], o["sig_mes"], pen=pg.mkPen("#1f77b4", width=2))
        self.g.plot(o["eps_bois"], o["sigma_MPa"], pen=pg.mkPen("k", width=2, style=Qt.DashLine))
        import numpy as np
        self.g_debut.clear()
        for e_, s_, pen in ((o["eps_mes"], o["sig_mes"], pg.mkPen("#1f77b4", width=2)),
                            (o["eps_bois"], o["sigma_MPa"], pg.mkPen("k", width=2, style=Qt.DashLine))):
            e_, s_ = np.asarray(e_), np.asarray(s_)
            m = e_ <= 0.12
            self.g_debut.plot(e_[m], s_[m], pen=pen)
        f = o.get("forme") or {}
        t = [f"RMS log10 {o['rms_log']:.4f}, biais {o['biais_log']:+.4f} ; modèle calibré sans la planche de cette "
             f"pièce (pli {nom})."]
        if f:
            t.append("Forme (prévu − mesuré) : " + ", ".join(
                f"{moteurs.NOMS_FORME.get(k, k)} {v:+.3f}" for k, v in f.items() if math.isfinite(v)) + ".")
        essai = next((e for e in moteurs.essais() if e.code == o["code"]), None)
        hors = moteurs.hors_domaine(essai) if essai is not None else []
        if hors:
            t.append("<span style='color:#b00'>⚠ hors du domaine des essais : " + " ; ".join(hors) + "</span>")
        self.info_piece.setText("<br>".join(t))

    def maintien(self, i: int) -> None:
        if not 0 <= i < len(getattr(self, "lignes_maintien", [])):
            return
        import numpy as np
        import pyqtgraph as pg
        nom, o = self.lignes_maintien[i]
        t = np.asarray(o["t"], float)
        m = t > 0                                            # échelle logarithmique du temps
        self.g_maintien.clear()
        self.g_maintien.plot(t[m], np.asarray(o["r_mesure"])[m], pen=pg.mkPen("#1f77b4", width=2))
        self.g_maintien.plot(t[m], np.asarray(o["r_prevu"])[m], pen=pg.mkPen("k", width=2, style=Qt.DashLine))
        self.info_maintien.setText(f"RMS sur r {o['rms']:.4f}, biais {o['biais']:+.4f} ; modèle calibré sans la "
                                   f"planche de cette pièce (pli {nom}).")

    def fermer(self) -> None:
        if self._calcul is not None:
            self._calcul.stop.set()
            self._calcul.wait()
