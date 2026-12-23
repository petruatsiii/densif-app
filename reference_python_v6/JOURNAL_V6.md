# Journal du v6

(Les livraisons 6.1, 6.2 et 6.3 sont en fin de fichier.)

Chaque étape : ce qui a été fait, ce que les données ont montré, la décision. Les chiffres « en échantillon » sont
mesurés sur les 18 pièces du réplicat 1 (exploration rapide) ; les chiffres de validation sont des erreurs de
PRÉDICTION sur des pièces jamais vues (3 plis, découpage identique au v5).

## Livraison 6.0 — 09/12/2026

### Cadre (décisions de l'utilisateur)

- v6 = projet séparé du v5 (le v5 et les données ne sont pas modifiés), en Python, Numba pour la boucle.
- Chaque équation = loi de conservation ou mécanisme réel ; le moins de calibration possible ; seules des grandeurs
  physiques mesurables sont calibrées.
- Humidité initiale **de chaque pièce** (le v5 prenait la moyenne de l'échantillon depuis E4b). Les pièces seront
  séchées à l'étuve pour avoir les vraies humidités.
- Jugé avec les tests du v5 : mêmes pièces, mêmes plis, mêmes définitions des erreurs, même plancher.

### A0 — Référence v5 pièce par pièce

Les prédictions du v5 (E14c) sont recalculées pour chaque pièce avec les constantes de chaque pli
(`references_app/validation_E14`), sans recalibrer les 11 constantes de charge (`outils/reference_v5.py` →
`reference_v5/reference_v5_E14.json`). Plis : courbe 0.065 / 0.069 / 0.064 (identique au fichier E14),
e_après 0.45 / 0.31 / 0.43 mm.
⚠ Avec la définition commune (RMS des RMS par pièce), le v5 fait 0.066 sur la courbe, et non 0.058 comme dans
MODELE_PHYSIQUE.md : l'ancien chiffre agrégeait autrement. La comparaison v6/v5 utilise partout la même définition.

### A1 — Niveau 0 : littérature seule, aucun ajustement

Courbe 0.43 (log10), maintiens 0.45, e_après 8.5 mm. Les niveaux de H0 et H1 sont du bon ordre (biais −0.06 à
+0.03) ; H2 2 fois trop raide ; pente élastique 2.5 à 4 fois trop faible ; aucune relaxation, recouvrance presque
totale (fixation de la littérature, 200 s à 180 °C, trop lente).

### A2 — Viscoélasticité de la matrice (retenu)

Une même raideur de paroi pour la réponse élastique (≈ 1 s) et pour l'effondrement (≈ 1 min) ne tient pas près de
Tg. Module de chaque constituant au temps d'observation t : E_r + (E_g − E_r)/(1 + t/τ(T*)), τ par WLF (constantes
universelles). Retrouve, sans constante, la séparation des deux modules du v5 (E14).

### A3 — Module radial, rampe élastique, dispersion

- Raideur élastique en ρr² (direction radiale, rayons ; Gibson & Ashby ch. 10) au lieu de ρr³ : la pente élastique
  était 3 fois trop faible. ⚠ À confirmer : pièces comprimées en radial ?
- La contrainte de rappel monte élastiquement jusqu'à x_y = σ_c/E* (sinon un écoulement sans résistance au premier
  pas).
- Dispersion des épaisseurs de paroi calibrée : elle va en butée basse. Le plateau mesuré est plat : l'effondrement
  se propage par bandes à la contrainte de propagation. Dispersion mise à 0 (option conservée).
- Courbe (en échantillon) : 0.39 / 0.24 → **0.157**.

### A4 — Deux populations (rejeté) ; plastification de la lignine (retenu)

- Vaisseaux puis fibres en série (anatomie : 31 % de vaisseaux à paroi mince) : courbe 0.157 → 0.30, plateau 15 fois
  trop pentu (les fibres demandent 3 à 4 fois plus de contrainte) → **rejeté**. Kutnar et al. 2013 voient bien les
  vaisseaux s'écraser d'abord dans le peuplier hybride, mais le plateau mesuré ne montre pas de deuxième palier.
- k de Kwei de la lignine en place calibré : 7.5 (littérature 10, v5 9.0) ; courbe 0.157 → **0.085**, tous les
  critères de forme meilleurs → **retenu**. Mesurable par DMA à plusieurs humidités.

### A5 — Maintiens : mémoire, fixation, mécanosorption

- Toute la déformation d'effondrement stockée comme mémoire : maintiens sans relaxation, recouvrance totale.
- Mémoire = part élastique ψ = σ_B,max/σ_y seulement (la part des charnières plastiques est dissipée) : retenu.
- Fixation + V* + μ calibrés sur les maintiens : maintiens 0.344 → 0.061 ; e_après 7 → 2.1 mm (en échantillon).

### A6 — Contacts des parois

Contacts tous élastiques : la pièce reprend trop (no-hold : 19 mm prévus contre 12–14 mm) ; tous collés : elle ne
reprend rien. La part non collée est calibrée sur les épaisseurs après sortie (≈ 0.3–0.4) : **seule** constante de
l'ouverture (v5 : 7).

### A7 — Calibration complète en échantillon (réplicat 1)

Courbe 0.082, maintiens 0.059, e_après 1.24 mm ; recouvrance pendant la remontée 1.7 mm, pendant le suivi 2.6 mm.

### A8 — Recouvrance à la vitesse de la mobilité WLF (rejeté)

Idée : une paroi caoutchoutique revient à la vitesse de sa matrice. e_après 1.24 → 1.01 mm, mais maintiens
0.059 → 0.117 et trois constantes en butée (la recouvrance instantanée empêche la contrainte de relaxer pendant le
maintien) → **rejeté**, option `recouvrance_mobilite` conservée.

### V1 — Validation croisée (3 plis + autres phases + autres vitesses), 12 min

| Pièces jamais vues (phase A) | v6 | v5 (E14) | plancher |
|---|---|---|---|
| Courbe (RMS log10 σ) | 0.098 | 0.066 | 0.073 |
| Maintiens 1–600 s (RMS r) | 0.050 | 0.024 | 0.012 |
| Épaisseur après sortie (mm) | 1.20 | 0.40 | 0.30 |
| Recouvrance pendant la remontée / le suivi (mm) | 2.06 / 1.87 | 0.27 / 0.36 | 0.17 / 0.35 |

Constantes : 7 (puis 6, voir V4 ; v5 : 18), stables d'un pli à l'autre (0 à 21 %). μ va en butée basse (0.1) en validation croisée
alors qu'il allait en butée haute sur le seul réplicat 1 : **la mécanosorption n'est pas identifiable** avec ces
essais dans cette structure.
Autres phases : courbe 0.213 (biais +0.14), e_après 0.94 mm. Autres vitesses : courbe 0.172.

Ce que montrent les figures :
- **Courbes** : H0 et H2 bien suivis ; certaines pièces H1 prévues trop molles — ce sont celles dont l'humidité
  MESURÉE est la plus haute (effet direct de l'humidité par pièce ; voir V2).
- **Maintiens** : H1 et H2 bien prévus (0.02–0.05), H0 trop raide au début puis trop rapide (0.07–0.08).
- **Ouverture** : cinétique fausse. Le modèle ne rend presque rien pendant la remontée du plateau (mesuré : 2–3 mm),
  puis rend trop pendant le suivi ; les pièces H2 sans maintien reprennent trop (+2.5 mm). La recouvrance réelle est
  rapide au début puis logarithmique : signature d'un contact élastique dont la raideur croît avec la charge
  (Greenwood–Williamson), que le v5 décrivait avec λ, φ, p. Dans le v6, la part élastique des contacts revient au
  rythme de l'écoulement d'Eyring, trop lent au début.

### V2 — Variante : humidité moyenne de l'échantillon (pour mesurer l'effet du choix « par pièce »)

`python main.py valider --humidite-echantillon` (même modèle, même calibration, seule l'entrée M0 change) :

| | humidité par pièce (défaut) | moyenne de l'échantillon |
|---|---|---|
| Courbe (RMS log10 σ) | 0.098 | 0.092 |
| Maintiens | 0.050 | 0.051 |
| Épaisseur après sortie (mm) | 1.20 | 1.30 |

Le choix « par pièce » coûte peu sur la courbe (+0.006) et gagne sur l'épaisseur. L'écart pièce − moyenne retiré
est de 1.4 point d'humidité : une partie est du bruit de mesure (évaporation entre l'enceinte et la pesée). Les
humidités vraies à l'étuve trancheront.

### V3 — Convergence numérique (constantes calibrées)

`python main.py convergence` (4 pièces, référence 80 couches) : courbe 0.024–0.040 (10 couches), 0.008–0.026
(20 couches, défaut), 0.005–0.019 (40 couches) en log10 ; épaisseur après sortie à 0.05 mm près dès 10 couches.
Convergence en 1/N : sur les pièces humides, l'effondrement se localise dans la couche de surface chaude (le v5
avait la même difficulté, réglée par la longueur ℓ = 2 mm). 20 couches gardées (≈ 1/5 de l'erreur de prédiction) ;
une longueur interne physique (épaisseur d'une bande d'effondrement) serait la vraie correction.

### V4 — Identifiabilité (`python main.py identifiabilite`, `IDENTIFIABILITE.md`)

Six constantes sont bien fixées par les essais : incertitude relative 0.3 % (k de la lignine) à 5 % (fixation),
aucune corrélation au-delà de 0.72 (les étapes par mécanisme les séparent bien ; le v5 avait des corrélations
proches de −1 entre κ et Es_v). **μ (mécanosorption) n'a aucun effet mesurable** : sensibilité nulle, butée basse
dans tous les plis → retiré de la calibration et figé à 0.1 (HYP). Le v6 a donc **6 constantes calibrées** (v5 : 18).
La validation V1 reste valable (μ valait 0.1 dans chaque pli).

### Prochaines étapes proposées (v6.1)

1. Ouverture : rendre instantanée la recouvrance élastique des contacts, avec une raideur de contact qui croît avec
   la charge (Greenwood–Williamson), sans nouvelle constante si possible (raideur tirée de σ_d).
2. Maintiens H0 : le cœur froid se réchauffe pendant le maintien ; vérifier la part de la relaxation due au
   ramollissement thermique contre l'écoulement d'Eyring (sensibilité à V* par groupe).
3. Mesures qui transformeraient des constantes calibrées en constantes mesurées : DMA (k, rapport caoutchouc/
   vitreux), essais de recouvrance libre (part non collée des contacts), sens de compression (radial ?).
4. Humidités vraies (étuve) : refaire la validation pièce par pièce.
5. Convergence en maillage : longueur interne physique de la bande d'effondrement (mesurable en micrographie).


## Livraison 6.1 — 10/12/2026

Demande : un modèle physique prédictif plus fort, applicable à d'autres peupliers, indépendant des dimensions ;
améliorer la modélisation hygro-thermo-mécanique globale si nécessaire. Même règle d'acceptation, même validation
croisée (3 plis, découpage du v5). « En échantillon » = réplicat 1 seul (exploration rapide).

### Briques retenues

| Étape | Brique | Ce qui a été montré |
|---|---|---|
| A12 | **Matrice en place** : module vitreux de la matrice ≠ celui des lignines et hémicelluloses isolées (Cousins). Facteur calibré ≈ 0.27 → paroi vitreuse ≈ 4.5 GPa en travers, du même ordre que Bergander & Salmén 2002 | la pente élastique des pièces froides H0 était 1.8 fois trop raide. Validation croisée : courbe 0.098 → 0.083, épaisseur après sortie 1.20 → 0.51 mm ; V* retombe sur la valeur publiée pour le bois (0.75–0.91 nm³ ; Hung et al. 2019 : 0.83) |
| A15 | **Travail d'activation constant** : V*·σ_paroi ≈ 13 k_B T, d'où une sensibilité à la vitesse C = k_B T/(V* · 100 MPa) identique pour tous les états | les maintiens mesurés ont la même forme pour H0, H1 et H2 (déjà vu par le v5) ; maintiens 0.063 → 0.052 |
| A16 | **Profil d'humidité initial** reconstruit depuis les pesées datées : diffusion de Fick de l'eau liée, D(T, M) de Siau, humidité de surface déduite de chaque pesée, **aucune constante** | une pièce séchée la veille a un cœur plus humide (D8a.2 : 20 % au centre, 11 % en face) ; maintiens 0.052 → 0.041, **toutes les constantes deviennent stables** (≤ 20 % entre plis, k ne bute plus) |
| A14 | **Spectre de fixation** (3 modes, log-normale) : les liaisons du réseau n'ont pas toutes la même énergie | instable sans le profil (±50 %), stable avec (±2–15 %) ; maintiens 0.041 → 0.038 |
| A17 | **Collage des parois flambées** : la part collée (liaisons hydrogène) s'applique à toute la mémoire élastique, car les parois opposées d'une cellule effondrée se touchent aussi | les pièces H2 sans maintien reprenaient 2 mm de trop. En échantillon : épaisseur 0.86 → 0.37 mm ; validation croisée 0.86 → **0.44 mm** |
| N1 | **Maillage de Tchebychev** (couches resserrées près des plateaux), aucune longueur interne arbitraire | 20 couches à 0.001–0.007 d'un calcul à 160 couches (uniforme : 0.011–0.028). L'effondrement s'initie dans une bande d'une rangée de cellules (Papka & Kyriakides 1994) : la dépendance au maillage était un défaut de résolution, pas de physique |

### Briques testées et rejetées

| Étape | Brique | Résultat | Décision |
|---|---|---|---|
| A9, A13 | Contact rugueux des parois (Greenwood–Williamson, λ = rugosité/diamètre) | dynamique d'ouverture meilleure, mais épaisseur moins bonne ; rugosité calibrée → butée basse (0.05 µm) | rejeté (option `contact_rugueux`) |
| A10 | Relaxation du réseau au rythme de la mobilité WLF | courbe 0.106, maintiens 0.081 | rejeté (option `relaxation_reseau`) |
| A11 | Isotherme prolongée au-delà de 100 °C (DER) | validation croisée : courbe 0.098 → 0.101, épaisseur 1.20 → 1.25 mm | rejetée (option `isotherme_prolongee`) — plus juste physiquement, non confirmée par les données |

### Validation croisée finale (pièces jamais vues, 54 pièces de la phase A)

| | v6.0 | **v6.1** | v5 (E14) | plancher |
|---|---|---|---|---|
| Courbe (RMS log10 σ) | 0.098 | **0.087** | 0.066 | 0.073 |
| Maintiens (RMS r) | 0.050 | **0.036** | 0.024 | 0.012 |
| Épaisseur après sortie (mm) | 1.20 | **0.43** | 0.40 | 0.30 |
| Recouvrance remontée / suivi (mm) | 2.06 / 1.87 | **0.78 / 0.66** | 0.27 / 0.36 | 0.17 / 0.35 |
| Constantes calibrées | 6 | 8 | 18 | — |
| Écart des constantes entre plis | 0–21 % | **1–14 %** | 1–33 % | — |

Autres planches (phases B, C), modèle calibré sur la phase A : les pièces H0 et H1 conditionnées normalement sont
prévues à 0.03–0.06 en log10 (mieux que le plancher) ; les pièces H2 humidifiées ou séchées en 1–2 jours restent trop
raides (+0.13 à +0.30) malgré le profil reconstruit — leur histoire réelle (durée en enceinte, heure de l'essai)
n'est pas assez connue. Autres vitesses (2 et 200 mm/min, jamais vues) : courbe 0.150.

### Indépendance aux dimensions (`python main.py dimensions`)

Aucune constante ne dépend de la taille ; les dimensions n'entrent que par la conduction (e0) et la sortie de la
vapeur (L, W). À chaque taille (e0 de 10 à 40 mm, section ×0.5 à ×2), le calcul est convergé (≤ 0.016 en log10
entre 20 et 60 couches). Prédiction testable : à vitesse de traverse égale, une pièce H0 froide plus épaisse paraît
plus raide (σ(ε = 0.3) : 5.2 MPa à 10 mm, 7.6 MPa à 40 mm), car la zone chauffée par les plateaux y pèse moins.

### Constats physiques (prédictions testables)

- **Profil en U** : dans une pièce froide H0 à 170 °C, le cœur (≈ 40 °C, vitreux) ne s'écrase pas ; toute la
  compression se fait dans les couches chaudes près des plateaux. → densitométrie X d'une pièce H0.
- **Bombé** (centre plus épais que les bords, observé) : cohérent avec un séchage plus fort près des bords, d'où
  une mémoire plus fixée et moins de recouvrance. Le modèle 1D prédit l'épaisseur moyenne.

### Tests d'extrapolation (`python main.py extrapoler`) : conditions jamais vues

| Condition prédite sans l'avoir vue | n | courbe RMS log10 | biais | maintiens | e_après (mm) | constantes en butée |
|---|---|---|---|---|---|---|
| densités hautes (calibré sur ρ0 < médiane) | 27 | 0.089 | +0.065 | 0.042 | 0.47 | — |
| densités basses (calibré sur ρ0 ≥ médiane) | 27 | 0.115 | -0.067 | 0.036 | 0.38 | — |
| plateaux 170 °C (calibré à 130 °C) | 27 | 0.087 | +0.021 | 0.044 | 0.29 | — |
| plateaux 130 °C (calibré à 170 °C) | 27 | 0.089 | -0.023 | 0.040 | 0.53 | — |
| humide H2 (calibré sur H0 + H1) | 18 | 0.223 | +0.213 | 0.043 | 0.38 | dispersion_fixation, lignine_k |
| secs H0 + H1 (calibré sur H2) | 36 | 0.158 | -0.141 | 0.041 | 0.47 | — |
| froides H0 (calibré sur H1 + H2, pièces à 95 °C) | 18 | 0.094 | +0.081 | 0.057 | 0.43 | — |

- **Température** : le modèle extrapole dans les deux sens aussi bien qu'il prédit des planches nouvelles (0.087–0.089).
  v5 (E9b) : 0.077 de 130 vers 170 °C.
- **Densité** : calibré sur la moitié légère, il prédit la moitié dense à 0.089 (et l'inverse à 0.115) ; l'effet de
  la densité vient de la physique des cellules, sans exposant ajusté (v5 : n_ρ calibré, instable 0.27–0.93).
- **Pièces froides H0** depuis les pièces à 95 °C : 0.094 (v5 : 0.083).
- **Humidité** : point faible. Calibré sur H0 + H1, H2 est prévu 1.6 fois trop raide (0.223 ; v5 avec ses constantes
  de l'eau calibrées : 0.308) ; dans l'autre sens 0.158 (v5 : 0.122). H0 et H1 ont presque la même humidité (9 et
  10 %) : ces essais ne contiennent pas l'information sur la plastification par l'eau. **La DMA du bois à plusieurs
  humidités est la mesure décisive** : elle fixerait k (et le rapport caoutchouc/vitreux) au lieu de les calibrer.
- Dans tous les cas, maintiens (0.036–0.057) et épaisseur après sortie (0.29–0.53 mm) restent bien prévus.

### Identifiabilité (`IDENTIFIABILITE.md`)

Les 8 constantes sont fixées par les essais : incertitude relative 0.4 % (k) à 3.9 % (fixation), aucune corrélation
au-delà de 0.73 ; conditionnement de JᵀJ 641 (v6.0 : 10⁹ à cause de μ). L'étape par mécanisme sépare bien les
constantes : chaque bloc de données porte surtout les siennes.

### Ce qui reste (v6.2)

1. **Humidité** : faire entrer une mesure (DMA) plutôt qu'une calibration pour l'effet de l'eau ; c'est la clé de la
   transférabilité à d'autres humidités et à d'autres peupliers.
2. **Ouverture** : la recouvrance pendant la remontée et le suivi (0.78 / 0.66 mm) reste 2 à 3 fois moins bien
   prévue qu'au v5, alors que l'épaisseur finale est presque au même niveau.
3. **Pente du plateau** (critère de forme 0.61 contre 0.34 au v5).
4. **Pièces conditionnées en 1–2 jours** : noter l'heure de l'essai et les conditions de l'enceinte.
5. **Autre peuplier** : quelques essais à l'aveugle (`aveugle` du v5) sont la seule vraie preuve de transférabilité.


## Livraison 6.2 — 10/12/2026

Demande : améliorer la modélisation de l'élasticité, du flambement (effondrement) et de la densification. Même règle
d'acceptation, même validation croisée. « En échantillon » = réplicat 1, étape de charge recalibrée (≈ 1 min par
essai, outil `outils/explorer.py` hors paquet).

### Diagnostic de départ (v6.1, 54 pièces jamais vues, biais prévu − mesuré)

| Groupe | pente élastique | coude | pente du plateau | début de densification | raideur de densification |
|---|---|---|---|---|---|
| H0 130 | −0.02 | +0.02 | **+0.64** | +0.03 | −0.04 |
| H0 170 | +0.05 | 0.00 | **+0.55** | +0.08 | −0.03 |
| H1 130 | **−0.18** | **−0.18** | +0.31 | +0.03 | −0.01 |
| H1 170 | −0.07 | −0.11 | +0.36 | +0.07 | −0.06 |
| H2 130 | −0.01 | +0.06 | +0.49 | +0.06 | 0.00 |
| H2 170 | −0.01 | +0.08 | +0.36 | +0.09 | −0.03 |

Trois défauts : plateau trop pentu partout, densification un peu tardive, pièces H1 trop molles au début.

### Briques testées

| Étape | Brique (physique) | Résultat | Décision |
|---|---|---|---|
| B1 | **Densification de Gibson & Ashby** : σ = max(σ_c, (σ_c/D) ε_D/(ε_D − x)), plateau plat (propagation des bandes) puis contact | dents de scie couche par couche à 20 couches ; à 60 couches encore moins bonne que la forme additive (0.0744 contre 0.0635 en échantillon) : remontée trop raide | rejetée (option `densification`) |
| B1b | dispersion des épaisseurs de paroi DANS la couche, avec B1 | premier palier à basse contrainte (les cellules minces cèdent d'abord), absent des mesures : le coude mesuré est net | rejetée (confirme A3) |
| B2 | **Dispersion de la densité locale** sur le seul blocage : 1 − ε_D ∝ ρr local (CV 0.2) | le début de densification est bien avancé (0.058 → 0.036) mais la remontée des pièces humides H2 devient trop raide (+0.17) ; courbe 0.0675 → 0.0706 | rejetée (option `dispersion_densification`) |
| — | α = 1.4 (ε_D des mousses, Gibson & Ashby) | blocage beaucoup trop tôt | α = 1 confirmé (compaction complète de la paroi gonflée) |
| B4 | **Transition vitreuse large** : E = E_r + (E_g − E_r)/(1 + (t/τ)^β), β = 0.4 (Böhmer et al. 1993) | aucun effet mesurable sur la pente élastique | non retenue (option `transition_large`) |
| B5 | hémicelluloses sans relaxation (liées à la cellulose) | corrige H1 mais H2 trop raide (+0.17) : l'eau assouplit bien la paroi par les hémicelluloses | rejetée |
| — | k des hémicelluloses calibré | deux minima (16 et 4.1) ; 4.1 (Tg_H > 95 °C à 9 %) contredit les mesures diélectriques en place (Lenth & Kamke 2001 : 60–90 °C dès 5 % d'humidité) | non retenu |
| B3 | **Hémicelluloses en place avec leur propre rapport caoutchouc/vitreux** (0.01, ordre de grandeur de Cousins 1978 ; aucune constante en plus) | voir ci-dessous | **option, non retenue par défaut** |

### B3 : le résultat le plus instructif

Calibré librement sur le réplicat 1, le rapport des hémicelluloses va vers 0.04, très en dessous de celui de la paroi
(0.13) : les hémicelluloses perdent bien plus de raideur que la lignine à leur Tg, comme Cousins l'a mesuré sur les
constituants isolés (module ÷ ≈ 800 avec l'eau, contre ÷ 2–3 pour la lignine). Fixé à 0.01, il ne coûte aucune
constante. Effet physique : dans le cœur froid d'une pièce H0, les hémicelluloses sont près de leur Tg ; quand la
chaleur avance, elles perdent leur raideur et compensent le durcissement apparent du plateau. **La pente du plateau des
pièces H0 est corrigée** (biais +0.64 / +0.55 → −0.01 / +0.08).

Validation croisée (40 couches pour les deux, B3 demande ≥ 40 couches, voir ci-dessous) :

| Pièces jamais vues | v6.1 | B3 |
|---|---|---|
| Phase A : courbe (RMS log10) | 0.087 | **0.082** |
| Phase A : maintiens | 0.038 | 0.038 |
| Phase A : épaisseur après sortie (mm) | 0.43 | **0.36** (v5 : 0.40) |
| Phase A : recouvrance remontée / suivi (mm) | 0.78 / 0.66 | **0.54** / 0.66 |
| Phase A : pente du plateau (forme) | **0.64** | 0.72 (l'erreur passe des H0 aux H2 : +1.1 / +0.6) |
| Phase A : coude (forme) | **0.126** | 0.137 |
| Autres planches : courbe / maintiens | **0.196 / 0.056** | 0.213 / 0.091 |
| Autres vitesses : courbe | **0.151** | 0.163 |
| Écart des constantes entre plis | 1–14 % | 2–23 % |

B3 améliore la phase A mais transfère moins bien aux autres planches et aux autres vitesses. Le but étant un modèle
transférable, **B3 n'est pas retenu par défaut** (option `hemicelluloses_ancrees`). À reconsidérer quand la DMA du bois à
plusieurs humidités mesurera la hauteur des deux marches de module (lignine, hémicelluloses).

### Numérique

- Avec B3, 20 couches ne suffisent plus (H0 170 : 0.034 d'une référence à 160 couches ; 40 couches : ≤ 0.009). La v6.1
  donne la même validation à 20 et à 40 couches (0.087) : 20 couches restent le défaut.
- Correction : l'option `isotherme_prolongee` était sans effet (la table était bornée à `isotherme_T_max_C` = 100 °C).
  Elle lève maintenant la borne à 200 °C. Réellement active, elle ne change pas la courbe (0.0730 contre 0.0725 en
  échantillon) ni le coude de H1 : le rejet de A11 tient.

### Ce que disent les données sur la cellule

1. **Le coude est net** : la contrainte de propagation est celle de la cellule moyenne ; la dispersion des parois
   d'une couche ne se voit pas avant le blocage (Gibson & Ashby, ch. 5 ; Papka & Kyriakides 1994).
2. **Le plateau mesuré est plat puis la densification monte**, mais la loi de blocage divergente de Gibson & Ashby
   monte trop vite ; la forme additive (rappel des contacts dès l'effondrement) reste la meilleure description.
3. **La raideur des pièces H1** (≈ 10 %, 95 °C) reste trop basse au début (−0.13 à −0.20 sur le coude) quelle que soit la
   loi de paroi testée (transition large, hémicelluloses, isotherme) : à 9 % d'humidité, le bois réel perd peu de
   raideur entre 20 et 95 °C (≈ 17 % contre 43 % pour le modèle), alors qu'à 17 % il en perd autant que prévu.
   **La DMA du bois à 9 et 17 % entre 20 et 100 °C** trancherait (amplitude et position des deux transitions).


## Livraison 6.3 — 10/12/2026

Demande : priorité à la forme des courbes contrainte-déformation (H0 jugé insuffisant) ; l'épaisseur doit être une
plage, pas une valeur (variation ventre/côtés jusqu'à 0.5 mm) ; pas de bande de prédiction sur les courbes.

### Diagnostics

1. **H0** : deux planches entières (C0a, C8a, les plus denses : 387–391 kg/m³) prévues trop raides (+0.06 à +0.10).
   Le modèle donne σ ∝ ρ^3–4, les courbes ρ^1–2. Densité « porteuse » ρr ∝ ρ0^κ testée (C1) : κ instable entre plis
   (0.15 / 0.52 / 0.82), courbe 0.087 → 0.089 → **rejetée** (option `densite_porteuse`). L'écart de ces planches est une
   propriété de planche que les entrées mesurées ne contiennent pas.
2. **H1** : l'erreur suit l'humidité MESURÉE de chaque pièce (r = −0.74) ; l'humidité par pièce porte ≈ 1.4 point de bruit
   de pesée. Avec la moyenne de l'échantillon (pièces H1/H2 sans masse à l'étuve) : courbe 0.087 → 0.084, autres vitesses
   0.151 → 0.127. **Retenu en attendant l'étuve** : dès qu'une pièce a sa masse anhydre, SA valeur est utilisée.
3. **Plateau pentu des pièces H1/H2** : causé par le profil d'humidité initial. Le profil reconstruit avec la diffusion de
   l'eau liée SEULE (Siau) est trop marqué ; dans un bois léger à 95 °C, la vapeur des lumens domine le transport
   transverse. Facteur de diffusion transverse balayé (1 / 3 / 10 / 30) : courbe 0.074 / 0.075 / **0.064** / 0.074 sur
   les 54 pièces, pente du plateau 0.66 → 0.32. **Retenu à 10** (mesurable : cinétique de séchage d'une pièce pesée
   toutes les heures à 95 °C).
4. **Hémicelluloses en place** (option B3 de la 6.2) : retenue avec 2 et 3. Essai de l'appliquer aussi au module du
   réseau caoutchoutique : courbe 0.077 → 0.084, épaisseur 0.35 → 0.43 mm → non ; le rappel à long terme reste celui du
   réseau réticulé lignine–hémicelluloses, rapport commun.

### Validation croisée finale (pièces jamais vues, 40 couches)

| | v6.1 | **v6.3** | v5 (E14) | plancher |
|---|---|---|---|---|
| Courbe (RMS log10 σ) | 0.087 | **0.068** | 0.066 | 0.073 |
| Pente du plateau (forme) | 0.61 | **0.335** | 0.335 | — |
| Plateau (log10) | 0.074 | **0.058** | 0.057 | — |
| Limite élastique (log10) | 0.098 | **0.076** | 0.075 | — |
| Début de densification | 0.069 | **0.045** | 0.040 | — |
| Contrainte au coude (log10) | 0.126 | 0.138 | 0.103 | — |
| Maintiens (RMS r) | 0.036 | 0.042 | 0.024 | 0.012 |
| Épaisseur après sortie (RMS, mm) | 0.43 | 0.41 | 0.40 | 0.30 |
| Autres vitesses : courbe | 0.151 | **0.125** | — | — |
| Autres planches : courbe | 0.196 | 0.223 | — | — |
| Écart des constantes entre plis | 1–14 % | 0–11 % | 1–33 % | — |

Par groupe (courbe) : H0 0.052 / 0.056 ; H1 0.077 / 0.081 ; H2 0.079 / 0.057 (130 / 170 °C). La courbe atteint le niveau
du v5 et passe sous le plancher, avec 8 constantes ajustées + 1 choisie par balayage (v5 : 18) ; la forme du plateau
est celle du v5.

### Épaisseur en plage (`python main.py intervalles`)

Épaisseur prévue ± 0.25 mm (moitié de la variation ventre/côtés mesurée). Pièces jamais vues de la phase A : 54 % ont
leur épaisseur mesurée dans la plage, 72 % à ± 0.5 mm (plage prévue et plage réelle de la pièce qui se recouvrent).
Pas de bande sur les courbes (choix de l'utilisateur : lisibilité).

### Ce qui reste

- **Coude** des pièces H1 (−0.12 à −0.20) : trop bas.
- **Autres planches** (H2 conditionnées 1–2 jours) : 0.223.
- Ouverture : recouvrance pendant la remontée et le suivi (0.55 / 0.74 mm).

### Relecture de cohérence (10/12, soir)

- Le facteur de diffusion transverse (×10) est une constante choisie par balayage : le modèle a **8 constantes ajustées
  + 1 choisie par balayage** (corrigé dans le résumé physique).
- Les tests d'extrapolation et l'identifiabilité datent du v6.1 : à refaire sur le v6.3.
- Bornes physiques vérifiées sur une pièce par groupe : température entre la température initiale et celle des plateaux,
  humidité qui ne fait que baisser, contrainte de charge positive.
- Option `dispersion_seuils` mise à false : la dispersion valait déjà 0 (aucun effet sur les résultats).

## Livraison 6.3.2 — 10/12/2026

Demande : une commande qui trace toutes les figures comme le v5, sans refaire la validation croisée (à faire une
seule fois quand le modèle change). Nouvelle commande `python main.py tout` (module `analyse/rapport_complet.py`) :
chaque pièce simulée avec les constantes actuelles (< 1 min sur 2 cœurs), puis une figure par pièce (`pieces/`),
courbes, maintiens, épaisseurs, ouverture, profils, début de courbe, courbes par planche, moyennes v6 / v5 / mesures,
essais entiers, autres vitesses, épaisseur en plage, tableau par pièce (CSV) et `RAPPORT.md`. Le modèle et les
constantes ne changent pas. Correction : `intervalles` trouve aussi les dossiers `..._valider_humidite_echantillon`.

Référence v5 complétée : les 16 pièces hors phase A (9 autres planches, 7 autres vitesses) sont prévues par le v5
calibré sur toute la phase A (`outils/reference_v5_autres.py`, constantes finales E14, rien de recalibré), comme le v6
avec ses constantes actuelles. Courbe (RMS log10 σ) : autres planches v6 0.223 / v5 0.173 ; autres vitesses v6 0.125 /
v5 0.163. Les deux modèles échouent sur les mêmes pièces : B11a.3 (« H2 » à 12.6 % mesuré, mais plateau de pièce
très humide : humidité d'entrée douteuse, échantillon d'une seule pièce), D11b.2 et D11b.3 (planche à 422–441 kg/m³,
hors de la plage de la phase A 336–391 : sensibilité à la densité trop forte, déjà vue sur C0a et C8a), B3a (planche
la plus légère, 331 kg/m³) ; à 2 mm/min, le v6 ne rend pas la montée de la courbe (charge de 6 min : séchage et
fixation pendant la charge) et sous-estime l'épaisseur après sortie.

## Audit du 14/12/2026 (version 6.3.3 : modèle par défaut et constantes inchangés)

Demande : audit de cohérence du v6, lacunes, plan d'amélioration. Rapport complet : document « Audit du modèle v6 de
densification du peuplier ». Outils ajoutés : `outils/audit_v6.py` (diagnostic par pièce : écarts par phase de la
courbe, perte d'eau prévue contre pesées), `outils/sensibilite_v6.py` (27 constantes non calibrées).

- Cohérent : convergence (40 → 160 couches : biais ≤ 0.008 ; pas/2 : 0.003 en moyenne), lois conformes à la doc,
  courbe en prédiction (0.068) sous le plancher (0.073), aucun biais moyen par phase (élastique, coude, plateau,
  densification) sur la phase A.
- Extrapolation refaite (v6.1 → v6.3) : 170 °C depuis 130 °C 0.087 → 0.069 ; 130 depuis 170 0.089 → 0.075 ;
  densités 0.089–0.115 → 0.085–0.086 ; H2 depuis H0 + H1 0.223 → 0.089 ; secs depuis H2 0.158 → 0.110 (seuil en
  butée, épaisseur 0.96 mm) ; pièces froides 0.094 → 0.069.
- Identifiabilité (v6.3) : incertitudes 0.2–6.5 % ; corrélations rapport caoutchouc/matrice en place −0.93,
  temps de fixation/part non collée −0.89.
- Incohérences : (1) bilan d'eau jamais validé — perte prévue inférieure de 2.4 points en moyenne aux pesées
  (H2 130 °C : 7.7 contre 13.2) ; une sortie de 5 min n'ajoute que 0.2 point. (2) La conclusion v6.3 « l'écart des
  planches denses n'est pas un effet de densité » est démentie : pente +1.1 (log-log, r = 0.40) du biais de plateau
  avec ρ0 à condition égale. (3) Fermeture des vaisseaux de chaque couche calculée avec ε_D de la couche 0 : option
  `vaisseaux_par_couche` (sans recalibration : maintiens 0.041 → 0.046, épaisseur 0.42 → 0.45 mm) — à activer à la
  prochaine recalibration. (4) Isotherme figée à 100 °C (connu). (5) Commentaire σ_v de `cellules.py` corrigé.
  (7) Diffusion de vapeur le long des vaisseaux inactive avec une seule population (fraction de vaisseaux nulle).
- Diagnostic : élastique la phase la moins bien rendue (RMS 0.091 ; H1 130 °C −0.085, H0 +0.04) ; maintien H1 170 °C
  0.10 (relaxation trop rapide au début : r(10 s) 0.42 prévu contre 0.58) ; reprise instantanée à l'ouverture après
  5 min de maintien 0.01–0.03 mm prévue contre 0.3–0.5 mm mesurée (module de déchargement apparent 10–50 MPa mesuré,
  250–520 MPa prévu) ; 2 mm/min : épaisseur −0.9 à −1.2 mm.
- Sensibilité : Tg sèche de la lignine ±15 °C → biais ±0.09 ; C_el ±20 % → 0.07 ; perméabilité ×/÷10 → eau 2 points,
  maintien 0.036 ; Ea de fixation ±20 % → épaisseur 0.31 mm ; temps d'observation 0.6 s / 60 s ×/÷2 → < 0.01.
  Sans effet : μ, Ea sous Tg, rapport sec/vapeur, h_air, durée de pose, fraction de vaisseaux.
- Pistes (sans recalibration) : temps selon la vitesse (option `temps_selon_vitesse`) rejeté (vitesses 0.125 → 0.149) ;
  contact rugueux : bon ordre de reprise mais indépendant du maintien (la reprise doit suivre la contrainte restante) ;
  isotherme prolongée : eau −2.8 → −2.0 points, courbe 0.064 → 0.070.
- Priorités : loi de déchargement des parois densifiées ; recalibration avec les corrections ; contrôle du bilan d'eau
  dans `valider`/`tout` ; mesures : pesées à la sortie, humidité à l'étuve, DMA, charge–décharge, pièces de densités
  variées, autre peuplier à l'aveugle.

## Livraison 6.4.0 — 14/12/2026 : améliorations testées sur les lacunes de l'audit

Demande : tester des améliorations sur les grosses lacunes (ouverture, densité, eau) ; ne livrer que ce qui améliore
le modèle ; intégrer la 6.3.3. Règle : validation croisée complète (3 plis + autres phases + autres vitesses), chaque
variante recalibrée. Outil : `outils/valider_variante.py` (validation d'une variante sans toucher la configuration).

| Variante (validation croisée) | Courbe A | Maintiens | Épaisseur | Remontée / suivi (mm) | Autres planches | Autres vitesses | Forme : pente plateau / remontée densif. |
|---|---|---|---|---|---|---|---|
| v6.3 (référence) | 0.068 | 0.042 | 0.41 | 0.55 / 0.74 | 0.223 | 0.125 | 0.335 / 0.047 |
| contacts non fixés, rugosité calibrée | 0.069 | 0.039 | 0.40 | 0.49 / 0.69 | 0.212 | 0.131 | 0.327 / 0.057 — rugosité en butée, 44 % entre plis |
| **contacts non fixés, rugosité 0.1 µm (retenu)** | **0.068** | **0.038** | **0.40** | **0.49 / 0.71** | 0.221 | 0.129 | **0.321** / 0.064 |
| densité porteuse κ = 0.5 | 0.065 | 0.042 | 0.41 | 0.61 / 0.75 | 0.196 | 0.140 | 0.373 / 0.051 |
| contacts 0.1 µm + densité κ = 0.5 | 0.065 | 0.039 | 0.40 | 0.51 / 0.69 | 0.196 | 0.144 | 0.350 / 0.066 |
| ε_D de chaque couche (vaisseaux) | 0.068 | 0.045 | 0.38 | 0.71 / 0.94 | 0.222 | 0.120 | — |

Retenu : option `contact_memoire` (contacts élastiques de Greenwood–Williamson dont seule la part liée à la mémoire
non fixée reste réversible ; la part fixée devient permanente, tableau `cperm` de l'intégrateur), rugosité fixée à
0.1 µm (bas de la plage publiée, HYP). Aucune constante calibrée de plus. Constantes recalibrées (pli « autres phases »
de 2026-12-14_134306_valider_contact01) : seuil 206.9 MPa, rapport 0.1608, k 7.168, f_m 0.416, τ_fix 4.62 s,
V* 0.691 nm³, spectre 1.320, part non collée 0.591. Plage d'épaisseur : 50 % / 80 % (± 0.25 / ± 0.5 mm) contre
54 % / 72 %. Seul critère de forme dégradé : remontée de densification 0.047 → 0.064.
Limite restante : après 5 min de maintien, reprise instantanée prévue 0.02–0.11 mm contre 0.28–0.52 mm mesurée.
Non retenus : densité porteuse (gain sur les planches denses, perte sur la planche légère B3a et la pente du plateau),
ε_D par couche (recouvrance bien moins bonne), temps selon la vitesse (audit).

### Décision du 14/12/2026 (après la 6.4.0) : retour au modèle 6.3 → version 6.3.4

Les gains des contacts non fixés sont du même ordre que ce que change une simple recalibration (maintiens ±0.003 entre
variantes), la courbe ne bouge pas et la forme de la fin de densification se dégrade, pour une variable d'état et deux
constantes hypothétiques de plus (rugosité, contrainte d'adhésion). Choix de l'utilisateur : garder le modèle le plus
simple. Modèle par défaut et constantes de la 6.3 rétablis ; `contact_memoire` reste disponible en option désactivée
(code, tests, validation `resultats/v6.3.4_2026-12-14_134306_valider_contact01`). Conclusion à retenir : la reprise
élastique rapide à l'ouverture ne s'explique pas par la seule élasticité des contacts ; il faut des essais de
charge–décharge pour en trouver l'origine.

## Livraison 6.5.0 — 22/12/2026 : cohérence physique d'abord

Demande : auditer le code et privilégier la cohérence du modèle. Hors du champ (choix de l'utilisateur) : chaleur
dégagée par l'écrasement, élargissement de la pièce. Règle : une correction physiquement certaine est gardée même si
l'écart monte un peu, tant que la courbe reste au niveau de la dispersion entre planches (0.073) ; un mécanisme
incertain doit améliorer la prévision ou il est retiré. Aucune donnée modifiée.

### E1 — Tests de cohérence sans mesure (`outils/coherence_v6.py`)

Neuf règles qu'un modèle physique doit respecter. La 6.3.4 en respectait 6 : deux modules caoutchoutiques pour la même
paroi (627 et 1113 MPa), plateau qui montait légèrement avec la température des plateaux, couche plus mince que sa
matière (−0.0155 h0). La 6.5.0 en respecte 9. Le test « température des plateaux » tolère 2 % (couches en série : le
cœur encore froid domine). Dernière correction : une couche déjà pleine qui reprend de l'eau gonfle et repousse ;
sans effet sur les 54 pièces.

### E2 — Corrections retenues

| Correction | Pourquoi |
|---|---|
| Un seul rapport caoutchouc/vitreux pour la matrice | une paroi n'a qu'un module caoutchoutique ; le rapport propre des hémicelluloses (0.01) en donnait deux |
| Seuil de paroi par la loi d'Eyring complète, avec le même V* que la vitesse et la relaxation | la rampe linéaire de la 6.3 avait sa propre constante (195 MPa) sans lien avec V* ; σ_0 déduit de la Tg sèche de la lignine (laissé libre : annulation entre 185 et 211 °C) |
| Un facteur commun f sur la sensibilité à l'eau de la lignine et des hémicelluloses | la 6.3 ne corrigeait que la lignine |
| Diffusion en travers du fil par la loi de Siau, calculée | remplace le facteur 10 choisi par balayage et le facteur 1/50 supposé ; vaut environ 30 fois l'eau liée seule, dans la zone plate du balayage (3 à 30) |
| Humidité qui migre d'une couche à l'autre pendant l'essai | absente jusque-là |
| Diffusion de la vapeur le long des vaisseaux | inactive par erreur (fraction de vaisseaux nulle) |
| Fermeture des vaisseaux avec le ε_D de chaque couche | la 6.3 prenait celui de la couche 0 |
| Isotherme prolongée au-delà de 100 °C | figée, elle surestime l'eau retenue (tremble à 160 °C : 0.39–0.74 % mesuré, 1.68 % figée, 0.34 % prolongée) |
| Retrait radial au séchage, retiré de ε_D | absent jusque-là |
| Déformation élastique sur l'épaisseur actuelle ; t/l exact de l'hexagone | approximations de la 6.3 |
| Raccord flambement/charnières d'exposant 2 | forme de l'écrasement des tubes au lieu d'un raccord numérique d'exposant 4 |
| Bilan de masse sur H1 et H2 | 11 des 16 pièces séchées à fond perdaient plus d'eau qu'elles n'en contenaient |
| Mécanosorption et spectre de fixation retirés | non identifiables avec ces essais |

### E3 — Calibration

V* gouvernant à la fois le seuil, la vitesse et la relaxation, la calibration par étapes n'avait plus de sens : les
6 constantes sont ajustées ensemble (étape « ensemble », échelles 0.04 / 0.05 / 0.30 mm). Le séchage est résolu par
fausse position au lieu de 45 bissections : deux fois plus rapide, résultat identique à 4·10⁻¹² près.

| Validation croisée (pièces jamais vues) | 6.3.4 | 7 constantes, n = 4 | 7 constantes, n = 2 | **6.5.0 (6 constantes)** | v5 | plancher |
|---|---|---|---|---|---|---|
| Courbe (log10) | 0.068 | 0.075 | 0.074 | **0.074** | 0.066 | 0.073 |
| Maintiens | 0.042 | 0.043 | 0.045 | **0.047** | 0.024 | 0.012 |
| Épaisseur après sortie (mm) | 0.41 | 0.32 | 0.29 | **0.28** | 0.40 | 0.30 |
| Recouvrance pendant la remontée (mm) | 0.55 | 1.07 | 1.07 | **1.27** | 0.27 | 0.17 |
| Recouvrance pendant le suivi (mm) | 0.74 | 0.98 | 1.10 | **1.29** | 0.36 | 0.35 |
| Autres planches, courbe / épaisseur | 0.223 / 0.65 | 0.215 / 0.58 | 0.214 / 0.63 | **0.214 / 0.65** | | |
| Autres vitesses, courbe / épaisseur | 0.125 / 0.84 | | | **0.120 / 0.49** | | |
| Eau perdue contre pesées (points, biais / RMS) | −2.75 / 3.39 | | | **−1.25 / 2.41** | | |
| Épaisseur dans ± 0.25 mm / ± 0.50 mm | 54 % / 72 % | | | **74 % / 94 %** | | |

| Extrapolation : courbe / épaisseur (mm) | 6.3.4 | 6.5.0 |
|---|---|---|
| Plateaux 170 °C depuis 130 °C | 0.069 / 0.26 | 0.080 / 0.23 |
| Plateaux 130 °C depuis 170 °C | 0.075 / 0.61 | 0.097 / 0.36 |
| Planches denses depuis légères | 0.085 / 0.51 | 0.087 / 0.32 |
| Planches légères depuis denses | 0.086 / 0.40 | 0.085 / 0.23 |
| H0 depuis H1 et H2 | 0.069 / 0.57 | 0.063 / 0.34 |
| H2 depuis H0 et H1 | 0.089 / 0.24 | 0.124 / 0.21 |
| H0 et H1 depuis H2 | 0.110 / 0.96, une constante en butée | 0.107 / 0.33, aucune butée |

Bilan honnête : la courbe perd 0.006 et passe tout juste au-dessus de la limite fixée (0.073) ; elle s'extrapole moins
bien en température et vers H2. L'épaisseur est meilleure partout, l'eau aussi, avec 6 constantes au lieu de 9. Le
déroulement de l'ouverture est nettement moins bon : sans maintien, H0 et H1 reviennent trop tard (0.1 à 1.3 mm pendant
la remontée contre 1.8 à 2.9 mm) et H2 trop tôt (5 mm contre 3.3 mm). Constantes écrites : pli « autres phases » (54
pièces) de `2026-12-22_172220_valider`.

Identifiabilité : incertitudes 0.3 à 3 % ; r et f_m se compensent (−0.93), les autres paires ne dépassent pas 0.70. Entre
plis : 1 à 3 % pour V*, f et k_c, 16 % pour τ_180, 21–22 % pour r et f_m. Maillage : 40 couches à 0.003 au plus.

### E4 — Testé le 22/12 et non retenu (en échantillon, 54 pièces, chaque variante recalibrée)

- Viscoélasticité à mémoire (éléments de Maxwell par constituant) : courbe 0.075 → 0.083, autres vitesses 0.132 →
  0.150. L'écoulement d'Eyring décrit déjà cette relaxation : elle serait comptée deux fois. Option gardée, désactivée.
- Échanges de chaleur et d'eau par les bords latéraux : eau mieux prévue, courbe 0.077 → 0.084. Code retiré.
- Refroidissement pendant 10 s de transfert vers la presse : aucun effet. Code retiré.
- Seuil à déformation constante (2.7 %) : étape intermédiaire, remplacée par la loi d'Eyring.
- Recouvrance au rythme WLF : courbe 0.103, maintiens 0.129.
- Contacts non fixés (`contact_memoire`) : gains négligeables. Raccord d'exposant 1 : recouvrance 1.58 mm.
- Perméabilité 10⁻¹² et 10⁻¹³ m² : biais d'eau −4.0 et −6.5 points contre −1.5 à 10⁻¹¹ : les pesées confirment la
  valeur publiée.

### E5 — Corrections de texte

- Les k de Kwei publiés (10 et 13) viennent d'essais sur du BOIS (Kelley et al. 1987), pas sur des polymères isolés :
  textes corrigés ; `lignine_k_isolee` s'appelle `lignine_k_publie`.
- La constante « fixation » décrit le relâchement de la contrainte stockée (Yan et al. 2011 : essais de relaxation), 40
  fois plus rapide que la fixation permanente d'Inoue et al. 1993 : le modèle ne prévoit pas la reprise dans l'eau.
- Constantes inutilisées par défaut marquées « inactive » dans `config/materiau_v6.json`.
- `valider` et `tout` affichent maintenant l'eau perdue contre les pesées. `tests/test_v65.py` ajoute 7 tests (41 au
  total).

À faire en priorité : masses à l'étuve et délai pesée–presse ; DMA à 9 et 17 % ; charge–décharge du bois densifié (loi
d'ouverture). Le dépôt de l'application (v2.0.0) contient toujours le modèle 6.3.4.

## Livraison 6.6.0 — 22–23/12/2026 : lire les sources, puis extrapoler

Demande : lire les articles avant de justifier, dire ce qui est déduit, et viser l'extrapolation, qui prouve qu'un modèle
physique tient. Confirmé par l'utilisateur : cernes parallèles aux plateaux (compression radiale) ; passage de la pesée à
la presse considéré instantané ; masses à l'étuve pas encore disponibles. Aucune donnée modifiée.

### F1 — Ce que les textes disent vraiment (corrections de nos justifications)

- Module en radial : l'exposant 2 (E* ∝ ρr²) était attribué au chapitre « bois » de Gibson & Ashby. Les cours de L. Gibson
  donnent un exposant 3, Kamke & Kutnar 2010 aussi (éq. 4), Borrega & Gibson 2015 un mélange de 1 et de 3 (p. 82).
  L'exposant 2 est donc un choix du modèle (PROP), pas une valeur publiée pour le bois.
- Inoue et al. 1993 : la fixation est attribuée à la plastification, « not by degradation of the hemicelluloses » (p. 225).
  8 min sous vapeur à 180 °C, 20 h à sec (p. 227–228), pour la reprise dans l'eau : une autre grandeur que τ_180.
- Kelley et al. 1987 : l'eau perdue pendant les essais n'était pas mesurée ; au-dessus de 15 % leurs Tg tombent sous
  celles du bois saturé (Jakes et al. 2019, p. 30). f < 1 est donc attendu, et non seulement ajusté.
- Bergander & Salmén 2002 (tab. I, p. 152) donnent les modules des polymères DANS la paroi, en travers : lignine 2.0 GPa,
  hémicelluloses 3.5 ou 1.4 GPa (deux estimations), cellulose 27.2 GPa, à 12 %.
- Wolcott, Kasal, Kamke & Dillard 1989 (AMD 99:53–60, résumé) et Wolcott 1989 (thèse, ch. 4) traitent déjà le bois
  comprimé en travers comme une mousse.
- Placet et al. 2007 (tab. 1–3) et 2008 (tab. 2), lus dans leur PDF : pic de tan δ du peuplier saturé en radial 74 et
  78 °C à 0.1 Hz ; module divisé par 2.9 à 3.7 entre 5 et 90 °C ; chêne 153 → 88 MPa entre 100 et 135 °C.

### F2 — Diagnostic

- Densité : à condition égale, la contrainte mesurée suit ρ0 à la puissance 1.4 ± 0.4 (10 % de déformation) à 2.3 ± 0.3
  (50 %) ; les lois du nid d'abeilles donnaient 3.1 à 3.6. D'où le biais ± 0.05 sur les planches denses et légères.
- Paires de constantes : r et f_m se compensaient (−0.93) ; l'une des deux était superflue.
- Eau : une loi de vitesse du premier ordre sous-estime la perte aux temps courts, quand seuls les bords sèchent.

### F3 — Corrections retenues

| Correction | Statut | Source |
|---|---|---|
| Effondrement par les lois des solides à cellules ouvertes : 0.05 Es ρr², 0.3 σ_ys ρr^1.5, rappel 0.05 E_N ρr² (option `effondrement`) | LIT pour les lois, PROP pour leur emploi au bois radial | Gibson & Ashby 1997 (cours MIT 3.054, L7 et L16) ; Wolcott 1989 |
| Modules de la matrice pris dans la paroi ; facteur f_m supprimé | LIT ; moyenne des deux cas d'hémicelluloses : PROP | Bergander & Salmén 2002 |
| Diffusion 1.5 fois plus rapide dans l'épaisseur (option `diffusion_radiale`) | LIT ; orientation MES | Suchomelová et al. 2019, p. 9792 |
| Bords secs, milieu humide (option `diffusion_temps_courts`) : M est l'humidité du milieu, les bords ne comptent que dans le bilan d'eau | LIT (solution exacte) ; absence d'effet mécanique : PROP | Crank 1975, éq. 4.17–4.18 |

5 constantes ajustées au lieu de 6 : V* 0.797 nm³, r 0.0958, f 0.692, τ_180 15.8 s, k_c 0.569 (pli « autres phases »,
54 pièces, `2026-12-22_232818_valider`). Écart entre plis : 4, 1, 2, 15 et 1 % (6.5.0 : 3, 21, 1, 16, 3, et 22 % pour f_m).

### F4 — Résultats

| Validation croisée (pièces jamais vues) | 6.5.0 | **6.6.0** | v5 | plancher |
|---|---|---|---|---|
| Courbe (log10) | 0.074 | **0.070** | 0.066 | 0.073 |
| Maintiens | 0.047 | **0.047** | 0.024 | 0.012 |
| Épaisseur après sortie (mm) | 0.28 | **0.29** | 0.40 | 0.30 |
| Recouvrance pendant la remontée (mm) | 1.27 | **1.25** | 0.27 | 0.17 |
| Recouvrance pendant le suivi (mm) | 1.29 | **1.24** | 0.36 | 0.35 |
| Eau perdue contre pesées (points, biais / RMS) | −1.2 / 2.4 | **−0.8 / 2.0** | | |
| Autres planches, courbe / épaisseur | 0.214 / 0.65 | **0.197 / 0.63** | | |
| Autres vitesses, courbe / épaisseur | 0.120 / 0.49 | **0.136 / 0.48** | | |
| Épaisseur dans ± 0.25 mm / ± 0.50 mm | 74 % / 94 % | **67 % / 94 %** | | |

| Extrapolation : courbe / épaisseur (mm) | 6.3.4 | 6.5.0 | **6.6.0** | v5 (courbe) |
|---|---|---|---|---|
| Plateaux 170 °C depuis 130 °C | 0.069 / 0.26 | 0.080 / 0.23 | **0.080 / 0.25** | 0.077 |
| Plateaux 130 °C depuis 170 °C | 0.075 / 0.61 | 0.097 / 0.36 | **0.091 / 0.34** | |
| Planches denses depuis légères | 0.085 / 0.51 | 0.087 / 0.32 | **0.072 / 0.32** | |
| Planches légères depuis denses | 0.086 / 0.40 | 0.085 / 0.23 | **0.068 / 0.25** | |
| H0 depuis H1 et H2 | 0.069 / 0.57 | 0.063 / 0.34 | **0.057 / 0.32** | 0.083 |
| H2 depuis H0 et H1 | 0.089 / 0.24 | 0.124 / 0.21 | **0.091 / 0.22** | 0.308 |
| H0 et H1 depuis H2 | 0.110 / 0.96 | 0.107 / 0.33 | **0.098 / 0.44** | 0.122 |
| **Moyenne** | 0.083 / 0.51 | 0.092 / 0.29 | **0.080 / 0.31** | |

Ces 7 tests ont servi à choisir la forme du modèle : ils ne sont plus aveugles pour la forme, seulement pour les
constantes. À dire dans le mémoire.

Validation externe, rien d'ajusté (`python main.py externe`) : peuplier baumier à 20 °C (Huang et al. 2020) à 2 % près de
2 à 12 % d'humidité, 15 % trop haut à 17 % ; à 55–125 °C, mesures proches du cas « séché à l'air chaud » (l'article ne
dit pas l'humidité pendant la chauffe). Peuplier hybride sous vapeur (Kamke & Kutnar 2010) : juste à 150 °C, environ deux
fois trop haut à 160 et 170 °C. Tremble (Tabarsa & Chui 2001) : deux fois trop haut, densité non donnée. Placet et al.
2007 : pic de tan δ à 86 °C au lieu de 74–78 ; module divisé par 6.3 au lieu de 2.9–3.7.

Cohérence : 9/9. Tests : 46 réussis. Maillage : 40 couches à 0.003 au plus.

### F5 — L'eau et le cœur : ce que les pesées disent sans le modèle

- H2 à 130 °C sans maintien : 10.2 points perdus, 5.3 prévus. La chaleur donnée par les plateaux ne peut en évaporer
  qu'environ 6. Environ 4 points ont une autre origine : masse sèche estimée, ou chaleur stockée dans la pièce.
- Pièces du même échantillon, maintien 0 contre 10 min : il restait au moins 5.6 points (130 °C) et 7.3 points (170 °C)
  dans la pièce à la fin de la charge. Après 5 min à 170 °C, 0 à 2 % en moyenne : le cœur est sec.
- H2 à 130 °C sans maintien : 7.6 % en moyenne ; le cœur est entre 7.6 et 19 %. Le modèle prévoit 19 %. C'est une
  prévision, pas une mesure : thermocouple au cœur ou découpe en tranches.

### F6 — Testé et non retenu (extrapolation, moyenne des 7 tests, 20 couches ; 6.5.0 : 0.087 ; 6.6.0 : 0.078)

- Nid d'abeilles et rayons en parallèle (Borrega & Gibson 2015) : 0.082, mais épaisseur 0.54 mm et maintiens 0.074.
- Rapport caoutchouc/vitreux propre aux hémicelluloses : 0.088.
- Paroi vitreuse affaiblie par l'eau (Nissan 1977, cellulose et papier) : 0.106.
- f fixé à 0.79 (déduit de Placet et al. 2007) : 0.100 à 0.113.
- Transition étalée comme en DMA (β = 0.21 à 0.4) : 0.112 à 0.118.
- Bords chauffés par l'air de l'enceinte : 0.114.
- Séchage des bords appliqué à toute la couche : 0.124 (0.25 sur le test H2) ; d'où la séparation milieu/bords.
- Sans la correction du séchage des bords, le reste identique ou presque : 0.077, soit autant que la version retenue (l'écart est
  sous le bruit). La correction est gardée parce qu'elle est physiquement certaine et améliore l'eau (biais −1.2 → −0.8 point).

Identifiabilité (5 constantes, `IDENTIFIABILITE.md`) : incertitudes de 0.2 à 2.1 % ; plus forte corrélation −0.70 (r et k_c),
contre −0.93 en 6.5.0. Aucune paire ne se compense plus.

### F7 — Vérifications du 23/12/2026 (modèle inchangé, document complété)

- **Loi des cellules seule** (6.6.0, 7 tests, 20 couches, constantes recalibrées) : nid d'abeilles 0.082, cellules ouvertes
  0.078. Densité : 0.084 → 0.072 (denses) et 0.081 → 0.067 (légères), biais ± 0.049 → ± 0.022. Par planche, intervalles à 95 % :
  −0.010 [−0.017 ; −0.002] et −0.013 [−0.018 ; 0.000]. Température et humidité : pas de différence nette. Épaisseur 0.30 / 0.31 mm,
  maintiens 0.047 / 0.048. Fichiers : `resultats/extrapolations_v66/V660_nid.json` et `V660_mousse.json`.
- **Poids des constantes ajustées** (54 pièces, 20 couches, rien de recalibré ; courbe / épaisseur) : les cinq ajustées
  0.068 / 0.28 ; V* publié 0.83 : 0.069 / 0.29 ; f = 0.79 seul : 0.135 / 0.42 ; r = 0.066 seul : 0.114 / 0.64 ; V*, f et r de la
  littérature : 0.233 / 0.43 (contrainte environ 1.6 fois trop faible) ; τ_180 = 200 s seul : 0.068 / 2.50 ; k_c = 0 ou 1 seul :
  0.070 / 2.81 et 0.078 / 3.70 ; aucune ajustée : 0.21 à 0.26 / 2.8 à 7.3. La courbe est surtout physique ; l'épaisseur
  dépend de τ_180 et k_c.
- **V* ne dépend pas du départ** : calibration relancée depuis 0.3, 0.5, 2.0 et 3.0 nm³ → 0.799, 0.797, 0.799, 0.798. Les autres
  constantes reviennent aussi aux mêmes valeurs. V* reste ajusté (décision de l'utilisateur) : l'accord à 4 % avec 0.83 nm³
  (Hung et al. 2019) est un argument.
- **Critère de choix du modèle** (décision de l'utilisateur) : cohérence des lois et extrapolation, pas la meilleure
  reproduction des essais de calibration.
- **Ordre des mesures** : rayons X d'une pièce H0 déjà densifiée avant l'étuve, masses à l'étuve, DMA, puis essais de presse.

## Livraison 6.7.0 (23/12/2026) : étude d'ablation, modèle inchangé

Demande de l'utilisateur : retirer une brique, garder le reste, voir ce que chacune apporte, avec une commande à lancer soi-même.
Commande `python main.py ablation` (`densif6/analyse/ablation.py`). Lois, constantes et résultats de la 6.6.0 inchangés : les
70 pièces donnent les mêmes nombres, à la dernière décimale. Le code reçoit 8 interrupteurs (chaleur d'évaporation, séchage,
fermeture des vaisseaux, migration, flambement, charnières, sensibilité à la vitesse, seuil thermique), en place par défaut.

Méthode : 29 briques, 54 pièces de la phase A, 20 couches ; trois niveaux (constantes inchangées ; recalibrées sans la brique ;
7 tests d'extrapolation). Bruit : intervalle à 95 % de la différence par tirage des 18 planches. Règles de verdict écrites avant
les résultats (25 % : indispensable ; 5 % : utile).

Résultats (`resultats/v6.7.0_…_ablation/ABLATION.md`) :
- **17 indispensables** : gradient de température, chaleur d'évaporation, séchage, Darcy, eau → Tg, facteur f, deux polymères,
  ramollissement, raideur r, seuil thermique, charnières, contact, sensibilité à la vitesse, mémoire, fixation, effet de la
  chaleur sur la fixation, collage.
- **8 utiles** : pose, bords secs, fermeture des vaisseaux, isotherme prolongée, flambement, densité par pièce, retrait, effet
  de la vapeur sur la fixation. En extrapolation : fermeture 0.078 → 0.101 (H2 : 0.092 → 0.224), flambement 0.097, densité 0.092.
- **4 sans effet mesurable** : migration entre couches, profil d'humidité initial, diffusion radiale × 1.5 (même retirées
  ensemble : 0.077 en extrapolation), et la loi des cellules ouvertes en moyenne (son apport porte sur la densité, section F7).
- La sensibilité à la vitesse est prouvée par les maintiens (0.046 → 0.128), pas par les essais à 2 et 200 mm/min (0.138 / 0.140).
- 12 variantes perdent au moins un des 9 tests de cohérence.

Deux erreurs trouvées et corrigées en route :
- r presque nul (0.001) : une couche s'écrase totalement, division par zéro. La brique est réduite à r = 0.01. Une variante
  incalculable est maintenant signalée sans bloquer les autres.
- sensibilité à la vitesse × 0.01 : le calcul implicite n'a plus une seule solution, la contrainte tombe à zéro (courbe 0.50,
  faux). Avec × 0.1, le calcul est sain (0.069). Toute contrainte qui perd plus de 20 % d'un pas à l'autre est maintenant
  détectée (« calcul instable ») ; aucune variante recalibrée n'est concernée. Sans recalibration, deux le sont (r et contact).

À décider par l'utilisateur : désactiver ou non les trois briques sans effet (migration, profil, diffusion radiale). Non fait.
