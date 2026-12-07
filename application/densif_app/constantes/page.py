"""Constantes du matériau : valeur, unité, statut (LIT, DER, CAL, PROP, HYP, MES), source, note, plage de la
littérature — lues dans la configuration de référence (jamais modifiée). Un curseur change une copie ; l'effet sur une
pièce est recalculé par le moteur C++ (hors du fil de l'interface) et comparé à la calibration de référence."""
from __future__ import annotations

import math

from PySide6.QtCore import QThread, Qt, QTimer, Signal
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSlider,
                               QSplitter, QTableWidget, QTableWidgetItem, QTextBrowser, QVBoxLayout, QWidget)

from .. import moteurs

PAS_CURSEUR = 1000


class _Effet(QThread):
    fini = Signal(object, object, object)
    erreur = Signal(str)

    def __init__(self, essai, valeurs):
        super().__init__()
        self.essai, self.valeurs = essai, dict(valeurs)

    def run(self):
        try:
            ref = moteurs.prediction(self.essai)
            mod = moteurs.prediction(self.essai, moteurs.config_modifiee(self.valeurs)) if self.valeurs else ref
            self.fini.emit(ref, mod, self.valeurs)
        except Exception as exc:                            # valeur hors du domaine du modèle, etc.
            self.erreur.emit(str(exc))


def bornes(c: dict) -> tuple[float, float, bool]:
    """(min, max, logarithmique) du curseur : plage de la littérature si elle existe, sinon ±50 % (0 → 0..1)."""
    v = float(c["valeur"])
    if c["plage"] and len(c["plage"]) == 2:
        lo, hi = map(float, c["plage"])
        lo, hi = min(lo, v), max(hi, v)
    elif v != 0:
        lo, hi = sorted((0.5 * v, 1.5 * v))
    else:
        lo, hi = 0.0, 1.0
    return lo, hi, lo > 0 and hi / lo > 20


class PageConstantes(QWidget):
    def __init__(self, essais=None):
        super().__init__()
        self._essais = essais
        self.liste = []
        self.visibles = []
        self.modifs: dict = {}
        self._effet = None
        self._relancer = False
        lay = QHBoxLayout(self)
        sp = QSplitter(Qt.Horizontal)
        gauche = QWidget()
        lg = QVBoxLayout(gauche)
        filtres = QHBoxLayout()
        self.recherche = QLineEdit()
        self.recherche.setPlaceholderText("rechercher (nom, source, note)…")
        self.recherche.textChanged.connect(self.filtrer)
        self.statut = QComboBox()
        self.statut.addItem("tous les statuts", "")
        for k, v in moteurs.STATUTS.items():
            self.statut.addItem(f"{k} — {v}", k)
        self.statut.currentIndexChanged.connect(self.filtrer)
        filtres.addWidget(self.recherche, 1)
        filtres.addWidget(self.statut)
        lg.addLayout(filtres)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["constante", "valeur", "unité", "statut"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.currentCellChanged.connect(lambda r, *_: self.choisir(r))
        lg.addWidget(self.table, 1)
        jeux = QHBoxLayout()
        self.nom_jeu = QLineEdit()
        self.nom_jeu.setPlaceholderText("nom du jeu")
        b_sauver = QPushButton("Sauver le jeu")
        b_sauver.clicked.connect(self.sauver)
        self.choix_jeu = QComboBox()
        b_charger = QPushButton("Charger")
        b_charger.clicked.connect(self.charger)
        b_tout = QPushButton("Tout revenir à la référence")
        b_tout.clicked.connect(self.tout_revenir)
        for w in (self.nom_jeu, b_sauver, self.choix_jeu, b_charger):
            jeux.addWidget(w)
        lg.addLayout(jeux)
        lg.addWidget(b_tout)
        sp.addWidget(gauche)

        droite = QWidget()
        ld = QVBoxLayout(droite)
        self.fiche = QTextBrowser()
        self.fiche.setOpenExternalLinks(False)
        ld.addWidget(self.fiche, 2)
        reg = QHBoxLayout()
        self.curseur = QSlider(Qt.Horizontal)
        self.curseur.setRange(0, PAS_CURSEUR)
        self.curseur.valueChanged.connect(self._curseur)
        self.valeur = QDoubleSpinBox()
        self.valeur.setDecimals(6)
        self.valeur.setRange(-1e12, 1e12)
        self.valeur.valueChanged.connect(self._valeur)
        b_ref = QPushButton("Valeur de référence")
        b_ref.clicked.connect(self.revenir)
        for w in (self.curseur, self.valeur, b_ref):
            reg.addWidget(w)
        reg.setStretch(0, 1)
        ld.addLayout(reg)
        lp = QHBoxLayout()
        lp.addWidget(QLabel("Effet sur la pièce :"))
        self.piece = QComboBox()
        self.piece.currentIndexChanged.connect(self.planifier)
        lp.addWidget(self.piece, 1)
        ld.addLayout(lp)
        import pyqtgraph as pg
        pg.setConfigOptions(background="w", foreground="k", antialias=True)
        self.g = pg.PlotWidget(title="Charge prévue : référence (noir) et constantes modifiées (rouge)")
        self.g.setLabel("bottom", "ε (déformation nominale du bois)")
        self.g.setLabel("left", "σ (MPa)")
        self.g.getAxis("bottom").enableAutoSIPrefix(False)
        ld.addWidget(self.g, 3)
        self.effet = QLabel("")
        self.effet.setWordWrap(True)
        ld.addWidget(self.effet)
        sp.addWidget(droite)
        sp.setSizes([520, 680])
        lay.addWidget(sp)
        self.minuteur = QTimer(self)
        self.minuteur.setSingleShot(True)
        self.minuteur.setInterval(250)
        self.minuteur.timeout.connect(self.calculer)
        self.courante = None

    # -- liste -----------------------------------------------------------------------------------------------
    def showEvent(self, ev):
        super().showEvent(ev)
        if not self.liste:
            self.remplir()

    def remplir(self) -> None:
        self.liste = moteurs.constantes()
        self.ref = {c["chemin"]: float(c["valeur"]) for c in self.liste if isinstance(c["valeur"], (int, float))}
        self.liste = [c for c in self.liste if c["chemin"] in self.ref]
        if self._essais is None:
            self._essais = [e for e in moteurs.essais() if e.phase == "A"] or moteurs.essais()
        self.piece.blockSignals(True)
        for e in self._essais:
            self.piece.addItem(moteurs.libelle_essai(e))
        self.piece.blockSignals(False)
        self._jeux()
        self.filtrer()

    def filtrer(self) -> None:
        t, st = self.recherche.text().lower(), self.statut.currentData()
        self.visibles = [c for c in self.liste if (not st or c["statut"] == st)
                         and (not t or t in (c["chemin"] + c["source"] + c["note"]).lower())]
        self.table.setRowCount(len(self.visibles))
        for i, c in enumerate(self.visibles):
            v = self.modifs.get(c["chemin"], c["valeur"])
            for j, x in enumerate((c["chemin"], f"{v:.6g}" + (" *" if c["chemin"] in self.modifs else ""),
                                   c["unite"], c["statut"])):
                it = QTableWidgetItem(x)
                it.setToolTip(c["note"] or c["source"])
                self.table.setItem(i, j, it)
        self.table.resizeColumnToContents(0)
        self.courante = None
        if self.visibles:
            self.table.blockSignals(True)
            self.table.setCurrentCell(0, 0)
            self.table.blockSignals(False)
            self.choisir(0)            # explicite : la ligne courante peut rester 0 sans signal
        else:
            self.fiche.setHtml("<p>Aucune constante ne correspond.</p>")

    # -- fiche et réglage --------------------------------------------------------------------------------------
    def choisir(self, r: int) -> None:
        if not 0 <= r < len(self.visibles):
            return
        c = self.courante = self.visibles[r]
        self.lo, self.hi, self.log = bornes(c)
        self._regler(self.modifs.get(c["chemin"], self.ref[c["chemin"]]))
        self._fiche()

    def _fiche(self) -> None:
        c = dict(self.courante)
        c["unite"] = "" if c["unite"] in ("-", "—") else c["unite"]
        v = self.modifs.get(c["chemin"], self.ref[c["chemin"]])
        st = moteurs.STATUTS.get(c["statut"], c["statut"] or "statut à compléter")
        h = [f"<h3>{c['chemin']}</h3>",
             f"<p><b>Valeur de référence</b> : {self.ref[c['chemin']]:.6g} {c['unite']}"
             + (f" · <b>valeur essayée</b> : <span style='color:#b00'>{v:.6g}</span>" if c["chemin"] in self.modifs
                else "") + "</p>",
             f"<p><b>Statut</b> : {c['statut']} ({st})</p>",
             f"<p><b>Source</b> : {c['source']}" + (f" (vérifié : {c['verifie']})" if c["verifie"] else "") + "</p>"]
        if c["plage"]:
            h.append(f"<p><b>Plage de la littérature</b> : {c['plage'][0]:g} à {c['plage'][1]:g} {c['unite']}</p>")
        if c["calibration"]:
            h.append(f"<p><b>Calibration</b> : {c['calibration']}</p>")
        if c["note"]:
            h.append(f"<p><b>Sens physique, remarques</b> : {c['note']}</p>")
        h.append(f"<p><i>Curseur : {self.lo:g} à {self.hi:g}{' (échelle logarithmique)' if self.log else ''}.</i></p>")
        self.fiche.setHtml("".join(h))

    def _x_vers_v(self, x: int) -> float:
        a = x / PAS_CURSEUR
        if self.log:
            return math.exp(math.log(self.lo) + a * (math.log(self.hi) - math.log(self.lo)))
        return self.lo + a * (self.hi - self.lo)

    def _v_vers_x(self, v: float) -> int:
        if self.hi <= self.lo:
            return 0
        a = (math.log(v / self.lo) / math.log(self.hi / self.lo)) if self.log and v > 0 else (v - self.lo) / (self.hi - self.lo)
        return int(round(min(max(a, 0.0), 1.0) * PAS_CURSEUR))

    def _regler(self, v: float) -> None:
        for w, x in ((self.curseur, self._v_vers_x(v)), (self.valeur, v)):
            w.blockSignals(True)
            w.setValue(x)
            w.blockSignals(False)

    def _curseur(self, x: int) -> None:
        self.modifier(self._x_vers_v(x))

    def _valeur(self, v: float) -> None:
        self.modifier(v)

    def modifier(self, v: float) -> None:
        """Valeur essayée pour la constante courante (copie de la configuration ; la référence ne change pas)."""
        c = self.courante
        if c is None:
            return
        if abs(v - self.ref[c["chemin"]]) <= 1e-12 * max(1.0, abs(v)):
            self.modifs.pop(c["chemin"], None)
        else:
            self.modifs[c["chemin"]] = v
        self._regler(v)
        self._fiche()
        r = self.table.currentRow()
        if 0 <= r < len(self.visibles):
            self.table.item(r, 1).setText(f"{v:.6g}" + (" *" if c["chemin"] in self.modifs else ""))
        self.planifier()

    def revenir(self) -> None:
        if self.courante is not None:
            self.modifier(self.ref[self.courante["chemin"]])

    def tout_revenir(self) -> None:
        self.modifs.clear()
        self.filtrer()
        self.planifier()

    # -- jeux --------------------------------------------------------------------------------------------------
    def _jeux(self) -> None:
        self.choix_jeu.clear()
        self.choix_jeu.addItems(list(moteurs.jeux()))

    def sauver(self) -> None:
        if not self.modifs:
            self.effet.setText("Aucune constante modifiée : rien à sauver.")
            return
        f = moteurs.sauver_jeu(self.nom_jeu.text() or "jeu", self.modifs)
        self._jeux()
        self.effet.setText(f"Jeu sauvé : {f}")

    def charger(self) -> None:
        j = moteurs.jeux().get(self.choix_jeu.currentText())
        if j is None:
            return
        self.modifs = {k: float(v) for k, v in j.items() if k in self.ref}
        self.filtrer()
        self.planifier()

    # -- effet en direct --------------------------------------------------------------------------------------
    def planifier(self) -> None:
        self.minuteur.start()

    def calculer(self) -> None:
        if not self._essais or self.piece.count() == 0:
            return
        if self._effet is not None:
            self._relancer = True
            return
        self._effet = _Effet(self._essais[self.piece.currentIndex()], self.modifs)
        self._effet.fini.connect(self._fini)
        self._effet.erreur.connect(self._erreur)
        self.effet.setText("calcul en cours (moteur C++)…")
        self._effet.start()

    def _liberer(self) -> None:
        self._effet.wait()
        self._effet = None
        if self._relancer:
            self._relancer = False
            self.calculer()

    def _erreur(self, t: str) -> None:
        self._liberer()
        self.effet.setText(f"<span style='color:#b00'>Le moteur ne peut pas calculer avec ces valeurs : {t}</span>")

    def _fini(self, ref: dict, mod: dict, valeurs: dict) -> None:
        import pyqtgraph as pg
        self.g.clear()
        self.g.plot(ref["eps"], ref["sigma_MPa"], pen=pg.mkPen("k", width=2))
        if valeurs:
            self.g.plot(mod["eps"], mod["sigma_MPa"], pen=pg.mkPen("#c0392b", width=2))
        t = [f"σ en fin de charge : référence {ref['sigma_MPa'][-1]:.3f} MPa"
             + (f", modifiée {mod['sigma_MPa'][-1]:.3f} MPa" if valeurs else ""),
             f"épaisseur après sortie : référence {ref['e_apres_mm']:.2f} mm"
             + (f", modifiée {mod['e_apres_mm']:.2f} mm" if valeurs else "")]
        if valeurs:
            t.append(f"{len(valeurs)} constante(s) modifiée(s) : " + ", ".join(sorted(valeurs)))
        self.effet.setText("<br>".join(t))
        self.dernier = (ref, mod, valeurs)
        self._liberer()

    def fermer(self) -> None:
        self.minuteur.stop()
        if self._effet is not None:
            self._effet.wait()
