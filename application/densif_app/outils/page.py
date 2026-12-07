"""Outils (J10) : comparer deux scénarios, analyse de sensibilité, export CSV et PDF. Tous les résultats viennent du
moteur C++ (moteurs.simuler_protocole, moteurs.sensibilite, moteurs.exporter_*) ; la page ne fait qu'afficher."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QThread, QTimer, Signal
from PySide6.QtWidgets import (QFileDialog, QHBoxLayout, QProgressBar, QTableWidget, QTableWidgetItem,
                               QTabWidget, QVBoxLayout, QWidget)

from .. import moteurs, theme
from ..decouvrir.page import REGLAGES, Reglage
from ..piece_active import piece_active
from ..ui import bouton, carte, texte


class _Fil(QThread):
    fini = Signal(object)
    erreur = Signal(str)
    avance = Signal(int, int)

    def __init__(self, fonction):
        super().__init__()
        self.fonction = fonction

    def run(self):
        try:
            self.fini.emit(self.fonction(self))
        except Exception as exc:
            self.erreur.emit(f"{type(exc).__name__} : {exc}")


def _essai_avec(base, conditions: dict):
    c = moteurs.conditions_de(base)
    modif = {k: v for k, v in conditions.items() if v != c[k]}
    return moteurs.essai_libre(base, **modif) if modif else base


# -- comparer deux scénarios -----------------------------------------------------------------------------------------
class Scenarios(QWidget):
    COULEURS = {"A": theme.PREVISION, "B": theme.CHALEUR}

    def __init__(self):
        super().__init__()
        self.piece = piece_active()
        self.res = {}
        self._fil = None
        self._relancer = False
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(14)
        self.reglages = {}
        for nom in ("A", "B"):
            f, l = carte()
            t = texte(f"Scénario {nom}", "sous_titre")
            t.setStyleSheet(f"color: {self.COULEURS[nom]};")
            l.addWidget(t)
            self.reglages[nom] = {}
            for r in REGLAGES:
                w = Reglage(*r)
                w.change.connect(self._plus_tard)
                self.reglages[nom][r[0]] = w
                l.addWidget(w)
            l.addWidget(bouton("Reprendre la pièce suivie", action=lambda _=False, n=nom: self.reprendre(n)))
            l.addStretch(1)
            f.setFixedWidth(280)
            lay.addWidget(f)
        droite = QVBoxLayout()
        fg, lg = carte()
        import pyqtgraph as pg
        theme.options_graphes()
        self.graphe = pg.PlotWidget()
        theme.styler_graphe(self.graphe, "Force de la presse : scénario A et scénario B")
        self.graphe.setLabel("bottom", "écrasement du bois ε")
        self.graphe.setLabel("left", "σ (MPa)")
        self.graphe.addLegend(offset=(10, 10))
        lg.addWidget(self.graphe)
        droite.addWidget(fg, 1)
        ft, lt = carte()
        self.table = QTableWidget(3, 4)
        self.table.setHorizontalHeaderLabels(["", "A", "B", "B − A"])
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setFixedHeight(130)
        lt.addWidget(self.table)
        self.message = texte("", "etiquette")
        lt.addWidget(self.message)
        droite.addWidget(ft)
        lay.addLayout(droite, 1)
        self.attente = QTimer(self)
        self.attente.setSingleShot(True)
        self.attente.timeout.connect(self.calculer)
        self._pret = False

    def showEvent(self, ev):
        super().showEvent(ev)
        if not self._pret:
            self._pret = True
            c = moteurs.conditions_de(self.piece.essai())
            for nom in ("A", "B"):
                for k, w in self.reglages[nom].items():
                    w.regler(c[k])
            self.reglages["B"]["T_plateaux_C"].regler(170.0)       # exemple : la même pièce à 170 °C
            self.calculer()

    def reprendre(self, nom: str) -> None:
        c = moteurs.conditions_de(self.piece.essai())
        for k, w in self.reglages[nom].items():
            w.regler(c[k])
        self.calculer()

    def _plus_tard(self) -> None:
        self.attente.start(300)

    def essais(self) -> dict:
        base = self.piece.essai()
        return {n: _essai_avec(base, {k: w.valeur_() for k, w in self.reglages[n].items()}) for n in ("A", "B")}

    @staticmethod
    def _calcul(essais: dict) -> dict:
        return {n: moteurs.simuler_protocole(e, moteurs.protocole_standard(e)) for n, e in essais.items()}

    def calculer(self) -> None:
        if self._fil is not None:
            self._relancer = True
            return
        es = self.essais()
        self.message.setText("calcul en cours (moteur C++)…")
        self._fil = _Fil(lambda _f: self._calcul(es))
        self._fil.fini.connect(self._fini)
        self._fil.erreur.connect(lambda t: (self._liberer(), self.message.setText(f"le moteur refuse : {t}")))
        self._fil.start()

    def calculer_bloquant(self) -> None:
        self._fini(self._calcul(self.essais()))

    def _liberer(self) -> None:
        if self._fil is not None:
            self._fil.wait()
        self._fil = None
        if self._relancer:
            self._relancer = False
            self.calculer()

    def _fini(self, res: dict) -> None:
        import pyqtgraph as pg
        self.res = res
        self.graphe.clear()
        lignes = {}
        for n, r in res.items():
            ch = np.asarray(r["segment"]) == 0
            eps = np.asarray(r["ecrasement_mm"])[ch] / r["e0_mm"]
            sig = np.asarray(r["sigma_MPa"])[ch]
            self.graphe.plot(eps, sig, pen=pg.mkPen(self.COULEURS[n], width=2.5), name=f"scénario {n}")
            lignes[n] = (float(sig[-1]), float(r["e0_mm"] - r["ecrasement_mm"][int(np.flatnonzero(ch)[-1])]),
                         r["epaisseur_finale_mm"])
        for i, lib in enumerate(("contrainte en fin de charge (MPa)", "épaisseur sous la presse (mm)",
                                 "épaisseur après sortie (mm)")):
            a, b = lignes["A"][i], lignes["B"][i]
            for j, x in enumerate((lib, f"{a:.2f}" if a is not None else "—", f"{b:.2f}" if b is not None else "—",
                                   f"{b - a:+.2f}" if a is not None and b is not None else "—")):
                self.table.setItem(i, j, QTableWidgetItem(x))
        self.table.resizeColumnToContents(0)
        self.message.setText("Prévisions du moteur C++ (protocole standard), depuis la pièce suivie dont on change "
                             "quatre conditions.")
        self._liberer()

    def fermer(self) -> None:
        self.attente.stop()
        if self._fil is not None:
            self._fil.wait()


# -- sensibilité -----------------------------------------------------------------------------------------------------
class Sensibilite(QWidget):
    def __init__(self):
        super().__init__()
        self.piece = piece_active()
        self.res = None
        self._fil = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.addWidget(texte("Quelles constantes comptent le plus ? Chaque constante calibrée est changée de ±10 %, une à "
                            "une, et le moteur C++ recalcule la pièce suivie (en parallèle sur les processeurs). La "
                            "sensibilité indique de combien de % change la contrainte en fin de charge quand la "
                            "constante change de 1 %.", "discret"))
        haut = QHBoxLayout()
        self.b = bouton("Mesurer la sensibilité", "primaire", self.calculer)
        self.barre = QProgressBar()
        self.barre.setTextVisible(False)
        self.barre.setMaximumWidth(300)
        self.etat = texte("", "etiquette", retour=False)
        for w in (self.b, self.barre, self.etat):
            haut.addWidget(w)
        haut.addStretch(1)
        lay.addLayout(haut)
        corps = QHBoxLayout()
        fg, lg = carte()
        import pyqtgraph as pg
        theme.options_graphes()
        self.graphe = pg.PlotWidget()
        theme.styler_graphe(self.graphe, "Sensibilité de la contrainte en fin de charge")
        self.graphe.setLabel("bottom", "d ln σ / d ln x")
        lg.addWidget(self.graphe)
        corps.addWidget(fg, 3)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["constante", "valeur", "sensibilité de σ", "épaisseur après sortie"])
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        corps.addWidget(self.table, 2)
        lay.addLayout(corps, 1)

    def calculer(self) -> None:
        if self._fil is not None:
            return
        e = self.piece.essai()
        self.b.setEnabled(False)
        self.barre.setRange(0, len(moteurs.constantes_calibrees()))
        self.barre.setValue(0)
        self.etat.setText(f"calcul en cours (moteur C++) : {moteurs.libelle_essai(e)}")

        def travail(fil):
            return moteurs.sensibilite(e, avancement=lambda i, n: fil.avance.emit(i, n))
        self._fil = _Fil(travail)
        self._fil.avance.connect(lambda i, n: self.barre.setValue(i))
        self._fil.fini.connect(self._fini)
        self._fil.erreur.connect(lambda t: (self._liberer(), self.etat.setText(f"erreur : {t}")))
        self._fil.start()

    def _liberer(self) -> None:
        if self._fil is not None:
            self._fil.wait()
        self._fil = None
        self.b.setEnabled(True)

    def _fini(self, res: list) -> None:
        import pyqtgraph as pg
        self._liberer()
        res = sorted(res, key=lambda r: abs(r["s_sigma"]))
        self.res = res
        self.graphe.clear()
        y = np.arange(len(res))
        s = np.array([r["s_sigma"] for r in res])
        self.graphe.addItem(pg.BarGraphItem(x0=np.minimum(s, 0), width=np.abs(s), y=y, height=0.6,
                                            brushes=[theme.CHALEUR if v > 0 else theme.EAU for v in s], pen=None))
        ax = self.graphe.getAxis("left")
        ax.setTicks([[(i, r["nom"][:38]) for i, r in enumerate(res)]])
        self.table.setRowCount(len(res))
        for i, r in enumerate(reversed(res)):
            for j, x in enumerate((r["nom"], f"{r['valeur']:.6g}", f"{r['s_sigma']:+.3f}",
                                   f"{r['de_apres_mm']:+.3f} mm pour +10 %")):
                it = QTableWidgetItem(x)
                it.setToolTip(r["chemin"])
                self.table.setItem(i, j, it)
        self.table.resizeColumnToContents(0)
        self.etat.setText(f"{len(res)} constantes, chacune ±10 % (moteur C++).")


# -- export ----------------------------------------------------------------------------------------------------------
class Export(QWidget):
    def __init__(self):
        super().__init__()
        self.piece = piece_active()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        f, l = carte()
        l.addWidget(texte("Exporter la pièce suivie", "sous_titre"))
        l.addWidget(texte("CSV (séparateur « ; », point décimal) : courbe prévue, courbe mesurée, état de chaque couche "
                          "en fin de charge. PDF : un rapport de deux pages (conditions, courbes, épaisseur après "
                          "sortie, état des couches).", "discret"))
        g = QHBoxLayout()
        g.addWidget(bouton("Exporter en CSV…", "primaire", self.csv))
        g.addWidget(bouton("Rapport PDF…", action=self.pdf))
        g.addStretch(1)
        l.addLayout(g)
        self.message = texte("", "etiquette")
        l.addWidget(self.message)
        lay.addWidget(f)
        lay.addStretch(1)

    def csv(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Dossier où écrire les fichiers CSV")
        if d:
            fs = moteurs.exporter_csv(self.piece.essai(), d, self.piece.releve())
            self.message.setText("Écrit : " + ", ".join(f.name for f in fs))

    def pdf(self) -> None:
        f, _ = QFileDialog.getSaveFileName(self, "Rapport PDF", f"{self.piece.essai().code}.pdf", "PDF (*.pdf)")
        if f:
            moteurs.exporter_pdf(self.piece.essai(), f, self.piece.releve())
            self.message.setText(f"Écrit : {f}")


class PageOutils(QWidget):
    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(36, 26, 36, 26)
        lay.setSpacing(10)
        lay.addWidget(texte("Outils", "titre"))
        self.onglets = QTabWidget()
        self.scenarios = Scenarios()
        self.sensibilite = Sensibilite()
        self.export = Export()
        self.onglets.addTab(self.scenarios, "Comparer deux scénarios")
        self.onglets.addTab(self.sensibilite, "Sensibilité aux constantes")
        self.onglets.addTab(self.export, "Exporter")
        lay.addWidget(self.onglets, 1)

    def fermer(self) -> None:
        self.scenarios.fermer()
        if self.sensibilite._fil is not None:
            self.sensibilite._fil.wait()


__all__ = ["PageOutils", "Scenarios", "Sensibilite", "Export"]
