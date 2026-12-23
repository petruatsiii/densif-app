# densif6 — modèle physique 1D de la densification du peuplier (v6.7)

Version à part du v5 : chaque équation est une loi de conservation ou un mécanisme réel du bois (voir
`MODELE_PHYSIQUE_V6.md`). Le modèle prédit l'essai entier (pose, charge, maintien, remontée, suivi, épaisseur
après sortie) à partir des seules conditions initiales d'une pièce. Le chemin parcouru et chaque décision :
`JOURNAL_V6.md`.

## Installer

Python 3.10 ou plus récent, puis dans ce dossier :

    pip install -r requirements.txt

`numba` compile la boucle de calcul (≈ 50 fois plus rapide ; une première compilation de 20–30 s à chaque
lancement). Sans numba, tout fonctionne, mais lentement.

## Données

Le v6 lit les MÊMES fichiers que le v5, sans jamais les modifier : copier (ou laisser) le dossier `donnees/` du v5
à côté de `main.py` :

    donnees/labo1_echantillons_peuplier_resultats_final.xlsx
    donnees/courbes_txt/*.TXT
    donnees/masses_anhydres_etuve.csv     (facultatif : masses anhydres mesurées à l'étuve)

Ou indiquer un autre chemin dans `config/projet.json → chemins`.

**Humidité initiale** : celle de CHAQUE pièce si sa masse à l'étuve est connue ; sinon la masse sèche est corrigée pour
que l'eau soit conservée (option `bilan_masse_H1H2` de `config/projet.json`, v6.5) et on prend la moyenne de
l'échantillon pour H1 et H2. Le profil
d'humidité dans l'épaisseur est reconstruit depuis les pesées datées de l'Excel (onglets « Suivi conditionnement »
et « Suivi pièces ») quand elles existent ; option `profil_humidite_initial` de `config/modele.json`. Quand tu auras séché tes pièces,
mets leurs masses anhydres dans `donnees/masses_anhydres_etuve.csv` (format : `config/exemple_masses_anhydres_etuve.csv`
du v5) : elles remplacent automatiquement les masses estimées, l'Excel n'est pas touché.

## Commandes

    python main.py controle          lit les données, vérifie la configuration (étiquettes, sources)
    python main.py simuler -s D8a.2  simule une ou plusieurs pièces (codes séparés par des virgules, ou une
                                     sélection de config/projet.json : mini, phase_A, ...)
    python main.py simuler -f config/exemple_simulation.json
                                     pièce décrite par ses seules conditions initiales, protocole standard ou libre
                                     (paliers, décharges, maintien à force constante)
    python main.py niveau0           modèle SANS aucun ajustement (valeurs de la littérature)
    python main.py calibrer          calibration des 5 constantes, ensemble, sur toute la phase A (--ecrire : écrit
                                     les valeurs)
    python main.py valider           validation croisée (3 plis comme le v5, autres phases, autres vitesses),
                                     comparaison au v5 et au plancher, figures (≈ 12 min sur 2 cœurs)
    python main.py tout              TOUTES les figures, comme le v5 (quelques minutes) : chaque pièce simulée avec
                                     les constantes actuelles, sans calibration ni validation croisée ; une figure
                                     par pièce (pieces/), essais entiers, v6 contre v5, épaisseur en plage,
                                     resultats_par_piece.csv, RAPPORT.md ; -s pour une sélection
    python main.py valider --humidite-echantillon   même chose avec l'humidité moyenne de l'échantillon (variante)
    python main.py identifiabilite   ce que les essais fixent vraiment (sensibilités, corrélations)
    python main.py convergence       nombre de couches et pas de temps
    python main.py extrapoler        transférabilité : prédire des conditions jamais vues (densité, température,
                                     humidité) ; -s "densités" pour un seul test (≈ 5 min par test)
    python main.py externe           le modèle, sans aucun ajustement, contre des essais publiés sur d'autres peupliers
                                     (quelques secondes)
    python main.py dimensions        la même pièce à plusieurs tailles : convergence et effet physique de la taille
    python main.py ablation          retirer UNE brique du modèle à la fois et garder le reste : l'effet de chacune des
                                     29 briques (≈ 1 min) ; voir « Étude d'ablation » plus bas
    python outils/coherence_v6.py    9 tests de cohérence physique, sans aucune mesure (quelques secondes)
    python test.py                   toute la série de tests (physique, numérique, données)

Chaque commande écrit dans `resultats/<date>_<commande>/` (journal, rapport, figures) et affiche son avancement.
Nombre de cœurs utilisés : variable d'environnement `DENSIF6_COEURS` (par défaut : tous).

## Remplacer une constante calibrée par une mesure

Dans `config/materiau_v6.json`, mettre la valeur mesurée dans « valeur », l'étiquette « MES » et la source. Une
constante MES (ou marquée `"fige": true`) n'est plus jamais calibrée : le reste se recalibre autour d'elle.
Exemples : facteur d'eau et rapport caoutchouc/vitreux par DMA ; volume d'activation par sauts de vitesse ;
modules de la matrice par nano-indentation. Une constante qui porte le champ « inactive » n'est plus utilisée par le modèle par
défaut : elle sert aux options de `config/modele.json`.

## Organisation du code (un fichier par mécanisme)

    densif6/physique/transition_vitreuse.py   Tg(M) de la lignine et des hémicelluloses (Kwei)
    densif6/physique/mobilite.py              temps de relaxation WLF/Arrhenius, temps de fixation
    densif6/physique/paroi.py                 module et seuil de la paroi depuis ses constituants
    densif6/physique/cellules.py              solide cellulaire : élastique, effondrement, contacts, mémoire
    densif6/physique/eau.py                   isotherme, vapeur, chaleur de sorption, diffusion
    densif6/physique/thermique.py             propriétés thermiques, conduction implicite
    densif6/physique/parametres.py            constantes → tableau du noyau ; anatomie de la pièce
    densif6/resolution/integrateur.py         boucle en temps couplée (chaleur, eau, mécanique, mémoire)
    densif6/resolution/simulation.py          protocole, résultats lisibles
    densif6/calibration/                      calibration par étapes, plis, identifiabilité
    densif6/analyse/                          évaluation (définitions du v5), plancher, comparaison v5, figures
    densif6/donnees/, densif6/mesure/         copies conformes du v5 (lecture des données, indicateurs)
    reference_v5/reference_v5_E14.json        prédictions du v5 (E14) pièce par pièce, pour la comparaison
    outils/reference_v5.py                    régénère ce fichier depuis un dossier du v5

## Mises à jour

Les prochaines versions seront livrées en paquets de mise à jour avec un script `appliquer_maj.py` qui garde
les anciennes versions (`.avant_maj`).

## Épaisseur en plage (v6.3)

`python main.py intervalles` : à partir de la dernière validation croisée, donne l'épaisseur après sortie comme une plage
(prévue ± 0.25 mm, la variation ventre/côtés d'une pièce) et la part des pièces jamais vues qui y tombent ; figure
`07_epaisseur_intervalles.png`. `python main.py simuler -f conditions.json` affiche ensuite la plage.

## Toutes les figures en une commande (v6.3.2)

`python main.py tout` simule chaque pièce avec les constantes actuelles de `config/materiau_v6.json` (aucune
calibration, aucune validation croisée : quelques minutes) et écrit, dans `resultats/<date>_tout/` :

| Fichier | Contenu |
|---|---|
| `RAPPORT.md` | écarts par lot (phase A, autres planches, autres vitesses) et par condition, critères de forme, v5, constantes utilisées, index |
| `pieces/` | une figure par pièce, nommée par ses conditions initiales : courbe, maintien, épaisseur en plage (mesuré, v5, v6) |
| `resultats_par_piece.csv` | une ligne par pièce : conditions, écarts v6 et v5, épaisseur prévue (plage) et mesurée, dans la plage ou non |
| `00` à `05` | écarts, courbes, maintiens, épaisseurs, ouverture, profils en fin de charge |
| `06_debut_de_courbe.png` | partie élastique et coude (ε ≤ 0.12) |
| `07_epaisseur_plage.png` | plage prévue ± 0.25 mm contre mesure |
| `08_courbes_par_planche.png` | une couleur par planche : moyenne mesurée (tirets), moyenne prévue (trait plein) |
| `09_v6_v5_mesures.png` | moyenne de chaque condition : mesure, v5, v6, avec l'écart de chaque modèle |
| `10_essais_entiers.png` | une pièce par condition : force et épaisseur sur tout l'essai |
| `11_autres_vitesses.png` | pièces à 2 et 200 mm/min |

Les constantes ayant été calibrées sur la phase A, les écarts de la phase A sont des écarts d'ajustement. Les erreurs
de PRÉDICTION (pièces jamais vues) viennent de `python main.py valider`, à refaire seulement quand le modèle change.

## Étude d'ablation (v6.7)

    python main.py ablation                         retrait simple, constantes inchangées
    python main.py ablation --recalibrer            + recalibration sans la brique : le reste peut-il la remplacer ? (≈ 1 h sur 2 cœurs)
    python main.py ablation --extrapoler            + 7 tests dans des conditions jamais vues, par brique (plusieurs heures ; ≈ 4 min par brique sur 2 cœurs)
    python main.py ablation -s "sechage,collage"    seulement ces briques (clés : voir ci-dessous)
    python main.py ablation -s "profil+migration"   ces briques retirées ENSEMBLE
    python main.py ablation --recalibrer -f resultats/DATE_ablation     reprend un calcul interrompu ou ajoute un niveau

Résultats dans `resultats/<date>_ablation/` : `ABLATION.md` (tableaux et verdicts), `ablation.png` (figure),
`ablation.json` (tout, pièce par pièce). Les constantes de `config/` ne sont jamais modifiées. Le calcul se fait à
20 couches pour toutes les variantes, modèle complet compris : ses erreurs diffèrent un peu de celles à 40 couches.

Clés des briques : `gradient`, `evaporation`, `pose`, `sechage`, `darcy`, `bords`, `fermeture`, `migration`, `profil`,
`radiale`, `isotherme`, `eau_tg`, `facteur_f`, `deux_polymeres`, `ramollissement`, `reseau`, `seuil_chaud`,
`flambement`, `charnieres`, `contact`, `densite`, `cellules`, `retrait`, `vitesse`, `memoire`, `fixation`,
`fixation_vapeur`, `fixation_chaleur`, `collage`.

Ajouter une brique : une ligne dans la liste `BRIQUES` de `densif6/analyse/ablation.py`.
