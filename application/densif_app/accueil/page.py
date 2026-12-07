"""Accueil (refonte R1) : le modèle en une minute, sa précision mesurée, trois portes (Découvrir, Comprendre,
Approfondir). La pièce dessinée est la pièce active, calculée par le moteur C++ (relevé partagé)."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from .. import chemins, moteurs, theme
from ..piece_active import piece_active
from ..ui import bouton, carte, page_defilante, pastille, texte
from ..vue_piece import VuePiece

SECTION_PRECISION = "## État actuel (E14)"


def precision_du_modele() -> tuple[str, list[list[str]]]:
    """Tableau « État actuel (E14) » de MODELE_PHYSIQUE.md, repris tel quel : (titre de la section, lignes)."""
    lignes = (chemins.dossier_reference() / "documentation" / "MODELE_PHYSIQUE.md").read_text(
        encoding="utf-8").splitlines()
    i0 = next(i for i, l in enumerate(lignes) if l.startswith(SECTION_PRECISION))
    titre = lignes[i0][3:].strip()
    tab = []
    for l in lignes[i0 + 1:]:
        if l.startswith("## "):
            break
        if l.startswith("|") and not set(l) <= set("|- "):
            tab.append([c.strip() for c in l.strip().strip("|").split("|")])
    return titre, tab


PORTES = [("Découvrir", "decouvrir", theme.CHALEUR, "Écraser une pièce",
           "Choisissez l'humidité, la température des plateaux, la vitesse et l'écrasement : le modèle prévoit la "
           "force de la presse et l'épaisseur finale, face à la mesure."),
          ("Comprendre", "parcours", theme.EAU, "Le parcours du modèle",
           "Suivez un pas de temps station par station : ce qui est calculé, pourquoi, et ce qui passe à l'étape "
           "suivante, avec les vraies valeurs de la pièce suivie."),
          ("Approfondir", "constantes", theme.BOIS, "Constantes, données, validation",
           "Chaque constante avec sa source et son statut, les essais mesurés, la validation croisée, l'intérieur "
           "de la pièce couche par couche.")]


class PageAccueil(QWidget):
    aller = Signal(str)

    def __init__(self):
        super().__init__()
        self.piece = piece_active()
        self._i = 0
        self._d = None
        contenu = QWidget()
        lay = QVBoxLayout(contenu)
        lay.setContentsMargins(36, 28, 36, 28)
        lay.setSpacing(18)

        haut = QHBoxLayout()
        g = QVBoxLayout()
        g.setSpacing(10)
        g.addWidget(texte("Prévoir ce que devient le peuplier sous une presse chaude", "titre"))
        for p in ("Une pièce de peuplier est posée entre deux plateaux chauds, puis écrasée à une fraction de son "
                  "épaisseur ; la presse enregistre la force, la maintient, puis s'ouvre.",
                  "Le modèle prévoit la force, sa baisse pendant le maintien et l'épaisseur après ouverture à partir "
                  "des seules conditions initiales de la pièce. Il suit pour cela la chaleur, l'eau et l'écrasement "
                  "couche par couche, à chaque instant.",
                  "Sur des pièces qu'il n'a jamais vues, ses erreurs sont proches de la dispersion naturelle entre "
                  "planches (tableau ci-dessous)."):
            lab = texte(p)
            lab.setStyleSheet("font-size: 11.5pt;")
            g.addWidget(lab)
        g.addStretch(1)
        haut.addLayout(g, 5)
        fc, lc = carte()
        self.vue = VuePiece(260)
        lc.addWidget(self.vue, 1)
        self.legende = texte("", "etiquette")
        lc.addWidget(self.legende)
        haut.addWidget(fc, 4)
        lay.addLayout(haut)

        portes = QGridLayout()
        portes.setHorizontalSpacing(16)
        for j, (niveau, ident, coul, titre, desc) in enumerate(PORTES):
            f, l = carte()
            tete = QHBoxLayout()
            tete.addWidget(pastille(coul))
            tete.addWidget(texte(niveau.upper(), "etiquette", retour=False))
            tete.addStretch(1)
            l.addLayout(tete)
            l.addWidget(texte(titre, "sous_titre"))
            l.addWidget(texte(desc))
            l.addStretch(1)
            b = bouton(f"Ouvrir « {titre} »", "primaire" if j == 0 else None, lambda _=False, i=ident: self.aller.emit(i))
            l.addWidget(b)
            portes.addWidget(f, 0, j)
        lay.addLayout(portes)

        fp, lp = carte(douce=True)
        titre, tab = precision_du_modele()
        lp.addWidget(texte("Avec quelle précision ?", "sous_titre"))
        lp.addWidget(texte(f"{titre}. Source : reference_python/documentation/MODELE_PHYSIQUE.md.", "discret"))
        html = ["<table cellspacing='0' cellpadding='6' width='100%'>"]
        for k, r in enumerate(tab):
            tag = "th" if k == 0 else "td"
            style = f" style='color:{theme.DISCRET}; text-align:left'" if k == 0 else ""
            html.append("<tr>" + "".join(f"<{tag}{style}>{c}</{tag}>" for c in r) + "</tr>")
        html.append("</table>")
        self.tableau = texte("".join(html), riche=True)
        lp.addWidget(self.tableau)
        lay.addWidget(fp)
        lay.addStretch(1)
        racine = QVBoxLayout(self)
        racine.setContentsMargins(0, 0, 0, 0)
        racine.addWidget(page_defilante(contenu))

        self.minuteur = QTimer(self)
        self.minuteur.timeout.connect(self._suivant)
        self.piece.releve_pret.connect(self._releve)
        self.piece.changee.connect(lambda _e: self._releve(None))

    def showEvent(self, ev):
        super().showEvent(ev)
        d = self.piece.releve()
        if d is not None and d is not self._d:
            self._releve(d)
        if self._d is not None:
            self.minuteur.start(40)

    def hideEvent(self, ev):
        super().hideEvent(ev)
        self.minuteur.stop()

    def _releve(self, d) -> None:
        self._d = d
        self._i = 0
        if d is None:
            self.vue.regler(None, None, self.piece.essai().e0_mm, 0, 1, note="calcul de la pièce suivie…")
            self.piece.releve()
            return
        self._lo, self._hi = float(np.nanmin(d["T_C"])), float(np.nanmax(d["T_C"]))
        self.legende.setText(f"{moteurs.libelle_essai(self.piece.essai())} : couches à l'échelle de leur épaisseur, "
                             "couleur = température (calcul C++).")
        self.instant(0)
        if self.isVisible():
            self.minuteur.start(40)

    def instant(self, i: int) -> None:
        d = self._d
        if d is None:
            return
        i = min(max(i, 0), len(d["t_s"]) - 1)
        self.vue.regler(d["h_mm"][i], d["T_C"][i], d["e0_mm"], self._lo, self._hi, "chaleur",
                        "température (°C)", plateau_haut=d["phase"][i] != "mise_en_place",
                        note=f"t = {d['t_s'][i]:.0f} s · {d['phase'][i].replace('_', ' ')}")

    def _suivant(self) -> None:
        if self._d is None:
            return
        n = len(self._d["t_s"])
        pas = max(1, n // 240)
        self._i = (self._i + pas) % (n + 40 * pas)      # courte pause à la fin
        self.instant(min(self._i, n - 1))

    def fermer(self) -> None:
        self.minuteur.stop()
