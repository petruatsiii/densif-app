# État d'avancement

Session en cours : 2026-12-06 21:15 (Europe/Brussels)

**Étape en cours : J2 — moteur C++ : mécanique et intégrateur** (voir PLAN.md).
Dernière mise à jour : 06/12/2026, fin de J1.

## Prochaine action
Commencer J2 : lire `reference_python/densif5/mecanique/` (loi_couche.etats_couches, couches_serie, densification,
viscosite, recouvrance) puis `resolution/` (integrateur, protocole, cycles), porter dans `moteur/.../mecanique/` et
`resolution/`, croiser chaque bloc isolé à 1e-9 avant l'intégrateur complet (tolérance « courbe complète »).

## Fait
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
| durée des tests complets (local, 2 cœurs) | ≈ 2 min |

## Blocages
Aucun.

## En attente de l'utilisateur
- Publication publique des données (dépôt privé d'ici là).
