# Modèle physique v6 — résumé (version 6.3)

Modèle 1D de la densification THM du peuplier : chaque équation est une **loi de conservation** ou un
**mécanisme réel** du bois. Il prédit l'essai entier depuis les seules conditions initiales d'une pièce (et, si elles
sont connues, ses pesées de conditionnement) : pose, charge σ(ε), maintien r(t), remontée, suivi à 200 N, épaisseur
10 s après la sortie.

Légende : 🔵 [LIT] littérature · 🟣 [DER] dérivé · 🟠 [PROP] proposition (raisonnement propre, hors références) ·
⚪ [HYP] hypothèse · 🟤 [MES] mesuré · 🟢 [CAL] calibré (grandeur physique mesurable).
« 🔎 » : page ou valeur exacte à relever dans le texte. Toutes les valeurs, avec source et raison :
`config/materiau_v6.json`. Chemin parcouru et décisions : `JOURNAL_V6.md`.

---

## 1. Le système

- **Pièce** : une coordonnée, l'épaisseur, en coordonnée matérielle (couches à masse sèche conservée). Maillage de
  **Tchebychev** 🟣, avec des couches resserrées près des plateaux, là où le gradient de température est fort et où
  l'effondrement commence. 40 couches (v6.3) : courbe à ≤ 0.009 en log10 d'un calcul à 160 couches. Aucune
  longueur interne arbitraire : l'effondrement s'initie dans une bande d'une rangée de cellules (Papka & Kyriakides
  1994 🔵), bien plus mince qu'une couche.
- **Entrées** 🟤 : e0, L0, W0, ρ0, M0 (voir « Humidité »), T initiale, T des plateaux, vitesse, maintien, taux visé
  (0.60) ; **pesées datées** du conditionnement (facultatives).
- **Profil d'humidité initial** 🔵 (`physique/conditionnement.py`) : diffusion de Fick dans l'épaisseur pendant le
  conditionnement, D = f × D_eau liée(T, M), D_eau liée = 7·10⁻⁶ exp(−(38 500 − 290 M%)/RT) m²/s (Siau 1984 🔎) ; f = 10
  🟢 : la vapeur des lumens domine le transport transverse d'un bois léger à 95 °C (v6.3 : sans elle, profil trop marqué
  et plateau trop pentu).
- **Humidité** 🟤 : par pièce si la masse anhydre est mesurée à l'étuve ; sinon (H1/H2) moyenne de l'échantillon
  (≈ 1.4 point de bruit de pesée par pièce). L'humidité de surface
  est déduite de chaque pesée (inversion exacte) ; aucune constante. Une pièce séchée la veille a un cœur plus
  humide (D8a.2 : 20 % au centre, 11 % en face, 16.6 % en moyenne).
- **Protocole** 🟤 : pose 35 s sur le plateau inférieur, charge, maintien, remontée à 20 mm/min jusqu'à 200 N, suivi
  60 s à 200 N, sortie à l'air (20 °C), pied à coulisse 10 s plus tard. Presse : 100 kN/mm ⚪.
- **Dimensions** : elles n'entrent que par la conduction (e0) et la sortie de la vapeur (L, W) ; aucune constante ne
  dépend de la taille (`python main.py dimensions`).

## 2. Trois bilans, résolus ensemble à chaque pas (`resolution/integrateur.py`)

**Énergie** : conduction implicite entre couches ; k et c du Wood Handbook 2010 🔵 avec la masse volumique actuelle
de la couche ; plateaux : contact parfait ⚪ ; air : h = 20 W/m²K ⚪ ; chaleur de désorption prise à la couche.

**Eau** : équilibre eau liée ⇄ vapeur (Hailwood–Horrobin 🔵, figée à 100 °C ⚪ ; prolongement au-delà testé et non
retenu). La vapeur sort vers les bords : Darcy au-delà de 1 atm (perméabilité longitudinale du peuplier 🔵) et
diffusion (Schirmer 🔵) par la porosité ouverte, premier mode dans le plan L × W 🟣 ; les cellules écrasées ferment le
passage (débit ∝ ouverture³ 🔵) ; bilan implicite couplé à l'énergie. ⚠ Avec une seule population de cellules
(défaut), la diffusion le long des vaisseaux est inactive (fraction de vaisseaux nulle dans le calcul). ⚠ Bilan d'eau
non validé jusqu'au 14/12 : la perte prévue pendant l'essai est inférieure de 2.4 points en moyenne à celle des
pesées (H2 : 3 à 5 points) ; part due au délai avant pesée et à la dégradation inconnue.

**Équilibre** : même contrainte dans toutes les couches, en série avec la presse.

## 3. La paroi, depuis ses trois constituants

- **Tg** de la lignine et des hémicelluloses, abaissées par l'eau (Kwei 🔵). k de la lignine en place : **🟢 7.2**
  (littérature 6–14) ; mesurable par DMA à plusieurs humidités.
- **Mobilité** τ(T*) : WLF au-dessus de Tg (C1 = 17.44, C2 = 51.6 🔵), Arrhenius en dessous, τ(Tg) = 100 s 🔵.
- **Module transverse** : cellulose (27.2 GPa 🔵) dans la matrice (Halpin–Tsai 🔵). Chaque constituant relaxe
  (Debye 🟠) de son module vitreux vers son module caoutchoutique en place selon le temps d'observation :
  E(T*, t) = E_r + (E_g − E_r)/(1 + t/τ(T*)), avec t = 0.6 s (élastique) et 60 s (effondrement) 🟣.
  - **Matrice en place 🟢** : le module vitreux de la matrice dans la paroi est ≈ 0.42 fois celui des lignines et
    hémicelluloses isolées (Cousins). La paroi vitreuse vaut alors quelques GPa en travers, du même ordre que
    Bergander & Salmén 2002 🔵. Mesurable par nano-indentation transverse.
  - Rapport caoutchouc/vitreux : **lignine 🟢 0.16** (a priori 0.3, Salmén 1984) ; **hémicelluloses en place 🔵 0.01**
    (Cousins 1978 : leur module chute de près de 3 ordres de grandeur avec l'eau). Le rappel à long terme du réseau
    réticulé garde un rapport commun. Mesurable par DMA du bois à plusieurs humidités.
- **Seuil d'écoulement** (charnières plastiques) : décroît linéairement avec T jusqu'à Tg comme dans un polymère
  vitreux (Eyring 🔵). Seuil à T* = −100 °C : **🟢 ≈ 195 MPa** ; mesurable par micro-compression de paroi.

## 4. Les cellules (`physique/cellules.py`)

Nid d'abeilles chargé dans son plan (Gibson & Ashby 1997 🔵), t/l = (√3/2) ρr :
- **élastique** : E* = Es(0.6 s) ρr². En direction radiale, les rayons raidissent la structure 🔵 (GA ch. 10 🔎).
  ⚠ Cela suppose une compression radiale ;
- **effondrement** : le plus faible du flambement élastique (0.22 Es (t/l)³ 🔵) et des charnières plastiques
  ((2/3) σ_ys (t/l)² 🔵) plus le rappel du réseau caoutchoutique 🟠 ;
- **contact des parois** : σ_d = (σ_c/D) x/(ε_D − x), D = 2.3 🔵, ε_D = 1 − ρr(1 + M ρs/ρw) 🟣 (α = 1, non calibré).

**Deux parts dans la résistance** (Boyce, Parks & Argon 1988 🔵, appliqué au bois 🟠) : dissipative (charnières,
définitive) et élastique stockée σ_B (la **mémoire**). Écoulement d'Eyring dans les deux sens 🔵, sous σ − σ_B.
- **Travail d'activation constant** 🟠/🔵 : V*·σ_paroi ≈ 13 k_B T, d'où σ_v = C σ_c avec C = k_B T/(V* · 100 MPa).
  La sensibilité à la vitesse est la même pour tous les états, comme le montrent les maintiens mesurés.
  V* : **🟢 0.74 nm³**, du même ordre que la valeur publiée pour le bois (0.83 nm³, Hung et al. 2019 🔵) ; mesurable
  par sauts de vitesse.

## 5. Mémoire de forme : un seul mécanisme pour le maintien ET l'ouverture

- Seule la **part élastique** de chaque incrément d'écrasement est stockée ; le reste est dissipé.
- **Collage** 🟠 : quand les parois se touchent (contacts de densification ET parois opposées d'une cellule
  effondrée), une part se colle par liaisons hydrogène ; la part non collée **🟢 ≈ 0.59** est la seule constante
  propre à l'ouverture (v5 : 7 constantes). Mesurable par des essais de recouvrance libre.
- **Fixation** 🔵/🟠 : la mémoire non collée s'efface par scission et reformation des liaisons du réseau, plus vite
  avec l'eau et la chaleur : 1/τ = a_w/τ_vap(T) + 1/(120 τ_vap(T)), Ea = 81 kJ/mol 🔵. Les liaisons n'ont pas toutes
  la même énergie : **spectre log-normal** de 3 modes 🔵 (origine classique de la relaxation en exponentielle étirée).
  Temps à 180 °C sous vapeur **🟢 ≈ 5 s** ; largeur du spectre **🟢 ≈ 1.2** (écart-type de ln τ).
  Pendant le maintien, la fixation relaxe la contrainte ; à l'ouverture, la mémoire restante ramène la pièce. La
  recouvrance qui suit la force restante (constat du v5, corrélation 0.96) en est une conséquence.
- **Couches vitreuses** : mémoire « gelée » (seuil dissipatif élevé) ; les couches humides reprennent leur forme.
- **Mécanosorption** 🔵 : non identifiable avec ces essais, figée à 0.1 ⚪.

## 6. Calibration et validation

8 constantes ajustées par moindres carrés, toutes des grandeurs physiques mesurables, chacune sur la partie de l'essai
qu'elle gouverne (presses de la phase A seulement, aucune constante par groupe), plus 1 constante choisie par balayage
(facteur de diffusion transverse = 10, parmi 1 / 3 / 10 / 30) :
1. **charge** : seuil de paroi, rapport caoutchouc/vitreux, k de la lignine, matrice en place ;
2. **maintien** : temps de fixation, largeur du spectre, V* ;
3. **ouverture** : part non collée ;
4. **conditionnement** (balayage, v6.3) : facteur de diffusion transverse.

| Validation croisée (54 pièces jamais vues) | v6.0 | v6.1 | **v6.3** | v5 (E14) | plancher |
|---|---|---|---|---|---|
| Courbe (RMS log10 σ) | 0.098 | 0.087 | **0.068** | 0.066 | 0.073 |
| Pente du plateau (forme) | — | 0.61 | **0.335** | 0.335 | — |
| Maintiens (RMS r) | 0.050 | 0.036 | 0.042 | 0.024 | 0.012 |
| Épaisseur après sortie (mm) | 1.20 | 0.43 | 0.41 | 0.40 | 0.30 |
| Constantes ajustées (écart entre plis) | 6 (0–21 %) | 8 (1–14 %) | **8 (0–11 %) + 1 par balayage** | 18 (1–33 %) | — |

**Épaisseur donnée en plage** : prévue ± 0.25 mm (variation ventre/côtés d'une pièce). Pièces jamais vues : 54 % dans la
plage, 72 % à ± 0.5 mm (`python main.py intervalles`). Maillage : 40 couches (convergé à ≤ 0.009).

Autres planches (phases B, C) : les pièces H0 et H1 conditionnées normalement sont prévues à 0.05–0.12 en log10 (audit du 14/12).
Tests d'extrapolation refaits en v6.3 (audit du 14/12, conditions jamais vues, `python main.py extrapoler`) :
température 0.069–0.075 (v6.1 : 0.087–0.089), densité 0.085–0.086 (0.089–0.115), pièces froides 0.069 (0.094),
humidité 0.089 pour H2 prévu depuis H0 + H1 (0.223) et 0.110 pour H0 + H1 depuis H2 (0.158, seuil en butée).
Identifiabilité (v6.3) : 8 constantes, incertitude 0.2–6.5 % ; deux paires se compensent : rapport caoutchouc/vitreux
et matrice en place (−0.93), temps de fixation et part non collée (−0.89) (v6.1 : ≤ 0.73).

## 7. Briques testées et rejetées (règle : la courbe ne se dégrade pas et la forme s'améliore)

Deux populations de cellules (vaisseaux puis fibres) · dispersion des épaisseurs de paroi · densification de Gibson &
Ashby (plateau plat puis blocage divergent) · dispersion de la densité locale sur le blocage · transition vitreuse large
(spectre de relaxation) · hémicelluloses sans relaxation · recouvrance au rythme
de la mobilité WLF · contact rugueux des parois (Greenwood–Williamson) · relaxation du réseau au rythme de la
mobilité · isotherme prolongée au-delà de 100 °C · module élastique en ρr³. Toutes restent disponibles en option
(`config/modele.json`), avec leur résultat dans le journal.

Testées le 14/12/2026 et non retenues (validation croisée, chaque variante recalibrée ; détail dans le journal) :
contacts élastiques non fixés (option `contact_memoire` : maintiens 0.042 → 0.038, recouvrance pendant la remontée
0.55 → 0.49 mm, courbe inchangée, forme de la fin de densification moins bonne — gains trop faibles pour un mécanisme et
deux constantes non mesurées de plus) ; densité porteuse à κ = 0.5 fixé ; ε_D de chaque couche pour les vaisseaux.

Aussi rejetée en v6.3 : densité « porteuse » (ρr ∝ ρ0^κ ; κ instable entre plis). Audit du 14/12 : l'écart reste
pourtant un effet de densité — à condition égale, l'écart du plateau croît avec ρ0 (pente +1.1 en log-log, r = 0.40) :
la contrainte d'effondrement suit trop fortement ρr. Une loi de densité du bois réel demande des pièces de densités
variées pour être fixée.

## 8. Limites connues

- **Ouverture** : la recouvrance pendant la remontée et le suivi reste 2 fois moins bien prévue qu'au v5 (0.55 /
  0.74 mm contre 0.27 / 0.36 mm). L'épaisseur finale, elle, est presque au niveau du v5.
- **Coude** : critère de forme le moins bien rendu (0.138 contre 0.103 au v5), surtout pour H1.
- **Audit du 14/12/2026** (`outils/audit_v6.py`, `outils/sensibilite_v6.py`) : reprise instantanée à l'ouverture après
  maintien presque nulle dans le modèle (0.01–0.03 mm contre 0.3–0.5 mm après 5 min) — module de déchargement du
  bois densifié environ 13 fois trop raide ; fermeture des vaisseaux de chaque couche calculée avec le ε_D de la
  couche 0 (correction en option `vaisseaux_par_couche`, à activer à la prochaine recalibration) ; constantes de
  littérature les plus influentes : Tg sèche de la lignine, C_el, perméabilité. Rapport : document « Audit du
  modèle v6 ».
- **Raideur initiale des pièces H1** (≈ 10 %, 95 °C) trop basse : à 9 %, le bois réel perd peu de raideur entre 20 et
  95 °C ; aucune loi de paroi testée ne le reproduit sans dégrader H2 (→ DMA).
- **Pièces conditionnées en 1–2 jours** (H2 des autres phases) : encore trop raides ; leur histoire réelle (durées
  exactes, heure de l'essai) n'est pas assez connue.
- **Sens de compression** supposé radial ; isotherme figée à 100 °C ; fixation à 180 °C bien plus rapide que la
  fixation « à l'eau bouillante » publiée (critère différent).
- **Une seule essence, un seul lot.** Toutes les entrées propres à l'arbre sont mesurables (densité, Tg, modules) ;
  seuls des essais sur un autre peuplier prouveront la transférabilité.

## Mesures qui transformeraient des constantes calibrées en mesures

DMA du bois à plusieurs humidités (k, rapport caoutchouc/vitreux) · nano-indentation transverse de la paroi (matrice
en place) · micro-compression de paroi (seuil) · sauts de vitesse (V*) · relaxation à plusieurs températures
(fixation, spectre) · recouvrance libre (part non collée) · densitométrie X (profil en U prévu pour H0) · pesées
datées et heure de l'essai (profil d'humidité).

## Sources

Angell 1995, Science 267:1924 · Armstrong & Kingston 1960, Aust. J. Appl. Sci. 11:257 · Back & Salmén 1982, Tappi
65(7):107 · Balatinecz & Kretschmann 2001, Poplar Culture in North America, ch. 9 · Bergander & Salmén 2002, J. Mater.
Sci. 37:151 · Boyce, Parks & Argon 1988, Mech. Mater. 7:15 · Cousins 1976, Wood Sci. Technol. 10:9 ; 1978, 12:161 ·
Dwianto et al. 1996, Wood Res. 83 · Gibson & Ashby 1997, Cellular Solids, 2e éd. · Greenwood & Williamson 1966, Proc.
R. Soc. A 295:300 · Grossman 1976, Wood Sci. Technol. 10:163 · Halpin & Kardos 1976, Polym. Eng. Sci. 16:344 · Hung,
Wu & Wu 2019, Polymers 11:1215 · Inoue et al. 1993, Wood Fiber Sci. 25:224 · Kelley, Rials & Glasser 1987, J. Mater.
Sci. 22:617 · Kutnar et al. 2013, Wood Sci. Technol. (doi 10.1007/s00226-012-0496-5) · Lindsey & Patterson 1980, J.
Chem. Phys. 73:3348 · Navi & Heger 2004, MRS Bull. 29:332 · Navi & Sandberg 2012, Thermo-Hydro-Mechanical Processing
of Wood · Papka & Kyriakides 1994, J. Mech. Phys. Solids 42:1499 · Placet et al. 2007 · Salinas et al. 2022,
BioResources 17:1047 · Salmén 1984, J. Mater. Sci. 19:3090 · Schirmer 1938 · Siau 1984, Transport Processes in Wood ·
Simpson 1973, Wood Fiber 5:41 · Skaar 1988, Wood–Water Relations · Stamm 1964, Wood and Cellulose Science · Williams,
Landel & Ferry 1955, J. Am. Chem. Soc. 77:3701 · Wood Handbook 2010, FPL-GTR-190.
