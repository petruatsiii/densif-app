# Application v6 — cahier des charges

Branche `v6` du dépôt `densif-app`. Rédigé le 16/12/2026 à partir des décisions de l'utilisateur. Il remplace, pour
ce chantier, `documentation/DEMARRAGE_APPLICATION.md` (application v5, version 1.0.0 publiée, qui reste sur `main`).

> Mise à jour du 23/12/2026 : le modèle de référence est passé de la 6.3.4 à la **6.7.0** (application 2.2.0). Les
> chiffres de version ci-dessous sont ceux du lancement du chantier ; l'état à jour est dans `ETAT_V6.md`.

## 1. Contexte

Le modèle v6 est le modèle physique 1D de densification thermo-hydro-mécanique du peuplier (TFE UCLouvain). Sa
référence Python est dans `reference_python_v6/`, en version **6.3.4** (`densif6/`, `main.py`, `config/`, tests).
- Description : `reference_python_v6/MODELE_PHYSIQUE_V6.md` (résumé étiqueté) et
  `reference_python_v6/documentation/Modele_physique_v6.pdf` (document complet, 10 stations, section 17 : tableau des
  sources vérifiées, statut de chaque loi).
- Chemin parcouru et décisions : `reference_python_v6/JOURNAL_V6.md`.
- Constantes, sources, statuts : `reference_python_v6/config/materiau_v6.json` ; options : `config/modele.json`.
- Données : les mêmes que le v5, lues dans `reference_python/donnees/` (chemin relatif dans
  `reference_python_v6/config/projet.json`). **Rien n'y est modifié.**

## 2. Objectif

Un logiciel complet, propre et agréable, pour que d'autres (jury, professeurs, étudiants) **apprennent au fur et à
mesure** ce qui a été fait : ce que fait chaque station, quelles lois sont publiées et lesquelles sont des
hypothèses, ce que le modèle prédit et où il s'arrête. Il permet aussi de **tester** le modèle (simulateur, constantes,
briques) et d'utiliser les **outils avancés** (calibration, validation croisée, sensibilité, extrapolation,
identifiabilité, bilan d'eau).

## 3. Décisions déjà prises (utilisateur, 16/12/2026)

| Sujet | Décision |
|---|---|
| Base | Faire évoluer `densif-app` (dépôt, CI, installateurs, logique des mises à jour), sur la branche `v6`. |
| Interface | **Qt 6 Quick (QML)**, vraie application de bureau native. Pas d'interface web, pas d'Electron ni de Tauri. |
| Langage | **Application entièrement en C++** (C++17 au moins) : aucun Python dans l'application installée. Python ne sert qu'aux outils de développement et aux tests de croisement. |
| Moteur | Le modèle v6 **porté en C++**, comme pour le v5, avec des tests de non-régression contre `reference_python_v6/`. |
| Contenu | v6 seul (la comparaison v5/v6 n'est pas demandée) + parcours d'apprentissage + outils avancés. |

L'interface PySide6 du v5 (`application/`) et le moteur C++ v5 (`moteur/`) ne sont pas repris tels quels. Ils
servent d'exemples : simulation reprenable, parallélisme, mises à jour, packaging. Ce qui n'est plus utilisé est
retiré de la branche `v6` (l'historique git le garde).

## 4. Principe d'interface : « moderne et pas étouffante »

Le défaut à éviter est celui qu'avait la v5 avant sa refonte : trop d'informations à la fois, pas de fil conducteur.

- **Une idée par écran.** Chaque écran répond à une seule question, écrite en haut en une phrase.
- **Divulgation progressive.** On voit d'abord le résumé, puis on déplie pour avoir le détail : équations, sources,
  code. Il y a trois niveaux de lecture : *Découvrir* (sans équation), *Comprendre* (équations expliquées terme par
  terme), *Approfondir* (constantes, outils, chiffres de validation).
- **De l'air.** Marges généreuses, cartes, au plus 2 à 3 graphiques par écran, des listes courtes, et aucun tableau
  de plus de 8 colonnes visible d'un coup.
- **Le mouvement au service du sens.** Transitions courtes (150 à 250 ms) entre les écrans. Les animations montrent
  un mécanisme (la chaleur qui entre, la cellule qui flambe, la pièce qui remonte), jamais une décoration.
- **Typographie.** Une police sans empattement libre, embarquée (par exemple Inter), et une police à chasse fixe pour
  le code. Taille du texte réglable, thème clair et thème sombre.
- **Couleurs à sens fixe**, partout et dans les deux thèmes : chaleur orange, eau bleu, bois brun, mécanique gris
  ardoise. Chaque statut a aussi sa couleur : LIT, DER, CAL, PROP, HYP, MES. La palette du v5
  (`application/densif_app/theme.py`) sert de point de départ.
- **Navigation simple.** Une barre latérale fine (icônes et libellés) donne les grandes parties. Une recherche
  globale (Ctrl+K) trouve une grandeur, une constante, une station ou un terme du glossaire.
- **Une pièce active**, choisie en haut de la fenêtre et partagée par tous les écrans. Elle est calculée dès
  l'ouverture : aucun écran ne s'ouvre vide.
- **Accessibilité.** Contraste suffisant (WCAG AA), navigation au clavier, infobulles du glossaire sur chaque
  symbole.

Avant d'écrire du code d'interface, la session propose une direction artistique : 3 maquettes (accueil, une
station, simulateur), sous forme d'images ou de QML statique. L'utilisateur la valide.

## 5. Parcours d'apprentissage

Le parcours est le cœur de l'application. Il suit les 10 stations du document du modèle :
0 la pièce · 1 chauffer · 2 sécher · 3 ramollir · 4 la paroi · 5 les cellules · 6 écraser · 7 pas suivant ·
8 maintenir et ouvrir · 9 comparer à la mesure.

**Accueil : le modèle en une minute.** Le fil conducteur en une phrase (« le bois chauffe de l'extérieur, se ramollit
là où il est chaud et humide, les cellules s'y écrasent, puis le maintien fige une partie de la forme »), un schéma
animé des 10 stations, et trois portes : *Découvrir*, *Suivre le parcours*, *Tester le modèle*.

**Chaque station a la même forme, du haut vers le bas.**
1. La question de la station, en une phrase.
2. **L'intuition** : une animation pilotée par le vrai moteur et réglable par un curseur. Exemples : le cœur qui
   reste froid pendant la compression ; T − Tg qui fait passer un point de vitreux à caoutchouteux ; le nid
   d'abeilles qui fléchit, flambe puis se densifie, synchronisé avec σ(ε) ; la mémoire qui se fixe pendant le
   maintien.
3. **Pour la pièce active** : ce que la station reçoit (et de quelle station), ce qu'elle calcule et ce qu'elle
   transmet, avec les vraies valeurs à l'instant choisi par un curseur de temps, et un profil dans l'épaisseur.
4. **Les lois**, repliées par défaut. Chaque équation est mise en forme, avec le sens de chaque terme, sa source
   (lien DOI cliquable) et son **statut**. Les propositions (PROP) sont signalées clairement comme hypothèses du
   modèle, avec ce qui les inspire.
5. **Essaie** : un ou deux curseurs (une constante, une condition) et l'effet immédiat sur la courbe.
6. Station précédente / suivante.

La progression est mémorisée (stations vues), sans verrou : on peut sauter où l'on veut.

**Pages transversales :**
- *Hypothèses du modèle* : les propositions (relaxation par constituant, seuil linéaire jusqu'à Tg, rappel du réseau
  caoutchouteux, travail d'activation constant, collage, forme de la fixation) et les choix simplificateurs, chacun
  avec l'essai qui le confirmerait.
- *Ce qui est ajusté* : les 8 constantes calées, plus 1 choisie par balayage ; leur stabilité entre plis ; les deux
  paires corrélées.
- *Limites et mesures à faire* : ouverture instantanée, effet de densité, bilan d'eau, raideur de la presse, DMA.
- *Histoire du v6* : les étapes du journal, les briques retenues et rejetées, et pourquoi.
- *Sources* : le tableau de la section 17 du document, filtrable par statut, avec les points encore à vérifier.
- *Glossaire* : chaque symbole, avec son sens, son unité, et les stations où il apparaît.

## 6. Écrans

| Partie | Contenu |
|---|---|
| Découvrir · écraser une pièce | Quatre réglages (humidité, température des plateaux, vitesse, compression) ; prévision face à la mesure la plus proche ; pièce animée ; épaisseur finale donnée en plage (± 0.25 mm) ; phrases de lecture. |
| Parcours | Les 10 stations (section 5) et les pages transversales. |
| Simulateur | Conditions initiales libres ; protocole standard ou libre (pose, charge, maintien, remontée, force, sortie) ; résultats en direct. |
| Intérieur de la pièce | Cartes espace-temps et profils animés de T, M, T − Tg, modules, déformations, mémoire, densité ; pièce qui s'écrase couche par couche. |
| Données | Tous les essais (phases A, B, C), mesure et prévision superposées ; pièces nommées par leurs conditions, code entre parenthèses ; pièces exclues et hors domaine signalées. |
| Constantes et briques | Chaque constante : nom français, valeur, unité, sens, statut, source, effet d'une variation ; curseurs ; retour à la calibration de référence ; jeux de constantes sauvegardés ; chaque option de `modele.json` activable, avec le résultat du journal. |
| Validation | Validation croisée (3 plis, autres phases, autres vitesses), plancher, plages d'épaisseur, figures de la commande `tout` du v6. |
| Outils avancés | Calibration (phase A, par partie de l'essai), validation croisée, sensibilité, extrapolation, identifiabilité, bilan d'eau (audit), intervalles ; export CSV (point décimal, « ; ») et PDF ; calculs longs en parallèle, avec avancement et possibilité d'annuler. |
| Suivi du calcul | Pas à pas : avancer d'un pas ou d'un bloc, voir ce que chaque bloc reçoit et renvoie ; chronométrage par bloc ; la station active s'allume dans le parcours. |

## 7. Architecture proposée (à confirmer dans le plan)

```
densif-app/ (branche v6)
  reference_python_v6/   modèle Python 6.3.4 : référence, ne pas modifier sauf paquet de mise à jour demandé
  reference_python/      v5 : seules ses données (donnees/) servent encore
  moteur6/               bibliothèque C++ densif6 (sans Qt), un dossier par bloc physique, miroir de densif6/
    tests_cpp/           tests unitaires
    liaison_python/      module pybind11 pour les SEULS tests de croisement (non embarqué)
  application6/          application Qt Quick : C++ (modèles exposés à QML) + QML (vues) + ressources
  contenu6/              textes, stations, glossaire, sources, noms des constantes (JSON), lus au démarrage,
                         mis à jour sans recompiler
  outils/                exporter_donnees.py (Excel + courbes → données JSON/CSV lues par le C++),
                         tests.py (lanceur unique), maj/ (paquets de mise à jour)
  tests_croisement6/     C++ contre Python v6 (pytest)
  packaging/             CMake + windeployqt / Inno Setup ; macdeployqt / .dmg ; linuxdeploy / AppImage
  .github/workflows/     intégration et publication (à adapter)
```

**Principes :**
- **Qt 6.8 LTS** ou plus récent (licence LGPL, liaison dynamique). Qt Quick Controls avec un style propre ; Qt Graphs
  ou un tracé QML maison pour les courbes (à choisir dans le plan, critère : fluidité avec 54 courbes et un curseur
  de temps).
- **Aucun calcul physique en QML.** Les vues lisent des modèles C++ ; le moteur tourne dans un fil à part, sans
  bloquer l'interface.
- **Données** : le C++ ne lit pas l'Excel. Un outil de développement les exporte, sans les modifier, vers un format
  simple embarqué dans l'application ; un test vérifie que l'export redonne exactement les valeurs lues par le Python.
- **Simulation reprenable** (repris du v5) : `pas()`, `sous_calcul()` par bloc, `etat()` de toutes les couches,
  `chronos()`. Le pas à pas, la station qui s'allume et les animations utilisent ces mêmes méthodes.
- **Parallélisme** : `std::thread`, résultats identiques en série et en parallèle (même ordre des sommes).
- **Toutes les options** de `config/modele.json` sont reproduites, briques rejetées comprises, pour pouvoir les
  activer et voir leur effet.
- Pas de dépendance téléchargée à la construction en dehors de Qt (algèbre et Levenberg-Marquardt maison, comme au
  v5). Pas de `-ffast-math`.

**Tolérances C++ contre Python v6** (comme au v5) :

| Niveau | Comparaison | Tolérance |
|---|---|---|
| Bloc isolé | Tg, modules, cellules, conduction un pas, eau un pas, Eyring, mémoire un pas | 1e-9 relatif |
| Essai complet | σ(t) des 54 pièces de la phase A, maintiens, remontée, épaisseur après sortie | max \|Δσ\| ≤ 0.1 % de σ max par pièce ; épaisseurs ≤ 1e-3 mm |
| Calibration et validation | erreurs de validation croisée, constantes | ± 0.002 en log10 ; chaque constante dans son intervalle de confiance Python |

Le v6 Python utilise Numba : les comparaisons se font sur les sorties, pas sur le code.

## 8. Mises à jour

Même logique que l'application v5 (J11), réécrite en C++ :
- **Contenu** (textes, constantes, calibration, données exportées) : paquet .zip déposé ou glissé dans la fenêtre,
  examiné (version de départ → version d'arrivée, empreintes), appliqué dans le dossier utilisateur, tests de
  non-régression, retour arrière possible.
- **Application** : vérification des versions publiées sur GitHub, téléchargement et lancement de l'installateur du
  système.
- **Modèle Python de l'utilisateur** (son projet `densif6`) : paquets de mise à jour avec `appliquer_maj.py`, copies
  `.avant_maj`, jamais le projet entier.

## 9. Étapes proposées (le plan les précise ; une porte par étape, comme au v5)

| Étape | Contenu | Porte |
|---|---|---|
| W0 · Socle | CMake Qt Quick vide qui s'ouvre sur les 3 systèmes, CI, export des données, lanceur de tests, nettoyage de la branche | CI verte, export = lecture Python |
| W1 · Moteur : matériau, chaleur, eau | Tg, mobilité, modules de paroi, conduction, sorption, sortie de la vapeur, conditionnement | croisement bloc par bloc |
| W2 · Moteur : cellules, mécanique, mémoire, protocole | Nid d'abeilles, Eyring, mémoire, fixation, collage, couches en série, presse, ouverture | 54 pièces dans les tolérances |
| W3 · Moteur : outils | Calibration, validation croisée, sensibilité, extrapolation, identifiabilité, intervalles, bilan d'eau | mêmes chiffres que le Python |
| W4 · Direction artistique et charpente ⏸ REVUE | Maquettes validées, thème clair/sombre, navigation, pièce active, recherche, Découvrir | revue de l'utilisateur sur une construction d'essai |
| W5 · Parcours | 10 stations, animations, lois et sources, pages transversales, glossaire | chaque valeur affichée = `etat()` au bit près ; chaque texte cité existe dans la documentation |
| W6 · Tester | Simulateur, intérieur, données, constantes et briques, validation | chaque ancienne fonction v5 utile atteignable |
| W7 · Outils avancés et suivi du calcul ⏸ REVUE | Écrans des outils, pas à pas, exports | revue de l'utilisateur |
| W8 · Mises à jour et installateurs | Section 8, installateurs signés ou non, `--non-regression` de l'exécutable | **version 2.0.0** publiée par l'utilisateur |

## 10. Règles de travail (inchangées)

- Ne jamais modifier l'Excel ni les fichiers de données ; ne rien recalibrer sans demande.
- Décimales avec un point ; textes en français ; pièces nommées par leurs conditions initiales.
- Chaque valeur et chaque loi garde sa source et son statut (LIT / DER / PROP / HYP / MES / CAL). Ne citer que des
  chiffres et des pages vérifiés ; sinon « source à compléter ».
- Ne jamais affaiblir une tolérance ni supprimer un test pour passer une porte. Écart inexpliqué : s'arrêter et le
  décrire dans l'état d'avancement.
- **Commencer par un plan détaillé** (`PLAN_V6.md` : architecture, choix des bibliothèques Qt, étapes, ce qui sera
  livré et testé à chaque étape) **et le faire valider avant d'écrire du code.** Tenir à jour `ETAT_V6.md`.
- Revues prévues : fin de W4 et fin de W7.

## 11. À trancher par l'utilisateur

- **Visibilité du dépôt.** Le dépôt est **public** sur GitHub (vérifié le 16/12/2026), alors que `CLAUDE.md` demande
  qu'il reste privé tant que la publication des données expérimentales n'est pas décidée (accord des promoteurs).
- Certificats de signature (Windows, macOS) : sans eux, un avertissement s'affiche au premier lancement.
- Runner macOS : le runner `macos-latest` (arm64) n'a jamais été attribué pendant le v5 ; essayer `macos-14` ou
  `macos-15`.
- Numéro de la première version publiée de l'application v6 (proposé : 2.0.0).
