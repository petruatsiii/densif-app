# Étude d'ablation du v6 (6.7.0)

Une brique est retirée à la fois, tout le reste est gardé. Trois niveaux, du plus rapide au plus sévère :
  1. brut         la brique est retirée, les constantes restent celles du modèle complet : son effet direct ;
  2. recalibré    les constantes ajustées sont recalibrées sans la brique : le reste du modèle peut-il la remplacer ?
  3. extrapolé    7 fois, on calibre sur une partie des conditions et on prédit celles jamais vues : la brique aide-t-elle
                  à sortir du domaine connu ? (le critère de choix du modèle)

Une brique dont le retrait ne change rien au niveau 1 n'agit pas sur ces essais. Une brique dont l'effet disparaît au
niveau 2 est compensée par les constantes : ces essais ne prouvent pas qu'elle est nécessaire. Une brique qui compte
aux niveaux 2 ou 3 est portée par les mesures.

Bruit : les 54 pièces viennent de 18 planches. Pour chaque écart, on retire au sort les planches (2000 fois, avec
remise) et on garde l'intervalle à 95 % de la DIFFÉRENCE avec le modèle complet, pièce par pièce (même planche, même
tirage) : une différence dont l'intervalle contient zéro est dite non mesurable ; sous 5 %, elle est négligée.

54 pièces de la phase A, 20 couches. ↑ : l'erreur augmente d'au moins 5 % sans la brique, hors du bruit ; ↓ : elle baisse d'au moins 5 %, hors du bruit ; = : différence plus petite ou non mesurable. Recouvrance et autres vitesses (7 pièces à 2 et 200 mm/min) : contrôles, jamais calibrés, hors du verdict.

## Bilan

| Conclusion | Briques |
|---|---|
| indispensable (17) | Gradient de température ; Chaleur prise par l'évaporation ; Séchage pendant l'essai ; Vapeur chassée par la pression (Darcy) ; L'eau abaisse la Tg ; Facteur f sur l'effet de l'eau ; Deux polymères (lignine, hémicelluloses) ; Ramollissement de la paroi à la Tg ; Raideur restante au-dessus de Tg (r) ; La chaleur abaisse le seuil de la paroi ; Charnières plastiques ; Contact des parois (densification) ; Sensibilité à la vitesse (Eyring) ; Mémoire élastique ; Fixation de la mémoire ; La chaleur accélère la fixation ; Collage des parois en contact |
| utile (8) | Préchauffage pendant la pose (35 s) (aussi hors du domaine calibré) ; Bords secs, milieu humide ; Fermeture des vaisseaux écrasés (aussi hors du domaine calibré) ; Isotherme prolongée au-delà de 100 °C ; Flambement des parois (aussi hors du domaine calibré) ; Densité propre à chaque pièce (aussi hors du domaine calibré) ; Retrait du bois qui sèche (aussi hors du domaine calibré) ; La vapeur accélère la fixation (aussi hors du domaine calibré) |
| sans effet (5) | Migration de l'eau entre couches ; Profil d'humidité avant l'essai ; Diffusion radiale plus rapide (× 1.5) ; Loi des cellules ouvertes ; Ensemble : profil, migration, radiale |

La conclusion est le verdict du niveau le plus élevé calculé ; une brique « sans effet » au niveau 2 mais dont le retrait dégrade les conditions jamais vues (niveau 3) est classée « utile ».

## Niveau 1 : brique retirée, constantes inchangées

| Station | Brique retirée | Remplacée par | Courbe (log10 σ) | Maintiens (r) | Épaisseur (mm) | Eau (points) | Recouvrance à la remontée (mm) | Autres vitesses (log10 σ) | Cohérence | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| | **Modèle complet** | | **0.0679** | **0.0457** | **0.281** | **2.03** | **1.25** | **0.14** | 9/9 | |
| 1 | Gradient de température | toute la pièce à la température des plateaux | 0.203 ↑ | 0.0746 ↑ | 1.3 ↑ | 3.53 ↑ | 1.76 | 0.265 | 7/9 | indispensable |
| 1 | Chaleur prise par l'évaporation | l'eau part sans refroidir le bois | 0.0791 ↑ | 0.0518 = | 0.494 ↑ | 2.6 = | 1.11 | 0.161 | 8/9 | indispensable |
| 1 | Préchauffage pendant la pose (35 s) | charge immédiate | 0.0676 = | 0.0455 = | 0.31 = | 2.11 = | 1.25 | 0.132 | 9/9 | sans effet |
| 2 | Séchage pendant l'essai | aucune eau ne sort | 0.131 ↑ | 0.0759 ↑ | 0.484 ↑ | 10.9 ↑ | 0.942 | 0.249 | 8/9 | indispensable |
| 2 | Vapeur chassée par la pression (Darcy) | diffusion seule | 0.119 ↑ | 0.0761 ↑ | 0.481 ↑ | 9.33 ↑ | 0.954 | 0.249 | 9/9 | indispensable |
| 2 | Bords secs, milieu humide | séchage réparti sur toute la pièce (v6.5) | 0.0701 = | 0.0449 = | 0.279 = | 2.37 ↑ | 1.26 | 0.148 | 9/9 | utile |
| 2 | Fermeture des vaisseaux écrasés | vaisseaux toujours ouverts | 0.0689 = | 0.0651 ↑ | 0.316 ↑ | 1.8 = | 1.41 | 0.139 | 9/9 | indispensable |
| 2 | Migration de l'eau entre couches | chaque couche garde son eau | 0.0674 = | 0.0465 = | 0.286 = | 2.11 = | 1.25 | 0.133 | 9/9 | sans effet |
| 2 | Profil d'humidité avant l'essai | humidité uniforme au départ | 0.0679 = | 0.0456 = | 0.281 = | 2.03 = | 1.25 | 0.14 | 9/9 | sans effet |
| 2 | Diffusion radiale plus rapide (× 1.5) | diffusion tangentielle | 0.0678 = | 0.0459 = | 0.282 = | 2.05 = | 1.26 | 0.137 | 9/9 | sans effet |
| 2 | Isotherme prolongée au-delà de 100 °C | isotherme figée à 100 °C | 0.066 = | 0.0475 = | 0.292 = | 2.22 ↑ | 1.2 | 0.141 | 9/9 | utile |
| 3 | L'eau abaisse la Tg | Tg du bois sec | 0.299 ↑ | 0.0594 = | 1.59 ↑ | 1.78 ↓ | 1.77 | 0.347 | 8/9 | indispensable |
| 3 | Facteur f sur l'effet de l'eau | valeurs publiées brutes (f = 1) | 0.275 ↑ | 0.0726 ↑ | 0.731 ↑ | 1.97 = | 1.34 | 0.197 | 7/9 | indispensable |
| 3 | Deux polymères (lignine, hémicelluloses) | une seule Tg, celle de la lignine | 0.112 ↑ | 0.0565 ↑ | 0.82 ↑ | 2.14 ↑ | 1.37 | 0.195 | 9/9 | indispensable |
| 4 | Ramollissement de la paroi à la Tg | paroi toujours vitreuse | 0.26 ↑ | 0.0578 = | 1.4 ↑ | 1.79 ↓ | 1.76 | 0.316 | 7/9 | indispensable |
| 4 | Raideur restante au-dessus de Tg (r) | paroi chaude 10 fois plus molle (r = 0.01, bas de la plage) | 0.541 ↑ | 0.139 ↑ | 1.66 ↑ | 4.98 ↑ | 1.61 | 0.41 | 8/9 | calcul instable (9 pièces) |
| 4 | La chaleur abaisse le seuil de la paroi | seuil figé à sa valeur à 20 °C | 0.0934 ↑ | 0.0564 ↑ | 0.645 ↑ | 2.42 ↑ | 1.39 | 0.166 | 8/9 | indispensable |
| 5 | Flambement des parois | charnières et réseau seuls | 0.101 ↑ | 0.0382 ↓ | 0.332 = | 1.88 ↓ | 1.3 | 0.178 | 9/9 | indispensable |
| 5 | Charnières plastiques | flambement seul | 0.381 ↑ | 0.104 ↑ | 1.51 ↑ | 4.74 ↑ | 2.08 | 0.448 | 8/9 | indispensable |
| 5 | Contact des parois (densification) | pas de remontée finale | 0.176 ↑ | 0.0862 ↑ | 1.16 ↑ | 5.73 ↑ | 1.53 | 0.189 | 9/9 | calcul instable (8 pièces) |
| 5 | Densité propre à chaque pièce | toutes les pièces à 365 kg/m³ | 0.0789 = | 0.0452 = | 0.281 = | 2.02 = | 1.24 | 0.185 | 9/9 | sans effet |
| 5 | Loi des cellules ouvertes | loi du nid d'abeilles (v6.5) | 0.0904 ↑ | 0.049 ↑ | 0.333 ↑ | 2.04 = | 1.26 | 0.111 | 9/9 | indispensable |
| 6 | Retrait du bois qui sèche | aucun retrait | 0.0679 = | 0.0597 ↑ | 0.288 = | 2.05 = | 1.26 | 0.141 | 8/9 | indispensable |
| 6 | Sensibilité à la vitesse (Eyring) | 10 fois moins sensible à la vitesse | 0.0676 = | 0.163 ↑ | 1.56 ↑ | 2 = | 1.21 | 0.148 | 9/9 | indispensable |
| 8 | Mémoire élastique | tout l'écrasement est définitif | 0.0701 = | 0.0863 ↑ | 2.81 ↑ | 2.6 ↑ | 1.77 | 0.152 | 9/9 | indispensable |
| 8 | Fixation de la mémoire | la mémoire ne s'efface jamais | 0.068 = | 0.142 ↑ | 3.82 ↑ | 2.05 = | 1.44 | 0.137 | 8/9 | indispensable |
| 8 | La vapeur accélère la fixation | même vitesse à sec | 0.0677 = | 0.0588 = | 0.652 ↑ | 2.04 = | 1.23 | 0.147 | 9/9 | indispensable |
| 8 | La chaleur accélère la fixation | même vitesse à toute température | 0.0822 ↑ | 0.218 ↑ | 2.8 ↑ | 3.23 ↑ | 1.78 | 0.174 | 9/9 | indispensable |
| 8 | Collage des parois en contact | aucune paroi ne se colle | 0.0785 ↑ | 0.238 ↑ | 3.7 ↑ | 2.04 = | 4.47 | 0.138 | 8/9 | indispensable |
| — | Ensemble : profil, migration, radiale | chaque remplacement ci-dessus | 0.0674 = | 0.0465 = | 0.286 = | 2.11 = | 1.25 | 0.133 | 9/9 | sans effet |

## Niveau 2 : brique retirée, constantes recalibrées

| Station | Brique retirée | Remplacée par | Courbe (log10 σ) | Maintiens (r) | Épaisseur (mm) | Eau (points) | Recouvrance à la remontée (mm) | Autres vitesses (log10 σ) | Constantes qui compensent | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| | **Modèle complet** | | **0.0676** | **0.0461** | **0.281** | **2.03** | **1.25** | **0.138** |  | |
| 1 | Gradient de température | toute la pièce à la température des plateaux | 0.197 ↑ | 0.0765 ↑ | 0.61 ↑ | 3.54 ↑ | 0.613 | 0.264 | τ_180 15.9 → 10.2 | indispensable |
| 1 | Chaleur prise par l'évaporation | l'eau part sans refroidir le bois | 0.0749 ↑ | 0.0621 ↑ | 0.264 = | 2.6 = | 0.966 | 0.155 | — | indispensable |
| 1 | Préchauffage pendant la pose (35 s) | charge immédiate | 0.0679 = | 0.0438 = | 0.301 = | 2.09 = | 1.24 | 0.134 | — | sans effet |
| 2 | Séchage pendant l'essai | aucune eau ne sort | 0.0911 ↑ | 0.0575 ↑ | 0.318 = | 10.9 ↑ | 1.45 | 0.188 | τ_180 15.9 → 34.3 | indispensable |
| 2 | Vapeur chassée par la pression (Darcy) | diffusion seule | 0.0873 ↑ | 0.0591 ↑ | 0.318 = | 9.33 ↑ | 1.44 | 0.189 | τ_180 15.9 → 34.2 | indispensable |
| 2 | Bords secs, milieu humide | séchage réparti sur toute la pièce (v6.5) | 0.0678 = | 0.0459 = | 0.281 = | 2.39 ↑ | 1.24 | 0.138 | — | utile |
| 2 | Fermeture des vaisseaux écrasés | vaisseaux toujours ouverts | 0.0676 = | 0.0473 = | 0.317 ↑ | 1.81 = | 1.3 | 0.137 | τ_180 15.9 → 9.24 | utile |
| 2 | Migration de l'eau entre couches | chaque couche garde son eau | 0.0675 = | 0.0456 = | 0.282 = | 2.1 = | 1.25 | 0.137 | — | sans effet |
| 2 | Profil d'humidité avant l'essai | humidité uniforme au départ | 0.0676 = | 0.0461 = | 0.281 = | 2.03 = | 1.25 | 0.138 | — | sans effet |
| 2 | Diffusion radiale plus rapide (× 1.5) | diffusion tangentielle | 0.0678 = | 0.0459 = | 0.281 = | 2.04 = | 1.26 | 0.137 | — | sans effet |
| 2 | Isotherme prolongée au-delà de 100 °C | isotherme figée à 100 °C | 0.0655 = | 0.0467 = | 0.289 = | 2.23 ↑ | 1.22 | 0.14 | — | utile |
| 3 | L'eau abaisse la Tg | Tg du bois sec | 0.172 ↑ | 0.0923 ↑ | 0.525 ↑ | 1.74 ↓ | 0.415 | 0.247 | V* 0.798 → 1.12, r 0.095 → 0.036, τ_180 15.9 → 9.14, k_c 0.569 → 0.907 | indispensable |
| 3 | Facteur f sur l'effet de l'eau | valeurs publiées brutes (f = 1) | 0.166 ↑ | 0.0429 = | 0.388 ↑ | 1.99 = | 1.72 | 0.157 | r 0.095 → 0.165 | indispensable |
| 3 | Deux polymères (lignine, hémicelluloses) | une seule Tg, celle de la lignine | 0.0758 = | 0.0668 ↑ | 0.439 ↑ | 2.08 = | 1.3 | 0.159 | V* 0.798 → 1.04 | indispensable |
| 4 | Ramollissement de la paroi à la Tg | paroi toujours vitreuse | 0.168 ↑ | 0.0822 ↑ | 0.506 ↑ | 1.76 ↓ | 0.376 | 0.245 | r 0.095 → 0.0374, f 0.692 → 0.4 (butée), τ_180 15.9 → 9.08, k_c 0.569 → 0.882 | indispensable |
| 4 | Raideur restante au-dessus de Tg (r) | paroi chaude 10 fois plus molle (r = 0.01, bas de la plage) | 0.116 ↑ | 0.109 ↑ | 0.528 ↑ | 3.75 ↑ | 0.516 | 0.218 | V* 0.798 → 0.396, τ_180 15.9 → 8.41, k_c 0.569 → 1 (butée) | indispensable |
| 4 | La chaleur abaisse le seuil de la paroi | seuil figé à sa valeur à 20 °C | 0.073 = | 0.0655 ↑ | 0.412 ↑ | 2.23 ↑ | 1.29 | 0.143 | — | indispensable |
| 5 | Flambement des parois | charnières et réseau seuls | 0.0727 ↑ | 0.0532 ↑ | 0.33 ↑ | 1.92 ↓ | 1.2 | 0.149 | — | utile |
| 5 | Charnières plastiques | flambement seul | 0.236 ↑ | 0.0872 ↑ | 0.517 ↑ | 4.51 ↑ | 1.65 | 0.254 | V* 0.798 → 0.484 | indispensable |
| 5 | Contact des parois (densification) | pas de remontée finale | 0.13 ↑ | 0.0623 ↑ | 0.499 ↑ | 5.59 ↑ | 1.4 | 0.206 | r 0.095 → 0.154 | indispensable |
| 5 | Densité propre à chaque pièce | toutes les pièces à 365 kg/m³ | 0.0738 = | 0.0497 ↑ | 0.288 = | 2.03 = | 1.23 | 0.175 | — | utile |
| 5 | Loi des cellules ouvertes | loi du nid d'abeilles (v6.5) | 0.0716 = | 0.0458 = | 0.271 = | 2.02 = | 1.27 | 0.123 | — | sans effet |
| 6 | Retrait du bois qui sèche | aucun retrait | 0.0664 = | 0.0533 ↑ | 0.311 ↑ | 2.07 = | 1.24 | 0.138 | — | utile |
| 6 | Sensibilité à la vitesse (Eyring) | 10 fois moins sensible à la vitesse | 0.0691 = | 0.128 ↑ | 0.523 ↑ | 1.99 = | 1.37 | 0.14 | V* 0.798 → 0.591, τ_180 15.9 → 23.5 | indispensable |
| 8 | Mémoire élastique | tout l'écrasement est définitif | 0.0721 = | 0.0817 ↑ | 2.8 ↑ | 2.51 ↑ | 1.76 | 0.148 | — | indispensable |
| 8 | Fixation de la mémoire | la mémoire ne s'efface jamais | 0.0723 = | 0.0819 ↑ | 1.68 ↑ | 2.09 = | 1.76 | 0.123 | — | indispensable |
| 8 | La vapeur accélère la fixation | même vitesse à sec | 0.0681 = | 0.0476 = | 0.303 = | 2.01 = | 1.27 | 0.141 | τ_180 15.9 → 39.1 | sans effet |
| 8 | La chaleur accélère la fixation | même vitesse à toute température | 0.0672 = | 0.0487 = | 0.568 ↑ | 2.28 ↑ | 0.525 | 0.138 | τ_180 15.9 → 145 | indispensable |
| 8 | Collage des parois en contact | aucune paroi ne se colle | 0.104 ↑ | 0.0779 ↑ | 0.462 ↑ | 2.8 ↑ | 0.866 | 0.214 | V* 0.798 → 0.463, r 0.095 → 0.0274, τ_180 15.9 → 5.89 | indispensable |
| — | Ensemble : profil, migration, radiale | chaque remplacement ci-dessus | 0.0675 = | 0.0456 = | 0.282 = | 2.1 = | 1.25 | 0.137 | — | sans effet |

## Niveau 3 : conditions jamais vues (moyenne de 7 tests, constantes recalibrées à chaque test)

| Brique retirée | Courbe (log10 σ) | Biais absolu | Maintiens (r) | Épaisseur (mm) |
|---|---|---|---|---|
| **Modèle complet** | **0.078** | **0.035** | **0.048** | **0.31** |
| Préchauffage pendant la pose (35 s) | 0.074 = | 0.028 | 0.048 = | 0.35 ↑ |
| Bords secs, milieu humide | 0.079 = | 0.036 | 0.047 = | 0.31 = |
| Fermeture des vaisseaux écrasés | 0.101 ↑ | 0.061 | 0.049 = | 0.36 ↑ |
| Migration de l'eau entre couches | 0.077 = | 0.034 | 0.048 = | 0.31 = |
| Profil d'humidité avant l'essai | 0.078 = | 0.035 | 0.048 = | 0.31 = |
| Diffusion radiale plus rapide (× 1.5) | 0.078 = | 0.035 | 0.048 = | 0.31 = |
| Isotherme prolongée au-delà de 100 °C | 0.077 = | 0.036 | 0.046 = | 0.33 = |
| Flambement des parois | 0.097 ↑ | 0.056 | 0.055 ↑ | 0.38 ↑ |
| Densité propre à chaque pièce | 0.092 ↑ | 0.055 | 0.050 = | 0.32 = |
| Loi des cellules ouvertes | 0.082 = | 0.039 | 0.047 = | 0.30 = |
| Retrait du bois qui sèche | 0.072 ↓ | 0.026 | 0.057 ↑ | 0.39 ↑ |
| La vapeur accélère la fixation | 0.079 = | 0.036 | 0.052 ↑ | 0.35 ↑ |
| Ensemble : profil, migration, radiale | 0.077 = | 0.033 | 0.048 = | 0.31 = |

## Tests de cohérence perdus sans la brique

- Gradient de température : plateau monotone avec température des plateaux ; plateau monotone avec humidité
- Chaleur prise par l'évaporation : maintien à course bloquée, la contrainte ne remonte jamais
- Séchage pendant l'essai : équilibre à temps long (10 h)
- L'eau abaisse la Tg : plateau monotone avec humidité
- Facteur f sur l'effet de l'eau : plateau monotone avec température des plateaux ; plateau monotone avec humidité
- Ramollissement de la paroi à la Tg : module de paroi entièrement relâchée = rappel du réseau ; plateau monotone avec humidité
- Raideur restante au-dessus de Tg (r) : maintien à course bloquée, la contrainte ne remonte jamais
- La chaleur abaisse le seuil de la paroi : maintien à course bloquée, la contrainte ne remonte jamais
- Charnières plastiques : maintien à course bloquée, la contrainte ne remonte jamais
- Retrait du bois qui sèche : maintien à course bloquée, la contrainte ne remonte jamais
- Fixation de la mémoire : maintien à course bloquée, la contrainte ne remonte jamais
- Collage des parois en contact : maintien à course bloquée, la contrainte ne remonte jamais

Règles de verdict, fixées avant de voir les résultats (niveau 2 s'il est calculé, sinon niveau 1) ; mesures jugées :
courbe, maintiens, épaisseur (calibrées) et eau perdue (jamais calibrée) :
  indispensable   au moins une erreur augmente de 25 % ou plus, hors du bruit ;
  utile           au moins une erreur augmente de 5 à 25 %, hors du bruit ;
  gênante         aucune n'augmente et au moins une baisse de 5 % ou plus, hors du bruit ;
  sans effet      rien de mesurable avec ces essais (la brique peut rester pour une raison physique : le dire).