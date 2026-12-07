"""Constantes du matériau : valeur, unité, statut (LIT, DER, CAL, PROP, HYP, MES), source, note, plage de la
littérature — lues dans la configuration de référence (jamais modifiée). Un curseur change une copie ; l'effet sur une
pièce est recalculé par le moteur C++ (hors du fil de l'interface) et comparé à la calibration de référence.
Onglet « Briques » : choix de lois de config/modele.json, options du matériau et briques coupées par une constante
nulle (moteurs.briques) ; même copie de la configuration, même calcul C++, message du moteur s'il refuse."""
from __future__ import annotations

import math

import numpy as np

from PySide6.QtCore import QThread, Qt, QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel,
                               QLineEdit, QPushButton, QScrollArea, QSlider, QSplitter, QTableWidget, QTableWidgetItem,
                               QTabWidget, QTextBrowser, QVBoxLayout, QWidget)

from .. import moteurs
from ..theme import STATUT

PAS_CURSEUR = 1000


class _Effet(QThread):
    fini = Signal(object, object, object)
    erreur = Signal(str)

    def __init__(self, essai, valeurs, choix=None):
        super().__init__()
        self.essai, self.valeurs, self.choix = essai, dict(valeurs), dict(choix or {})

    def run(self):
        try:
            ref = moteurs.prediction(self.essai)
            mod = (moteurs.prediction(self.essai, moteurs.config_modifiee(self.valeurs, self.choix))
                   if self.valeurs or self.choix else ref)
            self.fini.emit(ref, mod, (self.valeurs, self.choix))
        except Exception as exc:                            # valeur hors du domaine du modèle, etc.
            self.erreur.emit(str(exc))


class _Variation(QThread):
    fini = Signal(object, str)
    erreur = Signal(str)

    def __init__(self, essai, chemin, valeurs, choix):
        super().__init__()
        self.essai, self.chemin, self.valeurs, self.choix = essai, chemin, dict(valeurs), dict(choix)

    def run(self):
        try:
            self.fini.emit(moteurs.effet_variation(self.essai, self.chemin, 0.10, self.valeurs, self.choix),
                           self.chemin)
        except Exception as exc:
            self.erreur.emit(str(exc))


def texte_variation(r: dict) -> str:
    """Effet mesuré de ±10 % : σ fin de charge et épaisseur après sortie, et sensibilité d ln σ / d ln x."""
    s, e, f = r["sigma_fin_MPa"], r["e_apres_mm"], r["fraction"]
    pct = int(round(100 * f))
    el = (s[2] - s[0]) / (2 * f * s[1]) if s[1] else float("nan")
    return (f"<b>Effet mesuré (moteur C++)</b> de −{pct} % / +{pct} % autour de {r['valeur']:.6g} : "
            f"σ fin de charge {s[0]:.3f} / {s[2]:.3f} MPa (au centre {s[1]:.3f} ; "
            f"{100 * (s[0] / s[1] - 1):+.1f} % / {100 * (s[2] / s[1] - 1):+.1f} %), "
            f"épaisseur après sortie {e[0]:.2f} / {e[2]:.2f} mm (au centre {e[1]:.2f} ; "
            f"{e[0] - e[1]:+.3f} / {e[2] - e[1]:+.3f} mm) ; sensibilité d ln σ / d ln x ≈ {el:.2f}.")


def _texte(v) -> str:
    return {True: "oui", False: "non"}.get(v, str(v)) if isinstance(v, bool) else str(v)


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
        self.choix: dict = {}
        self.widgets_briques: dict = {}
        self.briques: dict = {}
        self._effet = None
        self._relancer = False
        lay = QHBoxLayout(self)
        sp = QSplitter(Qt.Horizontal)
        gauche = QWidget()
        lg = QVBoxLayout(gauche)
        filtres = QHBoxLayout()
        self.recherche = QLineEdit()
        self.recherche.setPlaceholderText("rechercher (nom, clé, source, note)…")
        self.recherche.textChanged.connect(self.filtrer)
        self.statut = QComboBox()
        self.statut.addItem("tous les statuts", "")
        for k, v in moteurs.STATUTS.items():
            self.statut.addItem(f"{k} — {v}", k)
        self.statut.currentIndexChanged.connect(self.filtrer)
        filtres.addWidget(self.recherche, 1)
        filtres.addWidget(self.statut)
        lg.addLayout(filtres)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["constante", "valeur", "unité", "statut", "clé de code"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.currentCellChanged.connect(lambda r, *_: self.choisir(r))
        lg.addWidget(self.table, 1)
        self.onglets = QTabWidget()
        self.onglets.addTab(gauche, "Constantes")
        self.panneau_briques = QWidget()
        self.lb = QVBoxLayout(self.panneau_briques)
        defil = QScrollArea()
        defil.setWidgetResizable(True)
        defil.setWidget(self.panneau_briques)
        self.onglets.addTab(defil, "Briques")
        cote = QWidget()
        lc = QVBoxLayout(cote)
        lc.setContentsMargins(0, 0, 0, 0)
        lc.addWidget(self.onglets, 1)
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
        lc.addLayout(jeux)
        lc.addWidget(b_tout)
        sp.addWidget(cote)

        droite = QWidget()
        ld = QVBoxLayout(droite)
        self.fiche = QTextBrowser()
        self.fiche.setOpenExternalLinks(False)
        ld.addWidget(self.fiche, 2)
        self.fiche_md = QTextBrowser()                     # fiche détaillée (contenu/constantes), si elle existe
        self.fiche_md.setVisible(False)
        ld.addWidget(self.fiche_md, 2)
        lv = QHBoxLayout()
        self.b_variation = QPushButton("Effet de ±10 % (mesuré par le C++)")
        self.b_variation.clicked.connect(self.mesurer_variation)
        self.variation = QLabel("")
        self.variation.setWordWrap(True)
        lv.addWidget(self.b_variation)
        lv.addWidget(self.variation, 1)
        ld.addLayout(lv)
        self._variation = None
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
        from ..theme import options_graphes; options_graphes()
        self.g = pg.PlotWidget(title="Charge prévue : référence (noir) et modifiée (rouge : constantes, briques)")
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
        self._sur_piece_active()
        self.piece.blockSignals(False)
        self._jeux()
        self._construire_briques()
        self.filtrer()
        self.planifier()                   # courbe de référence dès l'ouverture

    def _sur_piece_active(self) -> None:
        from ..piece_active import piece_active
        codes = [e.code for e in self._essais]
        c = piece_active().essai().code
        if c in codes:
            self.piece.setCurrentIndex(codes.index(c))

    def piece_changee(self, _e=None) -> None:
        if self._essais is not None and self.piece.count():
            self._sur_piece_active()

    def filtrer(self) -> None:
        t, st = self.recherche.text().lower(), self.statut.currentData()
        self.visibles = [c for c in self.liste if (not st or c["statut"] == st)
                         and (not t or t in (c["chemin"] + moteurs.nom_constante(c["chemin"]) + c["source"]
                                             + c["note"]).lower())]
        self.table.setRowCount(len(self.visibles))
        for i, c in enumerate(self.visibles):
            v = self.modifs.get(c["chemin"], c["valeur"])
            for j, x in enumerate((moteurs.nom_constante(c["chemin"]),
                                   f"{v:.6g}" + (" *" if c["chemin"] in self.modifs else ""),
                                   c["unite"], c["statut"], c["chemin"])):
                it = QTableWidgetItem(x)
                it.setToolTip(c["note"] or c["source"])
                if j == 3:
                    it.setForeground(QColor(STATUT.get(x, "#6e685f")))
                if j == 4:
                    it.setForeground(QColor("#6e685f"))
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

    def montrer(self, chemin: str) -> None:
        """Sélectionne la constante `chemin` (onglet Constantes, filtre sur son nom)."""
        if not self.liste:
            self.remplir()
        self.onglets.setCurrentIndex(0)
        self.statut.setCurrentIndex(0)
        self.recherche.setText(chemin)
        for i, c in enumerate(self.visibles):
            if c["chemin"] == chemin:
                self.table.setCurrentCell(i, 0)
                self.choisir(i)
                return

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
        h = [f"<h3>{moteurs.nom_constante(c['chemin'])}</h3>",
             f"<p style='color:#6e685f'>clé de code : <code>{c['chemin']}</code></p>",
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
            h.append(f"<p><b>Sens physique, remarques</b> (note de la configuration) : {c['note']}</p>")
        md = moteurs.fiche_constante(c["chemin"])
        if md is None:
            h.append("<p><b>Fiche détaillée</b> (sens physique, effet d'une variation) : source à compléter. "
                     "L'effet d'une variation peut être mesuré ci-dessous.</p>")
        self.fiche_md.setVisible(md is not None)
        if md is not None:
            self.fiche_md.setMarkdown(md)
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
        self._synchro_briques()
        self.planifier()

    def revenir(self) -> None:
        if self.courante is not None:
            self.modifier(self.ref[self.courante["chemin"]])

    def tout_revenir(self) -> None:
        self.modifs.clear()
        self.choix.clear()
        self._synchro_briques()
        self.filtrer()
        self.planifier()

    # -- jeux --------------------------------------------------------------------------------------------------
    def _jeux(self) -> None:
        self.choix_jeu.clear()
        self.choix_jeu.addItems(list(moteurs.jeux()))

    def sauver(self) -> None:
        if not self.modifs and not self.choix:
            self.effet.setText("Aucune constante ni brique modifiée : rien à sauver.")
            return
        f = moteurs.sauver_jeu(self.nom_jeu.text() or "jeu", self.modifs, self.choix)
        self._jeux()
        self.effet.setText(f"Jeu sauvé : {f}")

    def charger(self) -> None:
        j = moteurs.jeux(complet=True).get(self.choix_jeu.currentText())
        if j is None:
            return
        self.modifs = {k: float(v) for k, v in j["valeurs"].items() if k in self.ref}
        self.choix = {k: v for k, v in j["choix"].items()
                      if k in self.briques and v != self.briques[k]["reference"]}
        self._synchro_briques()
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
        self._effet = _Effet(self._essais[self.piece.currentIndex()], self.modifs, self.choix)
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

    def _fini(self, ref: dict, mod: dict, modifs: tuple) -> None:
        import pyqtgraph as pg
        valeurs, choix = modifs
        change = bool(valeurs or choix)
        self.g.clear()
        self.g.plot(ref["eps"], ref["sigma_MPa"], pen=pg.mkPen("k", width=2))
        if change:
            self.g.plot(mod["eps"], mod["sigma_MPa"], pen=pg.mkPen("#c0392b", width=2))
        t = [f"σ en fin de charge : référence {ref['sigma_MPa'][-1]:.3f} MPa"
             + (f", modifiée {mod['sigma_MPa'][-1]:.3f} MPa" if change else ""),
             f"épaisseur après sortie : référence {ref['e_apres_mm']:.2f} mm"
             + (f", modifiée {mod['e_apres_mm']:.2f} mm" if change else "")]
        if valeurs:
            t.append(f"{len(valeurs)} constante(s) modifiée(s) : " + ", ".join(sorted(valeurs)))
        if choix:
            t.append(f"{len(choix)} brique(s) changée(s) : "
                     + ", ".join(f"{k.split('.', 1)[1]} = {_texte(v)}" for k, v in sorted(choix.items())))
        if change and np.array_equal(ref["sigma_MPa"], mod["sigma_MPa"]) and ref["e_apres_mm"] == mod["e_apres_mm"]:
            t.append("<i>Aucun effet sur cette pièce (charge, maintien et épaisseur après identiques).</i>")
        self.effet.setText("<br>".join(t))
        self.dernier = (ref, mod, (valeurs, choix))
        self._liberer()

    # -- effet d'une variation (mesuré) -------------------------------------------------------------------------
    def mesurer_variation(self) -> None:
        if self.courante is None or not self._essais or self._variation is not None:
            return
        self._variation = _Variation(self._essais[self.piece.currentIndex()], self.courante["chemin"], self.modifs,
                                     self.choix)
        self._variation.fini.connect(self._variation_finie)
        self._variation.erreur.connect(self._variation_erreur)
        self.variation.setText("mesure en cours (moteur C++, 3 calculs)…")
        self._variation.start()

    def _variation_finie(self, r: dict, chemin: str) -> None:
        self._variation.wait()
        self._variation = None
        self.derniere_variation = r
        self.variation.setText(f"{chemin} — " + texte_variation(r))

    def _variation_erreur(self, t: str) -> None:
        self._variation.wait()
        self._variation = None
        self.variation.setText(f"<span style='color:#b00'>{t}</span>")

    # -- briques ----------------------------------------------------------------------------------------------
    def _construire_briques(self) -> None:
        if self.briques:
            return
        groupes: dict = {}
        for b in moteurs.briques():
            self.briques[b["chemin"]] = b
            if b["groupe"] not in groupes:
                boite = QGroupBox(b["groupe"])
                groupes[b["groupe"]] = QFormLayout(boite)
                self.lb.addWidget(boite)
            nom = b["chemin"].split(".", 1)[1] if b["sorte"] == "choix" else b["chemin"]
            info = b["note"] or b["sans_effet"]
            if b["sorte"] == "choix":
                w = QComboBox()
                for v, d in b["options"]:
                    ref = " (référence)" if v == b["reference"] else ""
                    w.addItem(f"{_texte(v)}{ref}", v)
                    if d and d != _texte(v):
                        w.setItemData(w.count() - 1, d, Qt.ToolTipRole)
                w.setCurrentIndex([v for v, _ in b["options"]].index(b["reference"]))
                w.setMinimumContentsLength(18)
                w.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
                if not b["effet"]:
                    w.setEnabled(False)
                    info = f"Sans effet sur la simulation : {b['sans_effet']}."
                w.currentIndexChanged.connect(lambda _i, c=b["chemin"], w=w: self.choisir_brique(c, w.currentData()))
            else:
                if b["reference"] != 0:
                    w = QCheckBox(f"couper (0 au lieu de {b['reference']:g} {b.get('unite', '')})".replace(" -)", ")"))
                    w.toggled.connect(lambda x, c=b["chemin"]: self.couper_brique(c, x))
                else:
                    w = QCheckBox("coupée dans la référence (l'essayer : onglet Constantes)")
                    w.setChecked(True)
                    w.setEnabled(False)
            w.setToolTip(info)
            lab = QLabel(nom)
            lab.setToolTip(info)
            groupes[b["groupe"]].addRow(lab, w)
            self.widgets_briques[b["chemin"]] = w
        self.lb.addStretch(1)

    def _synchro_briques(self) -> None:
        """Widgets des briques ← self.choix et self.modifs (sans relancer de calcul)."""
        for c, w in self.widgets_briques.items():
            b = self.briques[c]
            w.blockSignals(True)
            if b["sorte"] == "choix":
                v = self.choix.get(c, b["reference"])
                w.setCurrentIndex([x for x, _ in b["options"]].index(v))
            elif b["reference"] != 0:
                w.setChecked(self.modifs.get(c) == 0.0)
            w.blockSignals(False)

    def choisir_brique(self, chemin: str, valeur) -> None:
        b = self.briques[chemin]
        if valeur == b["reference"]:
            self.choix.pop(chemin, None)
        else:
            self.choix[chemin] = valeur
        self._synchro_briques()
        self._fiche_brique(b)
        self.planifier()

    def couper_brique(self, chemin: str, couper: bool) -> None:
        b = self.briques[chemin]
        if couper:
            self.modifs[chemin] = 0.0
        else:
            self.modifs.pop(chemin, None)
        self._synchro_briques()
        for i, c in enumerate(self.visibles):
            if c["chemin"] == chemin:
                v = self.modifs.get(chemin, self.ref[chemin])
                self.table.item(i, 1).setText(f"{v:.6g}" + (" *" if chemin in self.modifs else ""))
        if self.courante is not None and self.courante["chemin"] == chemin:
            self._regler(self.modifs.get(chemin, self.ref[chemin]))
        self._fiche_brique(b)
        self.planifier()

    def _fiche_brique(self, b: dict) -> None:
        h = [f"<h3>{b['chemin']}</h3>", f"<p><b>Groupe</b> : {b['groupe']}</p>"]
        if b["sorte"] == "choix":
            essai = self.choix.get(b["chemin"], b["reference"])
            h.append(f"<p><b>Référence</b> : {_texte(b['reference'])}"
                     + (f" · <b>choix essayé</b> : <span style='color:#b00'>{_texte(essai)}</span>"
                        if b["chemin"] in self.choix else "") + "</p>")
            h.append("<p><b>Options</b> :</p><ul>" + "".join(f"<li><b>{_texte(v)}</b>"
                                                            + (f" : {d}" if d and d != _texte(v) else "") + "</li>"
                                                            for v, d in b["options"]) + "</ul>")
        else:
            h.append(f"<p><b>Constante</b> : {b['reference']:g} {b.get('unite', '')} (statut {b.get('statut', '')})"
                     + (" · <span style='color:#b00'>coupée (0)</span>" if self.modifs.get(b["chemin"]) == 0.0
                        else "") + "</p>")
        if b["sans_effet"]:
            h.append(f"<p><i>Sans effet sur la simulation : {b['sans_effet']}.</i></p>")
        if b["note"]:
            h.append(f"<p><b>Note de la configuration de référence</b> : {b['note']}</p>")
        self.fiche_md.setVisible(False)
        self.fiche.setHtml("".join(h))

    def fermer(self) -> None:
        self.minuteur.stop()
        if self._variation is not None:
            self._variation.wait()
        if self._effet is not None:
            self._effet.wait()
