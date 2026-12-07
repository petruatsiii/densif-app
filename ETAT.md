# État d'avancement

Session en cours : 07/12/2026 06:16 (Europe/Brussels)

**EN ATTENTE DE REVUE (fin de J7)** : l'utilisateur publie v0.7.0 (github.com → Releases → « Draft a new release »
→ étiquette v0.7.0 créée sur main → « Publish ») et revoit le grand schéma (et l'ergonomie de v0.5.0 s'il ne l'a
pas encore fait : v0.5.0 n'a pas été publiée, v0.7.0 la contient). Construction d'essai des installateurs : voir J7.
Pendant la revue : J8 (animations, n'en dépend pas).
**Étape en cours : J8 — animations** (voir PLAN.md). J0 à J7 terminées (portes franchies).
Dernière mise à jour : 07/12/2026.

## Prochaine action
Si des remarques de l'utilisateur (v0.5.0 / v0.7.0) arrivent (ETAT, issue ou message), les traiter d'abord. Sinon,
J8 : les 8 animations (cahier des charges point 11, `documentation/DEMARRAGE_APPLICATION.md`), réglables par curseurs,
calculées par le C++, accessibles depuis le bloc du grand schéma (ajouter un bouton « Animation » dans la fiche du
bloc, clé « animation » dans `contenu/schema/graphe.json`). Fonctions C++ déjà exposées utiles : `kwei`, `Tg`,
`T_reduite`, `module_paroi_en_place`, `module_elastique`, `contrainte_effondrement`, `squelette`, `Plaque` +
`pas_implicite`, `secher`, `facteur_porosite`, `pas_viscosite`, `etats_couches`, `Simulation`. Commencer par
transition vitreuse (Tg(M) de Kwei, point (T, M) vitreux → caoutchoutique) et thermique (Plaque, 35 s de pose).
Ne rien écrire de physique dans l'interface : chaque valeur affichée vient d'une fonction du moteur C++.
Déjà fait (J8 (1)) : page Animations (`application/densif_app/animations/`, liste `ANIMATIONS`, chaque classe a
`titre`, `bloc` et `arreter()`), animation « transition vitreuse » (Tg(M) de la paroi + Es(T), curseurs T et M,
« Animer » 20 → 170 °C), bouton « Voir l'animation » de la fiche du schéma (clé « animation » de graphe.json :
blocs tg et paroi). Nouveau lien C++ `Tg_paroi(M, p)` (même expression que `Simulation.etat()`), croisé au Python
(`test_croisement_materiau.py::test_tg_paroi`, 1e-12). Suite : thermique, séchage, cellules, couches en série,
viscosité et mécanosorption, ouverture ; puis porte J8 (tests complets, CI).
Piste de vitesse (facultative) : le bloc « modules » (`etats_couches`) prend ≈ 50 % du temps C++ ; Tg (Kwei) y est
recalculée deux fois par couche et par pas — la partager donne le même résultat au bit près.
Non porté : profil d'humidité initial E7 (option désactivée) et calibration sans viscosité → erreur claire.

## Fait
### J8 — animations (en cours, 07/12/2026)
- Voir « Prochaine action » : page Animations et animation de la transition vitreuse faites ; tests
  `tests_application/test_animations.py` (valeurs = C++ au bit près, ouverture depuis le schéma).

### J7 — grand schéma interactif (07/12/2026, porte franchie, EN ATTENTE DE REVUE)
- `contenu/schema/graphe.json` : 8 blocs de vue d'ensemble (entrées, boucle d'un pas : modules → mécanique →
  thermique → séchage, ouverture, sorties) et 18 sous-blocs (Tg, paroi, module élastique E14, solide cellulaire,
  seuil σ_c, densification ; couches en série, loi additive, Eyring, mécanosorption ; conduction, capacité et
  conductivité, conditions aux limites ; équilibre, limite thermique, échappement ; recouvrance, parts instantanée
  et différée), 13 flèches (8 « ordre des calculs », 5 rétroactions : densité → conduction, fermeture des pores →
  séchage, séchage → Tg → raideur, |dM| → mécanosorption, T → T*), chacune avec sa grandeur. Constantes par bloc
  (chemins de materiau_peuplier.json), bloc C++ (`Simulation.prochain_bloc`), clés de `Simulation.etat()`.
- Fiches : ce que calcule le bloc, entrées, sorties, code de la référence, sous-blocs, flèches, et « équations et
  explication » = extraits repris TELS QUELS de `MODELE_PHYSIQUE.md` (`moteurs.extrait` : section, ligne de début,
  ligne de fin ; un test vérifie qu'ils existent). Constantes du bloc (valeur, unité, statut coloré), bouton
  « Modifier dans la page Constantes » (navigation), « Effet de ±10 % » (C++, petit graphique σ(ε) −10 % / réf. / +10 %).
- Page **Grand schéma** (`application/densif_app/schema/`) : QGraphicsView, molette = zoom, glisser = déplacer,
  double-clic = zoom sur un bloc, sous-blocs visibles au-delà d'un zoom (ou forcés), recherche sans accents qui
  surligne, légende (flèches, bloc actif, statuts), export PNG (échelle ×3). Calcul C++ bloc par bloc (lancer,
  pause, bloc suivant) : le bloc calculé s'allume ; à la pause, la fiche montre les valeurs du bloc (faces, cœur,
  min, max). La page « Suivi du calcul » allume aussi le schéma (signal `bloc_actif`).
- Tests : `tests_application/test_schema.py` (graphe cohérent avec la configuration, la documentation et le C++ ;
  fiche ; recherche ; niveaux de détail ; export ; 400 sous-calculs = calcul direct au bit près). Application 0.7.0.
- Porte : tests complets verts (application 60), CI verte ; construction d'essai des 3 installateurs
  verte (Linux, Windows, macOS ; run 47740047323 de `publication.yml`, version 0.7.0).
### J6 — constantes, briques, validation (07/12/2026, porte franchie)
- **Briques** (onglet de la page Constantes) : `moteurs.briques()` lit la liste dans la configuration de référence :
  11 choix de `config/modele.json` (options = `_choix_*` du fichier ; `thermique` grisé : sert au seul diagnostic E0),
  `gonflement_paroi` oui / non / « initiale » (E4h, rejetée, JOURNAL_V5.md), 4 options texte du matériau
  (transition de la paroi, module des parois effondrées, module de la mécanosorption, forme de la recouvrance), et
  15 briques coupées par une constante nulle (note « 0 = … » de materiau_peuplier.json + mécanosorption et seuil non
  local) : celles actives dans la référence se coupent (→ 0), les autres renvoient à l'onglet Constantes.
  `config_modifiee(valeurs, choix)` (copie ; la référence n'est jamais modifiée), effet C++ en direct, message du
  moteur s'il refuse, « aucun effet sur cette pièce » si rien ne change ; jeux sauvés avec constantes ET briques.
  Croisement : chaque option (23 variantes) C++ = Python sur une pièce (écart σ ≤ 3.2e-14 relatif ; épaisseur après
  ≤ 1e-3 mm), `tests_application/test_briques.py`.
- **Fiches** `contenu/constantes/<chemin>.md` (11 constantes calibrées ou clés : Es_v, κ, α, n_ρ, Tg sèche, k de
  Kwei, s, s_r, s_rE, ℓ, C) : sens physique = extraits de `MODELE_PHYSIQUE.md` avec le § cité ; un test vérifie
  que chaque ligne citée y figure mot pour mot. Sans fiche : « source à compléter ». **Effet de ±10 % mesuré** par le
  C++ (`moteurs.effet_variation` : σ fin de charge, épaisseur après sortie, sensibilité d ln σ / d ln x).
- **Validation** : onglets Forme (10 critères de `densif5.analyse.forme`, RMS, plancher sur les mesures seules,
  rapport, biais), Courbes (+ début de courbe ε ≤ 0.12), Maintiens (r(t) mesuré / prévu par pièce, échelle log) ;
  dernier résultat gardé dans le dossier utilisateur (`validation/derniere_validation.pickle`, relu à l'ouverture si
  même modèle C++ et même configuration, empreinte SHA-256) ; avertissement hors domaine
  (`moteurs.hors_domaine`, DOMAINE de `resolution/simulation_libre.py`) dans Validation et Simulateur.
- Porte : `python outils/tests.py` complet vert (C++ 27, croisement 355, application 55, référence 130 dont lents ;
  ≈ 15 min) ; CI verte.
- Page **Constantes** : les 89 entrées de `materiau_peuplier.json` (référence jamais modifiée) : recherche, filtre
  par statut (LIT, DER, CAL, PROP, HYP, MES), fiche (valeur, unité, statut, source — « source à compléter » si
  absente —, vérification, plage de la littérature, calibration, note), curseur (plage de la littérature, échelle
  log si > ×20, sinon ±50 %) et champ numérique, effet en direct sur une pièce (C++ dans un fil, après 250 ms
  sans changement : σ(ε) référence / modifiée, σ fin de charge, e_après), retour à la référence (une ou toutes),
  jeux sauvés dans le dossier utilisateur (`jeux_constantes/*.json`). Exemple : κ +30 % → σ fin de charge de D8a.1
  4.53 → 5.63 MPa. Défaut corrigé avant livraison : après un filtrage, la fiche restait sur l'ancienne constante.
- Page **Validation** : validation croisée C++ lancée dans un fil (`moteurs.valider`, arrêt possible entre deux
  plis), journal d'avancement, erreurs de prédiction par pli, synthèse (intervalles à 95 %, plancher e_après),
  constantes par pli avec intervalles à 95 % et rapport max/min, courbe mesurée / prévue de chaque pièce test.
- `--verifier` (exécutable installé) : lit aussi les essais, calcule une pièce en C++, importe
  `densif_core.validation` et ouvre chaque page (sans écran). Application en version 0.5.0.
- Tests : `test_constantes.py`, `test_validation.py` (un pli, 2 évaluations : 13 s).

### J5 — simulateur, intérieur, données (07/12/2026, porte franchie)
- Page **Intérieur de la pièce** : relevé de `Simulation.etat()` après chaque pas (`moteurs.releve_interieur`, dans
  un fil, interruptible), cartes espace-temps (grille de temps régulière, palette viridis), profil dans l'épaisseur
  et schéma de la pièce (couches à l'échelle de leur épaisseur, même palette) à l'instant du curseur, lecture
  animée ; grandeurs : T, M, T − Tg, E, E_r, ε, ε_p, ρ0 h0/h, h. Test : relevé = calcul d'un coup au bit près.
- `moteurs.py` : `configuration()`, `essais()`, `libelle_essai()` (conditions, code entre parenthèses),
  `essai_libre(base, **conditions)` (copie d'une pièce réelle, conditions de `CONDITIONS` modifiables, sans courbe ni
  mesure), `mesures(e)` (lecture des courbes : charge σ(ε), relaxation r(t), e_après), `prediction(e)` (C++ :
  charge, maintien, épaisseur après sortie), `protocole_standard`, `simuler_protocole` (C++ `simuler_cycles`).
- Page **Données** : phases A, B, C (filtre), mesure (bleu) et prévision C++ (noir, tirets) superposées pour la
  charge et le maintien, épaisseur après sortie prévue / mesurée.
- Page **Simulateur** : pièce de départ, 10 conditions modifiables (un champ non modifié garde la valeur exacte de
  la pièce), protocole standard (suit les conditions) ou libre (table de segments), calcul C++ dans un QThread,
  σ(t), épaisseur(t), σ(ε) avec la mesure si la pièce est inchangée ; protocole refusé → message du moteur.
  Exemple C7a.2 : épaisseur après sortie prévue 9.07 mm, mesurée 9.10 mm.
- Tests : `test_essai_libre.py` (copie = même calcul C++ au bit près), `test_donnees.py`, `test_simulateur.py`
  (standard = `simuler_cycles` direct au bit près, conditions modifiées, protocole refusé puis accepté).

### J4 — suivi du calcul (07/12/2026, porte franchie)
- C++ : `Simulation.sous_calcul()` calcule un seul bloc du pas en cours (modules, mecanique, thermique, sechage ;
  `prochain_bloc`, `pas_en_cours`) ; `pas()` = suite de sous-calculs, même code, résultats identiques au bit près
  (`test_sous_calculs.py` : 3 pièces avec maintien, nombres de pas et d'itérations de Newton égaux). `etat()` donne
  en plus Tg de la paroi (Kwei en place) par couche, E, E_r, σc, εD du dernier bloc modules, dt.
- Application : page « Suivi du calcul » (`application/densif_app/suivi/`) : calcul dans un QThread par tranches de
  50 ms (pause entre deux tranches), lancer / pause / pas suivant / sous-calcul suivant, temps par bloc (bloc
  suivant surligné), pas, itérations de Newton, durée C++, comparaison avec le moteur Python (bouton, fil séparé),
  ce que le bloc calculé reçoit et renvoie et les grandeurs qu'il a modifiées, inspecteur couche par couche
  (T, M, Tg, T − Tg, E, E_r, σc, ε, ε_p, h), σ(t) en direct. Lecture des essais et de la configuration par
  `moteurs.essais()` / `moteurs.configuration()`.
- Tests : `tests_application/test_suivi.py` (pas à pas + sous-calculs + continu = calcul d'un coup au bit près ;
  minuteur du fil principal jamais bloqué plus de 0.5 s pendant un calcul ; pause et reprise ; page pilotée sans
  écran).

### J3 — calibration et validation croisée (06-07/12/2026, porte franchie)
- Partie 6 : `densif_core` est un paquet : extension `densif_core._noyau` + `densif_core/validation.py`
  (`valider`, `evaluer_pli`) : plis par réplicat (`decoupage.plis_replicats`), calibration LM C++, courbes test
  (`evaluer`, critères de forme), maintiens test (`relaxations`), ouverture (constantes E9 ajustées sur les courbes
  MESURÉES par `ouverture.calibrer_complete` de la référence, λ et M_c en C++, `etats_ouverture` +
  `ouverture_complete`), essais complets (`simuler_cycles`), incertitudes de prédiction (sans rien écrire). La
  lecture des mesures reprend les fonctions de densif5 (aucune simulation Python). PyInstaller : `_noyau` et
  `validation` déclarés ; construction d'essai des 3 installateurs verte.
- Partie 7 : `test_croisement_validation.py` : un pli à paramètres fixés contre courbes.evaluer, maintien.evaluer,
  ouverture.calibrer et ouverture.evaluer (écarts ≈ 1e-15) ; validation croisée complète (test lent,
  `DENSIF_TESTS_LENTS=1`, posé par `python outils/tests.py` sans `--rapide`) contre
  `validation_croisee_courbes_E14.json` et JOURNAL_V5.md (E14) : voir les chiffres.
- Partie 1 : `moteur/.../calibration/residus` : application d'un paramètre de calibration par son nom (35 noms de
  `courbes.CHEMINS`, même effet que `_cfg_params` + relecture), résidus d'une pièce (`ecarts_piece` : charge en
  log10 σ et maintiens en log10 r(t), calibration conjointe), résidus de toutes les pièces sur `std::thread`
  (série = parallèle au bit près). Python : `densif_core.Calibration(config, pieces)` (`.residus(noms, x)`,
  `.ecarts_piece(i, params)`), les mesures restant préparées en Python.
- Croisement : `test_croisement_calibration.py` (37 tests : 54 pièces, chaque paramètre par nom, série = parallèle).
- Partie 2 : `moteur/.../numerique/levenberg_marquardt` (bornes avec ensemble actif, échelle par les colonnes du
  jacobien comme `x_scale="jac"`, amortissement de Nielsen, critères ftol/xtol/gtol de MINPACK, jacobien évalué
  par lots en parallèle) ; `calibration::calibrer` (bornes = `plage_litterature` en log, paramètres « MES » ou
  `fige` exclus, covariance s²(JᵀJ)⁻¹, `sur_borne`, comme `courbes.calibrer`) ; instants préparés en C++
  (= `courbes.preparer`). Python : `Calibration.calibrer(noms, journal, n_fils, max_evaluations, x0)`.
  Problème complet (54 pièces, 11 paramètres, départ décalé de 15 %) : mêmes constantes que
  `scipy.least_squares` sur les mêmes résidus (≤ 8e-5 en ln, 0.00 σ), RMS 0.05848 dans les deux cas, et ce sont
  les constantes de la calibration E14 de la référence (Es_v 9255.44 contre 9255.49 MPa dans la configuration).
  Première version (pas projeté sans ensemble actif) : non convergée en 1200 évaluations à cause de Tg_sec_C sur
  sa borne ; corrigé. Tests : 3 tests C++ (`test_levenberg_marquardt.cpp`), 1 croisement court contre scipy.
- Partie 3 : `courbes.evaluer` en C++ parallèle (`Calibration.evaluer(params, eps)`), croisé à 1e-9.
- Parties 4 et 5 : `Calibration.relaxations(params)` (r(t) prévu sur la grille des maintiens = `maintien.evaluer`),
  `Calibration.etats_ouverture(params, config)` (= `etat_ouverture_complet`), `Calibration.calibrer_ouverture(params,
  config, e_apres, constantes)` (= `ouverture.calibrer` : λ en forme fermée, M_c balayé de 0 à 30 % si forme
  M_plus_Mc, constantes du pli remplaçables). Croisés à 1e-9 (formes M_plus_Mc et aucune). Correction : la liaison
  Python lisait des objets Python après avoir relâché le GIL (plantage) — corrigé partout.


### J2 — mécanique et intégrateur (06/12/2026, porte franchie)
- Mécanique C++ (`moteur/.../mecanique/`) : `etats_couches` (ψ, ψ_r, s_E/s_rE et module relaxé E_r, χ du contact,
  seuil non local, gonflement de la paroi dont « initiale », χ_D), densification, couches en série (dispersion de
  densité, loi additive, dichotomie sur la course), viscosité (squelette, limite avec β et pic, module de décharge,
  contact, fixation, pas implicite à une branche, à deux branches, pas à force imposée).
- Intégrateur C++ (`resolution/protocole`, `resolution/integrateur`) : charge + maintien, objet `Simulation`
  reprenable (`pas()`, `simuler()`, `etat()`, `chronos()` par bloc : modules, mécanique, thermique, séchage ;
  pas et itérations de Newton). Exposé : `densif_core.Simulation`, `densif_core.simuler_charge`, `densif_core.phases`.
- Croisement : `test_croisement_mecanique.py` (45 tests, pas isolés jusqu'à 48 % de déformation, chaque option),
  `test_croisement_pieces.py` (54 pièces de la phase A, 6 variantes de l'intégrateur, pas à pas = calcul d'un coup).
- Ouverture C++ (`resolution/ouverture`) : état à l'ouverture (`densif_core.etat_ouverture`), courbes prévues en forme
  fermée (`ouverture_complete` : remontée, suivi, épaisseur après), recouvrance couche par couche E11
  (`simuler_charge(..., avec_ouverture=True)`), ouverture simulée du modèle à deux branches (E5, `Simulation.ouvrir`).
- Protocoles libres C++ (`resolution/cycles`) : `densif_core.simuler_cycles`, `densif_core.protocole_standard`
  (charge, maintien, décharge partielle, fluage à force constante, recharge et recharge partielle, sortie directe).
- Croisement : `test_croisement_ouverture.py` (54 pièces + formes d'humidité + deux branches, 67 tests),
  `test_croisement_cycles.py` (19 tests), `test_physique_cpp.py` (15 propriétés physiques des tests de la référence
  — cycles, ouverture, recouvrance, dimensions, mécanosorption — vérifiées sur le C++ seul ; les tests de la
  référence ne sont pas modifiés). Total croisement : 301 tests. Porte : tests complets verts en local, CI verte.

### J1 — matériau, thermique, séchage (06/12/2026)
- C++ : `materiau/` (Tg Kwei / Gordon-Taylor v4 / partage de l'eau ; paroi en place avec plancher et pente de
  transition, paroi « constituants » Reuss/Voigt + Halpin-Tsai ; propriétés thermiques ; module E* et contrainte
  d'effondrement, 4 mécanismes, exposant de densité), `thermique/` (Plaque, pas implicite, conditions aux limites,
  conductivité de la vapeur, série de Fourier), `hydrique/sechage` (isotherme, équilibre à p_atm, porosité,
  activité de l'eau, pression des pores, séchage limité par la chaleur).
- Paramètres typés construits depuis la configuration de la référence, surcharges de calibration comprises
  (`moteur/bindings/configuration.cpp`, seul endroit où apparaissent les clés JSON).
- `-ffp-contract=off` (pas de FMA, actif par défaut sur Apple Silicon) : même arithmétique que numpy partout.
- Tests C++ : 24 OK (cas analytiques et bilans de la référence). Croisement : 87 tests (grilles T × M × ρ, chaque
  choix de loi de modele.json, surcharges de calibration, pas isolés, suites de pas) à 1e-9 relatif.
- Non porté (diagnostic E0, pas utilisé par l'intégrateur) : `T_a_la_fraction`, `thermique/simulation.py`.

### J0 — socle (06/12/2026)
- Référence Python 5.0-E14c copiée dans `reference_python/` (120 tests rapides OK, 10 lents).
- Moteur C++ : solveur tridiagonal (Thomas), version ; module `densif_core` (pybind11, scikit-build-core).
  Tests C++ : 4 OK. Croisement : tridiagonal contre `scipy.linalg.solve_banded` (système de conduction de la
  référence) écart ≤ 1e-12 relatif (mesuré 2.2e-16) ; gain × 8 à 10 sur ce bloc seul (41 couches).
- Application PySide6 : navigation (pages à venir avec leur étape), À propos (versions des moteurs, mesure du gain),
  option `--verifier` (contrôle sans fenêtre). 3 tests d'application OK.
- `outils/tests.py` : lanceur unique (familles cpp, croisement, application, reference) → RAPPORT_TESTS.md.
- PyInstaller : exécutable Linux construit et vérifié (385 Mo décompressé ; référence Python et données embarquées).
- CI : `integration.yml` (Linux + Windows à chaque envoi) verte ; `publication.yml` : les 3 installateurs construits
  et l'exécutable contrôlé (`--verifier`) sur Windows, macOS (macos-latest, Apple Silicon) et Linux (ubuntu-22.04).
  Tailles : Windows 81 Mo, Linux 143 Mo. Publication d'une version : par l'utilisateur (CLAUDE.md, Git).
- Porte J0 franchie : `python outils/tests.py` complet (130 tests de la référence dont les lents, croisement,
  application, C++) vert en local ; CI verte.
- Paquet pour le projet Python de l'utilisateur : `maj_densif_5.0-E14b_vers_5.0-E14c` (figure 15 des maintiens
  en validation croisée produite par `valider` ; `appliquer_maj.py` trouve seul le projet, `--annuler`). Testé :
  paquet dans le projet, à côté du projet, déjà appliqué, annulation (retour identique à l'original).
- Note : GoogleTest non utilisé (téléchargement bloqué dans l'environnement de construction) → outil de test maison
  `moteur/tests_cpp/verif.hpp`.

## Chiffres mesurés
| quoi | valeur |
|---|---|
| tridiagonal 41 couches, C++ / scipy | × 8 à 10, écart 2.2e-16 |
| J1 : écart max lois (Tg, Es, c, a_w), C++ / Python | 2.2e-16 relatif |
| J1 : 3000 pas conduction + séchage (41 couches), écart T / M | 1.0e-13 / 1.0e-14 relatif |
| J1 : 3000 pas conduction + séchage, gain C++ / Python | × 20.7 (0.017 s contre 0.352 s) |
| J2 : pas à deux branches (21 couches), gain C++ / Python | × 22 (0.0096 ms contre 0.208 ms) |
| J2 : 54 pièces phase A, charge + maintien, écart max \|Δσ\| / σ max | 6.7e-14 (tolérance 1e-3) |
| J2 : 54 pièces phase A, charge + maintien, durée | Python 16.3 s, C++ 1.64 s : × 9.9 |
| J2 : répartition du temps C++ (phase A) | modules 0.97 s, mécanique 0.48 s, séchage 0.09 s, thermique 0.07 s ; 48 225 pas, 102 605 itérations de Newton |
| J2 : épaisseur après sortie, 54 pièces (état à l'ouverture + courbes) | écart max 1.3e-13 mm ; Python 17.5 s, C++ 1.70 s : × 10.3 |
| J2 : protocole standard complet (cycles), 18 pièces | écart max 8.2e-14 mm ; Python 4.13 s, C++ 0.40 s : × 10.3 |
| J3 : une évaluation de calibration (54 pièces, 2052 résidus), écart | 7.7e-14 (log10) |
| J3 : une évaluation de calibration, durée | Python 18.2 s (en série), C++ 1.78 s en série (× 10.2), 1.03 s sur 2 cœurs (× 17.7) |
| J3 : calibration complète (54 pièces, 11 paramètres, départ à +15 %), LM C++ | 13 itérations, 172 évaluations, 138 s (2 cœurs) |
| J3 : même problème, scipy.least_squares sur les résidus C++ | 19 évaluations de f (+ jacobiens), 146 s |
| J3 : validation croisée, RMS log10 des plis réplicat 1 / 2 / 3, C++ (Python E14) | 0.0652 / 0.0690 / 0.0635 (0.0652 / 0.0689 / 0.0636), écarts ≤ 2e-5 |
| J3 : validation croisée, constantes des 3 plis (33 valeurs) | écart max 0.32 % (n_rho), toutes à ≤ 1.5 % de leur demi-intervalle à 95 % |
| J3 : validation croisée, courbe (moyenne) / maintiens / e_après | 0.05792 / 0.0239 / 0.401 mm (Python : 0.05792 / 0.0240 / 0.401 mm) |
| J3 : validation croisée complète en C++ (4 plis dont « autres phases », 2 cœurs) | 503 s (3 plis réplicat : 372 s) ; Python : « ≈ 1 h » (main.py, non remesuré) |
| J3 : un pli réduit (11 pièces cal., 8 test, sans calibration), C++ / Python | 1.3 s contre 11.2 s : × 8.3 |
| durée des tests complets (local, 2 cœurs, validation croisée complète comprise) | ≈ 15 min |

## Blocages
Aucun.

## En attente de l'utilisateur
- Publication publique des données (dépôt privé d'ici là).
