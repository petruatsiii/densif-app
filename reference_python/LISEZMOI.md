# Densification du peuplier — modèle 1D v5

**État : étape E4g (couches élasto-viscoplastiques couplées à la thermique et au séchage, transition vitreuse de la lignine en place : chargement complet
ET maintien de chaque pièce, prévus depuis ses seules conditions initiales ; 9 paramètres calibrés ensemble sur les
chargements et les maintiens de la phase A ; erreur de prédiction 0.060 en log10 (validation croisée), égale au plancher de dispersion entre planches ; aucun paramètre propre à une taille de pièce).**
Prochaine étape : E5 (ouverture et retour élastique).
Objectif : prédire la courbe complète (chargement σ(ε), maintien σ(t), ouverture) d'une pièce à partir de ses
seules conditions initiales, avec un modèle physique par couches normalisé par la transition vitreuse.

> Windows : le calcul parallèle démarre en mode « spawn » (E4f) ; lancer depuis un terminal (`python main.py ...`).

> ⚠️ **Raideur de la presse : 100 kN/mm est une valeur théorique (⚪ hypothèse), à remplacer par la donnée
> du labo** dans `config/projet.json` → `machine.raideur_kN_mm`. Borne mesurée sur les courbes : ≥ 53 kN/mm.

## Installation
Python ≥ 3.10 : `pip install -r requirements.txt` (numpy, scipy, matplotlib, openpyxl, pytest).

## Les deux seuls fichiers à lancer (terminal ouvert dans ce dossier)
```
python main.py                    # sans commande : liste de toutes les commandes, avec exemples
python main.py controle            # lit l'Excel et les courbes, liste les essais, corrections et exclusions
python main.py explorer            # indicateurs, thermique (mise en place comprise), normalisation, figures, rapport (~20 s)
python main.py explorer --raideur 150   # idem avec une autre raideur de presse (kN/mm)
python main.py thermique -s "C1a.2"     # thermique d'une pièce (ou "C1a.2,D8a.2", ou une sélection : mini, phase_A)
python main.py niveau0             # E2 : prédiction sans aucun ajustement, comparée aux mesures (~30 s)
python main.py predire -s phase_A  # courbes prévues contre mesurées : figure par groupe + une figure PAR PIÈCE (dossier pieces/)
python main.py predire -s "C1a.2,D8a.3"  # quelques pièces choisies par leur code
python main.py calibrer            # calibre les 7 paramètres sur les COURBES de la phase A (≈ 5–10 min, avancement affiché)
python main.py calibrer --methode maintien   # (facultatif depuis E4g : C est calibré avec le reste) valide maintiens et vitesse
python main.py valider            # validation croisée par réplicat (≈ 30–60 min, avancement affiché) : rapport + figures par groupe et PAR PIÈCE, chaque pièce prévue sans l'avoir vue
python main.py simuler            # E4d : courbe prévue pour des données initiales LIBRES (pièce non testée)
python main.py simuler -f mes_cas.json   # idem avec ton fichier (modèle : config/exemple_simulation.json)
python main.py cycles             # E12 : protocoles libres (paliers, décharges, recharges) ; modèle : config/exemple_cycles.json
python main.py calibrer --ecrire   # idem, et écrit les valeurs dans config/materiau_peuplier.json
python main.py calibrer --methode indicateurs   # ancienne calibration E2b (E_app et σ_plateau)
python main.py minimal             # E3 : test du modèle minimal, couches contre température moyenne (~2 min)
python main.py calibrer --ecrire --reprendre   # E6 : reprend une calibration interrompue depuis son point de reprise
python main.py aveugle -f mon_plan.json        # E10 : prédiction À L'AVEUGLE scellée d'essais prévus, avec intervalle à 95 %
                                               #       (modèle : config/exemple_plan_aveugle.json) — à faire AVANT les essais
python main.py comparer -f resultats/aveugle_...   # E10 : après les essais, compare (sceau vérifié, part des points dans l'intervalle)
python main.py extrapoler          # E10 : tests d'extrapolation (prédire une condition jamais vue), ≈ 30 min par test
python main.py extrapoler -s 5,6   # seulement les tests 5 et 6 (liste : densif5/calibration/extrapolation.py)

python test.py                     # tous les tests (~20 s) -> resultats/tests_<date>/RAPPORT_TESTS.md
python test.py --rapide            # sans les tests lents, à lancer après chaque modification
python test.py --niveau physique   # une famille : numerique, physique, coherence, donnees, validation, nonregression
python test.py --nouvelle-reference   # réenregistre la non-régression APRÈS un changement voulu (le noter au journal)
```

## Où sont les résultats
Chaque commande crée `resultats/<commande>_<date>/` avec une copie de la configuration utilisée
(`config_utilisee/`), `version.json` et `journal.log` : tout résultat peut être refait à l'identique.
`explorer` produit en plus :
* `RAPPORT_EXPLORATION.md` : tous les chiffres de l'exploration ;
* `indicateurs.csv` (séparateur « ; », point décimal) : une ligne par pièce, **première colonne = conditions**
  (« H2 18.4 % · 130 °C (pièce à 95 °C) · 20 mm/min · maintien 0 min »), puis le code ;
* `figures/` : 9 figures (couleur = humidité, tirets = 130 °C, trait plein = 170 °C).

`thermique` : `thermique_<pièce>.csv` (température de chaque couche, chaque seconde) et `thermique_<pièce>.png`.
`niveau0` : `RAPPORT_NIVEAU0.md` (prévu contre mesuré, 4 variantes), `10_niveau0.png`, `indicateurs.csv`
(colonnes `prevu_*`).
`predire` : `courbe_<pièce>.csv` (temps, course, ε du bois, σ prévue et mesurée, ε et T des couches bas / cœur /
haut), `12_courbes_prevues.png` (une case par groupe), `13_profils_densification.png`.
`calibrer` : `RAPPORT_CALIBRATION.md` (paramètres, incertitudes, écarts par groupe et pièce par pièce),
`12_courbes_validation.png`, `12b_courbes_calibration.png`. `minimal` : `RAPPORT_MODELE_MINIMAL.md`,
`14_modele_minimal.png`. Avec `--ecrire`, l'ancienne configuration est
gardée en `config/materiau_peuplier.json.avant_calibration`.

## Réglages
* `config/projet.json` : blocs `calibration` (sélection des 18 pièces) et `calibration_courbes` (plage de ε,
  paramètres calibrés) ; chemins, protocole (T1 = 130 °C, températures initiales, **mise en place 35 s sur le
  plateau inférieur**, échange avec l'air h = 20 W/m²K, contact plateau-bois), discrétisation (`numerique`),
  raideur machine, définitions de mesure (contrainte nominale ou corrigée de l'élargissement), sélections,
  définitions des indicateurs.
* `config/materiau_peuplier.json` : chaque paramètre avec valeur, unité, étiquette (LIT, DER, PROP, HYP, MES,
  CAL), source et page ; blocs `constituants` (modules des polymères) et `solide_cellulaire` (Gibson-Ashby).
* `config/modele.json` : choix des lois par module (Tg de Kwei ou Gordon-Taylor v4, matrice de paroi Reuss ou
  Voigt, effondrement par flambement, rotules plastiques ou le minimum des deux).

## Organisation
```
main.py                     point d'entrée unique du modèle
test.py                     batterie de tests
config/                     projet.json, materiau_peuplier.json, modele.json
densif5/donnees/            excel.py, courbes_presse.py, essai.py (Essai, Courbe), corrections.py, chargement.py
densif5/materiau/           tg.py (Tg, T*), proprietes_thermiques.py, paroi.py (module de paroi)
densif5/thermique/          conduction_1d.py (volumes finis), conditions_limites.py, simulation.py, estimation_analytique.py (E0)
densif5/resolution/         protocole.py (mise en place, charge, maintien ; ouverture en E5)
densif5/analyse/            indicateurs.py, normalisation.py, exploration.py, niveau0.py, forme.py (critères de forme), figures.py, rapports.py
densif5/mecanique/          elastique.py, effondrement.py, densification.py, loi_couche.py, couches_serie.py, viscosite.py (E4)
densif5/resolution/         protocole.py, integrateur.py (thermique + mécanique + séchage couplés, pas à pas)
densif5/hydrique/           sechage.py (isotherme, chaleur latente, temps d'échappement de la vapeur)
densif5/calibration/        courbes.py (courbes complètes, E3), maintien.py (viscosité, E4), identification.py (indicateurs, E2b), decoupage.py
tests/                      un fichier par famille et par module
documentation/              MODELE_PHYSIQUE.md (résumé du modèle, code couleur, sources), JOURNAL_V5.md
donnees/                    Excel du labo (jamais modifié) + courbes_txt/
```

Code couleur des sources (dans le code et la documentation) : 🔵 littérature · 🟣 dérivé · 🟠 proposition de
Claude · ⚪ hypothèse · 🟤 mesuré · 🟢 calibré.

## Mesures complémentaires et calibration gelée (E10)

- **Humidité vraie** : sécher les pièces densifiées à l'étuve (103 °C, masse constante) et noter les masses dans
  `donnees/masses_anhydres_etuve.csv` (modèle : `config/exemple_masses_anhydres_etuve.csv`, `code;masse_anhydre_g`).
  L'Excel n'est pas modifié ; ces pièces prennent leur humidité et leur densité mesurées.
- **Paramètre mesuré** (DMA, nano-indentation, raideur de presse…) : dans `config/materiau_peuplier.json`, mettre la
  valeur mesurée et `"etiquette": "MES"` (ou `"fige": true`). La calibration ne le touche plus.
- **Calibration de référence** : `calibrer --ecrire` gèle les paramètres dans `config/calibration_reference.json`.
  `predire`, `simuler` et `aveugle` préviennent si la configuration s'en écarte. De nouveaux essais servent à
  VALIDER (`comparer`), pas à recalibrer ; ne recalibrer que si le modèle change.
- **Intervalles de prédiction** : `valider` écrit `config/incertitudes.json` (erreurs mesurées en validation croisée
  et paramètres des plis). `simuler` et `aveugle` donnent l'intervalle à 95 % et le profil de densité prévu.

## Recouvrance couche par couche (E11)

- À l'ouverture, chaque couche écrasée rend une part de son écrasement proportionnelle à (M + M_c), M étant son
  humidité à ce moment : une couche séchée sous charge a « figé » sa déformation. Réglage :
  `solide_cellulaire.recouvrance_humidite` (`"forme": "aucune"` redonne E10). M_c est ajusté avec λ par
  `calibrer` et par chaque pli de `valider`.
- `simuler` écrit, pour chaque cas, le profil de densité **en fin de charge et après la sortie**
  (`densite_<cas>.csv`, une ligne par couche) : à comparer à une densitométrie.
- Épaisseur après sortie prévue sans voir la pièce : 0.40 mm d'erreur en E14 (E13b : 0.38 mm ; E10 : 0.69 mm ; dispersion entre
  planches 0.30 mm).


## Protocoles libres (E12)

`python main.py cycles -f mon_protocole.json` : une pièce (mêmes données que `simuler`) et une suite de segments
`charge` {taux, vitesse_mm_min}, `maintien` {duree_s}, `decharge` {force_N}, `maintien_force` {duree_s},
`sortie` {delai_s}. Sorties : journal par segment, `cycles_<cas>.csv` (temps, course, épaisseur, σ),
`cycles_densite_<cas>.csv` (profil de densité à la fin de chaque segment), `cycles.png`. Seul le protocole des
essais est validé : tout autre protocole est signalé « NON VALIDÉE ».

## Essai entier (E13)

`predire` et `valider` produisent `14_essais_complets.png` : pour une pièce maintenue 5 min de chaque groupe, la
force (échelle log) et l'épaisseur sur tout l'essai — charge, maintien, remontée du plateau, suivi à 200 N — prévues
contre mesurées (dans `valider`, chaque pièce est prévue sans avoir vu sa planche). Options du modèle (défaut E13) :
`viscosite.mecanosorption_module` (« vitreux » ; « couche » = E12), `solide_cellulaire.exposant_recouvrance_differee_r`
(q ; 1 = E12). Option désactivée (E13b, mal déterminée) : `solide_cellulaire.ramollissement_densification` (χ_D).

## Module élastique de la paroi (E14)

La pente élastique a son propre module de paroi : il ne ramollit pas sous Tg et chute plus vite au-dessus
(`paroi_en_place.pente_transition_elastique_par_C`, calibré). L'effondrement garde le module habituel ; une fois les
cellules effondrées, la décharge suit le module de l'effondrement (`paroi_en_place.module_effondre` = « relaxe »).
Validation croisée : courbe 0.0579 (E13b : 0.0605), maintiens 0.024 (0.028), pente élastique 0.107 (0.125, plancher
0.100). Pour revenir à E13b : mettre `ramollissement_vitreux_elastique_par_C` et `pente_transition_elastique_par_C`
à `null`, `module_effondre` à « elastique », et recalibrer.
