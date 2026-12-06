# Journal v5

Suivi de chaque livraison : ce qui a été fait, pourquoi, résultats chiffrés, échecs.
Cadrage initial : `PROMPT_V5.md` et `CADRAGE_V5.md` (dans le projet claude.ai « Densification »).

---

## E0 — exploration des données, sans modèle (2026-11-17)

### Ce qui a été fait
1. **Nouvelle architecture** (`main.py`, `test.py`, `densif5/` par aspect physique, `config/`). Lecteurs Excel et courbes réécrits depuis la v4 (même logique, code neuf).
2. **Corrections d'entrée** : T1 = 130 °C (valeur réelle, confirmée le 2026-11-17 ; l'Excel dit 140 °C et n'est pas modifié) ; humidité H0 par bilan de masse (acquis v4) ; raideur machine 100 kN/mm ⚪ en attendant la donnée du labo.
3. **Indicateurs figés** par pièce (définitions en tête de `analyse/indicateurs.py`).
4. **Tests** : temps thermiques, normalisation par Tg (5 lois × 2 températures × 3 exposants de densité), variations à l'intérieur des groupes, forme commune, relaxation, vitesse, raideur machine.
5. **Désignation des pièces par leurs conditions**, code entre parenthèses (demande du 2026-11-17).

### Résultats (chiffres : `resultats/explorer_<date>/RAPPORT_E0.md`)

**1. Le cœur s'écrase froid.** Diffusivité estimée 1.0–1.4·10⁻⁷ m²/s : en fin de charge à 20 mm/min (≈ 36 s), le cœur n'a gagné que ≈ 10 °C (H0 : 20 → 30–32 °C). L'hypothèse du cadrage est confirmée : le modèle par couches est indispensable.

**2. Le plan ne permet pas de départager les lois de Tg.** Il ne contient que 3 états du cœur : (20 °C ; 9 %), (95 °C ; 10 %), (95 °C ; 17 %). N'importe quelle grandeur monotone les sépare. Résultat : toutes les variantes (lignine ou hémicelluloses, Kwei ou Gordon–Taylor, température initiale ou du front) regroupent les plateaux à peu près aussi bien (écart log10 0.089 à 0.096, contre 0.234 sans normalisation et 0.121 avec l'humidité seule). **Conséquence** : les Tg restent des valeurs de littérature, non calibrées. L'ordre physique est cohérent avec Kwei/lignine : H0 vitreux (T* ≈ −65 °C), H1 dans la transition (+15 °C), H2 caoutchoutique (+35 °C).

**3. H0 / H1 : c'est la température initiale qui compte.** Les deux groupes ont presque la même humidité (9.0 et 9.8–10.9 %) ; le plateau passe pourtant de 5.4 à 3.1 MPa à 130 °C. Le niveau « H1 » du plan n'est pas « plus humide » en réalité (cible 12 %, atteint ≈ 10 %), il est surtout **plus chaud au départ**.

**4. L'humidité de la pièce n'a pas d'effet à l'intérieur d'un groupe.** Régression avec effet de groupe : +0.004 ± 0.005 log10 par point d'humidité, alors que l'écart H1 → H2 correspond à −0.040 (130 °C) et −0.051 (170 °C) log10/point. Deux explications possibles, non séparables avec ces données :
   - l'humidité mesurée pièce par pièce est trop incertaine (difficulté de mesure déjà connue : ouverture de l'enceinte) ;
   - 🟠 l'écart H1 → H2 vient aussi de l'**historique** : toutes les pièces H1/H2 ont été séchées à l'étuve, puis H2 est resté ≈ 12 jours à 95 °C / ≈ 98 % HR, H1 ≈ 2 jours (dates de l'onglet Échantillons). Un long séjour hydrothermique peut modifier les hémicelluloses.
   C'est un **risque pour l'extrapolation** : si l'historique compte, un modèle piloté par M seul attribuera à l'humidité un effet qui ne lui appartient pas.

**5. 130 → 170 °C : effet plus fort que prévu.** Plateau ×0.83 (H0), ×0.84 (H1), ×0.75 (H2), alors que la couche qui s'effondre n'est estimée que 4 °C plus chaude. Avec la pente mesurée entre groupes (≈ −0.004 log10/°C), on attendrait ≈ −4 %. La surface chauffe donc plus que ne le prévoit la conduction pure pendant la charge. Pistes : contact avec le plateau inférieur pendant la mise en place (préchauffage non compté), transport de vapeur, ou rôle des couches de surface plus grand que l'estimation du « front ». **Question posée à l'utilisateur.**

**6. Forme commune (test d'Uhmeier).** σ/σ_plateau varie de 2 à 5 % entre pièces pour ε = 0.10–0.35 (contre 50 % pour σ brute). L'écriture σ = σ_pl(état) × f(ε) tient sur le plateau. En densification, la dispersion remonte (14 % à 0.50, 19 % à 0.55) : les pièces humides raidissent relativement plus tôt (ε_D mesuré 0.53 pour H0, 0.44 pour H2 ; Gibson–Ashby prévoit 0.66).

**7. Densité.** À l'intérieur des groupes, σ_pl ∝ ρ0^(1.1 ± 0.3) : ni l'exposant 2 (rotules plastiques) ni 3 (flambement). Les écarts de densité entre planches ne sont pas une homothétie des parois (proportion de vaisseaux, largeur de cerne…).

**8. Relaxation.** 40 pièces : F/F0 = 0.82 à 1 s, 0.61 à 10 s, 0.31 à 100 s, demi-chute 26 ± 7 s. Courbe maîtresse : exponentielle étirée exp(−(t/67 s)^0.38), écart RMS 0.016 (loi puissance : 0.034, deux exponentielles : 0.034). Effet de la température modéré : demi-chute 26 → 16 s (H0) et 30 → 22 s (H1) de 130 à 170 °C, pas d'effet net pour H2.

**9. Vitesse (phase B, 170 °C).** m = dln σ/dln v = 0.19 (H0), 0.10 (H1), 0.06 (H2). Une loi viscoplastique seule qui expliquerait la relaxation demanderait m ≈ 0.27 : vitesse et relaxation ne relèvent donc pas d'un seul exposant constant. De plus, un essai lent (6 min) laisse le temps à la chaleur d'entrer : pour H0, une partie de l'« effet de vitesse » est thermique. À modéliser avec la thermique (E3–E4).

**10. Raideur machine.** Pente au début de l'ouverture (machine + bois en série) : max 53 kN/mm, donc k_machine ≥ 53 kN/mm. Effet sur le module apparent médian : 153 (50 kN/mm) / 135 (100) / 126 (200) / 118 MPa (sans correction). Plateau et ε_D : inchangés.

### Ce qui a été écarté ou reste ouvert
- Option 🟠 « partage de l'eau entre constituants » : implémentée et testée, non retenue (indiscernable, et facteurs non sourcés).
- Loi puissance pour la relaxation : moins bonne que l'exponentielle étirée.

### Décisions de l'utilisateur (2026-11-17)
1. Mise en place : la pièce reste **30 à 40 s** dans l'enceinte chaude, **posée sur le plateau inférieur** (seul le plateau supérieur bouge) avant la compression.
2. Historique de conditionnement : **limite connue**, le modèle reste piloté par l'humidité M seule.
3. Structure σ = σ_pl(T*) × f(ε) par couches : **validée**.
4. Symétrie : au choix de Claude pour les meilleurs résultats, **avec un test de symétrie** → thermique sur toute l'épaisseur (voir E1).

---

## E1 — thermique volumes finis sur toute l'épaisseur (2026-11-17)

### Pourquoi pas de symétrie
Calcul de vérification : 35 s de mise en place sur le plateau inférieur seul doublent l'écart de température
de la couche qui s'effondre entre 130 et 170 °C (5.7 → 12.9 °C pour H0) ; supposer la mise en place sur les
deux faces (hypothèse symétrique) l'aurait surestimé d'environ 30 % (17.0 °C). En mécanique, la symétrie
n'apporte rien (couches en série : même contrainte, l'ordre ne change pas σ(ε)) ; en 1D, calculer toute
l'épaisseur ne coûte presque rien. Le modèle est donc **asymétrique par construction**, et plus universel
(un seul plateau chauffé, deux plateaux à des températures différentes…). Le cas symétrique est testé.

### Ce qui a été fait
1. `thermique/conduction_1d.py` : volumes finis, Euler implicite, couches matérielles (masse conservée,
   conductivité qui augmente avec la densité locale, Wood Handbook éq. 4-15), bilan d'énergie exact.
2. `thermique/conditions_limites.py` : contact (parfait par défaut, ⚪), convection avec l'air de l'enceinte
   (h effectif = convection naturelle + rayonnement linéarisé ≈ 20 W/m²K, ⚪/🟣), adiabatique.
3. `resolution/protocole.py` : phases d'un essai d'après ses consignes : mise en place (35 s, plateau
   inférieur + air), charge, maintien (l'ouverture arrive en E5).
4. `thermique/simulation.py` : simulation thermique d'un essai, compression **uniforme provisoire** (⚪,
   remplacée par la mécanique couche par couche en E3) ; température du front d'effondrement.
5. `explorer` utilise maintenant ce solveur (`config/modele.json` → `"thermique": "volumes_finis"` ; l'ancien
   calcul analytique reste disponible avec `"analytique_plaque"`).
6. Tests (14 nouveaux) : série de Fourier (écart < 0.3 °C), compression uniforme contre solution exacte en
   coordonnée matérielle, régime permanent avec convection, convergence espace / temps, bilan d'énergie
   (fermé et ouvert), principe du maximum, **symétrie** (conditions symétriques → profil symétrique à 1e-9 °C,
   avec propriétés constantes ET avec les propriétés réelles du bois), asymétrie de la mise en place,
   convergence des réglages du projet sur la température du front (< 1 °C).

### Résultats
**L'anomalie 130 / 170 °C d'E0 est expliquée par la mise en place.** Prévision (pente mesurée entre H0 et H1,
−0.0050 log10/°C, appliquée à l'écart de température du front) contre mesure :

| Groupe | front 170 − 130 °C | σ_pl(170)/σ_pl(130) prévu | mesuré |
|---|---|---|---|
| H0 | 13.4 °C | 0.86 | 0.83 |
| H1 | 11.6 °C | 0.88 | 0.84 |
| H2 | 11.6 °C | 0.88 | **0.75** |

- E0 sans mise en place prévoyait 0.96 environ : l'écart venait du préchauffage par le plateau inférieur.
- **Peu sensible aux hypothèses** : mise en place 30–40 s et h = 5–50 W/m²K donnent 0.83 à 0.85 (pièces H0).
- **H2 reste plus sensible à la température que prévu** (0.75). Pistes pour E2–E3 : à 170 °C, les couches
  de surface très humides produisent de la vapeur (puits de chaleur, mais aussi ramollissement rapide), ou
  la pente de ramollissement est plus forte au-dessus de Tg que la pente moyenne H0 → H1.
- Températures du front (moyenne ε = 0.10–0.30) : H0 59 / 73 °C (130 / 170 °C), H1 106 / 118 °C,
  H2 105 / 117 °C. Cœur en fin de charge : H0 38–44 °C, H1/H2 98–102 °C.
- Normalisation par Tg : toujours indiscernable entre lois (0.086 à 0.095 en log10), comme attendu (E0).

### Non-régression
Référence `tests/reference_E0.json` réenregistrée (changement voulu : T_front avec mise en place). Les
indicateurs mesurés (σ_pl, E_app, relaxation, raideur) sont inchangés.

### Décision (2026-11-17, après E1)
Chaque brique du modèle doit prouver son utilité. **Ajout au plan d'E3 : test « modèle minimal »** :
modèle par couches contre modèle à une seule température moyenne, mêmes données, même nombre de
paramètres calibrés. On garde le plus simple qui reproduit les courbes ; l'écart chiffré justifie (ou non)
le modèle par couches.

---

## E2 — loi d'une couche, prédiction de niveau 0 (2026-11-17)

### Ce qui a été fait
1. `materiau/paroi.py` : module transverse de la paroi depuis ses constituants. Chaque polymère amorphe a
   son propre T* (Kwei) et passe d'un plateau vitreux à un plateau caoutchoutique (sigmoïde en log, 🟠) ;
   valeurs 🔵 Cousins 1976 (lignine : 6.7 GPa à 3.6 %, 3.1 GPa à 12 %) et Cousins 1978 (hémicelluloses :
   8 GPa sèches, 10 MPa saturées) ; plastification vitreuse 🟣 déduite des deux points de Cousins
   (−0.0129 /°C) ; cellulose 27.2 GPa en transverse, non ramollie ; fibrilles dans la matrice par
   Halpin-Tsai (ξ = 2) ; matrice hémicelluloses + lignine en série (Reuss) ou en parallèle (Voigt).
2. `mecanique/` : élastique E* = 1.50 Es ρr³, effondrement par flambement σ = 0.143 Es ρr³ ou par rotules
   plastiques σ = 0.50 σys ρr² (🔵 Gibson & Ashby, hexagones réguliers), densification
   (ε_D/(ε_D − ε))^m avec ε_D = 1 − 1.4 ρr, m = 1 ; `loi_couche.py` assemble le tout.
3. `analyse/niveau0.py` + commande `python main.py niveau0` : prédiction **sans aucun ajustement** des
   indicateurs du chargement (module apparent avec les couches en série au début de la charge, plateau à la
   température du front d'effondrement), 4 variantes.
4. Commande `python main.py thermique -s "C1a.2"` : CSV couche par couche + figure pour une pièce.
   Rapport d'exploration renommé `RAPPORT_EXPLORATION.md`.
5. Tests : 11 nouveaux (constituants qui retrouvent les valeurs de Cousins, monotonie, bornes de
   Halpin-Tsai, constantes de Gibson-Ashby, efficacité maximale en ε_D (1 − 1/e), continuité de la loi,
   niveau 0).

### Résultats du niveau 0 (`resultats/niveau0_<date>/RAPPORT_NIVEAU0.md`)

| Ce qui est prévu sans ajustement | Prévu | Mesuré | Verdict |
|---|---|---|---|
| ε_D (maximum d'efficacité, géométrie seule) | 0.41–0.42 | 0.44–0.53 | **tient** (5 à 20 %) |
| Module de paroi impliqué par E_app (Es = E_app / 1.50 ρr³) | — | 9.4 (H0) → 3.2 GPa (H2, 170 °C) | plausible pour une paroi |
| Module apparent, constituants isolés | 1.5 à 37 MPa | 62 à 213 MPa | **échec** (×5 à ×100) |
| Plateau, constituants isolés | 0.06 à 7 MPa | 1.25 à 5.4 MPa | **échec** sauf H0 (Voigt, flambement) |
| σ_pl / E_app (indépendant de Es) | 0.095 (flambement), 0.041 (plastique) | **0.016–0.026**, constant | aucun des deux |

Lecture physique :
- **La géométrie de Gibson–Ashby fonctionne** pour la densification, et l'ordre de grandeur du module de
  paroi impliqué est cohérent.
- **Le ramollissement « de bas en haut » échoue.** Les modules des polymères ISOLÉS à l'état caoutchoutique
  (10 MPa pour les hémicelluloses humides) ne représentent pas la paroi en place : mesurée, elle garde environ
  un tiers de sa rigidité entre H0 froid et H2 chaud (9.4 → 3.2 GPa), au lieu de perdre deux ordres de
  grandeur. En place, les hémicelluloses sont liées aux fibrilles de cellulose et la paroi ne se comporte pas
  comme un mélange de polymères libres.
- **Le rapport σ_pl/E est constant** (0.02 ± 0.005) quel que soit l'état : un seul module de paroi pilote à la
  fois la rigidité et l'effondrement (✅ Wolcott et al.), mais l'effondrement survient environ 4 fois plus tôt
  que le flambement d'un nid d'abeille régulier. Pistes : effondrement d'abord des **vaisseaux** (✅ Tabarsa &
  Chui 2001 sur le tremble : le seuil correspond à l'effondrement des vaisseaux), ou rayons qui raidissent le
  module initial.

### Proposition pour E2b (à valider avant toute calibration)
Remplacer le mélange de constituants par une **loi de paroi en place**, avec des paramètres mesurables :
- Es(T*) = Es,v · [r + (1 − r) S(T*/w)] (avec la plastification vitreuse), T* de la lignine ;
  **Es,v** (module transverse vitreux de la paroi, catégorie A : nano-indentation ; ≈ 9.4 GPa impliqué),
  **r** (rapport caoutchoutique/vitreux en place, catégorie A : DMA du bois humide ; ≈ 0.35 impliqué),
  **w** (largeur de transition, catégorie A : DMA).
- Effondrement σ_c = κ E* avec **κ ≈ 0.02** : déformation d'effondrement effective (catégorie B, ou A si
  mesurée en micro-compression).
- Calibration sur un sous-ensemble, validation sur le reste, comme prévu en E6.

---

## E2b — loi de paroi en place, calibration sur les presses uniquement (2026-11-17)

### Décisions de l'utilisateur
- Loi de paroi « en place » acceptée (perte du lien avec la chimie : une autre espèce demandera de
  revérifier les paramètres de paroi).
- **Calibration uniquement sur les résultats de presse** ; sinon valeurs de littérature (pas de calibration).

### Ce qui a été fait
1. `materiau/paroi.py` : loi `en_place` : ln Es = ln(r Es_g(T*)) + ln(1/r) S(T*), Es_g = Es_v exp(s (T* − T*_ref)),
   T* de la lignine (Kwei). La loi par constituants (E2) reste disponible (`config/modele.json` → paroi.loi).
2. `mecanique/effondrement.py` : mécanisme `proportionnel` σ_c = κ E*.
3. `calibration/` : `identification.py` (moindres carrés sur log10 de E_app et σ_pl, bornes = plages de
   littérature, incertitudes et corrélations par le jacobien), `decoupage.py` (calibration : phase A,
   réplicat 1, 18 pièces ; validation : 45 pièces d'AUTRES échantillons). Commande `python main.py calibrer
   [--ecrire]`.
4. Tests : 4 nouveaux (loi en place, plancher caoutchoutique, identification sur données synthétiques,
   seuils de validation).

### Ce que la calibration a montré (démarche, dans l'ordre)
1. **4 paramètres (Es_v, r, w, κ)** : r va en butée à 1 et w à 40 °C ; corrélations Es_v / r = −0.99,
   r / w = −0.97 → **non identifiables**. Les presses ne montrent aucun plateau caoutchoutique.
2. **Tg sèche de la lignine en place à la place de w** (paramètre le plus incertain de la littérature) :
   en butée à 235 °C, corrélée à −0.99 avec Es_v → non identifiable, gardée à 205 °C (littérature).
3. **2 paramètres (Es_v, κ), pente de ramollissement de la littérature** : même qualité d'ajustement,
   corrélation Es_v / κ = −0.71 (identifiables).
4. **Vérification indépendante** : en laissant la pente libre, les presses donnent s = −0.0119 ± 0.0017 /°C,
   la lignine isolée de Cousins −0.0129 /°C : **accord à 0.6 écart-type**. Le ramollissement thermique et
   hydrique de la paroi est donc entièrement donné par la littérature ; seuls Es_v et κ viennent des presses.

### Résultat
| Paramètre 🟢 | Valeur | Incertitude | Plage littérature | Sens |
|---|---|---|---|---|
| Es_v | 25.7 GPa | ±7 % | 1–30 GPa | module transverse de la paroi sèche à l'ambiante (T* = −100 °C) |
| κ | 0.0236 | ±11 % | 0.005–0.1 | plateau / module (flambement d'hexagones réguliers : 0.095) |

| Jeu | RMS log10 E_app | RMS log10 σ_pl | Biais |
|---|---|---|---|
| calibration (18) | 0.156 (±43 %) | 0.106 (±28 %) | 0 |
| **validation (45, jamais vues)** | **0.209 (±62 %)** | **0.126 (±34 %)** | +9 % / +6 % |

Comparaison : niveau 0 (constituants, aucune calibration) : RMS log10 σ_pl 0.71 à 1.52 (facteur 5 à 30).

### Limites identifiées
- **Humidité de la pièce** : H1 à 170 °C sous-estimé, H2 surestimé, et quelques pièces H1 à humidité mesurée
  atypique très mal prévues. C'est le constat d'E0 (l'humidité mesurée pièce par pièce n'agit pas comme
  prévu à l'intérieur d'un groupe) : limite des données, pas du modèle.
- **Module apparent** moins bien prévu que le plateau : mise en contact (pied de courbe), raideur machine
  supposée.
- **Extrapolation** : la loi exponentielle n'a pas de plancher. Au-delà du domaine d'essai (T* > +45 °C),
  elle continuerait à ramollir ; un plancher r < 1 devra être réintroduit si de nouvelles données le montrent.
- Es_v = 25.7 GPa est dans le haut de la plage des modules de paroi : 🟠 il absorbe probablement l'effet des rayons et des
  vaisseaux (structure réelle plus raide qu'un nid d'abeille régulier), d'où κ ≈ 4 fois plus petit que le
  flambement idéal.

---

## E3 — couches couplées à la thermique : courbes de chargement complètes (2026-11-17)

### Ce qui a été fait
1. `mecanique/couches_serie.py` : couches en série (même contrainte), presse en série (u = Σ h0 ε + σ A / k),
   inversion exacte de la loi de couche, contrainte commune par dichotomie.
2. `resolution/integrateur.py` : pas à pas thermique + mécanique depuis les seules conditions initiales
   (mise en place, puis charge à vitesse de traverse constante) ; les épaisseurs des couches données par la
   mécanique alimentent la thermique. Mode « moyenne » pour le test du modèle minimal.
3. Loi de couche revue : **plateau, puis densification** de Gibson–Ashby G = max(1, (1/D)(ε_D/(ε_D − ε))^m),
   D = 2.3 (🔵 🔎). En E2, le facteur de densification était appliqué dès ε = 0 : plateau beaucoup trop
   raide (×2 à ×3 à ε = 0.5). Plateau linéaire de σ_c (1 − δ) à σ_c (1 + δ) (🟠 dispersion des seuils).
4. `calibration/courbes.py` : calibration sur les **courbes complètes** (log10 σ, ε de 0.005 à 0.55, un tiers
   des points avant 0.05), températures figées puis recalcul couplé (2 tours).
5. Commandes : `predire -s …` (courbes prévues, CSV par pièce, profils de densification),
   `calibrer` (courbes, défaut ; `--methode indicateurs` = E2b), `minimal` (test du modèle minimal).
6. Tests : 8 nouveaux (inversion, couches identiques = une couche, partage bois/presse, couches chaudes d'abord,
   **symétrie mécanique**, intégrateur, seuils de validation des courbes) ; 2 tests E2 mis à jour.

### Résultats, dans l'ordre de la démarche
- Grille commençant à ε = 0.03 : Es_v et κ corrélés à −1 (seul leur produit, la contrainte d'effondrement, est
  vu). Grille à partir de 0.005 (partie élastique incluse) : corrélation −0.91, identifiables.
- δ calibré librement avec les couches : **borne basse (0.02)** — la pente du plateau vient entièrement du
  gradient thermique. Le modèle à température moyenne demande δ ≈ 0.26. δ est donc fixé à 0.02 (⚪).
- **Test du modèle minimal** (2 paramètres chacun, `RAPPORT_MODELE_MINIMAL.md`) :

| Modèle | Validation RMS log10 | Biais H0 130 / 170 °C | Biais H2 130 / 170 °C |
|---|---|---|---|
| couches | **0.166** | **+7 % / +2 %** | +31 % / +38 % |
| température moyenne | 0.176 | +20 % / +28 % | +22 % / +40 % |

  Les couches sont justifiées là où la physique le prévoit (H0 : cœur à 20 °C, surfaces chaudes) ; égalité
  pour H1/H2 (départ à 95 °C, faible gradient). Le modèle à température moyenne n'égale les couches qu'avec un
  paramètre empirique de plus (δ).
- **Densification** : avec α = 1.4 (Gibson–Ashby), biais de fin de courbe +17 %. α calibré : **1.13 ± 5 %**
  (biais de fin de courbe 0 %, validation 0.166 → 0.160). α et m non séparables (corrélation −0.99) : m = 1.

### Paramètres calibrés (courbes de presse uniquement, 18 pièces)
| Paramètre 🟢 | Valeur | Incertitude | Sens / essai qui le mesurerait |
|---|---|---|---|
| Es_v | 21.5 GPa | ±4 % | module transverse de paroi sèche (nano-indentation) |
| κ | 0.032 | ±5 % | plateau / module (micro-compression) |
| α | 1.13 | ±5 % | compacité : ε_D = 1 − α ρr (compression jusqu'à densification complète) |

**Validation : courbes de chargement de 45 pièces jamais vues, RMS log10 = 0.160 (±45 %), biais +6 %.**
Par groupe (phase A complète, `predire`) : H0 0.07–0.12, H1 0.12–0.16, H2 0.12–0.15.

### Ce que le modèle montre de nouveau
- **Effondrement en bandes de surface** : à ε ≈ 0.15, seules les couches proches des plateaux (≈ 15 % de
  l'épaisseur de chaque côté) se sont effondrées ; le cœur est encore élastique. En fin de charge, le profil
  devient presque symétrique (les deux faces ont chauffé) mais reste plus dense en surface qu'au cœur
  (H0 170 °C : 0.68 en surface contre 0.48 au cœur). C'est une prédiction vérifiable sur les photos ou coupes
  (profil de densité).

### Limites
- Petites dents de scie (H0) : artefact du découpage en couches (chaque couche cède à son tour), amplitude < 5 %.
- Coude au début de la densification : toutes les couches y entrent à la même déformation (ε1 purement
  géométrique). Une dispersion de densité entre couches (mesurable par densitométrie) l'adoucirait.
- H2 surestimé (+30 à +40 %), H1 130 °C sous-estimé : effet de l'humidité mesurée (constat d'E0).
- Vitesse (phase B), maintien et ouverture : E4 et E5.


---

## E3b — forme du plateau, séchage, indépendance aux dimensions (17/11/2026)

**Demande** : plateau trop incurvé et transition plateau → densification peu naturelle ; partie élastique
cohérente (limite élastique ni trop haute ni trop basse) ; modèle **non dépendant des dimensions**.

### Critères de forme (nouveau, `analyse/forme.py`)
Les indicateurs de l'exploration (E_app, σ_y, σ_pl, pente relative du plateau, ε_D) sont calculés sur la courbe
prévue et la courbe mesurée de chaque pièce de validation ; le rapport de calibration les donne en RMS et biais.

### Essais (validation sur 45 pièces ; pente = biais de pente relative du plateau)
| Variante | Validation RMS log10 | Pente | σ_y biais | Retenue |
|---|---|---|---|---|
| E3 (humidité constante) | 0.160 | +0.82 | −0.03 | référence |
| Séchage, D_v = 2·10⁻⁶ m²/s (τ_v ≈ 43 s) | **0.161** | **+0.36** | **−0.01** | **oui** |
| Séchage, D_v = 6·10⁻⁷ | 0.160 | +0.65 | | non |
| Séchage instantané | 0.168 | −0.17 | | non (trop fort) |
| Séchage + dispersion de densité Δ calibrée (0.067) | 0.160 | +0.46 | −0.01 | non : n'apporte rien |
| Séchage + plancher caoutchoutique | 0.171–0.182 | | | non |

- **Dispersion de densité** : corrigée (les sous-populations ont E et σ_c ∝ f³, sinon elles changent toutes de
  branche à la même contrainte) et vectorisée. Calibrée, elle ne gagne rien en précision et raidit le plateau :
  **retirée** (Δ = 0, code conservé). « Chaque brique doit prouver son utilité. »
- **Séchage** : l'ancienne constante τ_v (10 s) était propre à la taille des pièces → remplacée par la
  diffusivité intrinsèque D_v ; τ_v se calcule depuis W et L de chaque pièce.
- **Contrôle indépendant par la masse** (jamais utilisé en calibration) : la perte supplémentaire entre 2 et
  200 mm/min (même éprouvette, 3 éprouvettes) est de 7.6 points mesurés contre 7.6 prévus. Au-dessus de
  D_v ≈ 6·10⁻⁷, le séchage est limité par la chaleur et D_v n'influence presque plus rien.
- Avec l'ancienne loi de couche (Gibson–Ashby par morceaux) + séchage : Es_v 19.5 GPa, κ 0.031, α 1.21,
  validation 0.161. **Mais les courbes gardaient un coude net vers ε ≈ 0.45–0.52 et, en H0, un creux de
  contrainte juste avant la densification** (couches chaudes qui ramollissent pendant que toutes les couches
  arrivent ensemble en ε1). Le séchage seul ne réglait donc pas la transition.

### Loi de couche additive (cause du coude)
Le coude vient de la loi elle-même : plateau jusqu'à ε1, puis densification avec un saut de pente.
Physiquement, le contact entre parois commence dès l'écrasement des premières cellules et croît
progressivement. Loi additive 🟠 : σ = σ_c(1 − δ) + a(ε − ε_y) + (σ_c/D)(ε − ε_y)/(ε_D − ε) ; même asymptote
que Gibson–Ashby, aucun paramètre de plus, inverse exacte.

| Variante (avec séchage) | Validation | Pente plateau | σ_y | E_app | ε_D | Forme visuelle |
|---|---|---|---|---|---|---|
| Gibson–Ashby par morceaux | 0.161 | +0.36 | −0.01 | −0.05 | +0.02 | coude, creux en H0, dents de scie |
| **Additive (retenue)** | **0.159** | **+0.34** | **+0.00** | **−0.05** | +0.05 | **progressive, sans coude** |

- **Recalibration** (mêmes 3 paramètres, mêmes 18 pièces) : Es_v 21.5 → 20.4 GPa, κ 0.032 → 0.025,
  α 1.13 → 1.02. Validation 0.159 (biais +7 %) ; phase A complète 0.118 (E3 : 0.120).
- **Partie élastique** : module apparent biais −0.05 log10 (−11 %), limite élastique +0.00 log10.
- κ baisse parce que le contact des parois porte maintenant une part de la contrainte sur le plateau.

### Tests ajoutés
`test_inversion_de_la_loi` pour les deux lois ; `test_loi_additive_sans_saut_de_pente` (pente continue en ε1,
alors que l'ancienne loi saute d'un facteur > 3) ; critères de forme dans `test_validation_courbes_jamais_vues`
(|biais| E_app et σ_y ≤ 0.08 log10, pente ≤ 0.5) ;
`tests/test_physique_dimensions.py` : loi d'échelle τ_v ∝ dimension² ; aucune constante dimensionnelle dans la
config ; σ(ε_bois) identique pour une section × 4 ; séchage peu sensible à la taille (régime thermique).
Le test de symétrie passe avec le séchage actif (l'échec venait de l'ancien τ fixe).

### Limites restantes
- H2 surestimé (+28 à +49 %) et H1 130 °C sous-estimé (−25 %) : incohérence d'humidité entre groupes (E0),
  le séchage ne la résout pas.
- La perte d'eau pendant l'ouverture et avant pesée n'est pas simulée (E5).
- Début de densification prévu un peu tard (+0.05) ; en H2 la remontée mesurée est plus brusque.


---

## E4 — viscosité : chargement, maintien et vitesse (17/11/2026)

**Demande** : améliorer le modèle avant de passer à l'ouverture. La viscosité agit aussi pendant le chargement
(36 s de charge, relaxation de l'ordre de 10 à 60 s) : E4 modifie donc le chargement, le maintien et la vitesse.

### Ce que les données ont montré d'abord
1. **Humidité H1/H2 par bilan de masse** : après 10 min à 170 °C, l'humidité impliquée par les masses est
   −0.4 % (H1) et −1.3 % (H2, de −4.9 à +3.6 % selon la pièce). Négatif est impossible : soit M0 est sous-estimé
   de 1 à 2 points pour H2, soit la dégradation thermique emporte 1 à 2 % de masse. Non séparable : **pas de
   correction**. Incertitude par pièce H2 ≈ ±2 points. Cela n'explique pas H1 130 °C sous-estimé (−25 %).
2. **Relaxation au maintien : la même forme pour tous les groupes** (r = 0.75 à 2 s, 0.60 à 10 s, 0.48 à 30 s,
   0.33 à 100 s) ; H2 ne relaxe pas plus que H0. **La viscosité ne peut donc pas expliquer la surestimation de
   H2** (contrairement à ce que j'avais annoncé avant l'analyse).
3. **Effet de vitesse** (phase B, 2 → 200 mm/min, log10 σ200/σ2 à ε = 0.2) : mesuré 0.39 (H0), 0.21 (H1),
   0.14 (H2) ; la thermique seule (E3b) prévoit 0.28, 0.02, 0.01. Il manque ≈ 0.05–0.1 par décade : un vrai
   effet visqueux, modéré.
4. **La thermique seule ne prévoit aucune relaxation** au maintien (elle prévoit même une remontée, le bois
   séchant) : la relaxation mesurée est visqueuse.
5. La relaxation est presque linéaire en log(t) (≈ 0.25 par décade) : signature d'un **écoulement d'Eyring**,
   σ = σ_y (1 + C ln(ε̇/ε̇_ref)), c'est-à-dire le **terme de vitesse de Johnson–Cook** des aciers. C ≈ 0.1 donne
   à la fois ≈ 0.23 par décade au maintien et ≈ 0.1 par décade de vitesse.

### Démarche du modèle
| Étape | Maintiens validation (RMS r) | Ce qui clochait |
|---|---|---|
| 1. Surcontrainte sur le squelette actuel (σ = σ_b(p) + E_u(ε − p)) | 0.065 | le séchage pendant le maintien raidit le squelette et **fait remonter σ** sans déformation : non physique |
| 2. Hypoélastique + limite d'écoulement (comme les aciers) | 0.056 | H1/H2 à 170 °C : la relaxation se bloque après 30 s (séchage pendant le maintien) |
| 3. + fermeture des pores : D_v × ((ε_D − ε)/ε_D)², D_v = 1·10⁻⁵ | **0.031** | — |

- Étape 3 : sans séchage pendant le maintien, la fin de relaxation est juste ; physiquement, les lumens se
  ferment à ε_D et la vapeur reste piégée jusqu'à l'ouverture (on refroidit avant d'ouvrir une presse pour
  cette raison). D_v passe de 2·10⁻⁶ (E3b, qui compensait l'absence de fermeture) à 1·10⁻⁵ (ordre de grandeur
  physique, non calibré). Contrôle par les masses : 6.6 points prévus contre 7.6 mesurés (borne basse).
- Recalibration (mêmes données, alternée jusqu'à convergence) : squelette sur les chargements (Es_v 18.9 GPa,
  κ 0.024, α 1.22), puis C sur les maintiens (**C = 0.081 ± 1 %**).

### Résultats
| Validation (jamais utilisé en calibration) | E3b | E4 |
|---|---|---|
| Chargements, 45 pièces, RMS log10 | 0.159 | 0.159 |
| Chargements phase A complète | 0.118 | **0.113** (H0 0.055–0.070) |
| Limite élastique σ_y, RMS log10 / biais | 0.18 / 0.00 | **0.15 / 0.00** |
| Pente relative du plateau, RMS / biais | 0.74 / +0.34 | **0.51 / +0.28** |
| Début de densification, biais | +0.05 | **+0.04** |
| Maintiens, 28 pièces, RMS sur r(t) | non prévus | **0.031** (0.028–0.037 par groupe) |
| Effet de vitesse H1 / H0 / H2 (ε = 0.2) | 0.02 / 0.28 / 0.01 | **0.19** / 0.45 / 0.18 (mesuré 0.21 / 0.39 / 0.14) |

### Tests ajoutés (`tests/test_physique_viscosite.py`)
Limite sans viscosité = squelette ; sensibilité à la vitesse = C ; relaxation logarithmique (2.3 C par décade)
et jamais de remontée ; un raidissement ne crée pas de contrainte (hypoélasticité) ; facteur de porosité ;
seuils de validation des maintiens (RMS ≤ 0.05). Deux tests d'E2 revus : la méthode E2b se calibre elle-même
(elle ne partage plus les valeurs du modèle complet) ; le niveau 0 utilise α = 1.4 de la littérature
(vraie « zéro calibration ») et son seuil sur ε_D passe à 35 %.

### Limites restantes
- **H2 surestimé (+21 % à 130 °C, +53 % à 170 °C) et H1 130 °C sous-estimé (−29 %)** : ni la viscosité ni le
  séchage ne les expliquent ; humidité / historique de conditionnement (E0), seule piste restante.
- Effet de vitesse un peu trop fort pour H0 en fin de plateau (0.53 contre 0.41 à ε = 0.3) et pour H2.
- C supposé indépendant de T* (les données ne montrent pas de dépendance nette).


---

## E4b — chargement sur une large plage d'humidité et de température (17/11/2026)

**Demande** : avant l'ouverture, corriger H1/H2 et rendre le modèle valable sur une large plage de M et T ;
expliquer si la température compte vraiment.

### La température compte (réponse à la question)
Pièce à 20 → 95 °C à humidité presque égale (H0 → H1) : plateau −43 % ; plateaux 130 → 170 °C : −16 à −25 % ;
modèle à une seule température moyenne : biais H0 +20 à +28 % au lieu de +2 à +7 %. C'est l'effet le plus fort
du jeu de données.

### Diagnostic
Biais par groupe contre T* des couches qui s'effondrent : H0 bon ; pour le bois humide, l'effet 130 → 170 °C est
sous-estimé (rapport prévu ≈ 1.0 pour H1 et 0.87 pour H2, contre 0.84 et 0.75 mesurés) et l'écart H1 → H2 est
trop faible : le bois humide au-dessus de Tg ne ramollit pas assez.

### Variantes (toutes calibrées sur les mêmes 18 pièces ; validation 45 pièces)
| Variante | Validation | H0 130/170 | H1 130/170 | H2 130/170 | Retenue |
|---|---|---|---|---|---|
| E4 | 0.159 | −3 / +5 % | −29 / −2 % | +21 / +53 % | référence |
| sans séchage | 0.153 | +7 / +1 % | −23 / −9 % | +28 / +38 % | non : effet de vitesse faux (0.35–0.47 prévu, 0.12–0.21 mesuré) |
| transition, Tg sèche en place calibrée | 0.145 | +10 / +13 % | −24 / +1 % | +9 / +31 % | non : Tg en butée (235 °C) |
| **transition, k de Kwei en place calibré** | 0.144 | +10 / +10 % | −23 / −2 % | +14 / +32 % | **oui** (aucune butée) |
| + masse sèche réelle H1/H2 (bilan de masse) | 0.144 | +12 / +13 % | −25 / −2 % | +13 / +26 % | non : gain faible, hypothèse en plus |
| **+ humidité moyenne par échantillon** | **0.141** | +10 / +10 % | −23 / −1 % | +13 / +31 % | **oui** (réduit le bruit) |
| E4 + caloduc (vapeur dans l'épaisseur) | 0.158 | −2 / +5 % | −30 / −2 % | +21 / +53 % | non : D_v,⊥ va à la borne basse (aucun effet) |

- **Transition vitreuse en place** : pente vitreuse sous Tg, pente plus forte au-dessus (s_r = 0.013 /°C, total
  ≈ 2 fois la pente vitreuse) ; k de Kwei de la lignine en place 7.9 (lignine isolée 10) : la lignine en place est
  un peu moins plastifiée par l'eau. Deux paramètres de catégorie A (DMA).
- **Bilan de masse H1/H2** : après ≥ 5 min à 170 °C, les pièces pèsent moins que m0 (1 + 0.25 %) : δ = 0.7 % (H1),
  1.0 % (H2) de matière perdue, probablement pendant le conditionnement (95 °C / 98 % HR). Code gardé, désactivé.
- **Humidité par échantillon** : la dispersion pièce par pièce (jusqu'à 5 points dans un échantillon conditionné
  ensemble) n'a aucun effet mesurable (E0) : bruit de mesure. Moyenne par (niveau, échantillon).
- **Caloduc** (🔵 de Vries 1958) : rejeté par les données, désactivé.

### Recalibration (alternée jusqu'à convergence)
Es_v 16.9 GPa ± 9 %, κ 0.025, α 1.11, s_r 0.013 ± 20 %, k en place 7.9 ± 7 % ; C = 0.075.

### Résultats
| Validation (jamais utilisé en calibration) | E4 | E4b |
|---|---|---|
| Chargements, 45 pièces, RMS log10 | 0.159 | **0.141** |
| Phase A complète | 0.113 | **0.096** |
| σ_y RMS / σ_pl RMS | 0.153 / 0.133 | **0.135 / 0.114** |
| Module apparent, biais | −0.06 | −0.04 |
| Début de densification, biais | +0.04 | +0.06 |
| Maintiens, RMS | 0.031 | 0.032 |
| Vitesse H1 / H0 / H2 (ε = 0.2 ; mesuré 0.21 / 0.39 / 0.14) | 0.19 / 0.45 / 0.18 | 0.16 / 0.45 / 0.12 |

### Tests ajoutés (`tests/test_physique_transition.py`)
Pentes sous et au-dessus de Tg ; activité de l'eau inverse de l'isotherme ; caloduc nul si désactivé et croissant
en T ; humidité unique par (niveau, échantillon). Le k de la lignine isolée (Kelley, 10) reste celui de la loi par
constituants (E2) ; la lignine en place a son propre k.

### Limites restantes
- H1 130 °C (−23 %) et H2 170 °C (+31 %) : en grande partie un échantillon par groupe ; l'historique de
  conditionnement reste la piste non modélisée.
- H0 légèrement surestimé (+9 %) ; début de densification un peu tard.


---

## E4c — densité, validation croisée, humidité non uniforme (18/11/2026)

**Demande** : « Je veux vraiment un modèle physique de prédiction précis » : H0 170 °C (fin de courbe), H1, H2 130 °C.

### Ce qu'on peut encore gagner : le plancher
Une pièce prévue par la moyenne des AUTRES pièces de son groupe (sans modèle) : RMS log10 **0.072**. C'est la
dispersion naturelle entre planches ; aucun modèle piloté par les conditions de groupe ne peut descendre en dessous.

### 1. Densité (gain principal)
Gibson–Ashby (E*, σ_c ∝ ρr³) appliqué ENTRE pièces : pour ρ0 = 331 à 441 kg/m³, facteur 2.4 prévu, ≈ 1.07 mesuré.
Exposant mesuré dans les groupes : 0.24 (courbe entière) à 1.1 (σ_pl, E0). Exposant calibré : 1.11 (réplicat 1),
0.63 (phase A). Validation (réplicat 1 → 45 pièces) : 0.141 → **0.118**.

### 2. Testé et rejeté
| Variante | Résultat |
|---|---|
| gonflement de la paroi par l'eau liée (ε_D plus faible en bois humide) | 0.119 contre 0.118 : rien |
| exposant de densification m libre (loi additive généralisée) | m = 1.23 mais α en butée basse (non séparables) : rien |

### 3. Validation croisée par réplicat (nouvelle commande `valider`)
Calibration sur 2 réplicats de la phase A, prévision du 3e (autres planches) :

| Pli | Test | RMS log10 |
|---|---|---|
| réplicat 1 retiré | 18 pièces | 0.092 |
| réplicat 2 retiré | 18 pièces | 0.100 |
| réplicat 3 retiré | 18 pièces | 0.074 |
| **phase A, 54 pièces prévues sans les avoir vues** | | **0.082** (plancher 0.072) |
| phase A → autres phases | 9 pièces | 0.198 (H2 170 °C +52 %) |

### 4. Les pièces « divisées en 3 humidités »
Les pièces hors phase A mal prévues sont les échantillons B3a, C9a, D11b, B11a (onglet « Suivi spécial ») : une
même planche découpée en pièces H0 / H1 / H2, humidifiées ou séchées en **1 à 2 jours** (C9a.3 : 8.7 → 21.2 % en un
jour ; D11b.2 : 18.9 → 8.5 % en deux jours). Temps de diffusion de l'eau dans 20 mm à 95 °C ≈ 10 h : surfaces et cœur
n'ont pas la même humidité. Une pièce humidifiée vite a des surfaces très humides, qui s'effondrent en premier :
elle est bien plus molle que ne le dit son humidité moyenne (H2 170 °C : +50 % prévu ; H1 de la même planche : juste).
Les inclure dans la calibration dégradait la phase A (H2 170 °C : +8 à +18 % au lieu de +2 à +11 %).
→ **Calibration finale sur la phase A (54 pièces)** ; ces échantillons restent des cas test.

### Paramètres (phase A, 54 pièces) et résultats
Es_v 17.1 GPa ± 4 %, κ 0.0249 ± 2 %, α 1.04 ± 3 %, s_r 0.0179 ± 6 %, k en place 7.85 ± 2 %, n_ρ 0.63 ± 20 % ;
C = 0.072 (maintiens). Erreur de prédiction 0.082 (validation croisée) ; maintiens 0.038 ; vitesse H1 0.16
(mesuré 0.21), H0 0.44 (0.39).

### Limites restantes
- **Remontée finale à 170 °C** plus raide mesurée que prévue (H0, H1, H2) ; α est à la limite physique (≈ 1,
  compaction totale à la densité de paroi) : le défaut est dans la forme de la densification à chaud, pas dans ε_D.
- **Humidité non uniforme** : il faudrait simuler la diffusion de l'eau pendant le conditionnement (durées et pesées
  dans l'Excel, onglets « Suivi conditionnement » et « Suivi spécial »).
- Test `test_ajustement_courbes` : ajustement (toutes les pièces calibrées) ; la prédiction se mesure par `valider`.


---

## E4d — outils de prédiction (18/11/2026)

- **`predire`** : en plus de la figure par groupe, **une figure par pièce** (`resultats/predire_<date>/pieces/piece_<code>.png`) :
  chargement prévu contre mesuré (écart RMS et biais en %), et maintien prévu contre mesuré (σ en MPa) si la pièce a
  un maintien. Toutes les vitesses sont traitées (pas de temps 0.01 s à 200 mm/min).
- **`simuler`** (nouveau) : courbe prévue pour des **données initiales libres** (pièce non testée), lues dans un fichier
  JSON (modèle : `config/exemple_simulation.json`) : humidité, ρ0 ou masse anhydre, dimensions, température de la
  pièce et des plateaux, vitesse, maintien, taux de compression. Sorties : figure superposée et CSV par cas. Les
  grandeurs hors du domaine des essais (humidité 8.5–19 %, pièce 20–95 °C, plateaux 130–170 °C, 2–200 mm/min,
  ρ0 330–445 kg/m³) sont signalées (extrapolation) et tracées en pointillés.
- Lecture des figures : les courbes prévues d'une même condition se superposent (mêmes données initiales ; les
  3 pièces d'une planche ont le même chargement) ; les courbes mesurées s'écartent de ≈ ±18 % (planches). Critère :
  la courbe prévue doit passer au MILIEU du faisceau mesuré. Erreur totale 0.082 ≈ 0.072 (dispersion) ⊕ 0.039 (biais).
- Défaut visible sur les figures par pièce : pour H0 130 °C, la courbe prévue monte régulièrement entre ε = 0.15 et
  0.35, la mesure garde un vrai plateau (à traiter avec la remontée finale à 170 °C).
- Tests : `tests/test_donnees_simulation_libre.py` (lecture, domaine, identité avec un essai réel, taux de compression).


---

## E4e — coude élastique, plateau, fin de courbe ; validation croisée avec figures (18/11/2026)

**Demande** : validation croisée dans le paquet ; travailler le plateau, la fin de courbe à 170 °C et la limite
d'élasticité (« montée linéaire, puis petite montée à courbure négative avant le plateau ») ; règles : calibration
sur la phase A uniquement, pas de paramètre par groupe, une brique n'est gardée que si elle améliore la validation
croisée.

### Outils
- `calibrer` et `valider` : pièces réparties sur les cœurs (multiprocessing) et un seul tour avec la viscosité :
  un pli de validation croisée passe d'environ 35 à 10 min.
- `valider` produit maintenant `12_validation_croisee.png` (par groupe) et une figure par pièce
  (`pieces/piece_<code>.png`), chaque pièce prévue par un modèle calibré SANS sa planche : ce sont les figures à
  mettre dans un rapport (les figures de `predire` sur la phase A sont de l'ajustement).

### Ce que montre le zoom sur le coude (ε < 0.12)
Mesuré : montée linéaire, coude arrondi sur ≈ 0.01, plateau plat (H1 170 °C : léger pic puis chute, effondrement
d'une bande entière). Prévu : cède trop tôt et trop bas, puis monte en escalier (les couches de surface, très
chaudes, s'effondrent une à une). La pièce réelle cède plus « d'un bloc ».

### Briques testées (tri : calibration réplicat 1 → test 36 pièces ; puis validation croisée complète)
| Brique | Tri (36 pièces) | Validation croisée (54) | Décision |
|---|---|---|---|
| base (E4d) | 0.0878 | **0.0818** | référence |
| effondrement progressif (Voce, 2 param.) | 0.0875 ; ε_t en butée | — | rejetée |
| résistance de contact plateau-bois R_c | **0.0854** ; R_c = 2.6·10⁻³ m²K/W ± 18 % | **0.0817** | rejetée (gain nul) |
| R_c + contact distinct pendant la pose | 0.0856 ; R_pose en butée | — | rejetée |
| R_c + Voce | 0.0861 ; β, ε_t en butée | — | rejetée |
| amplitude du contact des parois D | 0.0872 ; α en butée | — | rejetée |

R_c en validation croisée : limite élastique RMS 0.096 → 0.080, pente du plateau 0.52 → 0.45, début de
densification 0.077 → 0.063, mais module apparent 0.159 → 0.171 et H0 170 °C +5 → +18 % (H2 : +8/+14 → +3/+6 %).
Il améliore la forme sans améliorer la prédiction globale : selon la règle, rejeté ; gardé en option.

### Conclusion
Le modèle E4d reste le meilleur prédicteur (0.082, plancher 0.072). Le coude et la pente du plateau sont pilotés
par le gradient de température près des plateaux ; une piste qui pourrait départager : la température de surface
mesurée (thermocouple) pendant la charge.


---

## E4f — pente vitreuse de la paroi en place ; règle de forme ; Windows ; avancement (18/11/2026)

**Demande** : le comportement élastique et la densification finale ne sont pas retrouvés ; règle revue : une brique
est gardée si l'erreur sur la courbe ne se dégrade pas (≤ +0.002) ET si la forme s'améliore. Lois libres (pas
forcément Gibson–Ashby) tant que ce qui sort de la littérature est signalé ; le bois se comporte comme un polymère.
Correctifs : `calibrer` plantait sous Windows (`fork`) ; avancement affiché pour les calculs longs.

### Diagnostic
Profils prévus (ε et T par couche, `scratch`) : la déformation avance des deux faces vers le cœur, en suivant la
chaleur ; la contrainte suit le seuil de la couche au front, de plus en plus froide → plateau qui monte. Le seuil
des couches chaudes était 5.5 fois plus bas que celui du cœur (H0, 130 °C) : coude trop bas, plateau trop pentu,
remontée finale trop douce (H1/H2 170 °C −13 à −24 % sur ε 0.48–0.58).

### Ce qui a marché : la pente vitreuse de la paroi EN PLACE
La pente sous Tg venait de la lignine ISOLÉE (plastification par l'eau, convertie en température par Kwei :
−0.0129 /°C). Calibrée sur les presses : **−0.0056 /°C** (plis −0.0043 à −0.0064). Le bois en place, sous sa
transition, ramollit 2.3 fois moins vite avec la température que ne le disait la lignine isolée ; la transition
au-dessus de Tg reste raide (s_r 0.027 /°C). Comportement typique d'un polymère semi-cristallin renforcé (cellulose).

| Validation croisée phase A (54 pièces) | E4e | **E4f** |
|---|---|---|
| Erreur sur la courbe, RMS log10 (plancher 0.072) | 0.082 | **0.074** |
| Plis réplicat 1 / 2 / 3 | 0.092 / 0.100 / 0.075 | 0.083 / 0.091 / 0.074 |
| Module apparent (RMS log10) | 0.159 | 0.136 |
| Limite élastique σ_y | 0.096 | 0.080 |
| Pente relative du plateau | 0.52 (biais +0.28) | 0.31 (biais +0.05) |
| Début de densification ε_D | 0.076 (biais +0.07) | 0.043 (biais +0.03) |
| Raideur de la densification (nouveau critère) | 0.086 (biais −0.07) | 0.054 (biais −0.02) |
| Biais par groupe H0 / H1 / H2 (130 ; 170 °C) | +7 +5 / −12 −14 / +8 +14 % | −3 0 / −5 −11 / +8 +12 % |
| Effet de vitesse H0 log10(σ200/σ2) à ε 0.1/0.2/0.3 (mesuré 0.33/0.39/0.41) | 0.31/0.44/0.53 | 0.27/0.31/0.37 |

Viscosité recalibrée sur les maintiens : C = 0.0747 (RMS r(t) 0.034 ; maintiens de validation 0.038).

### Testé et rejeté (tri : calibration réplicat 1, test 36 pièces ; 🟠 = hors références)
| Brique | Résultat | Raison |
|---|---|---|
| 🟠 seuil non local (bande d'effondrement d'épaisseur ℓ, analogue d'une bande de Lüders) | courbe 0.080 → 0.071, ℓ = 4.6 mm | forme plus mauvaise (module, pente, ε_D, remontée) : relève surtout le niveau de H1 |
| 🟠 crochet d'amorçage (limite haute puis front qui se propage au seuil, via le voisinage) | pic → 0.017 (butée) | aucun effet : pas de pic général dans les données |
| 🟠 contact des parois piloté par la compression de la paroi pleine (b ∝ Es^χ, K peu sensible à Tg) | χ = 0.6–0.7 | α en butée basse, ε_D plus mauvais |
| 🔵 gonflement de la paroi par l'eau liée | +0.002 | forme mixte |
| 🔵 surpression de vapeur dans les lumens fermés (Terzaghi/Biot) | −0.001 | aucun effet de forme : les surfaces chaudes sont sèches |
| 🟤 élargissement mesuré (largeur +8.1 %, longueur 0, ν_A = 0.14) | 0 | α compense |
| résistance de contact R_c (avec la pente calibrée) | 0.080 → 0.072 | forme plus mauvaise ; relève surtout H1 |

Constat : ℓ et R_c relèvent tous deux le niveau des pièces H1 (préchauffées à 95 °C) en rendant leurs surfaces
moins molles. L'écart H1 restant (−5 / −11 %) est un écart de NIVEAU, pas de forme : piste historique de
conditionnement (E0), toujours hors du modèle.

### Outils
- Calcul parallèle portable : « fork » sous Linux, « spawn » sous Windows/macOS (`courbes._pool`) ;
  test `tests/test_calcul_parallele.py` (même résultat qu'en série, démarrage « spawn » forcé).
- `densif5/avancement.py` : avancement affiché (k/N, %, écoulé, restant estimé) dans `calibrer` (chaque
  évaluation, avec son RMS), `calibrer --methode maintien`, `valider` (plis, pièces), `predire` (simulations, figures).
- Nouveau critère de forme `remontee` ; tableau de forme et règle d'acceptation dans le rapport de `valider`.
- Options désactivées (valeur 0 ou 1 = E4e) : `longueur_bande_mm`, `pic_effondrement`, `exposant_contact_paroi`,
  `hydrique.coefficient_biot`, `expansion_laterale`.

### Limites restantes (figures de validation croisée)
- Coude de H1 et H2 à 170 °C : mesuré net (montée linéaire puis plateau plat dès ε ≈ 0.03), prévu arrondi
  jusqu'à ε ≈ 0.08 ; H0 à 170 °C : petites marches au début (couches de surface qui cèdent une à une).
- Niveau : H1 170 °C −11 %, H2 170 °C +12 % (historique de conditionnement, non modélisé).
- Pièces à humidité non uniforme (autres phases) : 0.205, inchangé (profil d'humidité initial non simulé).


---

## E4g — partie élastique : compensation du pied, diagnostic, coude (18/11/2026)

**Demande** : améliorer la partie élastique (« de grosses disparités ») ; modèle physique universel, en utilisant
la littérature OU d'autres lois quand elle ne convient pas (l'acier = exemple de rigueur, pas de lois à copier).

### 1. Diagnostic (mesures seules, `diagnostic_elastique.png`)
Par pièce : pente élastique (plus grande pente sur Δε = 0.005), mise en contact (pied de la droite élastique),
coude (pente retombée à 50 %), largeur du coude (80 % → 20 %).
- L'écart du modèle par groupe (RMS 48 MPa sur la pente) dépasse la dispersion intra-planche (26) et entre planches
  (23) : défaut systématique.
- H0 (20 °C) et H1 (95 °C), même humidité (≈ 10 %) : pente mesurée presque égale (243 et 216 MPa à 130 °C) alors que
  le plateau baisse de 40 % ; déformation au seuil mesurée quasi constante (0.012–0.015).
- À 170 °C, le modèle cède trop tôt et en escalier (contrainte au coude −27 / −35 / −18 % pour H0 / H1 / H2).
- Pied de mise en contact : 0.0015 à 0.003 de déformation.

### 2. Retenu : compensation du pied de courbe (traitement des mesures) 🔵
Zéro de déformation recalé au pied de la droite élastique (ASTM D695, annexe « toe compensation ») : au début de la
courbe, le pied pesait plus que la pente élastique, et la calibration le compensait par une paroi trop molle.

| Validation croisée phase A (54 pièces) | E4f | compensation seule |
|---|---|---|
| Erreur sur la courbe (plancher 0.067 brut / 0.060 compensé) | 0.074 | **0.065** |
| Pente élastique (plancher entre planches 0.100) | 0.172 | **0.125** |
| Contrainte au coude | 0.137 | **0.119** |
| Module apparent | 0.142 | **0.116** |
| Limite élastique | 0.080 | 0.079 |
| Pente du plateau | 0.31 | 0.31 |
| Début / raideur de la densification | 0.043 / 0.054 | 0.040 / 0.051 |

(tri E4f sur 36 pièces pour les critères élastiques ; plancher = pièce prévue par la moyenne des pièces des AUTRES
planches de son groupe, sans modèle.) Paramètres : Es_v 16.4 GPa, κ 0.0167 : la paroi est plus raide et le seuil
plus bas relativement au module (σ_c/E* = 0.017, comme le rapport σ_pl/E_app mesuré en E2 : 0.016–0.026).

### 3. Défaut numérique trouvé : le coude dépend du maillage
Avec un seuil local, la couche de surface chauffée cède seule : H0 170 °C, contrainte au coude 2.55 / 2.12 / 1.55 /
1.02 / 0.96 MPa pour 20 / 40 / 60 / 120 / 240 couches (plateau inchangé, 4.8 MPa). Correction 🟠 : seuil non local
sur une épaisseur ℓ (une couche plus mince ne s'effondre pas seule ; longueur interne des modèles à gradient) ; avec
ℓ = 1 mm le coude converge (2.0 MPa ; mesuré 1.9). Test `test_coude_independant_du_maillage_avec_bande`.

| Variante (validation croisée, 54 pièces) | Courbe | Maintiens r(t) | Pente él. | Coude | Pente plateau | ε_D | Remontée | Marches |
|---|---|---|---|---|---|---|---|---|
| E4f | 0.074 | 0.038 | 0.172* | 0.137* | 0.31 | 0.043 | 0.054 | oui |
| compensation du pied | 0.065 | 0.042 | 0.125 | 0.119 | 0.31 | 0.040 | 0.051 | oui |
| + ℓ = 2 mm (chargements seuls) | 0.062 | 0.049–0.053 | 0.118 | 0.102 | 0.32 | 0.040 | 0.056 | non |
| **+ ℓ = 2 mm, calibration conjointe chargements + maintiens, Tg sèche libre** | **0.061** | **0.032** | 0.127 | 0.108 | 0.31 | 0.045 | 0.053 | **non** |

| **+ gonflement de la paroi par l'eau liée** (tri, 36 pièces) | 0.067 (0.068 sans) | 0.031 (0.033) | 0.115 | 0.098 | 0.33 | 0.039 | **0.037** | non |

(* tri sur 36 pièces.) Plancher : 0.060. Gonflement de la paroi (Stamm, aucun paramètre ; rejeté en E4b et E4f avec
la calibration sur les chargements seuls) : avec la calibration conjointe, raideur de la densification au plancher
(0.037), début de densification 0.045 → 0.039, α 1.18 → 1.04 (valeur physique) : **retenu**. ℓ seul dégradait les maintiens : la calibration sur les chargements seuls
raidissait la transition au-dessus de Tg (s_r 0.029 → 0.037) et les zones chaudes relaxaient trop à 170 °C.
**Retenu : calibration conjointe** (les maintiens sont des résultats de presse de la phase A ; C calibré avec le
reste ; `projet.json → calibration_courbes.poids_maintiens` = 1). La Tg sèche de la lignine en place, libre, va en
**butée haute (235 °C)** : les surfaces séchées à 170 °C restent raides, d'où le coude net et le plateau plat
mesurés pour H1/H2 (le modèle cédait plus bas puis remontait de ≈ 40 %). Plis : 0.071 / 0.079 / 0.061 ; maintiens
0.031 / 0.030 / 0.035.

### 4. Rejeté
| Brique | Résultat |
|---|---|
| 🟠 module instantané de la paroi (élastique) distinct du module relaxé (effondrement), ψ | ψ → 1 (butée) avec et sans compensation |
| contact imparfait pendant la pose (sous le seul poids) | R_pose → 1.3·10⁻³ m²K/W, aucun effet |
| raideur machine 200 kN/mm | module −0.095 → −0.088 log10 : négligeable |
| humidité par l'isotherme de l'enceinte | 14.4 % (H1, 90 % HR) et 19.8 % (H2, 98 % HR) prévus à l'équilibre, contre 10–12 et 16–19 % pesés (adsorption depuis l'état sec, équilibre non atteint) : la pesée reste la meilleure mesure |

### 5. Résultat final E4g (`valider`, calibration conjointe sur la phase A, 9 paramètres)
Compensation du pied + bande ℓ = 2 mm + gonflement de la paroi + calibration conjointe chargements/maintiens (C et
Tg sèche compris). Paramètres : Es_v 14.5 GPa, κ 0.0185, α 1.04, s_v 0.0081 /°C, s_r 0.031 /°C, k en place 9.09,
n_ρ 0.75, C 0.080, Tg sèche 235 °C (butée).

| Validation croisée (54 pièces sans leur planche) | E4f | **E4g** | plancher |
|---|---|---|---|
| Courbe, RMS log10 | 0.074 | **0.060** | 0.060 |
| Plis réplicat 1 / 2 / 3 | 0.083 / 0.091 / 0.074 | 0.068 / 0.076 / 0.062 | |
| Maintiens r(t) | 0.038 | **0.031** | |
| Limite élastique | 0.080 | 0.075 | 0.078 |
| Contrainte de plateau | 0.067 | 0.058 | 0.061 |
| Pente du plateau | 0.31 | 0.33 | 0.34 |
| Raideur de la densification | 0.054 | 0.037 | 0.037 |
| Début de densification | 0.043 | 0.039 | 0.019 |
| Pente élastique | 0.17* | 0.124 | 0.100 |
| Contrainte au coude | 0.14* | 0.105 | 0.084 |
| Largeur du coude | | 0.006 | 0.004 |
| Autres phases (humidité non uniforme) | 0.205 | 0.166 | |

Courbes lisses (plus de marches), coude net, plateau plat (`12c_validation_croisee_debut.png`). Restent : début de
densification (×2 le plancher, prévu ≈ 0.03 trop tard pour H1 170 °C et H2), coude de H0 170 °C 20–30 % trop haut,
écarts de niveau par planche (humidité mesurée).

### Humidité : ce qu'elle explique
Sensibilité : 1 point d'humidité déplace la courbe de 8–10 % (H1) et 5 % (H2). Les écarts de niveau restants
(H1 −5 / −11 %, H2 +7 / +11 %) valent 1 à 2 points, dans l'incertitude de la mesure (H0 : humidité ambiante supposée
9 ± 2 % ; C7a, C2a, C9a : masse anhydre estimée). Par planche, H1 va de +10 % (D1b) à −32 % (D3a) sur la pente
élastique : variabilité de planche.

### Outils
- `forme.py` : critères élastiques `E_el`, `sigma_coude`, `eps_coude`, `larg_coude` (rapports de calibration et de
  validation croisée).
- `valider` : `12c_validation_croisee_debut.png` (zoom ε < 0.12) ; `predire` : `12c_courbes_prevues_debut.png` ;
  figures par pièce : encart ε < 0.08.
- Tests : `tests/test_physique_elastique.py` (pied retrouvé, compensation, indicateurs du coude, maillage).


## E4h–E5 — partie élastique (suite), début de densification, ouverture (19/11/2026)

Règle inchangée : une brique n'est retenue que si la validation croisée s'améliore (courbe, maintiens, critères de
forme). Tri : calibration sur le réplicat 1, test sur les 36 autres pièces ; validation croisée complète (3 plis)
pour les candidats.

### Rejeté (E4h)

| Essai | Résultat | Décision |
|---|---|---|
| Parois visqueuses + contacts élastiques (deux branches) | courbe 0.0712, maintiens 0.053, ε_D 0.068 | rejeté : les maintiens relaxent jusqu'à ≈ 0.2, les contacts relaxent aussi |
| Fermeture progressive des lumens θ_cl 🟠 | θ → borne basse, résultats identiques | rejeté (aucun gain) |
| Gonflement des parois à l'humidité INITIALE (`gonflement_paroi = "initiale"`) | VC : courbe 0.0603 (=), maintiens 0.0321 contre 0.0314, ε_D 0.036 contre 0.039, remontée 0.034 contre 0.037, pente 0.332 contre 0.328 | non retenu : gain marginal, maintiens légèrement moins bons (option disponible) |
| Exposant de contact χ, m libre, δ libre | aucun gain | rejeté |

Comparaison à méthode égale (VC, script identique) : E4g = courbe 0.0603, maintiens 0.0314, ε_D 0.039, remontée 0.037.

### Retenu (E5) : épaisseur après ouverture

- **Constat** : la recouvrance mesurée est proportionnelle à σ_ouv/σ_max (r = 0.96).
- **Loi 🟠** : e_après = e0 − u_bois (1 − λ σ_ouv/σ_max). Raideur de décharge des jonctions ∝ σ_max (aire réelle ∝ charge, Bowden et Tabor). Détails dans `MODELE_PHYSIQUE.md` §5b.
- **λ = 0.439 🟢**, un seul paramètre, calibré en forme fermée. Le chargement et le maintien sont inchangés (non-régression identique).
- **Validation croisée** : e_après RMS **0.93 mm** (2.77 sans recouvrance ; plancher 0.30). Autres phases : 1.36 mm (3.85 sans).

### Essais d'ouverture mécanique (rejetés, options désactivées)

- **Fixation des contacts** 🟠 : ds/dt = (ε − ε_y − s)/τ_f, avec écoulement des parois dans les deux sens en décharge. Remontée, suivi à 200 N, sortie libre.
  - Résultat : e_après 1.57 mm et maintiens mieux prévus après 250 s.
  - Rejeté : la fin de chargement se dégrade (ε_D 0.057, remontée 0.065).
- **Maintiens calibrés sur 600 s** : e_après 0.78 mm, mais maintiens 0.048 contre 0.031. Rejeté.

### Ce qui reste

- **Relaxation longue** : le modèle (Eyring, une seule viscosité) relaxe trop peu au-delà de 250 s (r prévu 0.27 à 600 s, mesuré 0.10). C'est la source du biais de +0.4 mm sur e_après après 5–10 min.
  - Piste physique : la fixation (relaxation des contraintes stockées dans la matrice), mais sans dégrader la fin de chargement.
- **Début de densification** prévu trop tard pour les pièces chaudes et humides (H1 170 °C, H2 130 °C) : effet de température, sans brique gagnante pour l'instant.
- **Recouvrance différée pendant le suivi** (≈ 40 % de la recouvrance, mesurée par la presse à 200 N) : non modélisée. Seule l'épaisseur au pied à coulisse est prévue.

### Outils

- `calibrer` : λ calibré et écrit avec les autres paramètres (`--ecrire`).
- `valider` : e_après par pli et tableau par condition dans `RAPPORT_VALIDATION_CROISEE.md`.
- `simuler` : épaisseur après sortie prévue.
- Tests : `tests/test_ouverture.py`.


## E6 — relaxation longue : fluage mécanosorptif (19–20/11/2026)

### Diagnostic
Pendant le maintien, la limite d'écoulement moyenne des couches REMONTE après 60 s (D8a.3 : 4.2 → 8.1 MPa, module
59 → 134 MPa) : les couches chaudes sèchent (jusqu'à 4.4 %), leur Tg monte, elles se raidissent et la relaxation
s'arrête. Mesuré : la relaxation continue jusqu'à la fin (r ≈ 0.05–0.12 à 600 s ; E5 : 0.14–0.27).
Biais d'épaisseur après ouverture d'E5 selon le maintien : −0.47 / +0.63 / +1.03 mm (0 / 5 / 10 min).

### Retenu : fluage mécanosorptif 🔵
dε_ms = μ (σ/E*) |dM| : sécher sous contrainte accélère le fluage (Armstrong & Kingston 1960, Grossman 1976).
Forme sans dimension : μ = m_paroi E_s, m_paroi = 0.12–0.17 GPa⁻¹ (Salinas et al. 2022) → μ ≈ 2.
Implémenté comme une déformation irréversible imposée au pas suivant (explicite), dans chaque couche.

| Tri (calibration réplicat 1, test 36 pièces) | courbe | maintiens 250 s | 600 s | e_après | μ |
|---|---|---|---|---|---|
| E5 | 0.0665 | 0.0305 | 0.0404 | 0.94 mm | — |
| μ, maintiens 250 s | 0.0667 | 0.0293 | 0.0386 | 0.92 mm | 0.32 |
| **μ, maintiens 600 s** | 0.0672 | 0.0310 | **0.0346** | **0.79 mm** | **1.01** |

Validation croisée (3 plis) : courbe 0.0603 → 0.0608 (tolérance +0.002), maintiens 250 s 0.0314 → 0.0317,
**600 s 0.0404 → 0.0345**, **e_après 0.93 → 0.77 mm**, ε_D 0.039 → 0.037, remontée 0.037 → 0.034 ; élastique, plateau,
coude +0.001 à +0.002. μ par pli : 1.39 / 1.13 / 1.21. Calibration finale (54 pièces) : **μ = 1.22 ± 9 %**, λ = 0.460.
Maintiens 10 min (18 pièces), RMS sur r(t) de 1 à 590 s : 0.045 → 0.038 (`maintiens_E5_E6.png`).

### Rejeté
| Essai | Résultat |
|---|---|
| Retrait hydrique libre 🔵 (Wood Handbook, β = 0.0014 /%) | à la valeur des tables : relaxation beaucoup trop forte (−0.1 à −0.25 sur r) ; calibré : β et μ en butée basse, courbe 0.0704, maintiens 0.036 |
| Module instantané au-dessus de Tg (ψ_r, équivalence temps-température) | ψ_r → 1 (butée), aucun changement |
| Maintiens 600 s sans mécanosorption (E5) | maintiens 0.048 : le modèle ne peut pas suivre la relaxation longue sans un mécanisme de plus |

### Partie élastique : ce que montrent les mesures
De H0 (pièce à 20 °C) à H1 (95 °C) à 130 °C, le module élastique mesuré baisse de 13 % (242 → 211 MPa), le modèle
prévoit −43 %. La contrainte au coude baisse de 12 % (prévu −30 %), le plateau de 43 %. Le module élastique est
donc moins sensible à la transition que l'effondrement. Le module instantané (ψ, ψ_r) n'a pas été retenu par la
calibration ; l'écart de H1 130 °C dans les plis de test reste dans la dispersion entre planches (−32 à +10 % par
planche). Pas de lien avec la densité (r = −0.04) ; lien faible avec l'humidité mesurée à l'intérieur des groupes
(r = −0.33 à −0.46 sur les résidus) : l'humidité mesurée par pièce reste imprécise (constat E0).

### Début de densification par groupe (biais prévu − mesuré)
H0 130 °C −0.022 ; H0 170 °C +0.018 ; H1 130 °C +0.020 ; **H1 170 °C +0.057** ; **H2 130 °C +0.047** ; H2 170 °C +0.017.
Pas de tendance simple en T ou M : pas de brique proposée pour l'instant.

### Outils
- `calibrer --reprendre` : la calibration écrit ses meilleurs paramètres après chaque évaluation
  (`resultats/calibration_en_cours.json`) et peut repartir de là après une interruption.
- Mise à jour : les paramètres calibrés (étiquette CAL) sont toujours remplacés par les valeurs livrées (une
  calibration va avec sa version du modèle) ; correctif E5a.
- Tests : `tests/test_mecanosorption.py`.

## E7 — autres phases (B, C) : diagnostic, aucune brique retenue (20/11/2026)

Erreur E6 sur les 16 pièces des phases B et C : RMS log10 0.163 (phase A : 0.06). Elle vient surtout de 4
échantillons : B3a (+0.22 à +0.28, aux 3 vitesses), B11a.3 (+0.29), D11b.2 (+0.21), D11b.3 (+0.09). Les pièces à
humidité cohérente (C6a, B1a.1, C9a.1) sont au niveau de la phase A (0.013 à 0.04).

**Brique testée et rejetée : profil d'humidité initial** (🔵 diffusion de Fick, pesées datées) : avant l'essai, les
pièces H1/H2 passent 1 à 2 jours à 95 °C et leur humidité moyenne change de 5 à 13 points (H1 : 6 → 20 → 10 %) ;
le profil est reconstruit depuis les pesées (`hydrique/historique.py`, `donnees/historique_pesees.py`). Tri avec
calibration : D va en butée basse (1e-10 m²/s, profils très marqués), courbe 0.0672 → 0.0705, maintiens 0.031 → 0.035,
pente du plateau 0.33 → 0.42. Option désactivée (`modele.profil_humidite_initial`, `hydrique.diffusion_transverse_m2_s` = 0).

**Diagnostic : l'humidité d'entrée des pièces spéciales est fausse de plusieurs points.**
- Les 3 pièces de B11a, issues du même échantillon conditionné d'un bloc et pesées au même moment (13/10 15 h),
  sortent à 20.4 / 16.3 / 12.6 % : impossible physiquement. L'humidité d'une pièce découpée est calculée avec une masse
  anhydre ESTIMÉE (m0 de l'échantillon au prorata de la longueur) : la densité varie le long de l'échantillon.
- Mesuré : B11a.3 (« 12.6 % ») se comporte comme une pièce H2 (σ(0.2) = 1.02 MPa ; H2 : 1.0–1.4 ; H1 : 2.3–2.9).
- Humidité qui ferait coller le modèle (inversion) : B11a.3 22.6 % (l'échantillon était à 19.5–23 %), C9a.3 18.7 %,
  C9a.2 9.0 % : plausibles ; l'erreur tombe alors à 0.02–0.04. Avec ces 4 pièces corrigées : 0.163 → 0.143 ; sans
  B3a et D11b.3 (humidité requise 25 %, implausible : effet de planche, B3a est la planche la moins dense) : 0.093.
- Reste un effet de vitesse sur H1 (B1a) : 2 et 200 mm/min prévus trop raides (+0.11, +0.07 ; 20 mm/min : +0.01) ;
  une seule planche, pas de brique.

**Mesure qui réglerait le problème** : sécher à l'étuve (103 °C, masse constante) les pièces densifiées des
échantillons spéciaux (B3a, B11a, C9a, D11b) et, si possible, toutes les autres : la masse anhydre de CHAQUE pièce
devient mesurée, et M0 = masse avant / m0 − 1 aussi (Excel : « Masse anhydre pièce – estimée (modifiable) »).

## E8 — début de densification : diagnostic, aucune brique retenue (20/11/2026)

Biais ε_D (prévu − mesuré, critère d'efficacité d'Avalle), E6, 54 pièces : H0 130 °C −0.010, H0 170 °C +0.027,
H1 130 °C +0.013, **H1 170 °C +0.056**, **H2 130 °C +0.042**, H2 170 °C +0.021.

**Le modèle se trompe de sens sur l'effet des plateaux** : mesuré, ε_D baisse de 130 à 170 °C (H0 0.526 → 0.513,
H1 0.494 → 0.476) ; prévu, il monte (0.516 → 0.540, 0.507 → 0.532). Les courbes normalisées par le plateau montrent
pourquoi : mesuré, le plateau reste plat jusqu'à ε ≈ 0.45 puis remonte d'un coup ; prévu, la remontée est plus
précoce et plus étalée (pente du plateau H1/H2 : 1.00–1.18 prévu, 0.81–0.95 mesuré).

**Ce que fait le modèle à 170 °C (B4a.1, H1)** : la face posée sur le plateau sèche pendant les 35 s de pose
(M = 1.5 %), sa Tg remonte, elle devient vitreuse et raide : à ε = 0.45 global, les 2 mm extérieurs ne sont comprimés
qu'à 0.02–0.09, la bande d'effondrement est à ≈ 3 mm sous la face (ε = 0.47–0.49). Le reste de la pièce doit donc
prendre plus de déformation : la densification d'ensemble arrive plus tard et plus progressivement.
La littérature du pressage à chaud 🔵 dit l'inverse : les faces au contact des plateaux chauds se densifient
d'abord (profil de densité à pics de surface, Wang & Winistorfer ; Kamke).

| Essai (tri, test 36 pièces ; E6 : courbe 0.0672, maintiens 600 s 0.0346, ε_D 0.037, pente 0.331, remontée 0.033) | Résultat | Décision |
|---|---|---|
| Gonflement de paroi à l'humidité initiale (paroi figée) | ε_D −0.005 | négligeable |
| Séchage plus lent (D_v = 3e-6, 1e-6 ; sans recalibration) | ε_D 0.045 / 0.069 | pire |
| Sans séchage (diagnostic) | ε_D 0.068, courbe 0.24 | pire |
| ℓ = 0 ; Tg sèche 205 °C (diagnostic couches) | faces toujours peu comprimées | sans effet |
| Fermeture progressive des lumens θ_cl (calibré : 0.086) | courbe 0.0673, maintiens 0.0342, ε_D 0.035, pente 0.323 | gain marginal, non retenu |
| Résistances de contact R_c (1.6e-3) et de pose R_pose (1.3e-2 m²K/W, valeurs plausibles ; Tg sèche quitte la butée) | courbe 0.0661, ε_D 0.036, mais maintiens 0.0381 et remontée 0.040 | rejeté (maintiens) |

**Mesure qui trancherait** : le profil de densité dans l'épaisseur de quelques pièces densifiées à 130 et 170 °C
(densitométrie X, ou tranches de 1 mm pesées). Le modèle prévoit des faces PEU densifiées à 170 °C ; la littérature,
des faces PLUS densifiées. Si les faces sont denses, c'est la raideur du bois chaud et sec en surface (Tg sèche,
séchage pendant la pose) qu'il faut revoir ; si elles ne le sont pas, l'écart vient d'ailleurs (forme du contact
des parois).

## E9 — ouverture complète : remontée du plateau et suivi à 200 N (20/11/2026)

**Mesuré** (courbes de la presse, 54 pièces) : sans maintien, ≈ 60 % de la recouvrance est instantanée (remontée,
1.8 à 3.4 mm), ≈ 40 % différée (suivi de 60 s, 1.1 à 2.7 mm) ; après la sortie, −0.3 à +0.5 mm (bruit). Une pièce a un
suivi aberrant (H0 170 °C, 5 min : +9.5 puis −9.3 mm) : exclue.
- Remontée : le déplacement recouvré suit ln(F_ouv/F) (contact à raideur ∝ charge, Greenwood & Williamson 1966) ;
  la force chute un peu plus vite au début : Δ/Δ_fin = [ln(F_ouv/F)/ln(F_ouv/F_fin)]^p, p = 1.31 (1.29–1.33 par pli).
- Suivi : exponentielle étirée (KWW) τ = 7.8 s, β = 0.68 (un seul temps : RMS 0.085 ; KWW : 0.024).
- φ = 0.61 (0.54–0.66 par groupe, sans tendance en T ou M). Après maintien, φ mesuré 0.44 (5 min), 0.29 (10 min) : non
  modélisé (recouvrances faibles).

**Modèle** : R = λ r_ouv u_bois (E5, λ = 0.462 recalé sur la recouvrance totale), part instantanée φR (remontée),
part différée (1 − φ)R f(t). Constantes mesurées en forme fermée sur les courbes d'ouverture des pièces de calibration.

| Validation croisée (3 plis) | Modèle | Plancher |
|---|---|---|
| recouvrance pendant la remontée | 0.47 mm | 0.13 mm |
| recouvrance pendant le suivi | 0.46 mm | 0.27 mm |
| courbe d'épaisseur pendant le suivi | 0.38 mm | 0.17 mm |
| force de remontée, sans maintien (log10) | 0.136 (sans p : 0.204) | 0.068 |
| force de remontée, maintien 5 / 10 min | 0.35 / 0.61 | 0.18 / 0.15 |
| épaisseur après sortie | 0.77 mm (inchangée) ; autres phases 1.26 mm (E6 : 1.36) | 0.30 mm |

Après maintien, l'erreur vient surtout du niveau de force à l'ouverture (relaxation après 5–10 min encore un peu
lente, E6) : biais de la recouvrance instantanée +0.24 mm (5 min), +0.42 mm (10 min).
Nouveau : `13_ouverture_prevue.png` (`predire`), tableau « Courbes d'ouverture » dans le rapport de `valider`,
recouvrances et épaisseur en fin de suivi dans `simuler`. Tests : `tests/test_ouverture.py`.


## E9b — tests d'extrapolation : prédire une condition jamais vue (20/11/2026)

Calibration complète (10 paramètres, chargements + maintiens) sur une partie des conditions ; prédiction d'une
condition ENTIÈRE jamais vue. Référence (validation croisée par réplicat, toutes conditions vues) : courbe 0.061,
maintiens 0.035.

| Test | Calibré sur | Prédit | Courbe (RMS log10) | Biais | Maintiens | Remarques |
|---|---|---|---|---|---|---|
| Température des plateaux | 130 °C (27 pièces) | 170 °C (27) | **0.077** | −1 % | 0.062 | Tg sèche → 208 °C (littérature 205), μ → 2.0 (littérature ≈ 2) |
| Température initiale | pièces à 95 °C, H1 + H2 (36) | pièces à 20 °C, H0 (18) | **0.083** | +17 % | 0.024 | plateau 0.056 ; élastique 0.175, pente du plateau 0.53 |
| Humidité, tout calibré | H0 + H1 (36) | H2 (18) | 0.308 | +100 % | 0.031 | H0 et H1 ont presque la même humidité (9 et 10 %) : k de Kwei va en butée basse (2), Tg sèche 165 °C |
| Humidité, k et Tg sèche de la littérature | H0 + H1 | H2 | 0.225 | +63 % | 0.054 | s_r (ramollissement au-dessus de Tg) → 0 : H0/H1 sont presque entièrement sous Tg |
| Humidité, k, Tg sèche ET s_r de la littérature (10 ; 205 °C ; 0.035 /°C, ordre de grandeur DMA, Salmén 1984) | H0 + H1 | H2 | **0.075** | −5 % | 0.057 | forme bonne (coude 0.073, élastique 0.124) ; mais n_ρ et s vont en butée (compensations) |

**Conclusions**
- En température (plateaux ou état initial), le modèle extrapole : erreur +25 à +35 % au-dessus de la validation
  interne, sans biais majeur. La physique porte l'effet de la température, elle ne l'apprend pas.
- En humidité, les essais ne contiennent pas l'information (deux états presque identiques sous Tg et un seul
  au-dessus). Avec les constantes de l'eau de la littérature, H2 est prédit correctement sans avoir été vu : la
  structure est bonne, mais ces constantes doivent être MESURÉES (DMA du bois humide en température) et non
  calibrées pour que l'extrapolation en humidité soit sûre.
- Les tests sans k et Tg sèche calibrés font remonter la Tg sèche vers sa valeur de littérature : sa butée à 235 °C
  dans la calibration complète est une compensation (probablement de l'effet de l'eau), pas une propriété du bois.

## E10 — outils de prédiction, ouverture après maintien, extrapolations complémentaires (20/11/2026)

### Retenu
**Part instantanée de l'ouverture par la loi de contact** (aucun paramètre de plus) : mesuré, la part instantanée
varie comme r^1.34 (corrélation 0.95) et la part différée comme r^0.82. La loi de contact de la remontée
(Greenwood & Williamson) donne directement une amplitude ∝ r ln(F_ouv/F_suivi). λ = 0.489.

| Validation croisée (3 plis) | E9 | E10 | + part différée ∝ r^q |
|---|---|---|---|
| épaisseur après sortie | 0.77 mm | **0.69 mm** | 0.74 mm |
| recouvrance pendant la remontée | 0.47 mm | **0.41 mm** | 0.41 mm |
| force de remontée (log10) | 0.322 | **0.283** | 0.281 |
| biais après 5 / 10 min | +0.47 / +0.75 mm | +0.28 / +0.59 mm | +0.40 / +0.70 mm |

### Rejeté (comme défaut)
**Constantes de l'eau de la littérature figées dans la calibration interne** (k = 10, Tg sèche 205 °C,
s_r 0.035) : premier pli 0.070 → 0.086 (courbes), 0.034 → 0.043 (maintiens), n_ρ et s en butée. Validation arrêtée
après le premier pli (écart très au-delà de la tolérance). Disponible : mettre ces valeurs avec `"fige": true`.

### Extrapolation humide → sec (`python main.py extrapoler -s 5,6`)
| Test | Courbe | Biais | Maintiens | e_après | Détail |
|---|---|---|---|---|---|
| H0 + H1 depuis H2, tout calibré | 0.122 | −12 % | 0.034 | 1.17 mm | H0 0.05–0.07 ; H1 trop mou ≈ 28 % ; k → 12.3 (littérature 10) ; Es_v en butée (30 GPa) |
| H0 + H1 depuis H2, eau de la littérature | 0.109 | +6 % | 0.040 | 1.13 mm | H1 0.08–0.13 ; H0 0.10–0.12 ; s en butée |

Bilan des extrapolations (E9b + E10) : température 0.077–0.083 ; humidité sec → humide 0.308 (littérature 0.075) ;
humide → sec 0.122 (littérature 0.109). H1 (95 °C, 10 %, au milieu de la transition vitreuse) est la condition la plus
difficile à extrapoler. Partant de H2 seul, la calibration ne converge pas (directions plates : paramètres non
identifiables) : `extrapoler` plafonne désormais à 250 évaluations.

### Outils ajoutés
- `aveugle -f plan.json` / `comparer -f dossier` : prédiction à l'aveugle scellée (SHA-256), comparaison ultérieure.
- `extrapoler [-s …]` : tests « condition jamais vue » (6 tests par défaut).
- Intervalles à 95 % (`config/incertitudes.json`, écrit par `valider`) dans `simuler` et `aveugle`.
- Profil de densité prévu en fin de charge (`simuler`, `aveugle`).
- `donnees/masses_anhydres_etuve.csv` : masses anhydres mesurées après essai (humidité et densité vraies).
- Paramètre mesuré figé (`"etiquette": "MES"` ou `"fige": true`) : jamais recalibré.
- Calibration de référence gelée (`config/calibration_reference.json`), vérifiée par `predire`, `simuler`, `aveugle`.
- Tests : `tests/test_outils_e10.py`.


## E11 — recouvrance couche par couche, pondérée par l'eau liée ; décharge dans l'intégrateur (25/11/2026)

### Démarche
1. Diagnostic (scratch/e11/ana.py, ana2.py) : résidus E10 de e_après (validation croisée) contre l'état des couches à
   l'ouverture. Corrélation avec l'humidité des couches écrasées (pondérée par h0·ε) : −0.83 au total, −0.68 à −0.84
   à durée de maintien égale ; avec T − Tg : −0.53 ; avec la souplesse de la paroi : −0.44. Les pièces humides
   rendent plus que prévu, les pièces séchées pendant le maintien moins : c'est la « fixation » par séchage sous
   charge (Navi & Heger 2004).
2. Formes testées (en échantillon, λ réajusté) : sigmoïde de T* (0.60 mm), exp(min(T*,0)/w) (0.59), (Es_v/Es)^a
   (0.63), surpression de vapeur (0.68, coefficient négatif : rejetée), ΔTg(M) (0.46, sans paramètre), M (0.47),
   **M + M_c (0.40)**. Les deux parts (remontée et suivi) s'améliorent avec le même poids.
3. Correction trouvée en vérifiant l'égalité intégrateur / post-traitement : E10 prenait l'écrasement en fin de
   charge. Pendant le maintien, la presse se détend (Δσ A/k) : l'écrasement à l'ouverture est celui de la fin du
   maintien. Seule, cette correction donne 0.69 → 0.64 mm.
4. Validation croisée (scratch/e11/cv11.py, paramètres de courbe de chaque pli E6, M_c et λ ajustés sur les
   seules pièces de calibration du pli) :

| | E10 | fin de maintien | E11 (M + M_c) |
|---|---|---|---|
| e_après | 0.688 | 0.637 | **0.367** mm |
| remontée (recouvrance) | 0.412 | 0.416 | **0.301** mm |
| suivi (recouvrance) | 0.466 | 0.470 | **0.366** mm |
| courbe de suivi | 0.383 | 0.384 | **0.320** mm |
| force de remontée | 0.283 | 0.285 | **0.252** log10 |
| biais 0 / 5 / 10 min | −0.12 / +0.26 / +0.58 | −0.09 / +0.14 / +0.45 | **−0.01 / −0.06 / +0.23** mm |
| H0 / H1 / H2 (RMS) | 0.73 / 0.52 / 0.79 | 0.67 / 0.45 / 0.75 | **0.39 / 0.40 / 0.29** mm |

   M_c par pli : 6.0 / 6.5 / 8.0 % (stable). Plancher (dispersion entre planches) : 0.30 mm.
5. Hors phase A (calibré sur toute la phase A, λ = 0.469, M_c = 7.0 %) : autres phases 1.20 → **0.72 mm** (9 pièces) ;
   autres vitesses 2.55 → **1.60 mm** (7 pièces).
6. Courbes et maintiens : inchangés (la mécanique de charge et de maintien n'est pas modifiée).

### Code
- `mecanique/recouvrance.py` (nouveau) : poids (M + M_c)/(M_ref + M_c), recouvrance de chaque couche.
- `resolution/integrateur.py` : `Resultat.etat_fin` (T, M, ε, εp, σ des couches en fin de simulation) ;
  `avec_ouverture=True` → décharge couche par couche (`ouverture_couches`) ; elle redonne exactement l'épaisseur
  après sortie du post-traitement (test).
- `calibration/ouverture.py` : écrasement en fin de maintien ; facteur d'humidité ; `calibrer` ajuste M_c avec λ ;
  `calibrer_M_c`.
- `resolution/aveugle.py`, `main.py simuler` : profil de densité après la sortie (CSV : fin de charge et après sortie).
- `main.py calibrer / valider` : M_c ajusté et écrit avec λ.
- Configuration : `solide_cellulaire.recouvrance_humidite` {forme M_plus_Mc, M_ref 10 %, M_c 7.0 % CAL} ; λ 0.469 ;
  `config/incertitudes.json` (e_après 0.37 mm, remontée 0.30, suivi 0.37) ; calibration de référence réécrite.
- Tests : `tests/test_recouvrance.py` (5).

### Reste
- Biais +0.23 mm après 10 min de maintien.
- Les cycles (paliers, charge–décharge) demandent une loi de RECHARGE des couches déchargées : E12.


## E12 — protocoles libres : paliers, décharges, recharges (25/11/2026)

### Fait
- `resolution/cycles.py` : intégrateur multi-segments (charge, maintien, decharge, maintien_force, sortie) ; mise
  en place d'abord. Charge et maintien : mêmes opérations, même ordre que `integrateur.simuler_charge`.
- Décharge : lois E10–E11 couche par couche, étendues à une décharge partielle (part différée en proportion de la
  part instantanée libérée). Force constante : fluage d'Eyring à σ fixée + mécanosorption. Recharge : couches en
  série avec les contacts qui se referment (même loi log, réversible), résolue par bissection sur σ.
- Choix testés pendant le développement :
  - recharge « contacts seuls jusqu'à σ_o, puis la couche » : saut de contrainte (7.3 → 6.2 MPa) quand la couche,
    réchauffée pendant la décharge, s'écoule plus bas que σ_o ; remplacé par la mise en série (pas de saut) ;
  - force constante sans fluage : la contrainte de recharge après une décharge partielle était surestimée.
- `main.py cycles -f …` : journal par segment (σ, épaisseur, ρ moyenne), CSV temporel, profils de densité à la fin
  de chaque segment, figure `cycles.png` ; avertissement « NON VALIDÉE » hors protocole des essais ; taux hors
  0.55–0.62 signalé.
- `config/exemple_cycles.json` (4 protocoles).
- Tests : `tests/test_cycles.py` (7) : protocole standard = intégrateur (au bit près) et E11 (0.0004 mm) ; paliers
  courts → continu ; palier long plus mou ; recharge referme la recouvrance ; décharge partielle rend moins ;
  segments invalides ; reconnaissance du protocole standard.

### Limites
- Aucun essai pour valider les paliers, décharges et recharges : à tester à l'aveugle si une campagne le permet.
- La recharge suppose des contacts élastiques réversibles (Greenwood & Williamson) ; la mémoire de la recouvrance
  restée ouverte est intégrée à la géométrie lors d'une nouvelle décharge (hypothèse simple).


## E13 — début de densification à 170 °C, relaxation longue (25/11/2026)

Objectif : ε_D (début de densification, 2 fois le plancher : 0.037 contre 0.019) et biais de +0.23 mm sur
e_après après 10 min. Diagnostic (calibration de référence, phase A) : ε_D prévu trop tard de +0.02 à +0.06,
surtout H1 170 °C (+0.056) et H2 130 °C (+0.042). Mesuré, ε_D baisse avec la souplesse du bois (H1 ≈ H0 en
humidité mais plus chaud : 0.49 contre 0.52) ; dans le modèle, seul le gonflement par l'eau le fait baisser.

Deux options ajoutées (désactivées) :
- `viscosite.mecanosorption_module = "vitreux"` : complaisance mécanosorptive de la paroi constante (E* de la
  paroi vitreuse), au lieu d'être proportionnelle à la souplesse de la couche.
- `solide_cellulaire.ramollissement_densification` χ_D : α_eff = α (Es_v/Es)^χ_D (paroi ramollie repliée plus
  compacte).

| Tri (cal. réplicat 1, test 36 pièces) | courbe | maintiens 600 s | ε_D | remontée | pente |
|---|---|---|---|---|---|
| référence (E6–E12) | 0.0672 | 0.0346 | 0.037 | 0.033 | 0.331 |
| mécanosorption « vitreux » | 0.0667 | **0.0271** | 0.041 | 0.038 | 0.323 |
| χ_D seul (χ_D → 0.096) | 0.0688 | 0.0380 | **0.027** | 0.037 | 0.368 |
| les deux | 0.0671 | **0.0222** | 0.038 | 0.034 | 0.330 |

Validation croisée complète (3 plis) des deux options ensemble, contre la référence :
courbe 0.0617 (0.0608) ; maintiens 600 s **0.024** (0.035) ; ε_D 0.0385 (0.0367) ; remontée 0.0356 (0.0339) ;
pente 0.333 (0.330) ; ouverture : e_après 0.399 mm (E11 : 0.367), remontée (force) **0.193** (0.252), biais
0 / 5 / 10 min +0.03 / −0.15 / +0.09 mm (E11 : −0.01 / −0.06 / +0.23).

Décision : **non retenu**. Les maintiens s'améliorent nettement (−32 %), mais ε_D, la remontée et e_après se
dégradent légèrement, et χ_D, bien calibré en tri, ne corrige pas ε_D en validation croisée. De plus, la
complaisance mécanosorptive obtenue (μ/Es_v ≈ 0.8 GPa⁻¹) est 5 à 6 fois la valeur de la paroi en littérature
(0.12–0.17 GPa⁻¹, Salinas et al. 2022). Options gardées dans le code, désactivées.

Conclusion : le début de densification à 170 °C n'est pas corrigeable avec les seules courbes de presse. La mesure
qui trancherait : un profil de densité de quelques pièces (le modèle prévoit des faces peu densifiées à 170 °C).


### E13 — décision révisée : RETENU (objectif : l'essai entier)
L'objectif devient de prédire l'essai entier (charge, maintien, remontée, suivi) ; l'erreur sur e_après (0.37 mm)
est jugée acceptable. Les deux options sont donc activées par défaut, avec q = 0.84 (part différée ∝ r^q,
mesuré en E10) :

| Validation croisée (3 plis, 54 pièces) | E12 | **E13** |
|---|---|---|
| courbe de chargement (log10) | 0.0608 | 0.0617 |
| maintiens 1–600 s (r) | 0.035 | **0.024** |
| force pendant la remontée (log10) | 0.252 | **0.194** |
| recouvrance pendant la remontée | 0.301 mm | **0.276 mm** |
| recouvrance pendant le suivi | 0.366 mm | 0.365 mm |
| courbe de suivi | 0.320 mm | **0.315 mm** |
| épaisseur après sortie | 0.367 mm | 0.390 mm |
| biais e_après 0 / 5 / 10 min | −0.01 / −0.06 / +0.23 | +0.01 / −0.08 / +0.14 mm |
| ε_D / remontée (forme) | 0.0367 / 0.0339 | 0.0385 / 0.0356 |

Calibration de référence (54 pièces) : Es_v 14 761 MPa, κ 0.01836, α 0.963, n_ρ 0.728, s 0.00829, s_r 0.0340,
k 8.98, C 0.0716, Tg sèche 235 (butée), μ 12.72 (m_p = μ/Es_v ≈ 0.86 GPa⁻¹ 🟠), χ_D 0.0506 ; λ 0.459, M_c 8.0 %.
Autres phases : courbe 0.165 (E12 0.166), e_après 0.72 mm (=).
Nouveau : `figures.essai_complet` (14_essais_complets.png, dans `predire` et `valider`) : force et épaisseur sur
tout l'essai, prévues contre mesurées.


## E13b — retirer ce qui est mal déterminé (25/11/2026)

Critère de robustesse (« un autre arbre ») : une constante calibrée est acceptable si les données la fixent,
c'est-à-dire si elle garde la même valeur d'un pli de validation croisée à l'autre (planches différentes).

| Constante (E13, 3 plis) | Valeurs | Variation |
|---|---|---|
| μ (mécanosorption) | 14.0 / 12.7 / 11.9 | 7 % : bien déterminée |
| C, k, κ, α, Es_v | | 1–4 % |
| s, s_r | | 8–14 % |
| χ_D | 0.045 / 0.031 / 0.074 | **36 % : mal déterminée** → retirée |
| n_ρ | 0.29 / 0.69 / 1.05 | **45 %** (déjà en E4–E12) : à fixer par des pièces de densités différentes |

E13b = E13 sans χ_D (10 paramètres calibrés). Validation croisée :

| | E12 | E13 | **E13b** |
|---|---|---|---|
| courbe | 0.0608 | 0.0617 | **0.0605** |
| maintiens 600 s | 0.0345 | 0.0235 | 0.0279 |
| ε_D / remontée (forme) | 0.0367 / 0.0339 | 0.0385 / 0.0356 | 0.0396 / 0.0373 |
| pente du plateau | 0.330 | 0.333 | **0.327** |
| e_après | 0.367 mm | 0.390 mm | 0.376 mm |
| remontée (recouvrance / force) | 0.301 mm / 0.252 | 0.276 mm / 0.194 | 0.279 mm / 0.205 |
| suivi (recouvrance / courbe) | 0.366 / 0.320 mm | 0.365 / 0.315 mm | **0.359 / 0.312 mm** |
| biais e_après 0 / 5 / 10 min | −0.01 / −0.06 / +0.23 | +0.01 / −0.08 / +0.14 | +0.01 / −0.07 / +0.12 mm |

μ par pli : 15.4 / 13.8 / 14.1 (5 %). Retenu : moins de paramètres, tous bien déterminés sauf n_ρ (inchangé),
meilleure courbe et meilleure ouverture que E13 ; seul coût : début et raideur de densification (+0.003).
Écarté : μ fixé à une valeur de littérature (eucalyptus, essence et direction différentes : sans pertinence).


## E13c — aide intégrée, mise à jour de la documentation (26/11/2026)
Aucun changement de calcul. `python main.py` (sans commande) et `python main.py --help` listent toutes les commandes
avec leur rôle, un exemple et le fichier modèle à copier (dont les étapes de `cycles`). `MODELE_PHYSIQUE.md` : bloc « État actuel (E13b) » en tête ; tests d'extrapolation
signalés comme faits avec E9–E10 (à relancer) ; incertitudes E13b. `LISEZMOI.md` : erreur e_après 0.38 mm.
`analyse/incertitude.py` : valeurs par défaut E13b (si `config/incertitudes.json` manque). Titre de la figure de
`cycles` sans numéro de version.


## E14 — module élastique de la paroi distinct de celui de l'effondrement (28/11/2026)

### Diagnostic (calibration de référence E13b, phase A)
Pente élastique moyenne mesurée / prévue (MPa) : H0 130 °C 244 / 258 ; H0 170 °C 201 / 248 ; H1 130 °C 215 / 148 ;
H1 170 °C 152 / 135 ; H2 130 °C 92 / 84 ; H2 170 °C 75 / 75. Mesuré : la limite élastique en déformation est presque
constante (≈ 1 %) ; la température du cœur (20 → 95 °C, H0 → H1, même humidité) change peu la pente (−12 %, prévu
−43 %), l'eau beaucoup (H1 → H2 à 95 °C : −57 %). État des couches à ε = 0.005 : la souplesse est répartie dans toute
l'épaisseur (les 20 % de couches les plus souples ne font que 22–29 % de la souplesse) : c'est le CŒUR qui fixe la
pente élastique, et dans le modèle E13b le cœur de H1 (95 °C, T − Tg ≈ −16 °C) était 46 % plus souple que celui de H0
à cause de la pente vitreuse s, calibrée pour l'effondrement.

### Briques testées (tri : calibration réplicat 1, test 36 pièces ; référence : courbe 0.0667, maintiens 0.0271,
pente élastique 0.115, coude 0.097, ε_D 0.041, remontée 0.038, pente du plateau 0.323)
| Brique | Résultat | Décision |
|---|---|---|
| paroi composite (Voigt) : Es_el = φ_c Es_v + (1 − φ_c) Es | φ_c → 0.01 (butée) : un plancher non ramolli rend H2 2 fois trop raide | rejetée |
| pente vitreuse élastique s_E seule | s_E → 0.0080 = s : aucun gain | rejetée |
| module instantané de transition ψ_r (sans recalibration) | H1 130 °C inchangé, H2 plus raide | rejetée |
| séchage plus rapide (D_v = 2·10⁻⁵, borne haute) | courbe 0.0658, maintiens 0.024, ε_D 0.035, remontée 0.032, mais pente du plateau 0.358 ; validation croisée : courbe 0.0610, maintiens 0.025, e_après 0.404 mm (0.376), pente du plateau 0.359 (0.327) | non retenue (mixte, en butée) ; D_v reste 1·10⁻⁵ |
| s_E + s_rE (pentes propres à l'élastique sous et au-dessus de Tg) | courbe 0.0637, élastique 0.094, ε_D 0.033 ; maintiens 0.032 (plus mauvais) | modifiée ↓ |
| **s_E + s_rE + module des parois effondrées = module de l'effondrement** | courbe 0.0638, élastique 0.096, maintiens **0.0245**, ε_D 0.038, remontée 0.034, pente 0.331 ; s_E → butée basse (≈ 0) | **retenue, s_E = 0** |

Pourquoi le troisième point : la pente élastique est celle des cellules intactes (flexion des parois). Une fois les
cellules effondrées, la raideur de décharge est celle du réseau de parois écrasées, piloté par le même module que
l'effondrement. Avec un seul module raidi partout, les maintiens relaxaient trop vite. Passage progressif :
E_u = [E_r + (E_el − E_r) exp(−ε_p/ε_y)]/(1 − ε_p)³, aucun paramètre.

### Loi retenue (E14)
- Module élastique de la paroi : Es_el = Es_v · exp(−s_rE · w · ln(1 + e^(T*/w))) — pas de ramollissement vitreux
  (s_E = 0, butée basse en calibration), transition au-dessus de Tg plus raide que pour l'effondrement
  (s_rE = 0.069 /°C contre s_r = 0.031). Même T* = T − Tg(M) (Kwei), même w.
- Effondrement : σ_c = κ E*(Es) inchangé ; Es garde s et s_r.
- 1 paramètre calibré de plus (s_rE) ; s_E fixé.
Lecture physique 🟠 (base 🔵 physique des polymères) : sous Tg, le module d'un polymère vitreux varie peu avec la
température, alors que sa contrainte d'écoulement baisse nettement ; la transition vitreuse fait chuter le module
élastique. Es_v (module de référence) passe de 14.6 à ≈ 9.5 GPa, proche du module de paroi impliqué par la pente
élastique mesurée en E2 (9.4 GPa).

### Validation croisée (3 plis, 54 pièces jamais vues)
| | E13b | **E14** | plancher |
|---|---|---|---|
| courbe de chargement (log10) | 0.0605 | **0.0579** | 0.060 |
| plis réplicat 1 / 2 / 3 | 0.0687 / 0.0769 / 0.0621 | 0.0652 / 0.0689 / 0.0636 | |
| maintiens 1–600 s (r) | 0.0279 | **0.0240** | |
| pente élastique | 0.125 | **0.107** | 0.100 |
| module apparent | 0.125 | **0.102** | |
| contrainte au coude | 0.103 | 0.103 | 0.084 |
| ε_D / remontée | 0.0396 / 0.0373 | 0.0403 / 0.0365 | |
| pente du plateau | 0.327 | 0.335 | 0.34 |
| force pendant la remontée (log10) | 0.205 | **0.187** | |
| recouvrance remontée / suivi | 0.279 / 0.359 mm | 0.270 / 0.358 mm | |
| courbe de suivi | 0.312 mm | 0.308 mm | |
| épaisseur après sortie | 0.376 mm | 0.401 mm | 0.30 mm |

Constantes par pli (planches différentes) : s_rE 0.064–0.073 (7 %), Es_v 8.8–10.0 GPa, κ 0.027–0.034, C 0.072–0.077,
μ 10.1–11.4, n_ρ 0.51–1.24 (toujours le moins bien déterminé, mais moins dispersé qu'en E13b : 0.27–0.93 → ratio 2.4
au lieu de 3.5). Coût : épaisseur après sortie +0.025 mm (dans la dispersion entre planches) et pente du plateau
+0.008. Le coude reste ≈ 1.2 fois le plancher (non corrigé : sa sensibilité aux plateaux à 170 °C n'est pas expliquée).

### Reste (élastique)
L'effet de la température des plateaux sur la pente élastique (130 → 170 °C : −18 à −29 % mesuré) reste sous-estimé.
Mesure qui trancherait : déformation locale sur l'éprouvette (extensomètre ou corrélation d'images).

## E14b — correction : maintien « 0 min » dans les essais complets (29/11/2026)
`resolution/cycles.protocole_standard` décharait immédiatement les pièces sans maintien, alors que la presse remonte
après ≈ 1 s (`projet.protocole.maintien_minimal_s`, utilisé par `calibration/ouverture.py`). La décharge partait donc
à r = 1 au lieu de ≈ 0.75 : épaisseur après sortie des pièces « 0 min » surestimée d'environ 1.4 mm dans les figures
d'essais complets (`14_essais_complets.png` de `predire`) et dans `cycles` pour le protocole standard. Les erreurs de
validation (calculées par `calibration/ouverture.py`) n'étaient pas touchées. Après correction, `cycles` redonne
exactement les épaisseurs de `ouverture` (validation croisée E14 : 0.401 mm dans les deux cas). Test ajouté.

## E14c — figure des maintiens en validation croisée ; mise à jour sans chemin à taper (06/12/2026)
* `valider` produit désormais `15_maintiens_validation_croisee.png` : pour chaque condition (humidité × température des
  plateaux), r(t) mesuré (couleur) et prévu (noir) de chaque pièce maintenue de la phase A, prévue par le modèle du
  pli qui n'a pas vu sa planche (mêmes valeurs que les RMS « maintiens test » du journal de `valider`). Aucun calcul
  nouveau : la figure réutilise les maintiens déjà évalués à chaque pli. Rien n'est recalibré.
* `appliquer_maj.py` trouve seul le projet (dossier du paquet, son dossier parent, le dossier courant ou ses parents :
  le premier qui contient `main.py` et `densif5/`), vérifie la version de départ, garde chaque fichier remplacé en
  `.avant_maj`, applique, lance `python test.py --rapide` ; `--annuler` remet la version précédente.
* Test ajouté : `tests/test_figure_maintiens.py` (la figure se construit à partir de lignes de maintien).
