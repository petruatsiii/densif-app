# Règles de travail — densif-app

> **Branche `v6` : chantier de l'application v6 (Qt Quick, entièrement en C++).** Sur cette branche, lire d'abord
> `documentation/DEMARRAGE_APPLICATION_V6.md` (cahier des charges, décisions du 16/12/2026), puis `ETAT_V6.md`.
> Référence du modèle : `reference_python_v6/` (6.3.4). Les règles ci-dessous restent valables ; celles qui citent
> l'interface PySide6, `reference_python/` comme référence du calcul ou `PLAN.md` / `ETAT.md` concernent la v5
> (branche `main`). Première action : écrire `PLAN_V6.md` et le faire valider, sans code.

Application de bureau (Windows, macOS, Linux) du modèle 1D de densification thermo-hydro-mécanique du peuplier
(TFE UCLouvain). Interface PySide6, moteur de calcul C++ (module `densif_core`), moteur Python de référence
`reference_python/` (version 5.0-E14c, ne sert qu'à comparer). Plan : `PLAN.md`. État : `ETAT.md`.

## Avant toute chose, à chaque session
1. Lire `ETAT.md` (où on en est, prochaine action, blocages) puis la section de l'étape en cours dans `PLAN.md`.
2. Installer : `pip install -r requirements-dev.txt` puis `pip install ./moteur` (à refaire après toute modification
   du C++). Sous Linux sans écran : `QT_QPA_PLATFORM=offscreen`.
3. Vérifier que tout passe avant de toucher quoi que ce soit : `python outils/tests.py --rapide`.

## Règles non négociables
- **Ne jamais modifier** `reference_python/donnees/` (l'Excel, les courbes) ni aucun fichier de données.
- **Ne rien recalibrer** sans demande explicite de l'utilisateur. Les constantes de référence sont celles de
  `reference_python/config/` (calibration E14). Le C++ reproduit le modèle, il ne le change pas.
- `reference_python/` est la référence : on n'y change rien, sauf par un paquet de mise à jour du modèle demandé
  par l'utilisateur (outils/maj/construire_maj.py), noté dans son `documentation/JOURNAL_V5.md`.
- **Aucun calcul physique dans l'interface** (`application/`) : elle appelle `densif_core` (C++) ; le moteur Python de
  référence n'est appelé que pour comparer (non-régression, gain de vitesse).
- Textes en français, décimales avec un point, unités du projet (mm, s, N, MPa, °C, M en % de la masse anhydre).
- Ne citer que des chiffres et des pages vérifiés dans `reference_python/documentation/` ou
  `reference_python/references_app/documents/`. Signaler ce qui sort de la littérature (statuts LIT, DER, CAL, PROP,
  HYP, MES). Ne rien inventer : si une source manque, écrire « source à compléter ».
- Calculs longs : avancement affiché. L'application doit tourner sous Windows, macOS et Linux (chemins avec
  `pathlib`, pas de dépendance propre à un système).
- Pas de `-ffast-math` ni d'option qui change l'arithmétique du C++.

## Critère de fin d'une étape (« porte »)
Une étape n'est terminée que si :
1. `python outils/tests.py` passe EN ENTIER (tests lents compris) en local ;
2. les tests propres à l'étape listés dans `PLAN.md` existent et passent ;
3. l'intégration continue GitHub est verte sur le commit poussé (`gh run list --limit 3`) ;
4. `ETAT.md` est mis à jour (fait, chiffres obtenus, prochaine action).
Ne jamais affaiblir une tolérance ou supprimer un test pour faire passer une porte. Si un écart C++ / Python
dépasse la tolérance et que la cause n'est pas trouvée après une recherche sérieuse : s'arrêter, décrire l'écart
dans `ETAT.md` (section « Blocages ») et ne pas passer à l'étape suivante.

## Quand s'arrêter et demander à l'utilisateur
- Revues prévues : fin de J5 (première interface utilisable) et fin de J7 (grand schéma). Lancer une construction
  d'essai des installateurs (voir Git) et demander à l'utilisateur de publier la version v0.x.0 (voir Git), écrire « EN ATTENTE DE REVUE » dans `ETAT.md`. Pendant la
  revue, on peut avancer sur une étape qui n'en dépend pas (indiquée dans PLAN.md).
- Toute décision physique, toute question de données ou de calibration, tout écart inexpliqué.
- Toute action irréversible (suppression de l'historique git, publication publique, changement de visibilité du
  dépôt : le dépôt reste PRIVÉ tant que l'utilisateur n'a pas tranché la publication des données).

## Git
- Une branche `main`. Commits petits, messages en français (« J1 : thermique en C++, croisement 1e-10 »).
- Pousser : `git -c push.negotiate=true push origin main`.
- Les sessions ne peuvent pas pousser d'étiquette git (refusé par le réseau) : ne pas chercher à contourner.
- Construction d'essai des trois installateurs : `gh workflow run publication.yml -R petruatsiii/densif-app --ref main`
  (installateurs téléchargeables dans les « artifacts » du run). Minutes macOS 10 fois plus chères : seulement aux
  revues et à la fin d'une étape importante.
- Publication d'une version : par l'UTILISATEUR, sur github.com → Releases → « Draft a new release » → étiquette
  v0.N.0 (créée sur main) → « Publish ». L'étiquette déclenche `publication.yml`, qui joint les installateurs.

## Livraisons à l'utilisateur
- Application : installateurs sur la page « Releases » du dépôt.
- Modèle Python (son projet `densif_v5_*`) : paquets de mise à jour seulement (`outils/maj/`), jamais le projet entier.
