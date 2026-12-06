# État d'avancement

Session en cours : 2026-12-06 21:15 (Europe/Brussels)

**Étape en cours : J1 — moteur C++ : matériau, thermique, séchage** (voir PLAN.md).
Dernière mise à jour : 06/12/2026, fin de J0.

## Prochaine action
Commencer J1 : lire `reference_python/densif5/materiau/` (tg, constituants, paroi, solide cellulaire), porter en
C++ dans `moteur/include/densif/materiau/` et `moteur/src/materiau/`, exposer dans `bindings/module.cpp`, écrire
`tests_croisement/test_croisement_materiau.py` (1e-9 relatif sur une grille de T, M, ρ et pour chaque choix de loi
de `config/modele.json`). Puis thermique, puis séchage.

## Fait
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
| durée des tests complets (local, 2 cœurs) | ≈ 2 min |

## Blocages
Aucun.

## En attente de l'utilisateur
- Publication publique des données (dépôt privé d'ici là).
