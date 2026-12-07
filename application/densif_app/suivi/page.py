"""Page « Suivi du calcul » : panneau temps réel, pas à pas, inspecteur des couches.

Affichage seulement : les grandeurs viennent de Simulation.etat() et .chronos() (moteur C++) ; T − Tg est une
différence de deux valeurs renvoyées par le moteur. Le moteur Python de référence ne sert qu'à la comparaison de
durée (bouton « Comparer avec Python »).
"""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QCheckBox, QComboBox, QGridLayout, QGroupBox, QHBoxLayout, QLabel, QPushButton,
                               QSplitter, QTableWidget, QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget)

from .. import moteurs
from .calcul import BLOCS, NOMS_BLOCS, Controleur

# Ce que chaque bloc reçoit et renvoie (ordre des calculs d'un pas de l'intégrateur C++)
ENTREES_SORTIES = {
    "modules": ("T et M de chaque couche au début du pas",
                "modules de paroi E et E_r, contraintes d'effondrement σc, déformations de densification εD"),
    "mecanique": ("course de la traverse u, états des couches (bloc modules), ε et ε_p du pas précédent",
                  "contrainte σ (Newton sur les couches en série), déformations ε et ε_p de chaque couche"),
    "thermique": ("épaisseurs des couches h = h0 (1 − ε), conditions aux limites de la phase (plateaux, air)",
                  "températures T de chaque couche à la fin du pas"),
    "sechage": ("T, M et ε de chaque couche (porosité restante pour l'échappement de la vapeur)",
                "humidités M de chaque couche à la fin du pas"),
}

# (clé de etat(), titre de colonne, format)
COLONNES = [("T_C", "T (°C)", "{:.2f}"), ("M", "M (%)", "{:.3f}"), ("Tg_C", "Tg (°C)", "{:.2f}"),
            ("T_moins_Tg", "T − Tg (°C)", "{:.2f}"), ("E_MPa", "E (MPa)", "{:.1f}"), ("E_r_MPa", "E_r (MPa)", "{:.1f}"),
            ("sc_MPa", "σc (MPa)", "{:.3f}"), ("eps", "ε", "{:.4f}"), ("eps_p", "ε_p", "{:.4f}"),
            ("h_mm", "h (mm)", "{:.4f}")]


def grandeurs_couches(etat: dict) -> dict:
    """Colonnes de l'inspecteur (tableaux par couche ; None si la grandeur n'existe pas encore)."""
    d = {k: (None if etat.get(k) is None else np.asarray(etat[k], float)) for k, _, _ in COLONNES if k in etat}
    d["T_moins_Tg"] = np.asarray(etat["T_C"], float) - np.asarray(etat["Tg_C"], float)
    return d


class _Comparaison(QThread):
    resultat = Signal(float)

    def __init__(self, essai):
        super().__init__()
        self.essai = essai

    def run(self):
        self.resultat.emit(moteurs.duree_reference(self.essai))


class PageSuivi(QWidget):
    bloc_actif = Signal(str)        # bloc calculé (ou prochain bloc) : allume le grand schéma

    def __init__(self, essais=None):
        super().__init__()
        self._essais = essais
        self.ctrl: Controleur | None = None
        self.dernier: dict | None = None
        self.precedent: dict | None = None
        self.histoire_t, self.histoire_s = [], []
        self._cmp = None
        self._construire()

    # -- interface -------------------------------------------------------------------------------------------
    def _construire(self) -> None:
        lay = QVBoxLayout(self)
        haut = QHBoxLayout()
        self.choix = QComboBox()
        self.choix.setMinimumWidth(380)
        self.maintien = QCheckBox("avec le maintien")
        self.maintien.setChecked(True)
        self.b_nouveau = QPushButton("Nouveau calcul")
        self.b_lancer = QPushButton("Lancer")
        self.b_pause = QPushButton("Pause")
        self.b_pas = QPushButton("Pas suivant")
        self.b_sous = QPushButton("Sous-calcul suivant")
        self.b_python = QPushButton("Comparer avec Python")
        for w in (QLabel("Pièce :"), self.choix, self.maintien, self.b_nouveau, self.b_lancer, self.b_pause,
                  self.b_pas, self.b_sous, self.b_python):
            haut.addWidget(w)
        haut.addStretch(1)
        lay.addLayout(haut)
        self.b_nouveau.clicked.connect(self.nouveau)
        self.b_lancer.clicked.connect(lambda: self._ordre("lancer"))
        self.b_pause.clicked.connect(lambda: self._ordre("pause"))
        self.b_pas.clicked.connect(lambda: self._ordre("pas_suivant"))
        self.b_sous.clicked.connect(lambda: self._ordre("sous_calcul_suivant"))
        self.b_python.clicked.connect(self.comparer)

        corps = QSplitter(Qt.Horizontal)
        gauche = QWidget()
        lg = QVBoxLayout(gauche)
        g = QGroupBox("Temps de calcul par bloc (moteur C++)")
        gl = QVBoxLayout(g)
        self.table_blocs = QTableWidget(len(BLOCS) + 1, 3)
        self.table_blocs.setHorizontalHeaderLabels(["bloc", "temps (s)", "part (%)"])
        for i, b in enumerate(list(BLOCS) + ["total"]):
            self.table_blocs.setItem(i, 0, QTableWidgetItem(NOMS_BLOCS.get(b, "Total")))
        self.table_blocs.verticalHeader().setVisible(False)
        self.table_blocs.resizeColumnsToContents()
        gl.addWidget(self.table_blocs)
        self.compteurs = QLabel("")
        self.compteurs.setTextInteractionFlags(Qt.TextSelectableByMouse)
        gl.addWidget(self.compteurs)
        lg.addWidget(g)
        self.bloc_texte = QTextBrowser()
        lg.addWidget(self.bloc_texte, 1)
        try:
            import pyqtgraph as pg
            pg.setConfigOptions(background="w", foreground="k", antialias=True)
            self.graphe = pg.PlotWidget()
            self.graphe.setLabel("bottom", "temps (s)")
            self.graphe.setLabel("left", "σ (MPa)")
            self.courbe = self.graphe.plot([], [], pen=pg.mkPen("#1f5fa8", width=2))
            lg.addWidget(self.graphe, 1)
        except Exception:                                   # pragma: no cover - pyqtgraph absent
            self.graphe = self.courbe = None
        corps.addWidget(gauche)
        droite = QGroupBox("Inspecteur : grandeurs de chaque couche (couche 1 = face inférieure)")
        dl = QVBoxLayout(droite)
        self.table_couches = QTableWidget(0, len(COLONNES))
        self.table_couches.setHorizontalHeaderLabels([t for _, t, _ in COLONNES])
        dl.addWidget(self.table_couches)
        corps.addWidget(droite)
        corps.setSizes([420, 780])
        lay.addWidget(corps, 1)
        self._boutons(False)

    def showEvent(self, ev):                                 # chargement des essais à la première ouverture
        super().showEvent(ev)
        if self.choix.count() == 0:
            self.remplir()

    def remplir(self) -> None:
        if self._essais is None:
            self._essais = [e for e in moteurs.essais() if e.phase == "A"] or moteurs.essais()
        self.choix.clear()
        for e in self._essais:
            self.choix.addItem(moteurs.libelle_essai(e))

    def _boutons(self, actif: bool) -> None:
        for b in (self.b_lancer, self.b_pause, self.b_pas, self.b_sous):
            b.setEnabled(actif)

    # -- ordres ------------------------------------------------------------------------------------------------
    def nouveau(self) -> None:
        self.fermer()
        if self.choix.count() == 0:
            self.remplir()
        e = self._essais[self.choix.currentIndex()]
        self.essai = e
        sim = moteurs.simulation(e, self.maintien.isChecked())
        self.ctrl = Controleur(sim, self)
        self.ctrl.instantane.connect(self.afficher)
        self.ctrl.erreur.connect(lambda t: self.bloc_texte.setHtml(f"<p style='color:#b00'>Erreur : {t}</p>"))
        self.histoire_t, self.histoire_s = [], []
        self.dernier = self.precedent = None
        self.t_python = None
        self._boutons(True)
        self.bloc_texte.setHtml(f"<p>Calcul prêt : {moteurs.libelle_essai(e)}.</p>")

    def _ordre(self, nom: str) -> None:
        if self.ctrl is not None:
            getattr(self.ctrl, nom)()

    def comparer(self) -> None:
        if not getattr(self, "essai", None) or self._cmp is not None:
            return
        self.b_python.setEnabled(False)
        self.b_python.setText("Calcul Python en cours…")
        self._cmp = _Comparaison(self.essai)
        self._cmp.resultat.connect(self._resultat_python)
        self._cmp.start()

    def _resultat_python(self, t: float) -> None:
        self.t_python = t
        self._cmp.wait()
        self._cmp = None
        self.b_python.setText("Comparer avec Python")
        self.b_python.setEnabled(True)
        if self.dernier:
            self.afficher(self.dernier, garder=True)

    def fermer(self) -> None:
        if self.ctrl is not None:
            self.ctrl.arreter()
            self.ctrl = None

    def closeEvent(self, ev):
        self.fermer()
        super().closeEvent(ev)

    # -- affichage -------------------------------------------------------------------------------------------
    def afficher(self, d: dict, garder: bool = False) -> None:
        if not garder:
            self.bloc_actif.emit(d.get("bloc") or d["etat"].get("prochain_bloc") or "")
            self.precedent, self.dernier = self.dernier, d
            et = d["etat"]
            if not self.histoire_t or et["t_s"] > self.histoire_t[-1]:
                self.histoire_t.append(et["t_s"])
                self.histoire_s.append(et["sigma_MPa"])
            if self.courbe is not None:
                self.courbe.setData(self.histoire_t, self.histoire_s)
        c, et = d["chronos"], d["etat"]
        total = sum(c[f"{b}_s"] for b in BLOCS)
        prochain = et["prochain_bloc"]
        for i, b in enumerate(list(BLOCS) + ["total"]):
            s = total if b == "total" else c[f"{b}_s"]
            self.table_blocs.setItem(i, 1, QTableWidgetItem(f"{s:.4f}"))
            self.table_blocs.setItem(i, 2, QTableWidgetItem(f"{100 * s / total:.1f}" if total > 0 else "—"))
            fond = QBrush(QColor("#ffe9a8")) if b == prochain else QBrush()
            for j in range(3):
                it = self.table_blocs.item(i, j)
                if it is not None:
                    it.setBackground(fond)
        lignes = [f"Phase : <b>{d['phase']}</b> · temps simulé {et['t_s']:.2f} s · σ = {et['sigma_MPa']:.3f} MPa",
                  f"Pas : {c['pas']} · itérations de Newton : {c['iterations_newton']}",
                  f"Durée du calcul C++ (mur) : {d.get('duree_s', 0.0):.3f} s"]
        if getattr(self, "t_python", None):
            lignes.append(f"Même calcul par le moteur Python de référence : {self.t_python:.2f} s")
            if d["termine"] and d.get("duree_s"):
                lignes.append(f"Gain C++ / Python : × {self.t_python / d['duree_s']:.1f}")
        lignes.append("Calcul terminé." if d["termine"] else f"Prochain bloc : <b>{NOMS_BLOCS.get(prochain, '—')}</b>")
        self.compteurs.setText("<br>".join(lignes))
        self._texte_bloc(d)
        self._table_couches(et)

    def _texte_bloc(self, d: dict) -> None:
        b = d.get("bloc") or ""
        if not b:
            self.bloc_texte.setHtml("<p>Pas complet : modules → mécanique → thermique → séchage pendant la charge et "
                                    "le maintien ; thermique → séchage pendant la mise en place.</p>")
            return
        rec, ren = ENTREES_SORTIES[b]
        h = [f"<h3>Bloc calculé : {NOMS_BLOCS[b]}</h3>", f"<p><b>Reçoit</b> : {rec}.</p>",
             f"<p><b>Renvoie</b> : {ren}.</p>"]
        if self.precedent is not None:
            a, n = grandeurs_couches(self.precedent["etat"]), grandeurs_couches(d["etat"])
            ch = []
            for k, t, f in COLONNES + [("sigma_MPa", "σ (MPa)", "{:.4f}")]:
                if k == "sigma_MPa":
                    x0, x1 = self.precedent["etat"][k], d["etat"][k]
                    if x0 != x1:
                        ch.append(f"{t} : {f.format(x0)} → {f.format(x1)}")
                    continue
                if a.get(k) is None or n.get(k) is None or a[k].shape != n[k].shape:
                    continue
                dm = float(np.max(np.abs(n[k] - a[k])))
                if dm > 0:
                    ch.append(f"{t} : variation maximale {f.format(dm)}")
            h.append("<p><b>Grandeurs modifiées par ce bloc</b> : " + ("<br>".join(ch) if ch else "aucune") + "</p>")
        self.bloc_texte.setHtml("".join(h))

    def _table_couches(self, et: dict) -> None:
        g = grandeurs_couches(et)
        n = len(et["T_C"])
        self.table_couches.setRowCount(n)
        for j, (k, _, f) in enumerate(COLONNES):
            v = g.get(k)
            for i in range(n):
                self.table_couches.setItem(i, j, QTableWidgetItem("—" if v is None else f.format(v[i])))
