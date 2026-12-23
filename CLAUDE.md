# Règles de travail — densif-app (branche `v6`)

Application de bureau (Windows et Linux ; macOS abandonné à la demande de l'utilisateur le 16/12/2026) du modèle 1D de densification thermo-hydro-mécanique du peuplier
(TFE UCLouvain), **v6 : Qt Quick 6.8 et C++17, sans Python à l'exécution**. Moteur `moteur6/` (bibliothèque
`densif6`), interface `application6/` (QML + C++), contenu `contenu6/` (configuration, essais, parcours, références).
Modèle de référence : `reference_python_v6/` (6.6.0), qui ne sert qu'à comparer. Cahier des charges :
`documentation/DEMARRAGE_APPLICATION_V6.md`. Plan : `PLAN_V6.md`. État : `ETAT_V6.md`.
La v5 (PySide6, `reference_python/` 5.0-E14c, `PLAN.md`, `ETAT.md`) vit sur la branche `main`.

## Avant toute chose, à chaque session
1. Lire `ETAT_V6.md` (où on en est, prochaine action, blocages).
2. Installer : Qt 6.8 (Core, Gui, Qml, Quick, QuickControls2, Svg, Network, Test, QuickTest), un compilateur C++17,
   CMake ≥ 3.24, puis `pip install -r requirements-dev.txt`. Sous Linux sans écran : `QT_QPA_PLATFORM=offscreen`.
3. Vérifier que tout passe avant de toucher quoi que ce soit : `python outils/tests.py --rapide --qt <dossier Qt>`.

## Règles non négociables
- **Ne jamais modifier** `reference_python/donnees/` (l'Excel, les courbes) ni aucun fichier de données ; un
  paquet de contenu ne touche jamais `contenu6/donnees/` (l'application le refuse).
- **Ne rien recalibrer** sans demande explicite de l'utilisateur. Les constantes de référence sont celles de
  `reference_python_v6/config/`, copiées telles quelles dans `contenu6/config/`. Le C++ reproduit le modèle, il ne
  le change pas. La calibration de l'écran « Outils » ne s'applique qu'à la demande, en mémoire, jamais aux fichiers.
- `reference_python_v6/` est la référence : on n'y change rien, sauf en appliquant un paquet de mise à jour du modèle
  fourni par l'utilisateur (dernier : 6.6.0, 23/12/2026). Garder alors les chemins de `config/projet.json` vers
  `reference_python/donnees/`, puis porter les lois dans `moteur6/` et régénérer le contenu (« Repères »).
- **Aucun calcul physique dans l'interface** : le QML affiche ce que renvoie le moteur (`Simu`, `Suivi`, `Outils`).
- Textes en français, décimales avec un point, unités du projet (mm, s, N, MPa, °C, M en % de la masse anhydre).
- Ne citer que des chiffres et des pages vérifiés dans `reference_python_v6/documentation/`. Signaler ce qui sort de
  la littérature (statuts LIT, DER, CAL, PROP, HYP, MES). Ne rien inventer : si une source manque, écrire « source à
  compléter ».
- Calculs longs : avancement affiché et annulation possible. Pas de dépendance propre à un système.
- Pas de `-ffast-math` ni d'option qui change l'arithmétique du C++ (`-ffp-contract=off`, `/fp:precise`).

## Tolérances (PLAN_V6.md, section 2.2)
Non-régression contre `contenu6/references/` : max |Δσ| ≤ 0.1 % de σ max par pièce, épaisseurs ≤ 1e-3 mm
(`densif --non-regression`). Croisement C++ / Python : tolérances des tests de `tests_croisement6/`.

## Critère de fin d'une étape (« porte »)
1. `python outils/tests.py` passe EN ENTIER (tests lents compris) en local ;
2. les tests propres à l'étape (PLAN_V6.md) existent et passent ;
3. l'intégration continue est verte sur le commit poussé (`gh run list -R petruatsiii/densif-app --branch v6 --limit 3`) ;
4. `ETAT_V6.md` est à jour (fait, chiffres obtenus, prochaine action).
Ne jamais affaiblir une tolérance ou supprimer un test pour faire passer une porte. Écart inexpliqué : s'arrêter,
le décrire dans `ETAT_V6.md` (« Blocages »).

## Quand s'arrêter et demander à l'utilisateur
- Toute décision physique, toute question de données ou de calibration, tout écart inexpliqué.
- Toute action irréversible (suppression de l'historique git, publication publique, changement de visibilité du
  dépôt).

## Git
- Branche `v6`. Commits petits, messages en français. Pousser : `git -c push.negotiate=true push origin v6`.
- Les sessions ne peuvent pas pousser d'étiquette git : ne pas chercher à contourner.
- Construction d'essai des installateurs (Windows, Linux) : `gh workflow run publication.yml -R petruatsiii/densif-app --ref v6`
  (installateurs dans les « artifacts » du run).
  `packaging/macos/` est conservé mais n'est plus construit.
- Publication d'une version : par l'UTILISATEUR, sur github.com → Releases → « Draft a new release » → étiquette
  v2.N.0 créée sur `v6` → « Publish ». L'étiquette déclenche `publication.yml`, qui joint les installateurs.

## Livraisons à l'utilisateur
- Application : installateurs sur la page « Releases » du dépôt.
- Mise à jour du contenu sans réinstaller : `outils/maj/construire_maj_contenu6.py` (paquet .zip, appliqué depuis
  Réglages → « Choisir un paquet… », vérifié par empreintes et non-régression, retour arrière possible).

## Repères
- Construire : `cmake -S . -B build -DCMAKE_PREFIX_PATH=<Qt> -DDENSIF6_TESTS=ON && cmake --build build`.
- `densif --verifier`, `densif --non-regression` (sans fenêtre) ; `densif --capture ecran[=cle][@défilement]:f.png
  [--sombre] [--taille LxH]` pour une image d'un écran (ex. `section=station3@700`).
- Contenu : `outils/exporter_donnees.py` (essais), `outils/contenu.py` (parcours, équations), `outils/references_v6.py`
  (sorties de référence) ; puis changer `contenu6/version.json`.
