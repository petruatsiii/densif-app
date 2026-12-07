"""Outils (J10) : comparer deux scénarios, analyse de sensibilité, prédiction à l'aveugle scellée, export CSV et PDF.
Tous les résultats viennent du moteur C++ (moteurs.simuler_protocole, moteurs.sensibilite, moteurs.predire_aveugle,
moteurs.exporter_*) ; la page ne fait qu'afficher."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QThread, QTimer, Signal
from PySide6.QtGui import QColor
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


# -- prédiction à l'aveugle ------------------------------------------------------------------------------------------
class Aveugle(QWidget):
    """Prédiction à l'aveugle scellée (comme « main.py aveugle » puis « comparer ») : 1. on prédit des essais PRÉVUS et
    on scelle le dossier AVANT de les faire ; 2. après les essais, on compare les mesures aux prédictions scellées."""
    COLONNES = ["cas", "σ fin de charge (MPa)", "épaisseur après sortie (mm) [95 %]", "densité faces / cœur",
                "hors du domaine des essais"]

    def __init__(self):
        super().__init__()
        self.piece = piece_active()
        self.plan = None
        self.cas: list[dict] = []
        self.predictions = None
        self.dossier = None
        self.comparaison = None
        self._fil = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(10)
        lay.addWidget(texte("La validation la plus forte d'un modèle : prédire des essais AVANT de les faire. Le modèle "
                            "gelé (calibration de référence) prédit chaque essai du plan avec un intervalle à 95 % "
                            "(erreur mesurée en validation croisée et écart entre les plis, config/incertitudes.json). "
                            "Le dossier est scellé (empreintes SHA-256) : à archiver ou envoyer avant les essais. "
                            "Ensuite, ajouter « code_essai » (code de la pièce dans l'Excel) à chaque cas du plan "
                            "et comparer.", "discret"))
        f1, l1 = carte()
        l1.addWidget(texte("1. Prédire avant l'essai", "sous_titre"))
        h = QHBoxLayout()
        h.addWidget(bouton("Plan d'exemple", action=lambda _=False: self.charger_plan(moteurs.plan_exemple())))
        h.addWidget(bouton("Ouvrir un plan…", action=self._ouvrir_plan))
        h.addWidget(bouton("Plan avec la pièce suivie…", action=self._plan_piece))
        self.b_predire = bouton("Prédire et sceller…", "primaire", self._predire)
        h.addWidget(self.b_predire)
        self.barre = QProgressBar()
        self.barre.setTextVisible(False)
        self.barre.setMaximumWidth(220)
        h.addWidget(self.barre)
        h.addStretch(1)
        l1.addLayout(h)
        self.etat_plan = texte("", "etiquette")
        l1.addWidget(self.etat_plan)
        self.table = QTableWidget(0, len(self.COLONNES))
        self.table.setHorizontalHeaderLabels(self.COLONNES)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setMaximumHeight(170)
        self.table.currentCellChanged.connect(lambda r, *_: self.tracer(r))
        l1.addWidget(self.table)
        lay.addWidget(f1)
        corps = QHBoxLayout()
        fg, lg = carte()
        import pyqtgraph as pg
        theme.options_graphes()
        self.graphe = pg.PlotWidget()
        theme.styler_graphe(self.graphe, "Courbe prédite et son intervalle à 95 %")
        self.graphe.setLabel("bottom", "écrasement du bois ε")
        self.graphe.setLabel("left", "σ (MPa)")
        self.graphe.addLegend(offset=(10, 10))
        lg.addWidget(self.graphe)
        corps.addWidget(fg, 3)
        f2, l2 = carte()
        l2.addWidget(texte("2. Comparer après les essais", "sous_titre"))
        l2.addWidget(texte("Ouvrir le dossier scellé : le sceau est vérifié, puis chaque cas dont « code_essai » désigne "
                           "une pièce mesurée est comparé à sa prédiction. Le rapport COMPARAISON.md est écrit dans "
                           "le dossier.", "discret"))
        l2.addWidget(bouton("Ouvrir un dossier scellé…", action=self._ouvrir_dossier))
        self.sceau = texte("", "etiquette")
        l2.addWidget(self.sceau)
        self.table_cmp = QTableWidget(0, 5)
        self.table_cmp.setHorizontalHeaderLabels(["cas", "essai", "RMS log10", "dans l'intervalle", "e_après mesuré / prévu"])
        self.table_cmp.verticalHeader().setVisible(False)
        self.table_cmp.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table_cmp.horizontalHeader().setStretchLastSection(True)
        l2.addWidget(self.table_cmp, 1)
        self.ensemble = texte("", "etiquette")
        l2.addWidget(self.ensemble)
        corps.addWidget(f2, 2)
        lay.addLayout(corps, 1)

    # plan
    def charger_plan(self, chemin) -> None:
        try:
            cas = moteurs.lire_plan(chemin)
        except Exception as exc:
            self.etat_plan.setText(f"plan illisible : {exc}")
            return
        self.plan, self.cas, self.predictions = chemin, cas, None
        n_hors = sum(1 for c in cas if c["hors_domaine"])
        self.etat_plan.setText(f"Plan : {chemin} — {len(cas)} cas"
                               + (f", dont {n_hors} hors du domaine des essais (extrapolation)" if n_hors else ""))
        self._remplir()

    def _ouvrir_plan(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, "Plan d'essais (JSON)", "", "JSON (*.json)")
        if f:
            self.charger_plan(f)

    def _plan_piece(self) -> None:
        import json
        f, _ = QFileDialog.getSaveFileName(self, "Plan d'essais avec la pièce suivie", "plan_aveugle.json",
                                           "JSON (*.json)")
        if f:
            plan = {"_aide": "Plan d'essais pour la prédiction à l'aveugle (format de exemple_plan_aveugle.json). "
                             "Après l'essai, remplir « code_essai » (code de la pièce dans l'Excel).",
                    "cas": [moteurs.cas_de_plan(self.piece.essai())]}
            from pathlib import Path
            Path(f).write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            self.charger_plan(f)

    def _remplir(self) -> None:
        P = {p["nom"]: p for p in (self.predictions or {}).get("cas", [])}
        self.table.setRowCount(len(self.cas))
        for i, c in enumerate(self.cas):
            p = P.get(c["nom"])
            if p:
                o = p["ouverture"]
                a, b = o["epaisseur_apres_95pct_mm"]
                v = (f"{p['sigma_max_MPa']:.2f}", f"{o['epaisseur_apres_mm']:.2f} [{a:.2f} ; {b:.2f}]",
                     f"{p['densite']['rapport_faces_coeur']:.2f}")
            else:
                v = ("—", "—", "—")
            for j, x in enumerate((c["nom"],) + v + ("; ".join(c["hors_domaine"]) or "non",)):
                it = QTableWidgetItem(x)
                if j == 4 and c["hors_domaine"]:
                    it.setForeground(QColor(theme.CHALEUR))
                self.table.setItem(i, j, it)
        self.table.resizeColumnsToContents()
        if self.cas:
            self.table.selectRow(0)
            self.tracer(0)

    # prédiction (fil séparé, avancement par cas)
    def _predire(self) -> None:
        if not self.cas:
            self.charger_plan(moteurs.plan_exemple())
        d = QFileDialog.getExistingDirectory(self, "Dossier (vide) où écrire et sceller les prédictions")
        if d:
            self.predire(d)

    def predire(self, dossier, bloquant: bool = False) -> None:
        if self._fil is not None:
            return
        plan = self.plan
        self.barre.setRange(0, len(self.cas))
        self.barre.setValue(0)
        self.b_predire.setEnabled(False)
        self.etat_plan.setText("prédiction en cours (moteur C++)…")
        if bloquant:
            self._predit(moteurs.predire_aveugle(plan, dossier), dossier)
            return

        def travail(fil):
            return moteurs.predire_aveugle(plan, dossier, avancement=lambda i, n, _nom: fil.avance.emit(i, n))
        self._fil = _Fil(travail)
        self._fil.avance.connect(lambda i, n: self.barre.setValue(i))
        self._fil.fini.connect(lambda r: self._predit(r, dossier))
        self._fil.erreur.connect(lambda t: (self._liberer(), self.etat_plan.setText(f"le moteur refuse : {t}")))
        self._fil.start()

    def _liberer(self) -> None:
        if self._fil is not None:
            self._fil.wait()
        self._fil = None
        self.b_predire.setEnabled(True)

    def _predit(self, res: dict, dossier) -> None:
        self._liberer()
        self.predictions, self.dossier, self.comparaison = res["predictions"], dossier, None
        self.barre.setValue(len(self.cas))
        s = res["sceau"]
        self.etat_plan.setText(f"{len(self.cas)} cas prédits et scellés le {s['date']} (modèle {s['version_modele']}, "
                               f"{s['moteur']}) dans {dossier} : PREDICTIONS.json, PREDICTIONS.csv, SCELLE.json. "
                               f"Intervalles : {res['incertitudes']['source']}.")
        self._remplir()

    # comparaison
    def _ouvrir_dossier(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "Dossier scellé d'une prédiction à l'aveugle")
        if d:
            self.comparer(d)

    def comparer(self, dossier) -> None:
        try:
            P = moteurs.lire_predictions(dossier)
            res = moteurs.comparer_aveugle(dossier)
        except FileNotFoundError:
            self.sceau.setText("Ce dossier ne contient pas PREDICTIONS.json et SCELLE.json.")
            return
        self.predictions, self.dossier, self.comparaison = P, dossier, res
        self.cas = [{"nom": p["nom"], "hors_domaine": p.get("hors_domaine") or [], "donnees": p.get("donnees")}
                    for p in P["cas"]]
        self.etat_plan.setText(f"Prédictions scellées lues dans {dossier} (plan : {P.get('plan', '?')}).")
        self.sceau.setText(res["message_sceau"])
        self.sceau.setStyleSheet(f"color: {theme.CHALEUR if not res['sceau_intact'] else theme.ENCRE};")
        self.table_cmp.setRowCount(len(res["cas"]))
        for i, c in enumerate(res["cas"]):
            ea = (f"{c['e_apres_mesure_mm']:.2f} / {c['e_apres_prevu_mm']:.2f} mm"
                  + ("" if c["e_apres_dans_intervalle"] else " (hors intervalle)")) if "e_apres_mesure_mm" in c else "—"
            for j, x in enumerate((c["nom"], c["code"], f"{c['rms_log10']:.3f}",
                                   f"{100 * c['part_dans_intervalle']:.0f} % des points", ea)):
                self.table_cmp.setItem(i, j, QTableWidgetItem(x))
        self.table_cmp.resizeColumnsToContents()
        t = []
        if res["ensemble"]:
            n = len(res["cas"])
            t.append(f"Ensemble ({n} essai{'s' if n > 1 else ''}) : RMS log10 {res['ensemble']['rms_log10']:.3f} ; "
                     f"points dans l'intervalle à 95 % : {100 * res['ensemble']['part_dans_intervalle']:.0f} % "
                     "(attendu ≈ 95 % si les intervalles sont justes).")
        if res["sans_essai"]:
            t.append(f"Sans essai associé (« code_essai » vide ou inconnu) : {', '.join(res['sans_essai'])}.")
        t.append(f"Rapport : {res['rapport']}")
        self.ensemble.setText("\n".join(t))
        self._remplir()

    def tracer(self, i: int) -> None:
        import pyqtgraph as pg
        self.graphe.clear()
        P = {p["nom"]: p for p in (self.predictions or {}).get("cas", [])}
        if not (0 <= i < len(self.cas)) or self.cas[i]["nom"] not in P:
            return
        p = P[self.cas[i]["nom"]]
        g = np.asarray(p["eps"])
        bas = pg.PlotDataItem(g, p["sigma_bas_MPa"], pen=pg.mkPen(theme.PREVISION, width=1))
        haut = pg.PlotDataItem(g, p["sigma_haut_MPa"], pen=pg.mkPen(theme.PREVISION, width=1))
        self.graphe.addItem(bas)
        self.graphe.addItem(haut)
        c = QColor(theme.PREVISION)
        c.setAlpha(50)
        self.graphe.addItem(pg.FillBetweenItem(bas, haut, brush=c))
        self.graphe.plot(g, p["sigma_MPa"], pen=pg.mkPen(theme.PREVISION, width=2.5), name="prédiction (C++)")
        code = (p.get("donnees") or {}).get("code_essai")
        if self.comparaison and code:
            e = next((x for x in moteurs.essais() if x.code == code), None)
            m = moteurs.mesures(e) if e is not None else None
            if m is not None:
                self.graphe.plot(m["eps"], m["sigma_MPa"], pen=pg.mkPen(theme.MESURE, width=2), name=f"mesure ({code})")

    def fermer(self) -> None:
        if self._fil is not None:
            self._fil.wait()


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
        self.aveugle = Aveugle()
        self.onglets.addTab(self.scenarios, "Comparer deux scénarios")
        self.onglets.addTab(self.sensibilite, "Sensibilité aux constantes")
        self.onglets.addTab(self.aveugle, "Prédiction à l'aveugle")
        self.onglets.addTab(self.export, "Exporter")
        lay.addWidget(self.onglets, 1)

    def fermer(self) -> None:
        self.scenarios.fermer()
        self.aveugle.fermer()
        if self.sensibilite._fil is not None:
            self.sensibilite._fil.wait()


__all__ = ["PageOutils", "Scenarios", "Sensibilite", "Aveugle", "Export"]
