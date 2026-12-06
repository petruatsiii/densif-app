# État d'avancement

Session en cours : 2026-12-06 21:53 (Europe/Brussels)

**Étape en cours : J2 — moteur C++ : mécanique et intégrateur** (voir PLAN.md).
Dernière mise à jour : 06/12/2026, J2 aux deux tiers (mécanique et charge + maintien faits ; ouverture et cycles à faire).

## Prochaine action
Finir J2 (partie 3/3), dans cet ordre :
1. **Ouverture par couches (E11, chemin par défaut)** : lire `reference_python/densif5/calibration/ouverture.py`
   (`constantes` l. 170, `_g_contact` l. 244, `CHEMIN_LAMBDA`), `mecanique/recouvrance.py` et
   `resolution/integrateur.py` (`ouverture_couches` l. 232). Porter dans `moteur/.../mecanique/recouvrance` et
   `resolution/ouverture` ; lire les constantes dans `bindings/configuration.cpp` ; ajouter `avec_ouverture` à
   `Simulation` et à `densif_core.simuler_charge` (aujourd'hui l'ouverture n'est pas calculée). Puis
   `_ouverture_deux` (option `contacts_elastiques`, l. 161 : remontée, suivi, sortie avec `pas_force_deux`, déjà
   porté). Test : `tests_croisement/test_croisement_ouverture.py` (54 pièces, épaisseur après ≤ 1e-3 mm).
2. **Cycles libres** : `resolution/cycles.py` (366 l. : segments charge/décharge/recharge/fluage/paliers),
   `test_croisement_cycles.py` contre `cycles.simuler` (exemple `config/exemple_cycles.json`).
3. Reprendre les tests physiques de la référence (cycles, recouvrance, ouverture, dimensions) sur le moteur C++.
4. Porte J2 : `python outils/tests.py` complet, CI verte, ETAT (gain par pièce et phase A avec ouverture).
Piste de vitesse (après la porte) : le bloc « modules » (`etats_couches`) prend 60 % du temps C++ ; Tg (Kwei)
est recalculée deux fois par couche et par pas (module relaxé et module élastique E14) — la partager donne le même
résultat au bit près.
Non porté pour l'instant : profil d'humidité initial E7 (`hydrique/historique.py`, option
`modele.profil_humidite_initial`, désactivée) → `densif_core` lève une erreur claire si l'option est activée.

## Fait
### J2 — mécanique et intégrateur (en cours, 06/12/2026)
- Mécanique C++ (`moteur/.../mecanique/`) : `etats_couches` (ψ, ψ_r, s_E/s_rE et module relaxé E_r, χ du contact,
  seuil non local, gonflement de la paroi dont « initiale », χ_D), densification, couches en série (dispersion de
  densité, loi additive, dichotomie sur la course), viscosité (squelette, limite avec β et pic, module de décharge,
  contact, fixation, pas implicite à une branche, à deux branches, pas à force imposée).
- Intégrateur C++ (`resolution/protocole`, `resolution/integrateur`) : charge + maintien, objet `Simulation`
  reprenable (`pas()`, `simuler()`, `etat()`, `chronos()` par bloc : modules, mécanique, thermique, séchage ;
  pas et itérations de Newton). Exposé : `densif_core.Simulation`, `densif_core.simuler_charge`, `densif_core.phases`.
- Croisement : `test_croisement_mecanique.py` (45 tests, pas isolés jusqu'à 48 % de déformation, chaque option),
  `test_croisement_pieces.py` (54 pièces de la phase A, 6 variantes de l'intégrateur, pas à pas = calcul d'un coup).
  Total croisement : 200 tests.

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
| durée des tests complets (local, 2 cœurs) | ≈ 2.5 min |

## Blocages
Aucun.

## En attente de l'utilisateur
- Publication publique des données (dépôt privé d'ici là).
