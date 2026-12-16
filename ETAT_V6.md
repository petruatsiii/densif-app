# État d'avancement — application v6

Branche `v6`. Cahier des charges : `documentation/DEMARRAGE_APPLICATION_V6.md`. Plan : `PLAN_V6.md`.

## Prochaine action
1. Construction d'essai des trois installateurs (`gh workflow run publication.yml -R petruatsiii/densif-app --ref v6`)
   puis, si elle est verte, publication de **v2.0.0 par l'utilisateur** (github.com → Releases → « Draft a new
   release » → étiquette `v2.0.0` créée sur `v6` → « Publish »).
2. Retours de l'utilisateur sur l'application installée (textes, écrans, ergonomie).

## Fait
- 16/12/2026 : branche `v6` ; `reference_python_v6/` = modèle Python 6.3.4 (inchangé). `PLAN_V6.md` et maquettes
  « Atelier » validés par l'utilisateur (D1 : visibilité du dépôt inchangée ; D2 à D4 laissés à l'appréciation).
- W0 à W3 — moteur C++ `moteur6/` (bibliothèque `densif6`) : matériau, chaleur, eau, cellules, mécanique,
  mémoire, protocole ; outils (évaluation, calibration, validation, planchers, sensibilité, extrapolation,
  identifiabilité, bilan d'eau). Croisement C++ / Python (`tests_croisement6/`, module pybind11) : 89 tests verts ;
  sorties identiques au bit près sur les 72 essais ; évaluation globale à 1.6e-12 près ; calibration 3 à 4 fois
  plus rapide que le Python.
- W4 à W7 — interface Qt Quick : accueil, parcours (10 stations, 8 pages de document), simulateur (pièce active,
  conditions libres, protocole libre, exports CSV et PDF), intérieur de la pièce (16 grandeurs, carte, coupe,
  profils), essais, constantes, validation, outils avancés, suivi du calcul pas à pas, découvrir, réglages ; thèmes
  clair et sombre ; glossaire et sources (statuts LIT, DER, CAL, PROP, HYP, MES).
- W8 — tests de l'application : `tests_application` (11 tests Qt Test : contenu, simulation identique au moteur et
  aux références, simulation libre, constantes, recherche, lecteur zip, paquet de contenu de bout en bout, outils,
  contrastes WCAG clair et sombre) et `tests_qml` (32 tests Qt Quick Test : 11 écrans, 10 stations, 8 pages, sans
  erreur QML). `outils/tests.py` réécrit pour le v6 (familles cpp, application, croisement, contenu, référence).
  Mises à jour du contenu par paquet (`outils/maj/construire_maj_contenu6.py`, empreintes, non-régression,
  retour arrière). Installateurs : Inno Setup (Windows), dmg (macOS), AppImage (Linux) dans `publication.yml`.
- Chiffres de la porte W8 (16/12/2026, Linux) : `python outils/tests.py` complet → TOUT PASSE (cpp 8, application
  11 + 32, croisement 89, contenu toutes pièces dans les tolérances, référence Python 34). Non-régression : pire
  écart |Δσ|/σmax = 6.03e-08 (tolérance 1e-3). Installation Linux (`cmake --install` dans
  `dist/densif.AppDir/usr`) : `densif --verifier` et `--non-regression` OK sans écran ; AppImage construite et
  vérifiée (`--appimage-extract-and-run --verifier`).
- Intégration continue : Linux vert ; Windows : moteur, croisement et contenu verts, tests de l'application sans
  sortie visible → résultats Qt Test désormais écrits dans un fichier et rapport affiché dans le journal.

## Blocages
- Aucun. (Les sessions ne peuvent pas pousser d'étiquette : la publication de v2.0.0 revient à l'utilisateur.)
