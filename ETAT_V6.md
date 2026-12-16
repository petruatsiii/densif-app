# État d'avancement — application v6

Branche `v6`. Cahier des charges : `documentation/DEMARRAGE_APPLICATION_V6.md`.

## Prochaine action
1. **EN ATTENTE DE VALIDATION** : l'utilisateur relit `PLAN_V6.md` (décisions D1 à D9 en tête) et les maquettes de
   `documentation/maquettes_v6/`. Aucun code avant sa validation.
2. Ensuite : W0 (socle).

## Fait
- 16/12/2026 : branche `v6` créée ; `reference_python_v6/` = modèle Python 6.3.4 (données lues dans
  `reference_python/donnees/` par un chemin relatif dans `config/projet.json`, seule différence avec le projet de
  l'utilisateur ; tests de données et de matériau verts) ; document du modèle et tableau des sources dans
  `reference_python_v6/documentation/`.
- 16/12/2026 : `PLAN_V6.md` écrit (architecture, Qt 6.8 et modules retenus, courbes maison, équations en SVG,
  étapes W0 à W8 avec livrables, tests et portes). Maquettes de direction artistique « Atelier » : accueil,
  station 3 (clair et sombre), simulateur, avec les valeurs réelles du Python 6.3.4 sur D8a.2
  (`documentation/maquettes_v6/sources/extraire_valeurs.py`). Constat : dans la session, Ubuntu 24.04 ne fournit
  que Qt 6.4 (décision D2).

## Blocages
- Aucun.
