"""Découvrir · Écraser une pièce (refonte R3). Quatre réglages sur la pièce suivie, prévision du moteur C++ (même
calcul que le simulateur complet : protocole standard, densif_core.simuler_cycles) face à la mesure, pièce qui
s'écrase, phrases de lecture. L'interface ne calcule rien : elle affiche les résultats du moteur."""
from __future__ import annotations

import math

import numpy as np
from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QSlider, QVBoxLayout, QWidget

from .. import moteurs, theme
from ..piece_active import piece_active
from ..ui import bouton, carte, page_defilante, texte
from ..vue_piece import VuePiece

# (condition de moteurs.CONDITIONS, libellé, unité, min, max, pas, échelle log, clé du domaine des essais)
REGLAGES = [("M0_pct", "Humidité du bois", "%", 4.0, 25.0, 0.1, False, "humidite_pct"),
            ("T_plateaux_C", "Température des plateaux", "°C", 100.0, 200.0, 1.0, False, "T_plateaux_C"),
            ("v_mm_min", "Vitesse de la presse", "mm/min", 1.0, 200.0, 0.0, True, "vitesse_mm_min"),
            ("taux_compression", "Écrasement visé", "% de l'épaisseur", 0.30, 0.70, 0.01, False, "taux_compression")]


class Reglage(QWidget):
    change = Signal()
    N = 400

    def __init__(self, cle, lib, unite, lo, hi, pas, log, dom):
        super().__init__()
        self.cle, self.unite, self.lo, self.hi, self.pas, self.log = cle, unite, lo, hi, pas, log
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 4, 0, 8)
        lay.setSpacing(2)
        haut = QHBoxLayout()
        haut.addWidget(texte(lib, retour=False))
        haut.addStretch(1)
        self.valeur = texte("", retour=False)
        self.valeur.setStyleSheet("font-weight: 600;")
        haut.addWidget(self.valeur)
        lay.addLayout(haut)
        self.s = QSlider(Qt.Horizontal)
        self.s.setRange(0, self.N)
        self.s.valueChanged.connect(self._bouge)
        lay.addWidget(self.s)
        moteurs.chemins.activer_reference()
        from densif5.resolution.simulation_libre import DOMAINE
        a, b = DOMAINE[dom]
        self.note = texte(f"essais : {self._fmt(a)} à {self._fmt(b)}", "etiquette")
        lay.addWidget(self.note)
        self._a, self._b = a, b

    def _fmt(self, v: float) -> str:
        if self.cle == "taux_compression":
            return f"{100 * v:.0f} %"
        if self.cle == "M0_pct":
            return f"{v:.1f} %"
        return f"{v:g} {self.unite}"

    def _vers_valeur(self, k: int) -> float:
        x = k / self.N
        if self.log:
            return float(math.exp(math.log(self.lo) + x * (math.log(self.hi) - math.log(self.lo))))
        v = self.lo + x * (self.hi - self.lo)
        return float(round(v / self.pas) * self.pas)

    def _vers_position(self, v: float) -> int:
        if self.log:
            x = (math.log(max(v, self.lo)) - math.log(self.lo)) / (math.log(self.hi) - math.log(self.lo))
        else:
            x = (v - self.lo) / (self.hi - self.lo)
        return int(round(min(max(x, 0.0), 1.0) * self.N))

    def regler(self, v: float) -> None:
        """Valeur exacte de la pièce (la position du curseur est arrondie, pas la valeur)."""
        self._v = float(v)
        self.s.blockSignals(True)
        self.s.setValue(self._vers_position(v))
        self.s.blockSignals(False)
        self._afficher()

    def valeur_(self) -> float:
        return self._v

    def _bouge(self, k: int) -> None:
        self._v = self._vers_valeur(k)
        if self.log:
            self._v = float(f"{self._v:.2g}") if self._v < 10 else float(round(self._v))
        self._afficher()
        self.change.emit()

    def _afficher(self) -> None:
        hors = not self._a <= self._v <= self._b
        self.valeur.setText(self._fmt(self._v))
        self.valeur.setStyleSheet(f"font-weight: 600; color: {theme.CHALEUR if hors else theme.ENCRE};")
        self.note.setStyleSheet(f"color: {theme.CHALEUR if hors else theme.DISCRET}; font-size: 9pt;")


class _Calcul(QThread):
    fini = Signal(object, object, object)       # essai, résultat, mesures
    erreur = Signal(str)

    def __init__(self, essai, libre: bool):
        super().__init__()
        self.essai, self.libre = essai, libre

    def run(self):
        try:
            r = moteurs.simuler_protocole(self.essai, moteurs.protocole_standard(self.essai))
            m = None if self.libre else moteurs.mesures(self.essai)
            self.fini.emit(self.essai, r, m)
        except Exception as exc:
            self.erreur.emit(f"{type(exc).__name__} : {exc}")


class PageDecouvrir(QWidget):
    aller = Signal(str)

    def __init__(self):
        super().__init__()
        self.piece = piece_active()
        self._calcul = None
        self._relancer = False
        self.resultat = None
        self.mesure = None
        self._i = 0
        contenu = QWidget()
        lay = QVBoxLayout(contenu)
        lay.setContentsMargins(36, 26, 36, 26)
        lay.setSpacing(14)
        lay.addWidget(texte("Écraser une pièce", "titre"))
        lay.addWidget(texte("Partez de la pièce suivie et changez quatre réglages : le modèle prévoit la force de la "
                            "presse et l'épaisseur du bois après sa sortie. La courbe bleue est ce que la presse a "
                            "mesuré, quand les réglages sont ceux de l'essai.", "discret"))
        corps = QHBoxLayout()
        corps.setSpacing(16)
        # réglages
        fr, lr = carte()
        lr.addWidget(texte("Réglages", "sous_titre"))
        self.reglages = {}
        for r in REGLAGES:
            w = Reglage(*r)
            w.change.connect(self._plus_tard)
            self.reglages[r[0]] = w
            lr.addWidget(w)
        self.b_mesure = bouton("Revenir aux réglages de l'essai", action=self.reprendre_piece)
        lr.addWidget(self.b_mesure)
        lr.addStretch(1)
        self.b_parcours = bouton("Comprendre pourquoi : le parcours du modèle →", "lien",
                                 lambda: self.aller.emit("parcours"))
        lr.addWidget(self.b_parcours)
        fr.setFixedWidth(330)
        corps.addWidget(fr)
        # résultats
        droite = QVBoxLayout()
        droite.setSpacing(14)
        chiffres = QGridLayout()
        chiffres.setHorizontalSpacing(14)
        self.c_sigma, self.c_sous, self.c_apres = (self._chiffre(t) for t in (
            "Contrainte en fin de charge", "Épaisseur sous la presse", "Épaisseur après sortie"))
        for j, (f, _, _) in enumerate((self.c_sigma, self.c_sous, self.c_apres)):
            chiffres.addWidget(f, 0, j)
        droite.addLayout(chiffres)
        bas = QHBoxLayout()
        bas.setSpacing(14)
        fg, lg = carte()
        import pyqtgraph as pg
        theme.options_graphes()
        self.graphe = pg.PlotWidget()
        theme.styler_graphe(self.graphe, "Force de la presse pendant l'écrasement")
        self.graphe.setLabel("bottom", "écrasement du bois ε (part de l'épaisseur initiale)")
        self.graphe.setLabel("left", "contrainte σ (MPa)")
        self.graphe.getAxis("bottom").enableAutoSIPrefix(False)
        self.graphe.addLegend(offset=(10, 10))
        self.graphe.setMinimumHeight(300)
        lg.addWidget(self.graphe)
        bas.addWidget(fg, 3)
        fv, lv = carte()
        lv.addWidget(texte("La pièce", "sous_titre"))
        self.vue = VuePiece(240)
        lv.addWidget(self.vue, 1)
        bas.addWidget(fv, 2)
        droite.addLayout(bas, 1)
        fl, ll = carte(douce=True)
        ll.addWidget(texte("Ce qu'il faut retenir", "sous_titre"))
        self.lecture = texte("", riche=True)
        ll.addWidget(self.lecture)
        droite.addWidget(fl)
        corps.addLayout(droite, 1)
        lay.addLayout(corps, 1)
        racine = QVBoxLayout(self)
        racine.setContentsMargins(0, 0, 0, 0)
        racine.addWidget(page_defilante(contenu))

        self.attente = QTimer(self)
        self.attente.setSingleShot(True)
        self.attente.timeout.connect(self.calculer)
        self.minuteur = QTimer(self)
        self.minuteur.timeout.connect(self._suivant)
        self.piece.changee.connect(lambda _e: self.reprendre_piece())
        self._pret = False

    def _chiffre(self, titre: str):
        f, l = carte()
        l.addWidget(texte(titre, "etiquette"))
        v = texte("—", "grand_chiffre")
        l.addWidget(v)
        n = texte("", "etiquette")
        l.addWidget(n)
        return f, v, n

    # -- réglages -------------------------------------------------------------------------------------------------
    def showEvent(self, ev):
        super().showEvent(ev)
        if not self._pret:
            self._pret = True
            self.reprendre_piece()
        elif self.resultat is not None:
            self.minuteur.start(30)

    def hideEvent(self, ev):
        super().hideEvent(ev)
        self.minuteur.stop()

    def reprendre_piece(self) -> None:
        c = moteurs.conditions_de(self.piece.essai())
        for k, w in self.reglages.items():
            w.regler(c[k])
        self.calculer()

    def conditions(self) -> dict:
        return {k: w.valeur_() for k, w in self.reglages.items()}

    def essai(self):
        """La pièce suivie, ou une copie à conditions libres si un réglage a changé."""
        e = self.piece.essai()
        c = moteurs.conditions_de(e)
        modif = {k: v for k, v in self.conditions().items() if v != c[k]}
        return (moteurs.essai_libre(e, **modif), True) if modif else (e, False)

    def _plus_tard(self) -> None:
        self.attente.start(300)

    def calculer(self) -> None:
        if self._calcul is not None:
            self._relancer = True
            return
        e, libre = self.essai()
        self._calcul = _Calcul(e, libre)
        self._calcul.fini.connect(self._fini)
        self._calcul.erreur.connect(self._erreur)
        self.lecture.setText("Calcul en cours (moteur C++)…")
        self._calcul.start()

    def calculer_bloquant(self) -> None:
        """Pour les tests : calcul fait tout de suite, dans le fil principal."""
        e, libre = self.essai()
        r = moteurs.simuler_protocole(e, moteurs.protocole_standard(e))
        self._fini(e, r, None if libre else moteurs.mesures(e))

    def _liberer(self) -> None:
        if self._calcul is not None:
            self._calcul.wait()
        self._calcul = None
        if self._relancer:
            self._relancer = False
            self.calculer()

    def _erreur(self, t: str) -> None:
        self._liberer()
        self.lecture.setText(f"<span style='color:{theme.CHALEUR}'>Le moteur refuse ces réglages : {t}</span>")

    # -- résultats ------------------------------------------------------------------------------------------------
    def _fini(self, e, r: dict, m) -> None:
        self.resultat, self.mesure, self.essai_calcule = r, m, e
        import pyqtgraph as pg
        self.graphe.clear()
        eps = np.asarray(r["ecrasement_mm"]) / r["e0_mm"]
        sig = np.asarray(r["sigma_MPa"])
        charge = np.asarray(r["segment"]) == 0           # segment 0 du protocole standard : la charge
        self.graphe.plot(eps[charge], sig[charge], pen=pg.mkPen(theme.PREVISION, width=2.5), name="prévision du modèle")
        if m is not None:
            self.graphe.plot(m["eps"], m["sigma_MPa"], pen=pg.mkPen(theme.MESURE, width=2), name="mesure de la presse")
        i_fin = int(np.flatnonzero(charge)[-1]) if charge.any() else int(np.argmax(sig))
        s_fin = float(sig[i_fin])
        taux = self.conditions()["taux_compression"]
        e_sous = r["e0_mm"] * (1.0 - taux)
        e_ap = r["epaisseur_finale_mm"]
        self.c_sigma[1].setText(f"{s_fin:.2f} MPa")
        self.c_sous[1].setText(f"{e_sous:.2f} mm")
        self.c_apres[1].setText("—" if e_ap is None else f"{e_ap:.2f} mm")
        self.c_sous[2].setText(f"épaisseur initiale {r['e0_mm']:.2f} mm")
        self.c_sigma[2].setText(f"mesurée : {float(np.max(m['sigma_MPa'])):.2f} MPa" if m is not None else "prévision")
        self.c_apres[2].setText(f"mesurée : {m['e_apres_mm']:.2f} mm" if m is not None and m["e_apres_mm"] is not None
                                else "prévision")
        hors = moteurs.hors_domaine(e)
        lignes = [f"Pour écraser la pièce de <b>{100 * taux:.0f} %</b>, la presse doit monter à <b>{s_fin:.2f} MPa</b>."]
        if e_ap is not None:
            lignes.append(f"À la sortie, le bois reprend <b>{e_ap - e_sous:.2f} mm</b> : il mesure <b>{e_ap:.2f} mm</b> "
                          f"au lieu de {e_sous:.2f} mm sous la presse.")
        if m is not None:
            lignes.append("Les réglages sont ceux de l'essai : la courbe bleue est la mesure.")
        else:
            lignes.append("Réglages modifiés : c'est une prévision, sans mesure à comparer.")
        if hors:
            lignes.append(f"<span style='color:{theme.CHALEUR}'>Hors des conditions des essais, la prévision est une "
                          "extrapolation : " + " ; ".join(hors) + ".</span>")
        self.lecture.setText("<br>".join(lignes))
        self._ep = r["e0_mm"] - np.asarray(r["ecrasement_mm"])
        self._t = np.asarray(r["t_s"])
        self._i = 0
        self._liberer()
        if self.isVisible():
            self.minuteur.start(30)
        self.instant(len(self._t) - 1)

    def instant(self, i: int) -> None:
        if self.resultat is None:
            return
        r = self.resultat
        i = min(max(i, 0), len(self._t) - 1)
        e0 = r["e0_mm"]
        ep = float(self._ep[i])
        n = 24                                   # dessin : épaisseur totale seulement (couches égales)
        self.vue.regler(np.full(n, ep / n), np.full(n, ep / e0), e0, 0.0, 1.0, "bois", "",
                        note=f"t = {self._t[i]:.0f} s · épaisseur {ep:.2f} mm")

    def _suivant(self) -> None:
        if self.resultat is None:
            return
        n = len(self._t)
        pas = max(1, n // 200)
        self._i = (self._i + pas) % (n + 50 * pas)
        self.instant(min(self._i, n - 1))

    def fermer(self) -> None:
        self.minuteur.stop()
        self.attente.stop()
        if self._calcul is not None:
            self._calcul.wait()
