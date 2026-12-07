# État d'avancement

**J11 — Mises à jour : porte franchie le 07/12/2026 → application 1.0.0, EN ATTENTE DE PUBLICATION (v1.0.0).**
Toutes les étapes du plan (J0 à J11, refonte R1 à R5 à la place de J9) sont faites. v0.8.0 (refonte) a été publiée
par l'utilisateur le 07/12/2026 ; aucune remarque déposée sur GitHub à ce jour.
Décisions de l'utilisateur (07/12/2026, après la revue de v0.7.0) : public large mais niveau « Découvrir » lisible
par un jury ; parcours sur la pièce choisie avec les vraies valeurs ; ancien grand schéma SUPPRIMÉ.
Dernière mise à jour : 07/12/2026.

## Prochaine action
1. L'utilisateur publie v1.0.0 : github.com → Releases → « Draft a new release » → étiquette **v1.0.0** (AVEC le
   « v ») créée sur main → « Publish ». Vérifier ensuite le run « Installateurs » de l'étiquette (`gh run list
   --workflow publication.yml`) : Windows et Linux doivent être joints ; relancer le travail macOS s'il est annulé
   (voir plus bas).
2. Remarques de l'utilisateur sur v0.8.0 / v1.0.0 : les traiter (petits commits, tests, CI ; nouvelle version
   v1.0.x à faire publier par l'utilisateur).
3. Rien d'autre n'est prévu par PLAN.md. Pistes facultatives (à proposer, pas à faire sans accord) : partager Tg
   dans le bloc « modules » (≈ 50 % du temps C++, même résultat au bit près) ; runner macOS (décision de
   l'utilisateur) ; signature des installateurs (certificats payants, à trancher).

**macOS bloqué par GitHub** : le travail macOS de `publication.yml` (runner `macos-latest`, arm64) est annulé sans
avoir démarré (« The job was not acquired by Runner of type hosted even after multiple attempts », file d'attente des
machines macOS arm64) : 3 fois pour v0.7.0 (run 47814948408), 1 fois pour l'essai de v0.8.0 (run 47832577383),
2 fois pour la publication de v0.8.0 (run 47841225250, relancé une fois le 07/12 à 15 h 39 : de nouveau non attribué),
1 fois pour l'essai de v1.0.0 (run 47860696732).
Windows et Linux sont verts. Relancer le travail macOS plus tard (`gh api -X POST
repos/petruatsiii/densif-app/actions/runs/<id>/rerun-failed-jobs`) ; changer de runner (macos-14/15, ou Intel) =
décision de l'utilisateur.
Piste de vitesse (facultative) : le bloc « modules » (`etats_couches`) prend ≈ 50 % du temps C++ ; Tg (Kwei) y est
recalculée deux fois par couche et par pas — la partager donne le même résultat au bit près.
Non porté : profil d'humidité initial E7 (option désactivée) et calibration sans viscosité → erreur claire.

## Fait
### J11 — Mises à jour (07/12/2026, porte franchie ; application 1.0.0, contenu 1.0.0)
- `mises_a_jour.py` (logique) : paquet = dossier ou .zip avec MANIFESTE.json et fichiers/ ; deux sortes :
  « modele » (paquet de `outils/maj/construire_maj.py`, chemins relatifs à reference_python/, versions densif5) et
  « contenu » (nouveau `outils/maj/construire_maj_contenu.py` : contenu/ et reference_python/config/, versions
  `contenu/version.json`). Examen sans rien modifier : version de départ = version en service, empreintes SHA-256,
  refus de reference_python/donnees/, des chemins avec « .. » ou hors ressources, des actions inconnues.
  Application : copie complète des ressources en service dans le dossier utilisateur (maj/versions/<nom>), changements
  appliqués et vérifiés, **tests de non-régression dans un processus à part** (`densif_app --non-regression RACINE
  SORTIE` : contenu JSON lisible, configuration, essais, et C++ = densif5 de la copie sur 2 pièces de la phase A,
  σ(t) et e_après à 1e-3) ; activée (maj/ACTIF.json) seulement si tout passe, sinon copie supprimée ; en service au
  redémarrage (`chemins.racine_ressources()` : DENSIF_RACINE, sinon mise à jour active, sinon installé ; le dossier
  installé n'est jamais modifié). Retour arrière (version précédente, copie supprimée) ou retour au contenu
  installé. Dossier `mises_a_jour/` du dossier utilisateur examiné au démarrage (paquet appliqué rangé dans
  `appliquees/`).
- Code compilé : « Nouvelle version de l'application… » lit la dernière version (API GitHub releases/latest), choisit
  l'installateur du système (.exe, .dmg, .AppImage), le télécharge et l'ouvre. Dépôt PRIVÉ : jeton en lecture dans
  `jeton_github.txt` (dossier utilisateur) ou DENSIF_JETON_GITHUB ; sans jeton, message clair et bouton « Ouvrir la
  page des Releases ».
- Interface (`maj_interface.py`) : menu « Mises à jour » (installer, historique et retour arrière, nouvelle version),
  aperçu (ce qui change, problèmes en orange), application dans un fil avec étapes, résultats des tests, bouton
  « Redémarrer maintenant » ; glisser-déposer d'un .zip ou d'un dossier sur la fenêtre.
- `publication.yml` : l'exécutable construit passe aussi `--non-regression installe` (vert sous Windows et Linux,
  essai run 47860696732 : C++ = référence sur 2 pièces, contenu 1.0.0).
- **Blocage corrigé** (trouvé en J11) : `test_interieur::test_page` se figeait (3 fois sur 3 par le lanceur) ;
  py-spy : le ramasse-miettes Python, déclenché dans le fil de calcul, y détruisait des objets Qt orphelins de tests
  précédents (verrou Qt pris, attente du GIL) pendant que le fil principal, qui tenait le GIL, détruisait un autre
  QObject et attendait ce verrou. Correctif : application = `pyqtgraph.util.garbage_collector.GarbageCollector`
  (ramassage seulement dans le fil de l'interface, chaque seconde) ; tests = ramassage automatique coupé et
  `gc.collect()` après chaque test (tests_application/conftest.py). 4 passages de suite verts ensuite. Les imports
  de `moteurs.py` sont aussi remontés au niveau du module (première hypothèse, sans effet sur le blocage mais plus
  propre). Les tests de l'application utilisent un dossier utilisateur temporaire (DENSIF_UTILISATEUR).
- Porte : `python outils/tests.py` complet vert (C++ 27, croisement 373 lents compris en 13 min, application 92,
  référence 130 ; ≈ 17 min) ; CI verte (run 47863787643, Ubuntu et Windows). Construction d'essai (run
  47860696732, J11 avant le correctif du ramasse-miettes) : Windows et Linux verts (--verifier et --non-regression
  de l'exécutable), macOS non attribué par GitHub.
- Tests : `tests_application/test_mises_a_jour.py` (8 : paquet de contenu reconnu ; refus ; application, contenu
  installé intact, retour arrière ; paquet du modèle qui change la physique (σ × 1.01) refusé par la non-régression,
  rien ne change ; dossier mises_a_jour/ et fenêtres ; menu de la fenêtre ; nouvelle version (dépôt privé, version
  publiée, téléchargement, simulés) ; `--non-regression installe`).

### J10 — Outils (07/12/2026, porte franchie)
- **Prédiction à l'aveugle scellée** : `densif_core.aveugle` (moteur/python) porte `resolution/aveugle.py`,
  `analyse/incertitude.bande_courbe` et `main.py aveugle / comparer` : simulations en C++ (`simuler_charge`,
  `etat_ouverture`, `ouverture_complete`, ouverture couche par couche par `simuler_charge(avec_ouverture=True)`) ;
  lectures (plan via `simulation_libre.lire_cas`, `incertitude.charger`, mesures) par la référence. Plis en parallèle
  (fils), série = parallèle au bit près. Sceau SHA-256 : mêmes empreintes que `aveugle.sceller` (+ version du moteur).
  Onglet « Prédiction à l'aveugle » de la page Outils : plan d'exemple / ouvrir / plan avec la pièce suivie,
  « Prédire et sceller… » (avancement par cas), tableau (σ fin de charge, épaisseur après sortie [95 %], densité
  faces / cœur, hors domaine en orange), courbe et bande à 95 %, « Ouvrir un dossier scellé… » (sceau vérifié,
  comparaison aux mesures par « code_essai », COMPARAISON.md, mesure superposée).
- Chiffres : plan d'exemple (2 cas), écart C++ / Python max 8.3e-14 relatif sur toutes les grandeurs prédites ;
  durée par cas Python 3.1–3.3 s, C++ 0.24–0.28 s (× 11 à 13, plis sur 2 fils).
- Tests : `tests_croisement/test_croisement_aveugle.py` (11 : 2 cas du plan dont 1 hors domaine, une pièce à
  200 mm/min, tolérance 1e-9 ; série = parallèle ; sceau identique à la référence et rompu après retouche ; CSV ;
  comparer_cas sur 3 pièces = référence à l'égalité ; comparaison d'un dossier), `test_outils.py::test_aveugle_page`.
- Porte : `python outils/tests.py` complet vert (C++ 27, croisement 373 lents compris en 12 min 31 s, application
  84, référence 130 ; 16 min) ; CI verte (run 47842374610, af24121, Ubuntu et Windows).
- Page **Outils** (`outils/`) : « Comparer deux scénarios » (A et B, quatre réglages chacun depuis la pièce suivie,
  σ(ε) superposées, tableau A / B / B − A), « Sensibilité aux constantes » (les 20 constantes CAL, ±10 %, moteur C++
  en parallèle par fils, barres triées et tableau), « Exporter » (CSV « ; » point décimal UTF-8 BOM : courbe prévue,
  courbe mesurée, couches en fin de charge ; rapport PDF deux pages, matplotlib PdfPages).
- `moteurs.constantes_calibrees`, `sensibilite` (série = parallèle au bit près), `exporter_csv`, `exporter_pdf`.
- Tests : `tests_application/test_outils.py` (5, puis 6 avec l'aveugle).
### Porte de la refonte (07/12/2026, franchie)
- `python outils/tests.py` complet vert : C++ 27, croisement 362 (lents compris, 9 min 21 s), application 78,
  référence 130 ; puis famille application 83 avec les Outils. CI verte (run 47830061295, ee7eeb8, Ubuntu et
  Windows). Construction d'essai (run 47832577383) : Windows et Linux verts, macOS non attribué par GitHub.
- Défaut corrigé avant la porte : sous Windows, retirer la légende d'un graphique du parcours laissait des objets
  Qt détruits que pyqtgraph réutilisait (échec de test_demarrage en CI) ; une seule légende, vidée.

### Refonte R1 à R5 (07/12/2026, remplace J9 ; application 0.8.0)
- **DA** (`theme.py`) : feuille de style Qt commune, police Inter embarquée (`contenu/polices`, licence OFL),
  palette à sens fixe (chaleur orange, eau bleu, bois brun, mécanique ardoise), graphiques pyqtgraph assortis
  (`theme.options_graphes`, `styler_graphe`), navigation sombre, cartes. `ui.py` (titres, cartes, boutons),
  `vue_piece.py` (pièce entre les plateaux, couches à l'échelle, couleur = grandeur du relevé).
- **R1** : `fenetre.py` refaite : en-tête avec la **pièce suivie** (`piece_active.py` : une pièce pour toutes les
  pages, relevé C++ `releve_interieur` calculé une fois dans un fil et partagé), navigation Accueil / DÉCOUVRIR /
  COMPRENDRE / APPROFONDIR (`pages.PAGES` à 5 champs, `NIVEAUX`), « À propos » dans le menu Aide, `afficher(ident)`.
  **Accueil** (`accueil/`) : le modèle en trois phrases, pièce suivie animée (température), trois portes, tableau de
  précision « État actuel (E14) » repris tel quel de MODELE_PHYSIQUE.md. Aucune page vide : Simulateur, Intérieur
  (relevé partagé), Constantes, Données s'ouvrent sur la pièce suivie et calculent dès l'ouverture.
- **R2** : **parcours du modèle** (`parcours/`, `contenu/parcours/stations.json`) : 10 stations (pièce, chauffer,
  sécher, ramollir, paroi, cellules, écraser, pas suivant, ouvrir, comparer), ligne de stations avec la boucle d'un pas
  de temps, curseur de temps (fin de la pose / de charge / du maintien), cartes « ce qu'elle reçoit (← station) /
  calcule / transmet (→ station) » avec face du bas · cœur · face du haut à l'instant choisi, profil dans l'épaisseur,
  pièce colorée, animations de la station, détails repliés (extraits, constantes, code). **Équations** (demande du
  07/12) : 17 équations, chacune mise en forme (mathtext, `equations.py`), lue en une phrase, avec un tableau des
  termes (sens, valeur C++ ou constante, provenance) et sa ligne source de MODELE_PHYSIQUE.md montrée telle quelle.
  Relevé : nouvelle grandeur `Es_MPa` (raideur de la paroi, C++ `module_paroi` pour T et M de l'instant) ; libellés
  corrigés : `E_MPa` = module élastique de la couche E* (E14, cellules intactes), `E_r_MPa` = E*(Es) des parois
  effondrées (vérifié dans `moteur/src/mecanique/etats_couches.cpp`). Grand schéma J7 supprimé (code, graphe.json,
  test_schema.py) à la demande de l'utilisateur.
- **R3** : **Écraser une pièce** (`decouvrir/`) : 4 curseurs (humidité, plateaux, vitesse en échelle log, écrasement)
  avec le domaine des essais (orange hors domaine), même calcul que le simulateur (`simuler_cycles`, protocole
  standard), 3 chiffres (contrainte fin de charge, épaisseur sous presse, après sortie ; mesures si réglages de
  l'essai), σ(ε) prévue / mesurée, pièce animée, phrases de lecture.
- **R4** : **Histoire du modèle** (`explications/`) : étapes E0 → E14 du JOURNAL_V5.md, « Où en est le modèle »,
  « Domaine de validité », « Ce que les données ont montré », tout repris tel quel ; **Glossaire** (26 termes,
  `contenu/explications/glossaire.json`), infobulles sur les termes des textes du parcours.
- **R5** : `contenu/constantes/noms.json` : nom français des 89 constantes, affiché d'abord (clé de code en dernière
  colonne et sous le titre de la fiche), recherche aussi sur le nom.
- Tests : `tests_application/test_refonte.py` (contenu du parcours et liens dans les deux sens, équations : source
  existante, rendu, termes valides ; textes sans chiffre non vérifié ; valeurs du parcours = relevé C++ recalculé au
  bit près à 4 instants, ouverture = `ouverture_complete`, comparaison = `prediction`, constantes = configuration ;
  pièce suivie ; aucune page vide ; Découvrir = simulateur ; histoire reprise telle quelle ; glossaire ; précision ;
  noms des constantes ; thème), `test_demarrage` et `test_animations` adaptés (animations ouvertes depuis les stations).

### J8 — animations (07/12/2026, porte franchie)
- Page **Animations** (`application/densif_app/animations/`) : 8 animations du cahier des charges (point 11), chacune
  avec `titre`, `bloc` et `arreter()`, liste `ANIMATIONS` ; curseurs, bouton « Animer » ou « Lire l'essai » (curseur de
  temps sur une grille régulière de 400 instants), calcul relancé 300 ms après le dernier réglage.
  - `piece.py` (vraie simulation C++ de la pièce, `moteurs.releve_interieur` avec configuration modifiable ;
    pièce de base = première pièce utilisable, conditions remplacées par les curseurs via `essai_libre`) :
    **thermique** (durée de la pose 0–60 s via `moteurs.config_protocole(mise_en_place_s=…)`, plateaux, T initiale,
    M0 : profil T(z), faces et cœur T(t), pièce colorée avec plateau supérieur absent pendant la pose),
    **séchage** (profil M(z) et porosité ouverte, M(t) face / quart / cœur, bande noire = pores fermés),
    **couches en série** (σ_c(z) de chaque couche contre σ, ε(z) et ε_D, pièce écrasée colorée par ε),
    **viscosité et mécanosorption** (σ(t) référence / mécanosorption coupée par `config_modifiee`, ε_p(z),
    deux amortisseurs : tige = ε_p moyenne, flèche = σ).
  - `materiau.py` (une couche) : **transition vitreuse** (J8 (1)), **modules de paroi** (Es, E, E_r, σ_c et ε_y en
    fonction de T, Tg, curseurs M et ρ0), **cellules** (squelette σ(ε) de la couche, repères ε_y, ε_1, ε_D, nid
    d'abeilles dessiné dont les rangées fléchissent, flambent une à une puis se touchent ; le dessin n'est qu'une
    illustration réglée sur les repères du moteur).
  - `ouverture.py` : **ouverture** (`etat_ouverture` + `ouverture_complete` : Δ(t) du suivi, parts instantanée et
    différée pour 8 durées de maintien 0–20 min, pièce dont les parois s'écartent).
- C++ (nouveau, croisé au Python) : `Simulation.etat()["pores_ouverts"]` = facteur de porosité du bloc séchage
  (`test_sous_calculs.py::test_etat_pores_ouverts`, 1e-12) ; `densif_core.reperes_squelette(et)` = ε_y, ε_1, ε_D
  du squelette (`test_croisement_mecanique.py::test_reperes_squelette`, 4 variantes). `releve_interieur` relève
  aussi Tg, σ_c, ε_D et la porosité ouverte (nouvelle grandeur de la page Intérieur).
- Schéma : clé « animation » sur 23 blocs (vue d'ensemble et sous-blocs) ; bouton « Voir l'animation » de la fiche.
- `--verifier` ouvre aussi chaque animation (calcul C++ compris) : 11 pages, 8 animations.
- Tests : `tests_application/test_animations.py` (11 tests : valeurs dessinées = appel C++ direct au bit près,
  configuration de référence intacte, ouverture depuis le schéma pour chaque animation, lecture).
- Porte : `python outils/tests.py` complet vert (C++ 27, croisement 362, application 71, référence 130 dont lents ;
  ≈ 15 min) ; CI verte (run 47757281863).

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
| J8 : calcul d'une animation sur pièce (relevé de etat() après chaque pas, 60 couches) | 0.04 s (charge seule, 718 pas) à 0.08 s (maintien 20 min, 1361 pas) ; ouverture (9 états à l'ouverture) 0.6 s |

## Blocages
Aucun.

## En attente de l'utilisateur
- Publication publique des données (dépôt privé d'ici là).
