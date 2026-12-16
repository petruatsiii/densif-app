# Plan — application v6 (Qt Quick, entièrement en C++)

Statut : **PROPOSÉ le 16/12/2026, à valider par l'utilisateur. Aucun code avant cette validation.**
Cahier des charges : `documentation/DEMARRAGE_APPLICATION_V6.md`. État : `ETAT_V6.md`. Règles : `CLAUDE.md`.
Référence du calcul : `reference_python_v6/` (6.3.4). Données : `reference_python/donnees/` (lues, jamais modifiées).
Maquettes de direction artistique : `documentation/maquettes_v6/` (section 5).

---

## 0. Ce qu'il faut trancher (avec ma recommandation)

| # | Question | Recommandation | Pourquoi |
|---|---|---|---|
| D1 | **Visibilité du dépôt** : il est public, alors que `CLAUDE.md` le veut privé tant que la publication des données n'est pas décidée | À trancher par vous (et vos promoteurs) **avant W0** | Les courbes et l'Excel sont dans le dépôt ; W0 va en plus les exporter vers `contenu6/donnees/`. Je ne change pas la visibilité moi-même. |
| D2 | **Qt pendant le développement.** Dans la session, Ubuntu 24.04 ne fournit que **Qt 6.4**. Pour avoir Qt 6.8, il faut autoriser `download.qt.io` dans le réseau de l'environnement (installation par `aqtinstall`). | Autoriser `download.qt.io` | Sinon je développe en 6.4 et la CI construit en 6.8. Dans ce cas, je m'interdis tout ce qui est apparu après 6.4 (`MultiEffect`, Qt Graphs, `pragma ComponentBehavior`…). Les écarts entre 6.4 et 6.8 ne se verraient qu'en CI. |
| D3 | **Courbes** : Qt Graphs (6.8) ou tracé maison | **Tracé maison** (item C++ dans le scene graph) | Section 4.3 : fluidité avec 54 courbes et un curseur, même rendu dans les deux thèmes, fonctionne en 6.4 comme en 6.8. Le module 2D de Qt Graphs n'est complet que depuis la 6.8. |
| D4 | **Équations** | SVG produits **pendant le développement** depuis le LaTeX du document (matplotlib mathtext), une version par thème | Qt n'a pas de moteur LaTeX. Aucune dépendance n'est ajoutée à l'exécutable. Les textes restent dans `contenu6/` et se mettent à jour sans recompiler. |
| D5 | Police à chasse fixe (code, valeurs) | **JetBrains Mono** (licence OFL), embarquée comme Inter | Libre, très lisible, chiffres bien distincts. |
| D6 | Runner macOS | abandonné le 16/12/2026 à la demande de l'utilisateur (`macos-14` retiré, `macos-15` jamais attribué) ; avant : seulement aux revues (W4, W7) et pour W8 | Pendant le v5, `macos-latest` n'a jamais été attribué. |
| D7 | Première version publiée | **2.0.0** (essais de revue : 1.9.x) | Ce que propose le cahier des charges. |
| D8 | Signature des installateurs | Pas de signature pour 2.0.0 ; une note explique l'avertissement du premier lancement | Il faudrait des certificats payants. |
| D9 | Direction artistique | Valider « Atelier » (section 5), ou demander des retouches | Pas de code d'interface avant votre accord (cahier des charges, §4). |

---

## 1. Architecture

```
densif-app/ (branche v6)
  reference_python_v6/     modèle Python 6.3.4 — référence, intouchable (sauf paquet de mise à jour demandé)
  reference_python/        v5 — on ne s'en sert plus que pour donnees/ ; rien n'y est modifié
  moteur6/                 bibliothèque C++17 densif6, SANS Qt
    include/densif6/       en-têtes, un dossier par bloc, miroir de densif6/ :
      physique/            transition_vitreuse, mobilite, paroi, cellules, eau, thermique, conditionnement, parametres
      resolution/          integrateur (objet Simulation reprenable), simulation (protocole, résultats), libre
      calibration/         identification (Levenberg-Marquardt maison), plis, identifiabilite
      analyse/             evaluation, plancher, intervalles (pas de figures : l'interface les trace)
      mesure/              forme, indicateurs (définitions du v5, reprises par le v6)
      donnees/             Essai, Courbe, Pesee (structures) ; corrections ; aucune lecture d'Excel
      outils/              pool de fils, avancement/annulation, tridiagonal, petits systèmes denses
    src/                   implémentation (même découpage)
    tests_cpp/             tests unitaires (outil maison verif.hpp repris du v5, aucune dépendance)
    liaison_python/        module pybind11 densif6_core — SEULEMENT pour les tests de croisement, jamais embarqué
  application6/            application Qt Quick
    src/                   C++ : moteur en fil à part, modèles exposés à QML, lecture JSON (QJsonDocument),
                           tracé des courbes (QQuickItem), recherche, progression, mises à jour, exports CSV/PDF
    qml/                   vues : Theme.qml (jetons), composants (Carte, Statut, Curseur, Courbe…), écrans
    ressources/            icônes SVG, polices (Inter, JetBrains Mono), images
    tests/                 Qt Test (C++) et Qt Quick Test (QML), sans écran (offscreen)
  contenu6/                lu au démarrage, mis à jour sans recompiler (paquet de contenu)
    config/                copie conforme de reference_python_v6/config/ (test : identique octet pour octet)
    donnees/               essais exportés (section 3)
    parcours/              stations.json, transversales.json (hypothèses, ajusté, limites, histoire)
    sources.json           tableau de la section 17 du document (référence, DOI, pages, statut, « à vérifier »)
    glossaire.json         symbole, sens, unité, stations où il apparaît
    equations/             SVG clair et sombre, produits par outils/equations.py
    version.json
  outils/                  exporter_donnees.py, equations.py, references_v6.py, tests.py (lanceur unique),
                           maj/ (paquets de mise à jour, logique du v5)
  tests_croisement6/       C++ contre Python v6 (pytest), sorties de référence versionnées (section 6)
  packaging/               CMake install + windeployqt/Inno Setup ; macdeployqt/.dmg ; linuxdeploy/AppImage
  .github/workflows/       integration.yml (chaque envoi sur v6), publication.yml (étiquette v2.*)
  CMakeLists.txt           construction unique : moteur6, application6, tests
```

**Ce qui est retiré de la branche `v6` en W0** (l'historique git le garde ; `main` reste intact) : `application/`,
`moteur/`, `tests_application/`, `tests_croisement/`, `packaging/lancer.py` et `densif_app.spec` (PyInstaller),
`contenu/` (les polices passent dans `application6/ressources/`). Ce qui est gardé : `reference_python/`,
`outils/maj/` (adapté), `packaging/` (scripts d'installateurs, adaptés). `PLAN.md` et `ETAT.md` (v5) restent sur `v6`
comme archive, sous une mention « v5, voir main ». `CLAUDE.md` est réécrit pour le v6 (avec votre accord sur le texte).

### Dépendances (toutes à la construction, aucune téléchargée par l'application)
- **Qt 6.8 LTS** (LGPL, liaison dynamique) : Core, Gui, Qml, Quick, QuickControls2 (style **Basic**, entièrement
  restylé), QuickShapes, Svg, Network (mises à jour), Concurrent n'est **pas** utilisé (`std::thread`).
  Pas de WebEngine, pas de Qt Graphs, pas de Qt Charts. La page « À propos » donne les textes de licence LGPL et OFL.
- C++17 (GCC ≥ 11, MSVC 2022, Apple Clang 15), CMake ≥ 3.21. Pas de `-ffast-math`, pas de `/fp:fast`.
- Python, pour le développement seulement : pybind11, pytest, et le `requirements.txt` du v6 (numpy, scipy,
  numba, openpyxl, matplotlib).

---

## 2. Moteur C++ `densif6`

### 2.1 Principes (repris du v5)
- **Typé, sans JSON ni Qt** : `Parametres` (le tableau de constantes du noyau, dans l'ordre de
  `physique/parametres.py`), `Options` (chaque clé de `modele.json`), `Essai`, `Protocole` (segments). Ces
  structures sont remplies par l'application (QJsonDocument) ou par `liaison_python/` (tests).
- **Toutes les options de `modele.json`** sont des branches du code, briques rejetées comprises. Exemples :
  `deux_populations`, `densification = gibson_ashby`, `contact_memoire`, `vaisseaux_par_couche`. Chaque option
  a son test de croisement.
- **Simulation reprenable**. Le noyau Python (`simuler_noyau`, une seule boucle compilée par Numba) devient un objet
  `Simulation` :
  `pas()`, `sous_calcul(bloc)`, `etat()` (copie de toutes les couches), `chronos()` (temps par bloc, nombre de pas
  et d'itérations de Newton), `resultat()`. Les blocs suivent l'ordre **réel** du code Python à chaque pas. L'écran
  « Suivi du calcul » montre cet ordre, et il n'est pas celui de la numérotation des stations :

  | Bloc (ordre du code) | Fonction Python | Station |
  |---|---|---|
  | 1. eau | `_pas_eau` | 2 Sécher |
  | 2. chaleur | conduction implicite | 1 Chauffer |
  | 3. propriétés | `_etat_couches` (Tg, T*, τ, modules, seuil, σc, εD) | 3 Ramollir, 4 La paroi, 5 Les cellules |
  | 4. mécanique | `_reponse` (couches en série, presse, Eyring) | 6 Écraser |
  | 5. mémoire | stockage, recouvrance, fixation (3 modes) | 8 Maintenir et ouvrir |
  | pas suivant | choix de dt, segment suivant, enregistrement | 7 Pas suivant |

- **Parallélisme** : un pool de `std::thread`. Une pièce reste séquentielle ; on parallélise les pièces, les colonnes
  du jacobien et les plis. Les sommes se font toujours dans le même ordre, donc les résultats sont identiques en
  série et en parallèle (test).
  Avancement par rappel, **annulation** par un drapeau atomique vérifié à chaque pas.
- **Algèbre maison** : tridiagonal, petits systèmes denses, Levenberg-Marquardt (repris du v5 et testés). Aucune
  bibliothèque téléchargée.

### 2.2 Tolérances C++ contre Python v6 (inchangées par rapport au cahier des charges)

| Niveau | Comparaison | Tolérance |
|---|---|---|
| Bloc isolé | Tg, τ, modules, seuil, cellules, conduction 1 pas, eau 1 pas, Eyring, mémoire 1 pas, profil initial | 1e-9 relatif |
| Essai complet | σ(t) des 54 pièces de la phase A, maintiens, remontée, épaisseur après sortie | max \|Δσ\| ≤ 0.1 % de σ max par pièce ; épaisseurs ≤ 1e-3 mm |
| Calibration, validation | erreurs de validation croisée, constantes | ± 0.002 en log10 ; chaque constante dans son intervalle de confiance Python |

Le Python compile avec Numba (`fastmath=False`, vérifié dans `physique/_jit.py`), mais LLVM peut encore contracter
certaines opérations ; les comparaisons portent donc sur les sorties. Si un bloc ne tient pas 1e-9, on cherche d'abord la cause
(ordre des sommes, `exp`/`log` de la bibliothèque) et on la décrit dans `ETAT_V6.md` ; la tolérance ne change pas.

---

## 3. Données

- `outils/exporter_donnees.py` lit l'Excel et les courbes **avec `densif6.donnees` lui-même** (aucune lecture
  parallèle) : conditions, corrections de `projet.json`, pesées datées du conditionnement, masses anhydres de
  l'étuve si elles existent, courbes corrigées (`t`, `F`, `d_bois`, indices de fin de charge, d'ouverture et de
  suivi), mesures après essai, statut (exclue, hors domaine).
- Sortie : `contenu6/donnees/essais.json` (conditions, pesées, mesures) et `contenu6/donnees/courbes/<code>.json`.
  Les nombres sont écrits en **17 chiffres significatifs**, ce qui permet un aller-retour exact. Les décimales sont
  écrites avec un point.
- Tests : (1) relire l'export en Python redonne **au bit près** les objets `Essai` de la référence ; (2) le chargeur
  C++ (via `liaison_python`) redonne les mêmes doubles ; (3) l'Excel et les courbes ont la même empreinte SHA-256
  avant et après l'export.
- Les pièces sont nommées par leurs conditions (« H2 17.8 % · 130 °C · 20 mm/min · maintien 5 min »), avec le code
  entre parenthèses, comme dans `Essai.etiquette()`.

---

## 4. Application Qt Quick

### 4.1 Organisation C++ / QML
- **Aucun calcul physique en QML** : tout ce qui s'affiche vient d'un modèle C++.
- `Moteur` (QObject) : possède le fil de calcul et une file de demandes. La dernière demande remplace celle en
  attente, ce qui garde les curseurs fluides. Il émet `avancement`, `resultatPret`, `annule`.
- `PieceActive` (singleton) : la pièce choisie en haut de la fenêtre. Elle est calculée **au démarrage**, dans le
  fil de calcul, avant l'ouverture du premier écran (écran d'attente avec avancement). Le dernier choix est
  mémorisé.
- Modèles (`QAbstractListModel`) : stations, constantes (nom français, valeur, unité, statut, source, effet),
  essais, options du modèle, sources, glossaire. Il y a aussi `Instantane` (l'`etat()` de la pièce active à
  l'instant du curseur) et `Recherche` (index de tout le contenu, approximatif, sans accents).
- `Contenu` : lit `contenu6/` (celui de l'application, ou celui du dossier utilisateur après une mise à jour).
- `Progression` : stations vues (QSettings), sans verrou.
- Navigation : barre latérale fine et `StackView`, avec transitions de 200 ms (opacité et léger glissement).
  `Ctrl+K` ouvre la recherche, `Alt+←` revient en arrière, `Ctrl+=` et `Ctrl+-` changent la taille du texte.

### 4.2 Thème
`Theme.qml` (singleton) contient tous les jetons de la section 5 en deux jeux (clair, sombre) et un facteur de taille
du texte (90 % à 130 %). Aucun composant n'écrit une couleur en dur. Un test vérifie que chaque couple texte/fond
du thème atteint **4.5:1** (WCAG AA) et chaque trait de courbe **3:1**.

### 4.3 Courbes (`Courbe`, item C++ du scene graph)
Il dessine des polylignes (`QSGGeometry`, lignes antialiasées), des zones, un curseur vertical, une légende et des
axes en QML. Les données viennent de modèles C++, sans passer par des tableaux JS. Il réduit les points au pixel
près (min/max par colonne de pixels), ce qui garde une courbe exacte à l'œil.
**Objectif mesuré en W4** : 54 courbes de ≈ 6 000 points (taille moyenne des fichiers de courbes ; le plus court en a 1 700) et un curseur déplacé à la souris, à 60 images/s sur la
construction d'essai Windows (avec chronométrage affiché en mode « Approfondir »).

### 4.4 Équations
`outils/equations.py` prend le LaTeX de chaque loi (écrit dans `stations.json`, copié du document
`modele_physique_v6.tex`) et en tire `equations/<id>_clair.svg` et `_sombre.svg`. Un test vérifie que chaque LaTeX
de `stations.json` existe tel quel dans le `.tex` et que chaque SVG est à jour.

### 4.5 Exports
CSV (point décimal, séparateur « ; », en-tête avec unités et version du modèle) et PDF (`QPdfWriter` : courbes
vectorielles et tableau des conditions). Rien n'est ajouté aux dépendances.

---

## 5. Direction artistique proposée : « Atelier »

Les images sont dans `documentation/maquettes_v6/`, produites par `sources/rendre.js` (ce ne sont pas des fichiers de
l'application). **Toutes les valeurs affichées sont réelles** : elles sortent du moteur Python 6.3.4 sur la pièce
D8a.2 (H2 17.8 % · 130 °C · 20 mm/min · maintien 5 min), via `sources/extraire_valeurs.py`.

| Maquette | Ce qu'elle montre |
|---|---|
| `1_accueil.png` | Le fil conducteur en une phrase (mots colorés par domaine), la chaîne des 10 stations (boucle 1→7 « à chaque pas »), la coupe de la pièce active à mi-charge (faces 130 °C, cœur 95 °C), les trois portes, la reprise du parcours. |
| `2_station_ramollir.png` | La station 3 dans l'ordre imposé : question → intuition (coupe en 40 couches colorée par T*, profil T*(z), curseur de temps, phrase de lecture) → « pour la pièce active » (reçoit / calcule / transmet, valeurs face et cœur) → lois repliées (Kwei dépliée : équation, sens, termes avec statut, sources) → « Essaie » (k de la lignine dans la plage de la littérature 6–14) → précédente / suivante. |
| `2b_station_ramollir_sombre.png` | La même station en thème sombre : les couleurs gardent leur sens. |
| `3_simulateur.png` | Les réglages à gauche (une couleur par domaine), le protocole en frise, trois chiffres clés face à la mesure (avec « hors plage » quand c'est le cas : 9.49 mm mesuré pour 8.61–9.11 prévu), σ(ε) et maintien, prévision et mesure superposées. |

Ce que la station 3 fait apparaître, et que l'application devra dire aussi bien : à mi-charge, le cœur de D8a.2
(17.9 %) est caoutchoutique (T* = +6.7 °C), la face posée sur le plateau a séché (4.0 %) et reste vitreuse
(T* = −20.4 °C), et la face du haut, restée à l'air pendant la pose, est très sèche (T* = −73.5 °C).

**Principes**
- Papier chaud et bois sombre (repris du v5) : un fond crème `#f6f3ee`, des cartes blanches aux coins de 14 px,
  une barre latérale de 76 px en bois sombre `#1f1b17`. Il y a beaucoup d'air (marges de 40 à 48 px, au plus
  2 ou 3 graphiques par écran).
- **Une question par écran**, en titre (Inter Display semi-gras, 26 à 34 px). Le texte courant est en Inter 14 px
  et les surtitres en capitales espacées de 11.5 px.
- Les trois niveaux de lecture sont un sélecteur dans la barre du haut (*Découvrir · Comprendre · Approfondir*).
  Il cache ou montre les blocs (lois, constantes, chiffres de validation) ; il ne change pas d'écran.
- La pièce active est toujours visible en haut, comme une « pastille ». Elle est marquée « calculée » quand elle
  est prête.
- Le mouvement montre un mécanisme : la coupe de la pièce s'anime avec le curseur de temps, et les transitions
  durent 150 à 250 ms.

**Couleurs à sens fixe**. Les rapports de contraste ont été vérifiés sur le fond des cartes et sur le fond de page,
en clair et en sombre. Tous sont ≥ 4.5:1.

| Sens | Clair | Sombre | | Statut | Clair | Sombre |
|---|---|---|---|---|---|---|
| Chaleur | `#c2410c` (trait `#d9541e`) | `#f28b4c` | | LIT | `#1d5fa8` | `#86b6ee` |
| Eau | `#2563c9` | `#78a9f2` | | DER | `#7a3fa0` | `#c6a1e3` |
| Bois, paroi, cellules | `#8a5a2b` | `#cf9f6b` | | CAL | `#1f7a4a` | `#6fcf97` |
| Mécanique | `#46505c` | `#a3aebb` | | PROP | `#b45309` | `#f2a65a` |
| Mesure | `#2563c9` | `#78a9f2` | | HYP | `#5b6670` | `#a9b3bb` |
| Prévision | encre `#1c1915` | `#ece6dc` | | MES | `#6d4c41` | `#cfa78f` |

Les statuts PROP (`#e67e22`, 2.9:1) et HYP (`#7f8c8d`, 3.5:1) du v5 n'atteignaient pas l'AA. Ils sont foncés ici
sans changer de teinte. Un statut est toujours une **pastille avec son sigle**, jamais une couleur seule.

**Écarts entre les maquettes et l'application** : la police à chasse fixe des images est DejaVu Sans Mono (D5 :
JetBrains Mono dans l'application). Les équations des images sont en HTML (D4 : SVG produits depuis le LaTeX).

---

## 6. Tests et portes

`python outils/tests.py` (lanceur unique, repris du v5) enchaîne : construction CMake, `ctest` (tests C++ du moteur
et de l'application), `pytest tests_croisement6`, tests du contenu, et écrit `resultats/<date>/RAPPORT_TESTS.md`.
`--rapide` saute les tests lents (54 pièces, calibration, validation croisée).

- **Sorties de référence** : `outils/references_v6.py` lance le Python v6 (Numba) une fois et range ses sorties dans
  `tests_croisement6/references/` (compressées, versionnées). La CI compare le C++ à ces fichiers sans recalculer le
  Python à chaque envoi. Un test lent recalcule le Python et vérifie que les références sont à jour.
- **Contenu** : chaque nombre et chaque page cités dans `contenu6/` doivent exister dans `modele_physique_v6.tex`,
  `MODELE_PHYSIQUE_V6.md`, `JOURNAL_V6.md` ou `materiau_v6.json`. Chaque constante citée y a la même valeur et le
  même statut. Chaque source citée existe dans `sources.json`. Une source qui manque est écrite « source à
  compléter » et le test l'accepte en la comptant.
- **Interface** (offscreen) : chaque écran s'ouvre non vide avec la pièce active ; chaque valeur affichée par une
  station est égale à `etat()` **au bit près** ; la navigation au clavier atteint chaque commande ; contrastes ≥ AA ;
  capture d'écran de chaque écran jointe au rapport.

Porte d'une étape (comme au v5) : `tests.py` complet vert en local, tests de l'étape présents et verts, CI verte sur
le commit poussé, `ETAT_V6.md` à jour. Jamais de tolérance affaiblie ni de test supprimé.

---

## 7. Étapes

### W0 — Socle
1. Nettoyage de la branche (section 1), nouveau `CLAUDE.md` v6, `CMakeLists.txt` racine.
2. Fenêtre Qt Quick vide (thème, barre latérale inerte, À propos avec licences) qui s'ouvre sous Windows, macOS et
   Linux.
3. `moteur6/` vide avec `version()`, `liaison_python/` et un premier test de croisement trivial.
4. `outils/exporter_donnees.py` et ses trois tests (section 3) ; `contenu6/config/` identique à la référence.
5. `outils/tests.py`, `integration.yml` (Linux et Windows à chaque envoi, Qt 6.8 par `install-qt-action`),
   `publication.yml` adapté (construction d'essai sur demande).

**Porte** : CI verte ; l'export redonne exactement la lecture Python ; la fenêtre s'ouvre sur les 3 systèmes
(construction d'essai, macos-14).

### W1 — Moteur : matériau, chaleur, eau
Porter ligne à ligne : `transition_vitreuse`, `mobilite` (WLF, Arrhenius, temps de fixation), `paroi` (Halpin-Tsai,
relaxation de Debye par constituant, matrice en place, hémicelluloses ancrées, seuil d'Eyring), `thermique`
(propriétés du Wood Handbook, conduction implicite, plateaux, air), `eau` (Hailwood–Horrobin figée à 100 °C,
prolongée en option ; Darcy et diffusion ; fermeture ∝ ouverture³ ; chaleur de sorption), `conditionnement` (profil
de Fick depuis les pesées datées), `parametres` (tableau du noyau, anatomie, maillage de Tchebychev).
**Tests** : croisement 1e-9 sur des grilles de (T, M, ρ, t) et sur des pas isolés d'eau et de chaleur, pour chaque
option touchée ; tests C++ unitaires (cas analytiques repris des tests du v6).
**Porte** : croisement bloc par bloc vert.

### W2 — Moteur : cellules, mécanique, mémoire, protocole
`cellules` (élastique, flambement, charnières, rappel du réseau, densification additive et Gibson-Ashby, mémoire),
`_reponse` (couches en série, presse 100 kN/mm, Newton), mémoire (stockage, collage, recouvrance, fixation en
3 modes log-normaux, mécanosorption), objet `Simulation` reprenable, protocole standard et libre (`libre.py` :
paliers, décharges, maintien à force constante), ouverture (remontée, suivi à 200 N, sortie à l'air, pied à
coulisse 10 s plus tard), `Resultat` (charge, maintien, épaisseur après sortie, ouverture).
**Tests** : les 54 pièces de la phase A dans les tolérances « essai complet » ; chaque option de `modele.json` sur
3 pièces (H0, H1, H2) ; série = parallèle ; `pas()` répété = `simuler()` au bit près ; `chronos()`.
**Livrable mesuré** : gain de vitesse C++ / Python (Numba) par pièce et sur la phase A, noté dans `ETAT_V6.md`.
**Porte** : 54 pièces dans les tolérances.

### W3 — Moteur : outils
`evaluation` (définitions du v5 : RMS log10, biais, pente du plateau, coude, maintiens, épaisseurs), `plancher`,
`intervalles` (plage ± 0.25 mm, taux dans la plage), calibration par mécanisme (charge, maintien, ouverture) et
balayage du facteur de diffusion, validation croisée (3 plis, autres phases, autres vitesses), sensibilité,
extrapolation (densité, température, humidité, pièces froides), identifiabilité (incertitudes, corrélations),
audit du bilan d'eau.
**Tests** : mêmes chiffres que le Python dans les tolérances « calibration » : validation croisée v6.3 (courbe
0.068, maintiens 0.042, épaisseur 0.41 mm), paires corrélées (−0.93, −0.89), taux dans la plage (54 % / 72 %) ;
annulation propre en cours de calcul.
**Porte** : mêmes chiffres que le Python.

### W4 — Direction artistique et charpente ⏸ REVUE
Thème clair et sombre (jetons de la section 5), composants (Carte, Statut, Curseur, Courbe, Coupe, Loi, Recherche),
navigation, pièce active calculée au démarrage, recherche Ctrl+K, taille du texte, accueil, écran *Découvrir ·
écraser une pièce* (4 réglages, mesure la plus proche, pièce animée, épaisseur en plage, phrases de lecture).
**Tests** : contrastes, clavier, écrans non vides, chronométrage des courbes (§ 4.3).
**Porte** : construction d'essai des 3 installateurs, **revue de l'utilisateur**, « EN ATTENTE DE REVUE » dans
`ETAT_V6.md`. Pendant la revue, on peut avancer W5 sur le contenu (textes, sources, glossaire), qui n'en dépend pas.

### W5 — Parcours
Les 10 stations dans l'ordre imposé (§ 5 du cahier des charges), animations pilotées par `etat()` (cœur froid,
T* qui bascule, nid d'abeilles synchronisé avec σ(ε), mémoire qui se fixe), lois avec équations, sens des termes,
sources (DOI cliquable), statut, PROP signalées comme hypothèses. Pages transversales : hypothèses, ce qui est ajusté,
limites et mesures à faire, histoire du v6, sources (filtrables), glossaire (infobulles sur chaque symbole).
Progression mémorisée.
**Porte** : chaque valeur affichée = `etat()` au bit près ; chaque texte cité existe dans la documentation.

### W6 — Tester
Simulateur (conditions libres, protocole standard ou libre, résultats en direct), Intérieur (cartes espace-temps et
profils animés de T, M, T*, modules, déformations, mémoire, densité ; pièce écrasée couche par couche), Données
(phases A, B, C, mesure et prévision, exclues et hors domaine signalées), Constantes et briques (curseurs, retour à
la calibration, jeux sauvegardés, chaque option avec le résultat du journal), Validation (plis, plancher, plages,
figures de la commande `tout`).
**Porte** : chaque fonction utile du v5 (liste établie au début de W6 depuis `ETAT.md`) atteignable.

### W7 — Outils avancés et suivi du calcul ⏸ REVUE
Écrans des outils (calibration, validation croisée, sensibilité, extrapolation, identifiabilité, intervalles,
bilan d'eau) en parallèle avec avancement et annulation ; exports CSV et PDF ; suivi pas à pas (un pas, un bloc,
ce que chaque bloc reçoit et renvoie, chronométrage, station qui s'allume dans le parcours).
**Porte** : construction d'essai, **revue de l'utilisateur**.

### W8 — Mises à jour et installateurs
Mises à jour du contenu (paquet .zip glissé dans la fenêtre, examen : version de départ → version d'arrivée et
empreintes, application dans le dossier utilisateur, non-régression, retour arrière) ; mises à jour de l'application
(vérification des versions publiées sur GitHub, téléchargement de l'installateur du système) ; paquets de mise à
jour du modèle Python de l'utilisateur (`appliquer_maj.py`, copies `.avant_maj`). L'exécutable accepte
`--non-regression` (54 pièces contre les références embarquées) et `--verifier`. Installateurs Windows (Inno
Setup), macOS (.dmg), Linux (AppImage).
**Porte** : **version 2.0.0** publiée par l'utilisateur (étiquette v2.0.0 sur github.com).

---

## 8. Risques et parades

| Risque | Parade |
|---|---|
| Le noyau Numba est une seule boucle compilée (`simuler_noyau`, dans un fichier de 421 lignes) : le découpage en blocs peut changer l'ordre des calculs | Chaque bloc découpé est comparé au noyau entier dès W2 (`pas()` = noyau, au bit près si possible, sinon tolérance « essai complet ») ; écart expliqué dans `ETAT_V6.md` |
| Qt 6.4 en local et 6.8 en CI (si D2 refusée) | Sous-ensemble 6.4 seulement ; CI sur 6.8 à chaque envoi |
| Runner macOS non attribué | `macos-14` ; travail macOS relancé seul ; pas bloquant pour W1–W3 |
| Calibration et validation longues | Parallélisme dès W3, mesure du temps notée ; tests lents hors `--rapide` |
| Textes du parcours qui « inventent » | Test de contenu (§ 6) ; « source à compléter » plutôt qu'une valeur non vérifiée |
| Licence Qt LGPL | Liaison dynamique, bibliothèques Qt remplaçables à côté de l'exécutable, textes de licence dans l'installateur et « À propos » |
