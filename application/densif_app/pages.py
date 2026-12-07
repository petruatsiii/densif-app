"""Pages de la fenêtre principale. J0 : squelette ; chaque page sera remplie à l'étape indiquée (PLAN.md)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QPushButton, QTextBrowser, QVBoxLayout, QWidget

from . import moteurs

# Navigation en trois niveaux (refonte R1) : (identifiant, titre, niveau, étape du plan, description).
# Niveau : "" (accueil), "Découvrir", "Comprendre", "Approfondir".
NIVEAUX = ["Découvrir", "Comprendre", "Approfondir"]
PAGES = [
    ("accueil", "Accueil", "", "R1", "Le modèle en une minute."),
    ("decouvrir", "Écraser une pièce", "Découvrir", "R3", "Quatre réglages, la prévision face à la mesure."),
    ("parcours", "Le parcours du modèle", "Comprendre", "R2",
     "Un pas de temps station par station : ce qu'on calcule, pourquoi, ce qu'on transmet."),
    ("animations", "Animations", "Comprendre", "J8", "Ce que modélise chaque équation, calculé par le moteur C++."),
    ("histoire", "Histoire du modèle", "Comprendre", "R4", "E0 → E14 : ce qui a été essayé, gardé, rejeté."),
    ("glossaire", "Glossaire", "Comprendre", "R4", "Les mots du modèle, en clair."),
    ("simulateur", "Simulateur complet", "Approfondir", "J5",
     "Conditions initiales libres, protocole standard ou libre, résultats en direct."),
    ("interieur", "Intérieur de la pièce", "Approfondir", "J5", "T, M, T − Tg, modules, déformations, densité, "
                                                                 "contrainte dans l'épaisseur et dans le temps."),
    ("donnees", "Données", "Approfondir", "J5", "Essais des phases A, B et C, courbes mesurées et prévues."),
    ("constantes", "Constantes et briques", "Approfondir", "J6",
     "Valeur, unité, sens physique, statut, source ; curseurs ; briques activables."),
    ("validation", "Validation", "Approfondir", "J6", "Validation croisée par réplicat, planchers, intervalles à 95 %."),
    ("suivi", "Suivi du calcul", "Approfondir", "J4", "Chronométrage par bloc, pas à pas, inspecteur des couches."),
    ("outils", "Outils", "Approfondir", "J10", "Sensibilité, comparaison de scénarios, export, prédiction à l'aveugle."),
]


class PageAVenir(QWidget):
    def __init__(self, titre: str, etape: str, description: str):
        super().__init__()
        lay = QVBoxLayout(self)
        t = QLabel(f"<h2>{titre}</h2><p>{description}</p><p><i>Disponible à l'étape {etape} du plan.</i></p>")
        t.setWordWrap(True)
        t.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        lay.addWidget(t)
        lay.addStretch(1)


class PageAPropos(QWidget):
    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        self.texte = QTextBrowser()
        lay.addWidget(self.texte)
        self.bouton = QPushButton("Mesurer le gain de vitesse C++ / Python")
        self.bouton.clicked.connect(self.mesurer)
        lay.addWidget(self.bouton)
        self.resultat = QLabel("")
        self.resultat.setWordWrap(True)
        lay.addWidget(self.resultat)
        self.afficher_versions()

    def afficher_versions(self) -> None:
        v = moteurs.versions()
        lignes = [f"<h2>Densification du peuplier — application {v.application}</h2>",
                  "<p>Modèle physique 1D thermo-hydro-mécanique de la densification du peuplier (TFE UCLouvain).</p>",
                  "<table cellpadding='4'>",
                  f"<tr><td>Moteur de calcul C++</td><td><b>{v.moteur_cpp or 'absent'}</b></td></tr>",
                  f"<tr><td>Modèle reproduit par le C++</td><td><b>{v.modele_cpp or '—'}</b></td></tr>",
                  f"<tr><td>Moteur Python de référence</td><td><b>{v.reference_python or 'absent'}</b></td></tr>",
                  "</table>"]
        if v.erreur:
            lignes.append(f"<p style='color:#b00'>{v.erreur}</p>")
        self.texte.setHtml("\n".join(lignes))

    def mesurer(self) -> None:
        c = moteurs.comparer_tridiagonal()
        self.resultat.setText(
            f"{c.brique}, {c.n} couches, {c.repetitions} résolutions : C++ {1e6 * c.t_cpp_s / c.repetitions:.1f} µs, "
            f"Python {1e6 * c.t_python_s / c.repetitions:.1f} µs par résolution — gain × {c.gain:.1f} ; "
            f"écart relatif maximal {c.ecart_max_rel:.1e}.")
