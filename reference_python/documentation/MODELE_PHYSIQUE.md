# Modèle physique v5 — résumé (version E14 : couches élasto-viscoplastiques couplées à la thermique et au séchage, transition vitreuse en place ; chargement, maintien et ouverture complète, recouvrance couche par couche ; protocoles libres : paliers, décharges, recharges ; essai entier, E13 ; module élastique de la paroi, E14)

Légende : 🔵 [LIT] source · 🟣 [DER] dérivé · 🟠 [PROP] proposition de Claude · ⚪ [HYP] hypothèse · 🟤 [MES] mesuré · 🟢 [CAL] calibré.
« ✅ » : source vérifiée par recherche (existence, contenu général) ; « 🔎 » : page ou valeur exacte à relever dans le texte.

Unités internes : mm, s, N, MPa, °C, humidité M en % de la masse anhydre, kg/m³.

---

## État actuel (E14) — erreurs mesurées sur des pièces jamais vues (validation croisée, 3 plis, 54 pièces)

| Grandeur | Erreur | Plancher (dispersion entre planches) |
|---|---|---|
| Courbe de chargement (log10 σ) | 0.0579 | 0.060 |
| Maintiens 1–600 s (r) | 0.024 | ≈ 0.03 |
| Pente élastique (log10) | 0.107 | 0.100 |
| Force pendant la remontée (log10 F) | 0.187 | — |
| Recouvrance pendant la remontée / le suivi | 0.27 / 0.36 mm | 0.29 / 0.26 mm |
| Épaisseur après sortie | 0.40 mm | 0.30 mm |

11 constantes calibrées sur les courbes (stables à 1–11 % d'une planche à l'autre, sauf n_ρ : 0.51–1.24), λ et M_c
sur les épaisseurs après sortie ; φ, τ, β, p, q mesurés sur les courbes d'ouverture. Les sections qui suivent
retracent l'historique (E0 → E14) ; les valeurs des tableaux sont celles de leur étape (valeurs actuelles :
`config/materiau_peuplier.json`, §4b pour E14).

---

## 0. Ce que les données ont montré (E0, détails dans `JOURNAL_V5.md`)

| Constat (mesuré 🟤) | Conséquence pour le modèle |
|---|---|
| Le cœur s'écrase à peu près à sa température initiale (+10 °C en fin de charge, estimation analytique). | Le modèle **par couches** est indispensable : la température d'une couche au moment où elle s'effondre pilote la courbe. |
| Le plan ne contient que **3 états du cœur** : (20 °C ; 9 %), (95 °C ; 10 %), (95 °C ; 17 %). | Les données ne peuvent **pas départager** les lois de Tg : toutes les variantes regroupent aussi bien les points (écart log10 0.089 à 0.096, contre 0.234 sans normalisation). Les lois de Tg resteront 🔵 littérature, non calibrées. |
| H0 et H1 ont presque la même humidité (9 et 10 %), mais un plateau de 5.4 contre 3.1 MPa. | L'écart vient surtout de la **température initiale** (20 contre 95 °C), pas de l'humidité. |
| À l'intérieur d'un groupe, l'humidité mesurée de la pièce n'a **aucun effet détectable** (+0.004 ± 0.005 log10/point, au lieu de −0.04 à −0.05 attendu d'après l'écart H1 → H2). | Soit l'humidité mesurée pièce par pièce est trop incertaine, soit l'écart H1 → H2 n'est pas dû qu'à l'humidité (🟠 historique : H2 ≈ 12 jours à 95 °C / 98 % HR, H1 ≈ 2 jours). **Point de décision.** |
| 130 → 170 °C : plateau −16 à −25 %. Sans mise en place, la conduction prévoyait une couche qui s'effondre à peine plus chaude (+4 °C). | **Expliqué en E1** : 30–40 s posée sur le plateau inférieur chaud (🟤 utilisateur). Rapport prévu 0.86–0.88, mesuré 0.83–0.84 (H0, H1). H2 reste plus sensible (0.75 mesuré). |
| σ(ε)/σ_plateau : dispersion entre pièces 2 à 5 % pour ε = 0.10–0.35 (contre 50 % brute). | ✅ Forme commune (Uhmeier et al. 1998) : **σ = σ_pl(état) × f(ε)** sur le plateau. La densification, elle, dépend de l'état (dispersion 19 % à ε = 0.55). |
| Exposant de densité à l'intérieur des groupes : n = 1.1 ± 0.3 (Gibson–Ashby prévoit 2 ou 3). | La différence de masse volumique entre planches n'est pas une simple homothétie des parois. La loi de Gibson–Ashby sert pour l'évolution **pendant** la compression ; l'effet de ρ0 entre planches reste un contrôle de validation. |
| Relaxation : courbe maîtresse F/F0 = exp(−(t/67 s)^0.38), écart RMS 0.016 (loi puissance : 0.034). | 🔵 Exponentielle étirée (Kohlrausch–Williams–Watts), typique d'un polymère près de Tg ; légère accélération à 170 °C pour H0 et H1. |
| Vitesse : m = dln σ/dln v = 0.19 (H0), 0.10 (H1), 0.06 (H2). | Un essai lent laisse plus de temps à la chaleur : le module « vitesse » et le module thermique sont couplés ; à traiter ensemble (E3–E4). |
| Raideur machine ≥ 53 kN/mm (pente d'ouverture). | Module apparent : −13 % / +13 % entre 50 kN/mm et sans correction ; plateau inchangé. |

---

## 1. Entrées d'une pièce (🟤 [MES])

ρ0 (masse anhydre / volume initial), M0 (humidité ; H0 corrigée par bilan de masse, ⚪ humidité résiduelle 0.25 % ;
**H1/H2 : moyenne de l'échantillon** 🟠 E4b, car l'humidité mesurée pièce par pièce varie jusqu'à 5 points dans un même
échantillon conditionné ensemble, sans aucun effet sur les courbes : bruit de mesure), e0, L0, W0, T_initiale (20 ou 95 °C), T_plateaux (130 ou 170 °C), vitesse, durée de maintien, taux de compression visé.

## 2. Transitions vitreuses (`materiau/tg.py`)

Deux transitions séparées, matrice non miscible ✅ (Kelley, Rials & Glasser 1987, J. Mater. Sci. 22:617).

Tg(M) = (w1 Tg1 + k w2 Tg2)/(w1 + k w2) + q w1 w2, avec w2 = M/(100 + M) (fraction massique d'eau).

| Paramètre | Lignine | Hémicelluloses | Statut |
|---|---|---|---|
| Tg sec | 205 °C | 180 °C | 🔵 Back & Salmén 1982 🔎 ; Irvine 1984 via Morsing 2000 p. 36 ✅ |
| k | 10 | 13 | 🔵 Kelley 1987, via Morsing 2000 Tab. 3.3 ✅ |
| q | 585 K | 355 K | 🔵 idem ; placement de q dans l'équation 🔎 |
| Tg de l'eau | −137 °C | | 🔵 Johari et al. 1987 🔎 |
| eau vue par le constituant | humidité du bois | | ⚪ (option 🟠 « partage » testée en E0, non retenue faute de pouvoir la départager) |

Température réduite : **T* = T − Tg(M)**, en °C. État initial des groupes (lignine) : H0 cœur T* ≈ −65 °C (vitreux), H1 ≈ +15 °C (dans la transition), H2 ≈ +35 °C (caoutchoutique).

## 3. Thermique par couches (`thermique/`) — codée et testée en E1

- **Toute l'épaisseur, sans hypothèse de symétrie** : en mécanique les couches sont en série (même contrainte, l'ordre ne compte pas) ; en thermique, le bas et le haut ne voient pas la même histoire. Le cas symétrique est un test.
- Volumes finis, Euler implicite, couches matérielles (🟣) : la masse de chaque couche est conservée, donc sa capacité thermique C_i = m0_i (1 + M/100) c(T, M) ; sa conductivité k(ρ_local, M) augmente quand elle se densifie. k et c : 🔵 Wood Handbook 2010 ch. 4 (éq. 4-15 à 4-18) 🔎.
- Protocole (`resolution/protocole.py`, 🟤 utilisateur) : **mise en place 35 s** (30–40 s) posée sur le plateau inférieur, face haute à l'air de l'enceinte ; puis charge (deux contacts) ; puis maintien.
- Conditions aux limites : contact parfait ⚪ (E4e : option résistance de contact `contact.resistance_m2K_W`, testée,
  non retenue — voir §4) ; air : h = 20 W/m²K ⚪/🟣 (convection naturelle + rayonnement linéarisé, ε ≈ 0.9) — résultat peu sensible (h = 5 à 50 : rapport 130/170 °C de 0.83 à 0.85).
- Humidité : voir §3b (séchage des couches chaudes, E3b).
- ⚪ Compression uniforme **provisoire** : en E3 la mécanique donnera la déformation de chaque couche.
- Vérifications : série de Fourier (🔵 Carslaw & Jaeger 1959 §3.3 🔎) à 0.3 °C près, solution exacte en compression, bilan d'énergie, symétrie, convergence.

## 3b. Séchage des couches chaudes (`hydrique/sechage.py`) — E3b

- Une couche au-dessus de 100 °C dont l'humidité dépasse l'équilibre sous vapeur à 1 atm perd l'excès.
  Isotherme 🔵 Hailwood–Horrobin (Simpson 1973) ; chaleur latente 🔵 (eau liquide + sorption).
- **Limite thermique** (🟣 bilan d'énergie) : l'eau évaporée ne peut pas dépasser la chaleur sensible de la couche
  au-dessus de 100 °C ; la couche se refroidit d'autant (chaleur latente).
- **Limite d'échappement** 🟠 : la vapeur sort par les bords (plateaux étanches) ; cinétique 1 − exp(−dt/τ),
  τ_v = 1 / (π² D_v (1/W² + 1/L²)) calculé depuis les **dimensions de chaque pièce**,
  D_v = 1·10⁻⁵ m²/s 🟣 (vapeur dans l'air vers 100 °C ≈ 3.5·10⁻⁵ m²/s × porosité/tortuosité ≈ 0.3), **non calibré**.
- **Fermeture des pores (E4)** 🟠 sur base 🔵 : dans chaque couche, D_v est multiplié par ((ε_D − ε)/ε_D)²
  (porosité ouverte restante ; exposant 2 de la percolation / loi d'Archie, Stauffer & Aharony 1994). Les lumens
  se ferment à ε_D : une fois comprimée, la pièce garde son eau jusqu'à l'ouverture. Aucun paramètre ajusté.
  *Pourquoi* : sans cette fermeture, le séchage pendant le maintien raidissait le bois et bloquait la relaxation
  de H1/H2 à 170 °C (0.33 de la force à 250 s au lieu de 0.18 mesuré).
- **Politique dimensions** : aucun paramètre propre à une taille de pièce ; la taille n'entre que par τ_v
  (∝ dimension², testé) et par la conduction (épaisseur).
- **Transport de chaleur par la vapeur (caloduc, 🔵 de Vries 1958)** : implémenté et testé en E4b
  (`hydrique.diffusivite_vapeur_transverse_m2_s`), **rejeté par les données** (calibré, il va à la borne basse) :
  désactivé (0).
- **Contrôle indépendant (masse 🟤, jamais utilisée en calibration)** : perte d'eau supplémentaire entre 2 et
  200 mm/min (même éprouvette, 3 éprouvettes) : prévue 6.6 points, mesurée 7.6 ; la mesure est une borne basse
  (la pièce rapide, plus humide, perd plus d'eau à l'ouverture, non simulée).

## 4. Mécanique d'une couche (`materiau/paroi.py`, `mecanique/`) — codée en E2, niveau 0 évalué

**σ(ε) = min(E* ε, σ_c) × (ε_D/(ε_D − ε))^m**, couche de densité relative ρr = ρ0/ρs (ρs = 1500 kg/m³ 🔵).

| Élément | Loi | Statut | Niveau 0 |
|---|---|---|---|
| Module de paroi Es(T, M) | constituants : lignine et hémicelluloses (T* propre, sigmoïde vitreux → caoutchouc 🟠), cellulose 27.2 GPa non ramollie ; Halpin-Tsai ξ = 2 ; matrice Reuss/Voigt | 🔵 Cousins 1976 ✅, 1978 ✅ ; Halpin & Kardos 1976 🔎 ; 🟣 plastification vitreuse −0.0129 /°C ; ⚪ lignine caoutchoutique 50 MPa (🟠) | **échec à chaud** (×5 à ×100 trop mou) |
| Élastique | E* = 1.50 Es ρr³ | 🔵/🟣 Gibson & Ashby (2.31 Es (t/l)³) ✅ ; **E4c : entre pièces, exposant de densité n_ρ = 0.63 au lieu de 3** | Es impliqué 3.2–9.4 GPa : plausible |
| Effondrement | flambement 0.143 Es ρr³ (✅ 0.22 Es (t/l)³) ou rotules 0.50 σys ρr² (🔎) | 🔵 ; Wolcott et al. ✅ | σ/E mesuré 0.02 constant, prévu 0.095 / 0.041 |
| Densification | ε_D = 1 − 1.4 ρr, m = 1 ; maximum d'efficacité en 0.632 ε_D (🟣) | 🔵 Gibson & Ashby 🔎 | **tient** : 0.41–0.42 contre 0.44–0.53 |

**Loi retenue (E3b, squelette d'E4)** — paroi en place, couches en série couplées à la thermique et au séchage :

- **Es(T, M) = Es_v · exp(s (T* − T*_ref) − s_r · w · ln(1 + e^(T*/w)))**, T* = T − Tg_lignine en place(M) (Kwei) :
  pente vitreuse s sous Tg, pente s − s_r au-dessus (zone de transition, 🔵 forme WLF / DMA), raccord lisse w = 5 °C ⚪.
  **E4f : la pente vitreuse s de la paroi EN PLACE est calibrée (s = −0.0056 /°C)** : la valeur reprise de la lignine
  isolée (−0.0129, plastification par l'eau convertie en température par Kwei) rendait les couches chaudes 2.4 fois
  trop molles par 100 °C. Conséquences corrigées d'un coup : coude trop bas, plateau qui monte, remontée finale trop
  douce, effet de vitesse de H0 surestimé.
  La lignine EN PLACE a son propre k de Kwei (plastification par l'eau), calibré (E4b).
  E* = 1.50 Es ρr_ref³ (ρr/ρr_ref)^n_ρ ; σ_c = κ E*. **n_ρ = 0.63** (E4c) : entre planches, la densité change peu
  la contrainte (mesuré dans les groupes : 0.24 à 1.1). Gibson–Ashby (n_ρ = 3, parois homothétiques) donnait un
  facteur 2.4 entre la pièce la plus légère et la plus dense (331 et 441 kg/m³), alors que les mesures montrent ≈ 1.1 :
  la densité d'un peuplier varie par la proportion de vaisseaux, de fibres et de bois de tension.
- couche, loi **additive** 🟠 (E3b) : élastique E* ε jusqu'à ε_y = σ_c(1 − δ)/E*, puis
  **σ = σ_c (1 − δ) + a (ε − ε_y) + (σ_c/D)(ε − ε_y)/(ε_D − ε)**, a = 2δσ_c/(ε1 − ε_y), ε_D = 1 − α ρr.
  Le premier terme est le plateau de flambement ; le second est le **contact progressif des parois**, qui
  commence dès l'effondrement et domine près de ε_D. Même asymptote que Gibson–Ashby (σ_c/D)·ε_D/(ε_D − ε)
  🔵, mêmes D et ε_D, **aucun paramètre de plus** ; inverse exacte (second degré).
  *Pourquoi* : la loi de Gibson–Ashby par morceaux (plateau puis densification à ε1) donnait un coude, et un
  creux de contrainte avant la densification quand les couches chaudes ramollissent. Les courbes mesurées
  remontent sans coude. L'ancienne loi reste disponible (`config/modele.json → densification`).
- couches en série (même σ, chacune à sa température et à son humidité), presse en série (u = Σ h0 ε + σ A / k)
- **gonflement de la paroi par l'eau liée (E4g) 🔵/🟠** (Stamm : volume de l'eau liée ≈ gain de volume de la paroi) :
  fraction de paroi ρr (1 + M ρs/ρw), M plafonnée à la saturation des parois, dans CHAQUE couche à son humidité :
  ε_D = 1 − α ρr (1 + M ρs/ρw). Le bois humide se densifie plus tôt ; les surfaces qui sèchent retrouvent leurs
  lumens. Aucun paramètre. Avec elle, α revient à 1.04 (compaction totale à la densité de paroi).
- **seuil d'effondrement non local (E4g) 🟠** : le seuil σ_c d'une couche est la moyenne des seuils locaux sur une
  épaisseur ℓ = 2 mm (noyau gaussien, tronqué aux faces). Une couche plus mince que ℓ ne peut pas s'effondrer seule.
  *Pourquoi* : avec un seuil local, la couche de surface chauffée par le plateau cède seule, la courbe fait des
  marches et le coude dépend du nombre de couches du calcul (H0 170 °C : contrainte au coude 2.55 → 0.96 MPa de 20 à
  240 couches ; le plateau ne bouge pas). Avec ℓ, il converge (2.0 MPa, mesuré 1.9) et les marches disparaissent.
  ℓ joue le rôle de la longueur interne des modèles de plasticité à gradient. ℓ = 1 mm laisse de petites marches ;
  calibré librement, ℓ monte vers 4 mm en corrigeant surtout le NIVEAU de H1 : fixé à 2 mm.

| Paramètre | Valeur | Statut |
|---|---|---|
| **s (pente vitreuse en place)** | **−0.0082 /°C ± 4 %** (E6 ; E4g −0.0081, E4f −0.0056) | 🟢 E4f (`ramollissement_vitreux_par_C`) ; 🟣 lignine isolée −0.0129 (Cousins 1976, Kwei) rejetée ; à mesurer par DMA transverse d'une lamelle sèche 20–120 °C |
| T*_ref | −100 °C | ⚪ |
| **Tg sèche de la lignine en place** | **235 °C (butée haute)** | 🟢 E4g, calibration conjointe ; littérature 134–235 °C (205 : Back & Salmén 1982) ; à mesurer : DMA du bois sec in situ |
| D ; m | 2.3 ; 1 | 🔵 Gibson & Ashby 1997 🔎 (m non séparable de α) |
| **ℓ (épaisseur minimale d'une bande d'effondrement)** | **2 mm** | 🟠 E4g, fixée (non calibrée) ; à mesurer : épaisseur des bandes effondrées (micrographie, corrélation d'images) |
| δ (dispersion des seuils) | 0.02 | ⚪ quasi nul : la pente du plateau vient du gradient thermique |
| **Es_v** (à T* = −100 °C) | **14.6 GPa ± 2 %** (E6) | 🟢 phase A, 54 pièces ; nano-indentation |
| **κ** | **0.0188 ± 2 %** (E6) | 🟢 ; micro-compression |
| **α** | **1.05 ± 1 %** (E6) | 🟢 (Gibson-Ashby : 1.4 ; ≥ 1 physiquement : compaction totale à ρs) |
| **s_r** (pente supplémentaire au-dessus de Tg) | **0.029 /°C ± 4 %** (E6) | 🟢 E4b ; DMA du bois humide en température |
| **k de Kwei, lignine en place** | **9.25 ± 2 %** (E6) | 🟢 E4b (lignine isolée, Kelley 1987 : 10) ; DMA à plusieurs humidités |
| **n_ρ** (exposant de densité entre pièces) | **0.68 ± 15 %** (E6) | 🟢 E4c ; série de densités |

**Calibration (E4g) : CONJOINTE** sur les chargements (log10 σ, 28 points) et les maintiens (log10 r(t), 15 instants
de 1 à 250 s) des 54 pièces de la phase A (3 réplicats), viscosité C comprise. *Pourquoi* : calibrés séparément, les
chargements poussaient la transition vers une pente trop raide qui dégradait les maintiens (0.053) ; ensemble, le
compromis est fixé par les données (maintiens 0.032 en validation croisée).
Phase A, 3 réplicats. Les échantillons « divisés en 3 humidités »
(B3a, C9a, D11b, B11a, onglet « Suivi spécial ») ont été humidifiés ou séchés en 1 à 2 jours juste avant l'essai :
humidité non uniforme dans l'épaisseur (temps de diffusion ≈ 10 h pour 20 mm) → exclus de la calibration, gardés
comme cas test.

**Erreur de prédiction (validation croisée par réplicat, `python main.py valider`)** : calibration conjointe sur
2 réplicats, prévision du 3e (autres planches) : **RMS log10 0.060 (E4g)** sur les 54 pièces (0.068 / 0.076 / 0.062
selon le pli ; E4f : 0.074, E4e : 0.082), **égal au plancher** (pièce prévue par la moyenne des pièces des autres
planches de son groupe, sans modèle : 0.060). Maintiens : 0.031. Forme (modèle / plancher) : limite élastique 0.075 /
0.078, plateau 0.058 / 0.061, pente du plateau 0.33 / 0.34, raideur de la densification 0.037 / 0.037 (au plancher) ;
pente élastique 0.124 / 0.100, contrainte au coude 0.105 / 0.084, début de densification 0.039 / 0.019 (à améliorer).
Autres phases : 0.166 (E4f 0.205). Le rapport de `valider` donne le plancher de chaque critère.
Ajustement phase A : 0.087 (H0 0.055 / 0.080, H1 0.085 / 0.108, H2 0.085 / 0.096 à 130 / 170 °C).
Forme (63 pièces) : module apparent −0.05 log10, limite élastique 0.00 (RMS 0.11), plateau +0.03 (RMS 0.09).
Cas test à humidité non uniforme : H2 170 °C surestimé de +50 % (H1 de la même planche : juste) → il faut le profil
d'humidité initial (diffusion pendant le conditionnement), non modélisé.

**Options testées en E4e (validation croisée complète ou tri), non retenues, disponibles dans la configuration :**

| Option | Effet | Décision |
|---|---|---|
| Résistance de contact plateau-bois R_c (calibrée 2.3·10⁻³ m²K/W) | erreur de prédiction 0.0817 contre 0.0818 ; limite élastique 0.080 contre 0.096, pente du plateau 0.45 contre 0.52 ; mais H0 170 °C +18 % contre +5 % | rejetée (pas de gain global), `contact.resistance_m2K_W` = 0 |
| Effondrement progressif (Voce) σ_y = σ_b (1 − β e^(−ε_p/ε_t)) | β, ε_t en butée ; aucun gain | rejetée, β = 0 |
| Amplitude du contact des parois D calibrée | α en butée basse ; aucun gain | rejetée, D = 2.3 |
| Contact distinct pendant la pose | en butée (contact parfait) | rejetée |

**E4f — règle d'acceptation** : une brique est gardée si, en validation croisée, l'erreur sur la courbe ne se dégrade
pas (≤ +0.002) ET les critères de forme s'améliorent (limite élastique, pente du plateau, début et raideur de la
densification ; nouveau critère `remontee` = log10(σ(ε_f)/σ_pl), ε_f ≤ 0.55). Le chiffre global seul est saturé par la
dispersion entre planches (0.072).

| Brique E4f (🟠 = proposition hors références) | Erreur courbe (tri) | Forme | Décision |
|---|---|---|---|
| **pente vitreuse en place calibrée** | 0.0878 → 0.0805 ; validation croisée 0.0818 → **0.0741** | **tous les critères meilleurs** | **retenue** |
| 🟠 seuil non local (bande d'effondrement d'épaisseur ℓ, comme une bande de Lüders) | 0.0805 → 0.0712 (ℓ = 4.6 mm) | 4 critères sur 6 plus mauvais (module, pente, ε_D, remontée) : corrige le NIVEAU de H1 (−20 → −8 %), pas la forme | rejetée, `longueur_bande_mm` = 0 |
| 🟠 crochet d'amorçage (pic puis front à σ_y, propagation de bande) | identique ; pic calibré 0.017 (en butée) | identique | rejetée, `pic_effondrement` = 0 |
| 🟠 contact des parois piloté par le module de compression de la paroi pleine (b ∝ Es^χ) | 0.0840 → 0.0829 | α en butée basse (0.8), ε_D plus mauvais | rejetée, χ = 1 |
| 🔵 gonflement de la paroi par l'eau liée (ε_D plus faible si humide) | +0.0018 | mixte | rejetée en E4f ; **retenue en E4g** (calibration conjointe) |
| 🔵 surpression de vapeur piégée dans les lumens fermés (Terzaghi/Biot, b = 1, aucun paramètre) | −0.0007 | inchangée (surfaces sèches : peu de vapeur) | rejetée, `coefficient_biot` = 0 |
| 🟤 élargissement mesuré de la pièce (largeur +8 %, ν_A = 0.14, aire porteuse A0(1 + ν_A ε)) | 0 | α compense, plus mauvaise | rejetée, `expansion_laterale` = 0 |
| résistance de contact R_c avec la pente calibrée | 0.0805 → 0.0720 | 4 critères sur 6 plus mauvais ; corrige surtout le niveau de H1 | rejetée |


## 4b. Module élastique de la paroi, distinct de celui de l'effondrement (E14)

**Constat (mesures)** : la limite élastique en déformation est presque constante (≈ 1 %) ; la température du cœur
(20 → 95 °C à même humidité, H0 → H1) change peu la pente élastique (−12 %), l'eau beaucoup (H1 → H2 à 95 °C : −57 %).
Le plateau, lui, baisse de 43 % de H0 à H1. Avec un seul module de paroi, le modèle E13b rendait le cœur de H1 46 %
trop souple (pente vitreuse s calibrée pour l'effondrement). À ε = 0.005, c'est le cœur qui fixe la pente
(la souplesse est répartie dans toute l'épaisseur).

**Loi (🟠, base 🔵 physique des polymères : sous Tg, le module varie peu avec T, la contrainte d'écoulement beaucoup)** :

    Es_el = Es_v · exp(−s_E (T* − T*_ref) − s_rE · w · ln(1 + e^(T*/w)))      (module élastique, cellules intactes)
    Es    = Es_v · exp(−s   (T* − T*_ref) − s_r  · w · ln(1 + e^(T*/w)))      (effondrement, inchangé : σ_c = κ E*(Es))
    E_u   = [E*(Es) + (E*(Es_el) − E*(Es)) exp(−ε_p/ε_y)] / (1 − ε_p)³       (décharge : parois effondrées → module Es)

| Constante | Valeur | Statut |
|---|---|---|
| s_E (pente vitreuse de l'élastique) | 0 | ⚪ calibrée, elle va en butée basse (≈ 0) : fixée |
| s_rE (transition de l'élastique) | 0.068 /°C (plis 0.064–0.073) | 🟢 ; à mesurer : DMA transverse d'une lamelle humide 60–150 °C |
| Es_v | 9.3 GPa (E13b : 14.6) | 🟢 ; proche du module de paroi impliqué par la pente mesurée (E2 : 9.4 GPa) |
| κ | 0.031 (E13b : 0.018) | 🟢 ; κ·Es_v (niveau de l'effondrement) inchangé |

Validation croisée : courbe 0.0605 → **0.0579**, maintiens 0.028 → **0.024**, pente élastique 0.125 → **0.107**
(plancher 0.100), module apparent 0.125 → 0.102, force de remontée 0.205 → 0.187 ; coût : e_après 0.376 → 0.401 mm,
pente du plateau 0.327 → 0.335. Testés et rejetés : paroi composite à plancher de cellulose (rend H2 2 fois trop
raide), s_E seule (va à s), module instantané de transition, séchage plus rapide (mixte, en butée). Reste : l'effet de
la température des plateaux sur la pente élastique (130 → 170 °C : −18 à −29 % mesuré) est sous-estimé.

## 5. Viscosité et maintien (`mecanique/viscosite.py`) — E4

Élasto-viscoplasticité, **comme pour les aciers** (Johnson–Cook : σ = σ_y(ε_p, T)(1 + C ln(ε̇/ε̇_ref))) :

- dσ = E_u (dε − dε_p), **hypoélastique** : un raidissement (séchage, refroidissement) ne crée pas de contrainte
  à déformation fixée ; E_u = E*(T, M)/(1 − ε_p)³ 🟣 (Gibson–Ashby à la densité actuelle ; décharge raide des parois). L'ouverture (E5) passe par la
  raideur des contacts, §5b.
- ε̇_p = ε̇_ref exp((σ/σ_y(ε_p) − 1)/C) 🔵 écoulement d'Eyring ; σ_y(ε_p) = squelette d'E3b ; ε̇_ref = 1/60 s⁻¹
  (vitesse nominale de la phase A, convention).
- Un seul paramètre, **C = 0.080 ± 1 % 🟢** (E6 : 0.0805 ; E4g, calibration conjointe avec les chargements ; E4f : 0.075, E4 : 0.081), calibré sur la relaxation des **maintiens** des pièces de
  calibration (1 à 250 s). ⚪ C indépendant de T* : les maintiens mesurés ont la même forme pour tous les groupes.
- Pendant un maintien : relaxation ≈ logarithmique (perte ≈ 2.3 C par décade de temps), accélérée par le
  ramollissement des couches qui chauffent (H0), sans paramètre de plus.

**Fluage mécanosorptif (E6) 🔵** (Armstrong & Kingston 1960 ; Grossman 1976 ; Ranta-Maunus 1975) :

    dε_ms = μ (σ/E*) |dM|        (M en kg/kg, E* module de la couche à son état actuel)

- **Pourquoi** : pendant le maintien, les couches chaudes sèchent. Elles se raidissent alors (la Tg monte), et dans
  E5 la relaxation s'arrêtait après ≈ 100 s (r = 0.27 prévu à 600 s, 0.10 mesuré). Dans le bois réel, sécher sous
  contrainte ACCÉLÈRE le fluage : c'est l'effet mécanosorptif, propre aux matériaux hygroscopiques.
- **Forme sans dimension** : la complaisance mécanosorptive de la paroi, m_p ≈ 0.12–0.17 GPa⁻¹ par unité
  d'humidité (Salinas et al. 2022, radial et tangentiel), est amplifiée dans le solide cellulaire comme la
  complaisance élastique (E_s/E*). D'où μ = m_p E_s ≈ 2 (ordre de grandeur).
- **μ = 1.22 ± 9 % 🟢**, calibré avec le reste. Il est stable d'un pli à l'autre (1.1–1.4) et de l'ordre de la
  littérature. Avec des maintiens limités à 250 s, μ n'est pas identifiable (0.3, sans effet) : depuis E6, les
  maintiens sont pris sur toute leur durée (`projet.calibration_courbes.t_max_maintien_s` = 600 s).
- Le chargement ne bouge presque pas (≈ 35 s de séchage) : erreur sur les courbes 0.065 → 0.066.

| Validation croisée (3 plis, 54 pièces jamais vues) | E5 | **E6** |
|---|---|---|
| Courbes de chargement (RMS log10) | 0.0603 | 0.0608 |
| Maintiens 1–250 s (RMS sur r) | 0.0314 | 0.0317 |
| **Maintiens 1–600 s** | 0.0404 | **0.0345** |
| **Épaisseur après ouverture** | 0.93 mm | **0.77 mm** |
| Début / raideur de la densification | 0.039 / 0.037 | **0.037 / 0.034** |
| Élastique, plateau, coude | | +0.001 à +0.002 (dispersion) |

Testés en E6 et rejetés (options désactivées) : **retrait hydrique** libre dans l'épaisseur
(`hydrique.retrait_par_pct`, 🔵 Wood Handbook : 0.0014 /%) : la valeur des tables relaxe beaucoup trop ; calibré, il
va en butée basse et dégrade courbes et maintiens (la pièce comprimée ne se rétracte pas comme du bois libre).
**Module instantané au-dessus de Tg** (`paroi_en_place.fraction_transition_instantanee`, ψ_r) : en butée à 1.

| Validation E4 (jamais utilisé en calibration) | Résultat |
|---|---|
| Maintiens de 28 pièces de validation, fraction de force r(t), 1–250 s | RMS 0.038, biais −0.013 |
| Effet de vitesse 2 → 200 mm/min, log10(σ200/σ2) à ε = 0.1/0.2/0.3 | H1 : 0.15/0.16/0.11 prévu, 0.20/0.21/0.16 mesuré ; H0 : 0.31/0.44/0.53 contre 0.33/0.39/0.41 ; H2 (B3a, humidité non uniforme) : 0.13/0.13/0.07 contre 0.12/0.14/0.11 |

## 5b. Ouverture : épaisseur après sortie (`calibration/ouverture.py`) — E5

**Constat (mesures seules, 54 pièces de la phase A)** : la déformation recouvrée (e_après − e_min)/e0 est
proportionnelle au rapport r_ouv = σ(ouverture)/σ(fin de charge) (corrélation 0.96). Elle ne suit ni la contrainte
absolue (0.76) ni son logarithme (0.80). Sans maintien, r_ouv ≈ 0.75 et la pièce reprend 30 à 47 % de sa
compression. Après 10 min, r_ouv ≈ 0.03 à 0.13 et la recouvrance est quasi nulle.

**Loi 🟠** (hors références, à vérifier) :

    e_après = e0 − u_bois (1 − λ r_ouv)

- **Mécanisme 🟠** : en fin de charge, les parois effondrées se touchent par des jonctions. Leur aire réelle est fixée par la contrainte atteinte : elle est proportionnelle à la charge 🔵 (Bowden et Tabor, aire réelle de contact).
- **Raideur de décharge** : celle du réseau de contacts vaut donc K = σ_max/λ.
- **À l'ouverture** : la contrainte encore stockée σ_ouv se libère élastiquement, Δε = σ_ouv/K = λ r_ouv par unité de compression.
- **Rôle du maintien** : il efface la recouvrance parce qu'il relaxe cette contrainte. C'est la même viscosité (Eyring, §5) qui prévoit le maintien.
- **Grandeurs prévues** : u_bois et r_ouv sont prévus par le modèle (charge + maintien), depuis les seules conditions initiales. Un maintien « 0 min » est simulé comme une ouverture après 1 s (🟤 protocole, `projet.protocole.maintien_minimal_s`).
- **λ = 0.460 🟢** (E6 ; E5 : 0.439) : un seul paramètre, sans dimension (recouvrance relative maximale), calibré en forme fermée sur les e_après de la phase A. Il est stable d'un pli à l'autre (E6 : 0.452–0.467 ; E5 : 0.432–0.444).

| Validation croisée par réplicat (36 pièces/pli, jamais vues) | e_après RMS | biais |
|---|---|---|
| E4g, sans recouvrance (e_après = e_min prévu) | 2.77 mm | −2.6 mm |
| E5 | 0.93 mm | +0.41 mm |
| **E6** (fluage mécanosorptif, §5) | **0.77 mm** | +0.32 mm |
| Plancher (dispersion entre planches, mêmes conditions) | 0.30 mm | |
| Autres phases B/C (9 pièces, λ de la phase A) | 1.36 mm (sans : 3.85) | −0.06 mm |

**Ouverture complète (E9).** Mesuré sur les courbes de la presse : sans maintien, ≈ 60 % de la recouvrance est
instantanée (pendant la remontée du plateau), ≈ 40 % différée (pendant le suivi de 60 s à 200 N) ; après la sortie,
il ne reste presque rien. La recouvrance totale R = λ r_ouv u_bois (ci-dessus) se partage en :

- **part instantanée φ R** 🔵/🟠, libérée pendant la remontée. Le déplacement recouvré suit le logarithme de la force,
  Δ/Δ_fin = [ln(F_ouv/F)/ln(F_ouv/F_suivi)]^p : raideur de décharge proportionnelle à la charge, signature d'un contact
  rugueux à aspérités de hauteurs exponentielles 🔵 (Greenwood & Williamson 1966, p = 1) ; mesuré p ≈ 1.3 (la force
  chute un peu plus vite au début).
- **part différée (1 − φ) R** 🔵, libérée pendant le suivi et après la sortie en exponentielle étirée
  f(t) = 1 − exp(−(t/τ)^β) (Kohlrausch–Williams–Watts, même forme que la relaxation des maintiens, §0).

| Constante (mesurée sur les courbes d'ouverture de 18 pièces sans maintien) | Valeur | Par groupe / par pli |
|---|---|---|
| φ, part instantanée | **0.61** 🟢 | 0.54–0.66 / 0.60–0.62 |
| τ, temps de la recouvrance différée | **7.8 s** 🟢 | 5–12 s / 6.9–9.1 s |
| β, exposant de la recouvrance différée | **0.68** 🟢 | 0.55–0.96 / 0.68–0.70 |
| p, forme de la remontée | **1.31** 🟢 | — / 1.29–1.33 |
| λ, recouvrance totale | **0.489** 🟢 (E10 ; E9 : 0.462) | — / 0.45–0.47 (E9) |

Aucune tendance en T ou M : constantes du matériau.

**E10 — part instantanée par la loi de contact** 🔵 : après un maintien, la part instantanée mesurée baisse
(φ apparent 0.44 à 5 min, 0.29 à 10 min) : elle varie comme r^1.34 (corrélation 0.95), la part différée comme r^0.82.
C'est ce que donne la loi de contact de la remontée : l'amplitude du déplacement recouvré est ∝ ln(F_ouv/F_suivi), qui
baisse avec la force encore stockée. Part instantanée = λ u φ r · ln(F_ouv/F_suivi)/ln(F_max/F_suivi), part
différée = λ u (1 − φ) r. **Aucun paramètre de plus** ; λ = 0.489. Validation croisée : épaisseur après sortie
0.77 → **0.69 mm**, recouvrance pendant la remontée 0.47 → **0.41 mm**, force de remontée 0.322 → **0.283** (log10),
biais après 5 / 10 min +0.47 / +0.75 → +0.28 / +0.59 mm ; autres phases 1.26 → 1.21 mm. Testé et non retenu :
part différée ∝ r^q (q mesuré 0.84 ; e_après 0.74 mm).

| Validation croisée (3 plis, pièces jamais vues) | Modèle | Plancher (dispersion entre planches) |
|---|---|---|
| Recouvrance pendant la remontée | 0.47 mm (E10 : **0.41 mm**) | 0.13 mm |
| Recouvrance pendant le suivi | 0.46 mm | 0.27 mm |
| Courbe d'épaisseur pendant le suivi | 0.38 mm | 0.17 mm |
| Force pendant la remontée, sans maintien | 0.136 (log10) | 0.068 |
| Force pendant la remontée, maintien 5 / 10 min | 0.35 / 0.61 | 0.18 / 0.15 |
| Épaisseur après sortie | 0.77 mm (E10 : **0.69 mm**) | 0.30 mm |

Après un maintien, l'erreur vient surtout du niveau de force à l'ouverture : la relaxation après 5–10 min reste
un peu trop lente (E6, ci-dessous). Figure : `13_ouverture_prevue.png` (`python main.py predire`).

**Reste** : biais +0.3 mm après 5 et 10 min de maintien. E6 a réduit l'écart sur la relaxation longue (r à 600 s par groupe : 0.07–0.23 prévu, 0.05–0.17 mesuré ; E5 : 0.15–0.28), sans l'annuler.

**Essais rejetés (E4h–E5)** :
- **Parois visqueuses ‖ contacts élastiques** : les maintiens mesurés relaxent jusqu'à ≈ 0.1 ; un contact élastique les bloque (maintiens 0.053).
- **Même modèle avec fixation des contacts** (état naturel qui suit la forme comprimée, τ_f ≈ 200 s) : ouverture mécanique complète. e_après 1.57 mm, mais début et raideur de la densification dégradés (ε_D 0.057, remontée 0.065 contre 0.033).
- **Maintiens calibrés sur toute leur durée** (600 s) SANS mécanisme de plus : maintiens plus mal prévus (0.048 contre 0.031). Avec le fluage mécanosorptif (E6), c'est devenu le bon choix.

Ces options restent dans le code, désactivées : `modele.contacts_elastiques`, `solide_cellulaire.temps_fixation_s` = 0.

**E11 — recouvrance couche par couche, pondérée par l'eau liée** 🟠 (base 🔵 : la déformation du bois densifié est
« fixée » par le séchage sous charge, les liaisons hydrogène de la matrice se reforment ; l'eau les rompt et libère le
retour — Navi & Heger 2004, *MRS Bulletin* 29(5) ; Navi & Sandberg 2012, *Thermo-Hydro-Mechanical Processing of
Wood*, EPFL Press). Constat : l'erreur E10 sur e_après est corrélée à −0.83 avec l'humidité des couches écrasées à
l'ouverture (−0.68 à −0.84 à durée de maintien égale) ; la température, T − Tg, la surpression de vapeur et la
souplesse de la paroi expliquent beaucoup moins (testés). Chaque couche rend

  R_i = λ r h0_i ε_i (M_i + M_c) / (M_ref + M_c),   M_ref = 10 %,

part instantanée φ R_i g_contact, part différée (1 − φ) R_i f(t) ; R = Σ R_i. M_c = **7.0 %** 🟢 (plis 6.0 / 6.5 / 8.0 %),
λ = **0.469** 🟢. Une couche anhydre rend encore M_c/(M_ref + M_c) ≈ 40 % de la recouvrance de référence.
Correction associée : l'écrasement à l'ouverture est pris en **fin de maintien** (E10 : fin de charge ; pendant le
maintien la presse se détend quand σ relaxe, le bois s'écrase de Δσ A/k).

| Validation croisée (3 plis, pièces jamais vues) | E10 | correction fin de maintien | **E11** | Plancher |
|---|---|---|---|---|
| Épaisseur après sortie | 0.69 mm | 0.64 mm | **0.37 mm** | 0.30 mm |
| Recouvrance pendant la remontée | 0.41 mm | 0.42 mm | **0.30 mm** | 0.29 mm |
| Recouvrance pendant le suivi | 0.47 mm | 0.47 mm | **0.37 mm** | 0.26 mm |
| Courbe d'épaisseur pendant le suivi | 0.38 mm | 0.38 mm | **0.32 mm** | 0.20 mm |
| Force pendant la remontée (log10) | 0.283 | 0.285 | **0.252** | — |
| Biais après 0 / 5 / 10 min | −0.12 / +0.26 / +0.58 mm | | **−0.01 / −0.06 / +0.23 mm** | |
| Autres phases (9 pièces, calibré phase A) | 1.20 mm | | **0.72 mm** | |
| Autres vitesses (7 pièces, 2 et 200 mm/min) | 2.55 mm | | **1.60 mm** | |

L'erreur sur l'épaisseur après sortie est maintenant proche du plancher (dispersion entre planches, 0.30 mm).
Testé et non retenu : poids ∝ M seul (0.47 mm), ∝ Tg sèche − Tg(M) (0.46 mm, sans paramètre), sigmoïde de T − Tg
(0.60 mm), souplesse de paroi (Es_v/Es)^a (0.63 mm), surpression de vapeur (0.68 mm, signe inverse).
La recouvrance est aussi calculée **couche par couche dans l'intégrateur** (`avec_ouverture=True`,
`mecanique/recouvrance.py`) : profil de densité après la sortie (`simuler`, `aveugle`), base des cycles (E12).
Option : `solide_cellulaire.recouvrance_humidite.forme` = `aucune` redonne E10.

## 5b-bis. Protocoles libres : paliers, décharges, recharges (`resolution/cycles.py`) — E12

`python main.py cycles -f protocole.json` (modèle : `config/exemple_cycles.json`). Un protocole est une suite de
segments : `charge` (course jusqu'à taux·e0, à une vitesse), `maintien` (course bloquée), `decharge` (jusqu'à une
force), `maintien_force` (force constante), `sortie` (épaisseur après un délai). Charge et maintien : exactement la
physique de l'intégrateur (test : au bit près). Décharge et recharge 🟠 (extension des lois E10–E11, **aucun
paramètre de plus**) :

- **décharge** depuis σ_o jusqu'à σ : chaque couche rend R_i,k(σ) = λ φ r g h0_k ε_k w_k [ln(σ_o/σ)/ln(σ_o/σ_s)]^p
  (loi de contact), puis en différé λ (1 − φ) r h0_k ε_k w_k a(σ_u) f(t) ; σ_s = 200 N/A0 (sous σ_s les contacts
  sont ouverts : la loi sature) ; a(σ_u) = [ln(σ_o/σ_u)/ln(σ_o/σ_s)]^p pour une décharge partielle. Décharge à
  200 N : loi E11 exacte.
- **force constante** : les couches continuent de fluer (Eyring à σ fixée + fluage mécanosorptif) ; négligeable à
  200 N (0.0004 mm sur e_après), sensible à mi-charge.
- **recharge** : les couches (loi élasto-viscoplastique) sont en série avec les contacts qui se referment sur la
  même loi logarithmique (contact élastique réversible, Greenwood & Williamson) : R_k(σ) = R_k(σ_min)
  [ln(σ_o/σ)/ln(σ_o/σ_min)]^p. Au-delà de σ_o, la couche reprend sa loi. Si elle recommence à s'écouler avant
  (couches réchauffées pendant la décharge), la contrainte plafonne et une partie de la recouvrance reste ouverte ;
  une nouvelle décharge part alors de la géométrie courante.
- **paliers** : suite de charges et de maintiens ; des paliers très courts redonnent l'essai continu (test :
  σ_max à 2 %, épaisseur finale à 0.05 mm).

**Non validé** : aucun essai par paliers ni de charge–décharge. `cycles` le signale pour tout protocole différent
de celui des essais (une charge à 55–62 %, maintien ≤ 10 min, 200 N, suivi, sortie). Exemple (H0, 170 °C,
`exemple_cycles.json`) : continu 60 % + 3 min → 8.48 mm ; 3 paliers de 20 % (1 min) → 9.25 mm ; décharge 30 s puis
recharge → 9.11 mm ; taux 45 % → 11.51 mm.

## 5b-ter. Essai entier : relaxation longue et ouverture (E13)

Objectif : prédire l'essai ENTIER (charge, maintien, remontée, suivi), figure `14_essais_complets.png`.
Trois changements, retenus sur la validation croisée (maintiens −32 %, force de remontée −23 %) :

- **Fluage mécanosorptif à complaisance de paroi constante** 🟠 (base 🔵 Armstrong & Kingston, Grossman) :
  dε_ms = μ σ/E*_v |dM|, E*_v = module de la couche calculé avec la paroi vitreuse Es_v (E6 : E* de la couche).
  Une couche qui sèche sous charge flue autant qu'elle soit raide ou molle. μ = 14.3 🟢 (E13b), soit une complaisance
  de paroi m_p ≈ 0.96 GPa⁻¹ — au-dessus des mesures sur paroi d'eucalyptus (0.12–0.17 GPa⁻¹, Salinas et al. 2022),
  valeur pour le peuplier en compression radiale inconnue.
- ~~Densification plus précoce d'une paroi ramollie~~ (χ_D) : **retirée en E13b**, mal déterminée (0.031–0.074
  selon le pli) et sans gain sur les pièces jamais vues ; option `solide_cellulaire.ramollissement_densification`.
- **Part différée de la recouvrance ∝ r^q**, q = 0.84 🟣 (mesuré en E10 sur les pièces maintenues, non calibré).
  Bonnes limites (r = 1 : cas sans maintien ; r → 0 : nulle) ; au-delà de 10 min de maintien (r < 0.1), hypothèse.

**Robustesse (E13b)** : chaque constante calibrée garde la même valeur d'une planche à l'autre (1 à 14 % entre plis ;
μ 5 %), sauf n_ρ (effet de la densité entre pièces, 0.27–0.93) : la prédiction d'un bois plus ou moins dense que
tes planches est la moins sûre (l'intervalle à 95 % l'inclut). Validation croisée E13b : courbe 0.0605, maintiens
0.028, e_après 0.38 mm, force de remontée 0.205. Le début de densification à
170 °C reste ≈ 2 fois le plancher : à trancher par un profil de densité mesuré.

## 5c. Domaine de validité : tests d'extrapolation (E9b)

Calibration sur une partie des conditions, prédiction d'une condition entière jamais vue (détails : `JOURNAL_V5.md`).
⚠ Tests faits avec le modèle E9–E10 ; **pas refaits depuis** (E11–E14 ne changent pas la charge, sauf la
mécanosorption en E13 et le module élastique en E14) : à relancer (`python main.py extrapoler`, ≈ 3 h).

| Condition prédite sans l'avoir vue | Erreur courbe | Biais |
|---|---|---|
| Référence : nouvelles planches, conditions vues | 0.061 | — |
| Plateaux 170 °C (calibré à 130 °C) | 0.077 | −1 % |
| Pièces froides H0 (calibré sur les pièces à 95 °C) | 0.083 | +17 % |
| H2 humide (calibré sur H0 + H1), constantes de l'eau calibrées | 0.308 | +100 % |
| H2 humide, constantes de l'eau de la littérature (k = 10, Tg sèche 205 °C, s_r 0.035 /°C) | 0.075 | −5 % |
| H0 + H1 secs (calibré sur H2 seul), constantes de l'eau calibrées (E10) | 0.122 | −12 % |
| H0 + H1 secs (calibré sur H2 seul), constantes de l'eau de la littérature (E10) | 0.109 | +6 % |

**E10 — constantes de l'eau de la littérature dans la calibration interne** (k = 10, Tg sèche 205 °C, s_r 0.035 figés) :
premier pli de la validation croisée 0.070 → 0.086 (courbes), 0.034 → 0.043 (maintiens), n_ρ et s en butée : non
retenu par défaut. Elles extrapolent mieux en humidité mais compensent moins bien à l'intérieur du domaine : seules des
valeurs MESURÉES (DMA) trancheront. Pour les utiliser : mettre ces valeurs avec `"fige": true` dans la configuration.

En température, le modèle extrapole. En humidité, les essais ne contiennent pas l'information (H0 et H1 ont presque
la même humidité ; depuis H2 seul, H0 est bien prévu mais H1, au milieu de la transition vitreuse, est trop mou de ≈ 28 %) : il faut des constantes de l'eau mesurées (DMA du bois humide en température) pour extrapoler
en humidité. Domaine d'utilisation prévu (plateaux 130–170 °C, humidités 9–18 %) : couvert.

## 5d. Prédire, et savoir avec quelle confiance (E10)

- **Intervalle à 95 %** de chaque grandeur prévue : ± 1.96 u, u² = u_VC² + u_param². u_VC = erreur de prédiction
  MESURÉE en validation croisée (E14 : courbe 0.058 log10, maintien 0.024, épaisseur après sortie 0.40 mm) ; u_param =
  écart des prédictions entre les paramètres des plis (petit dans le domaine, grand en extrapolation : la prédiction
  dépend alors de la calibration). `config/incertitudes.json`, écrit par `valider`.
- **Calibration de référence gelée** (`config/calibration_reference.json`, écrite par `calibrer --ecrire`) : les
  prédictions l'utilisent et préviennent si la configuration s'en écarte. Un paramètre MESURÉ (étiquette `MES` ou
  `"fige": true`) sort automatiquement de la calibration.
- **Prédiction à l'aveugle scellée** (`aveugle`, puis `comparer`) : prédictions datées et scellées (SHA-256) avant les
  essais, comparées ensuite ; la part des points dans l'intervalle à 95 % vérifie que les intervalles sont justes.
- **Profil de densité prévu** en fin de charge et après la sortie (`simuler`, `aveugle`, `cycles`) : à comparer à une
  mesure (densitométrie X).
- **Humidités vraies** : `donnees/masses_anhydres_etuve.csv` (masses anhydres mesurées après essai) remplace les
  masses estimées, sans toucher à l'Excel.

## 6. Machine et mesure (`donnees/`)

Course bois = course − F/k_machine, **k_machine = 100 kN/mm ⚪ (à remplacer par la donnée du labo ; borne mesurée ≥ 53 kN/mm)**. σ nominale = F/(L0 W0), ε nominale = course bois / e0.

**Compensation du pied de courbe (E4g) 🔵** (pratique des normes ASTM D695, annexe « toe compensation ») : le zéro de déformation est recalé
au pied de la droite élastique (plus grande pente sur Δε = 0.005), car la mise en contact (planéité, parallélisme,
jeu) n'est pas un comportement du bois. Pied mesuré 0.0015 à 0.003. Sur les premiers points de la courbe, il pesait
plus que la pente élastique (à ε = 0.005, un pied de 0.002 fait 40 %). Réglage : `projet.json → mesure.compensation_pied`.
Effet : la calibration retrouve une pente élastique juste (module, validation croisée 0.159 → 0.12), au lieu de
compenser le pied par une paroi trop molle.
Raideur machine testée à 200 kN/mm (au lieu de 100) : effet négligeable sur le module (−0.095 → −0.088 log10).

## Sources citées

de Vries 1958, Trans. Am. Geophys. Union 39:909–916 · Salmén 1984, J. Mater. Sci. 19:3090–3096 · Williams, Landel & Ferry 1955, J. Am. Chem. Soc. 77:3701–3707 · Johnson & Cook 1983, Proc. 7th Int. Symp. Ballistics, 541–547 · Eyring 1936, J. Chem. Phys. 4:283–291 · Stauffer & Aharony 1994, *Introduction to Percolation Theory*, 2e éd. · Simpson 1973, Wood Fiber 5(1):41–49 (isotherme Hailwood–Horrobin) 🔎 · Back & Salmén 1982, Tappi 65(7):107–110 · Bergander & Salmén 2002, J. Mater. Sci. 37:151–156 · Carslaw & Jaeger 1959, *Conduction of Heat in Solids* · Cousins 1976, Wood Sci. Technol. 10:9–17 ; 1978, 12:161–167 · Easterling, Harrysson, Gibson & Ashby 1982, Proc. R. Soc. A 383:31–41 · Gibson & Ashby 1997, *Cellular Solids*, 2e éd. · Irvine 1984, Tappi J. 67(5) · Johari, Hallbrucker & Mayer 1987, Nature 330:552 · Kelley, Rials & Glasser 1987, J. Mater. Sci. 22:617–624 · Kellogg & Wangaard 1969, Wood Fiber 1:180–204 · Morsing 2000, thèse DTU (Densification of wood) · Tabarsa & Chui 2001, Wood Fiber Sci. 33(2):223–232 · Uhmeier, Morooka & Norimoto 1998, Holzforschung 52(1):77–81 · Wolcott, Kamke & Dillard, Wood Fiber Sci. (« Fundamental aspects of wood deformation… ») · Wood Handbook 2010, FPL-GTR-190 · Avalle, Belingardi & Montanini 2001, Int. J. Impact Eng. 25:455–472 (définition de ε_D) 🔎 · Bowden & Tabor 1950, *The Friction and Lubrication of Solids* (aire réelle de contact ∝ charge) 🔎 · Greenwood & Williamson 1966, Proc. R. Soc. A 295:300–319 (contact de surfaces rugueuses) · Armstrong & Kingston 1960, Aust. J. Appl. Sci. 11:257–276 · Grossman 1976, Wood Sci. Technol. 10:163–168 · Ranta-Maunus 1975, VTT Publ. 4 · Salinas, Chávez, Cárdenas, Torres & Ananias 2022, BioResources 17(1):1047–1061 (coefficients mécanosorptifs radial et tangentiel) ✅.
