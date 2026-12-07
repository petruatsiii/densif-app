# Plan — application de modélisation « densification du peuplier »

Cahier des charges complet : `documentation/DEMARRAGE_APPLICATION.md`. Règles : `CLAUDE.md`. État : `ETAT.md`.

## Architecture (validée le 06/12/2026)

```
densif-app/
  reference_python/   modèle Python 5.0-E14c (référence, données, config, 125+ tests) — ne pas modifier
  moteur/             C++17 : bibliothèque densif + module Python densif_core (pybind11, scikit-build-core)
    include/densif/   en-têtes, un sous-dossier par bloc physique (miroir de densif5/)
    src/              implémentation
    bindings/         module.cpp : seule interface Python ↔ C++
    tests_cpp/        tests unitaires C++ (outil maison verif.hpp, aucune dépendance)
  application/        interface PySide6 (densif_app) : affichage seulement
  contenu/            textes, glossaire, description du grand schéma, jeux de constantes (mis à jour sans recompiler)
  tests_croisement/   C++ contre Python (pytest)
  tests_application/  interface (pytest, sans écran)
  outils/             tests.py (lanceur unique), maj/ (paquets de mise à jour du modèle Python)
  packaging/          PyInstaller + Inno Setup (Windows), hdiutil (macOS), AppImage (Linux)
  .github/workflows/  integration.yml (tests à chaque envoi), publication.yml (installateurs sur tag v*)
```

### Principes du moteur C++
- **Lecture de la configuration en Python** (densif5.configuration, JSON) ; le C++ reçoit des structures typées
  (`Parametres`, `Essai`, `Protocole`) construites dans `bindings/`. Pas d'analyseur JSON en C++.
- **Pas de dépendance à télécharger** (le réseau de construction peut les bloquer) : algèbre maison (tridiagonal,
  petits systèmes denses), pas d'Eigen. Levenberg-Marquardt maison pour la calibration (≤ 12 paramètres).
- **Simulation reprenable** : l'intégrateur est un objet `Simulation` avec `pas()` (un pas de temps),
  `sous_calcul()` (un bloc : thermique, séchage, Tg, modules, mécanique/Newton, ouverture), `etat()` (copie de
  l'état de toutes les couches) et `chronos()` (temps cumulé par bloc, nombre de pas et d'itérations de Newton).
  `simuler(...)` = boucle de `pas()` jusqu'à la fin. Le suivi en temps réel, le pas à pas et le schéma qui
  s'allume utilisent ces mêmes méthodes : rien de spécial à coder pour la pédagogie.
- **Parallélisme** : pool de `std::thread` (calibration : jacobien colonne par colonne et pièces en parallèle ;
  validation croisée : plis en parallèle). Le GIL est relâché dans tous les calculs longs. Résultats identiques en
  série et en parallèle (même ordre des sommes).
- Les choix de lois (`config/modele.json`) sont reproduits : chaque loi alternative est une branche du code C++.

### Tolérances (C++ contre Python)
| niveau | comparaison | tolérance |
|---|---|---|
| bloc isolé | Tg, modules, conduction 1 pas, séchage 1 pas, Eyring, couches en série 1 pas | 1e-9 relatif |
| courbe complète | σ(t) des 54 pièces de la phase A, maintiens, ouverture | max |Δσ| ≤ 0.1 % de σ max par pièce ; épaisseurs ≤ 1e-3 mm |
| calibration | erreur de validation croisée et de calibration | ± 0.002 en log10 ; chaque constante dans son intervalle de confiance Python |
Ces écarts sont numériques (arrondis, ordre des opérations), sans rapport avec le plancher de dispersion entre
planches (≈ 0.06 log10), qui reste identique puisque le modèle est le même.

## Étapes

Chaque étape : code + tests + `python outils/tests.py` complet vert + CI verte + `ETAT.md` à jour (voir CLAUDE.md).

### J0 — Socle ✅
Dépôt, référence Python 5.0-E14c, moteur C++ (solveur tridiagonal), module densif_core, application squelette
(navigation, À propos, mesure du gain), lanceur de tests unique, PyInstaller, scripts d'installateurs, CI.
Paquet de mise à jour du modèle Python 5.0-E14b → 5.0-E14c (figure 15 des maintiens en validation croisée,
`appliquer_maj.py` qui trouve seul le projet).

### J1 — Moteur C++ : matériau, thermique, séchage
Porter, dans cet ordre, en lisant chaque fichier Python ligne à ligne :
1. `densif5/materiau/` : Tg (Kwei, Gordon-Taylor v4), constituants, paroi (Reuss/Voigt, Halpin-Tsai, en place,
   pente vitreuse, plancher caoutchoutique), solide cellulaire (effondrement proportionnel/flambement/plastique).
2. `densif5/thermique/` : conduction_1d (volumes finis, Plaque, pas implicite), conditions_limites (mise en place
   35 s, contact plateau, échange avec l'air), analytique (série de Fourier, pour les tests).
3. `densif5/hydrique/sechage.py` : séchage de surface, facteur de porosité, pression des pores, temps d'échappement.
Tests : `tests_croisement/test_croisement_materiau.py`, `..._thermique.py`, `..._sechage.py` (1e-9 sur des grilles
de (T, M, ρ) et sur des pas isolés) + tests C++ unitaires (cas analytiques repris de reference_python/tests).

### J2 — Moteur C++ : mécanique et intégrateur
1. `mecanique/` : loi_couche, couches_serie (Newton), viscosite (Eyring log, module de décharge),
   mécanosorption, élargissement latéral.
2. `resolution/` : integrateur (objet Simulation reprenable, voir principes), protocole, cycles (protocoles libres,
   paliers, décharges, recharges), ouverture (remontée, suivi, sortie, part instantanée et différée).
3. Chronométrage par bloc (`chronos()`).
Tests : `test_croisement_pieces.py` — les 54 pièces de la phase A : charge + maintien + ouverture, C++ contre Python
(tolérance « courbe complète ») ; `test_croisement_cycles.py` ; reprise des tests physiques de la référence
(cycles, recouvrance, ouverture, dimensions) sur le moteur C++ (paramétrer « moteur = python | cpp »).
Livrable mesuré : gain de vitesse C++ / Python par pièce et sur la phase A entière (écrit dans ETAT.md).

### J3 — Calibration et validation croisée en C++ parallèle
`calibration/` : courbes (moindres carrés sur log σ, Levenberg-Marquardt maison, jacobien parallèle), maintien,
ouverture (constantes E9, λ, M_c), identification, découpage en plis ; validation croisée par réplicat complète ;
incertitudes (intervalles à 95 %). Comparaison avec `reference_python/references_app/validation_E14/` et avec un
`valider` Python relancé une fois (≈ 30–60 min, à faire tourner en arrière-plan avec avancement).
Tests : tolérance « calibration » ; série = parallèle à 1e-12 ; temps C++ contre Python.

### J4 — Suivi du calcul
Module `application/densif_app/suivi/` : panneau temps réel (temps par bloc, pas, itérations de Newton, total,
comparaison Python), mode pas à pas (lancer, pause, pas suivant, sous-calcul suivant), inspecteur (ce que chaque
bloc reçoit et renvoie : T, M, T − Tg, modules, contraintes, déformations par couche). Le calcul tourne dans un
QThread ; l'interface lit `etat()` et `chronos()`.
Tests : pas à pas = calcul d'un coup (identique) ; l'interface reste réactive (calcul hors du fil principal).

### J5 — Simulateur, intérieur de la pièce, données ⏸ REVUE UTILISATEUR
- Simulateur : conditions initiales libres (humidité, densité, dimensions, températures, vitesse, maintien, taux),
  protocole standard ou libre (éditeur de paliers, décharges, recharges, fluage), résultats en direct (pyqtgraph).
- Intérieur : cartes espace-temps (T, M, T − Tg, modules, déformations élastique/visqueuse/mécanosorptive,
  densité, contrainte), profils animés avec curseur de temps, schéma de la pièce qui s'écrase couche par couche.
- Données : essais des phases A, B, C ; courbes mesurées superposées aux prédictions ; pièces désignées par leurs
  conditions, code entre parenthèses (comme `indicateurs.csv`).
Publier `v0.5.0` ; revue de l'ergonomie par l'utilisateur. Pendant la revue : J6 (n'en dépend pas).

### J6 — Constantes, briques, validation
- `contenu/constantes/` : une fiche par constante (valeur, unité, sens physique, statut, source avec page ou
  équation — reprise de materiau_peuplier.json et des documents —, effet d'une variation). Curseurs avec effet en
  direct, retour à la calibration de référence, jeux sauvegardés (dossier utilisateur), interrupteurs des briques
  (mécanosorption, module élastique propre, seuil non local, etc. — liste exacte depuis config/modele.json).
- Validation : validation croisée par réplicat, planchers, stabilité des constantes entre plis, figures (courbes,
  début de courbe, maintiens, recouvrance), intervalles à 95 %, avertissements hors domaine.

### J7 — Grand schéma interactif ⏸ REVUE UTILISATEUR (supprimé par la refonte, voir R2)
Refait entièrement (celui de la synthèse PDF n'est pas assez clair). QGraphicsView ; description dans
`contenu/schema/graphe.json` (blocs, sous-blocs, ports, flèches, grandeurs échangées, liens vers fiches et
constantes). Zoom/déplacement, niveaux de détail (vue d'ensemble → blocs → sous-blocs → équations), fiches au
clic (ce que calcule le bloc, entrées/sorties, équations terme par terme, constantes modifiables, source, pourquoi
il est nécessaire, petit graphique d'effet), flèches « ordre des calculs » et « rétroactions » de deux couleurs
avec la grandeur échangée, bloc actif allumé pendant le calcul (J4), valeurs d'un bloc à l'instant choisi,
légende, recherche qui surligne, export image haute résolution.
Publier `v0.7.0`. Pendant la revue : J8 peut avancer.

### J8 — Animations
Les 8 animations (thermique, séchage, transition vitreuse, modules de paroi, cellules, couches en série,
viscosité et mécanosorption, ouverture ; détail dans le cahier des charges, point 11), réglables par curseurs,
calculées par le moteur C++, accessibles depuis le bloc du schéma.

### Refonte de l'ergonomie (R1 à R5, remplace J9) — décidée le 07/12/2026 après la revue de v0.7.0
Remarques de l'utilisateur : schéma incompréhensible, trop d'informations affichées, pas de fil conducteur. Décisions
(07/12/2026) : public = tout le monde, mais le niveau « Découvrir » doit être compréhensible par un jury ; parcours
sur la pièce choisie avec les vraies valeurs du C++ ; l'ancien grand schéma (J7) est SUPPRIMÉ ; tout est fait d'un
coup, avec une direction artistique soignée. La physique et le moteur C++ ne changent pas.
- **DA** : thème commun (feuille de style Qt, palette, typographie, graphiques pyqtgraph assortis). Couleurs à sens
  fixe partout : chaleur orange, eau bleu, matériau (bois) brun, mécanique gris ardoise.
- **R1 — navigation** : Accueil (le modèle en une minute, trois portes), puis trois niveaux dans la barre de
  gauche : Découvrir / Comprendre / Approfondir. Une pièce active choisie en haut de la fenêtre, partagée par les
  pages, calculée dès l'ouverture : aucune page ne s'ouvre vide. « À propos » passe dans le menu Aide.
  Test : chaque ancienne fonction reste atteignable ; aucune page n'est vide à l'ouverture.
- **R2 — le parcours du modèle** (remplace le grand schéma) : 10 stations (0 pièce, 1 chauffer, 2 sécher,
  3 ramollir, 4 paroi, 5 cellules, 6 écraser, 7 pas suivant, 8 ouvrir, 9 comparer à la mesure). Chaque station :
  une question, ce qu'elle reçoit (et de quelle station), ce qu'elle calcule, ce qu'elle transmet, avec les valeurs
  de la pièce active à l'instant choisi (curseur de temps), un profil dans l'épaisseur, détails repliés (extraits
  de MODELE_PHYSIQUE.md, constantes, code), son animation, boutons « station précédente / suivante ». Ordre réel
  du C++ rappelé (modules → mécanique → thermique → séchage : même boucle).
  Test : chaque valeur affichée = `Simulation.etat()` (relevé) au bit près ; chaque extrait existe dans la doc.
- **R3 — Découvrir · écraser une pièce** : quatre réglages (humidité, température des plateaux, vitesse,
  compression), prévision face à la mesure, pièce animée, épaisseur finale, phrases de lecture.
  Test : même résultat que le simulateur complet (qui passe dans Approfondir).
- **R4 — explications** (ancien J9) : texte simple par station, équations repliées, histoire E0 → E14 (depuis
  JOURNAL_V5.md), briques rejetées, limites, glossaire avec infobulles. Contenu dans `contenu/explications/`.
  Test : chaque chiffre ou extrait cité existe mot pour mot dans la documentation de la référence.
- **R5 — constantes lisibles** : nom français d'abord, sens, unité, puis clé de code et statut.
  Test : toutes les constantes ont un nom.
Après R1 à R5 : construction d'essai des installateurs, publication de v0.8.0 par l'utilisateur, revue.

### J10 — Compléments ✅
Analyse de sensibilité (moteur C++ parallèle), comparaison de deux scénarios, export CSV (point décimal, « ; ») et
PDF, prédiction à l'aveugle (scellée, comme `main.py aveugle`).

### J11 — Mises à jour → version 1.0 ✅
- Contenu : menu « Mises à jour » → « Installer une mise à jour… », glisser-déposer du dossier ou du .zip, dossier
  `mises_a_jour/` examiné au démarrage ; contrôle version de départ → d'arrivée, aperçu des changements,
  sauvegarde, application dans le dossier utilisateur (le contenu installé n'est jamais écrasé), tests de
  non-régression, proposition de redémarrer, retour arrière.
- Code : vérification des « Releases » GitHub, téléchargement et lancement du nouvel installateur.
Publier `v1.0.0`.

## À trancher par l'utilisateur
- Publication publique des données expérimentales (accord des promoteurs) : d'ici là, dépôt privé.
- Certificats de signature (Windows, macOS) : sans eux, avertissement au premier lancement.
