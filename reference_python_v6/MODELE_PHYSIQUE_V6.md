# Modèle physique v6 de la densification THM du peuplier

Version 6.7.0 (même modèle que la 6.6.0), texte du 23 décembre 2026. Même texte que le PDF « Modele_physique_v6 », sans les figures.

## Le problème

Le v6 prédit tout l'essai de densification d'une pièce de peuplier (courbe contrainte-déformation, relaxation pendant le maintien, épaisseur après sortie) à partir de ses mesures avant essai, avec 5 constantes ajustées. Chaque équation décrit un mécanisme du bois. Ce qui n'est pas publié tel quel est signalé : la section « Hypothèses propres au modèle » rassemble ce qui a été déduit ou proposé ici, et la section « Sources » donne, pour chaque loi, la page, la valeur et ce qui a vraiment été lu. Version 6.6.0, 22 décembre 2026.

**La densification THM.** On écrase une pièce de bois entre deux plateaux chauds pour en augmenter la masse volumique. Trois ingrédients agissent ensemble, d'où le nom : la **T**empérature ramollit la paroi des cellules, l'eau (**H**ydro) la plastifie, la force (**M**écanique) écrase les cellules creuses. Le peuplier est léger (≈ 365 kg/m³ sec, soit 24 % de paroi et 76 % de vide) : il y a beaucoup de vide à fermer.

*(Figure 1 du PDF : La pièce dans la presse · couches, chaleur, vapeur)*

Le modèle suit 40 couches dans l'épaisseur : chacune a sa température, son humidité et son écrasement.

**L'essai.** Une pièce d'environ 20 mm d'épaisseur passe par six étapes :

1. **Pose** : 35 s sur le plateau inférieur chaud (130 ou 170 °C) ; la face du bas chauffe.
2. **Charge** : le plateau supérieur descend à vitesse constante (20 mm/min ; aussi 2 et 200) jusqu'à 60 % d'écrasement. On mesure σ(ε).
3. **Maintien** : la position est tenue ; la force relaxe. On mesure r(t) = σ(t)/σ(0).
4. **Remontée** : le plateau remonte jusqu'à 200 N ; la pièce reprend une partie de son épaisseur.
5. **Suivi** : 60 s à 200 N.
6. **Sortie** : la pièce sort à l'air ; on mesure son épaisseur 10 s plus tard.

**Pourquoi c'est difficile.** Tout se passe en même temps et dépend de tout : la chaleur avance depuis les plateaux pendant qu'on écrase, l'eau s'évapore et change la raideur, la paroi passe de l'état vitreux (raide) à l'état caoutchoutique (mou) quelque part dans l'épaisseur, et ce qui a été écrasé garde une mémoire qui le fait revenir à l'ouverture. Trois groupes de pièces couvrent ces effets :

| Groupe | Température initiale | Humidité initiale | Ce qui domine |
| --- | --- | --- | --- |
| H0 | 20 °C | ≈ 9 % | Le cœur froid reste vitreux ; seules les couches chauffées s'écrasent |
| H1 | 95 °C | ≈ 10 % | Pièce chaude mais assez sèche ; paroi proche de sa transition |
| H2 | 95 °C | ≈ 17 % | Pièce chaude et humide ; paroi molle, plateau bas |

**Ce qu'on demande au modèle.** Prédire une pièce jamais vue, sans rien ajuster pour elle. Il est jugé en validation croisée : chaque pièce est prévue par un modèle calibré sans sa planche.

## Le parcours en dix stations

Le modèle suit la pièce comme une chaîne : chaque station reçoit des grandeurs des stations précédentes, calcule les siennes et les transmet. Les stations 1 à 7 sont refaites à chaque pas de temps, couche par couche ; la station 8 prend le relais à la fin de la charge.

| Station | Question | Ce qu'elle produit |
| --- | --- | --- |
| 0 La pièce | Qu'a-t-on au départ ? | Couches, ρ0, M0, T initiale, protocole |
| 1 Chauffer | Quelle est la température de chaque couche ? | T(z, t) |
| 2 Sécher | Combien d'eau reste dans chaque couche ? | M(z, t) |
| 3 Ramollir | La paroi est-elle vitreuse ou caoutchoutique ? | T\* = T − Tg, temps de mobilité τ |
| 4 La paroi | Quelle raideur et quel seuil a la paroi ? | Es, seuil σ\_ys |
| 5 Les cellules | À quelle contrainte les cellules s'effondrent-elles ? | E\*, σ\_c, ε\_D |
| 6 Écraser | Comment l'écrasement se répartit-il ? | σ et écrasement x de chaque couche |
| 7 Pas suivant | Comment avance-t-on dans le temps ? | Nouvel état de la pièce |
| 8 Maintenir et ouvrir | Que garde la pièce une fois libérée ? | r(t), épaisseur après sortie |
| 9 Comparer | Le modèle prévoit-il des pièces jamais vues ? | Écarts, validation croisée |

*(Figure 2 du PDF : Le parcours des stations · boucle de calcul et fin d'essai)*

La station 6 (en couleur) est le cœur : c'est là que l'écrasement de la presse se répartit entre les couches.

**Comment lire une station.** Chaque station suit le même ordre : la question, l'explication simple, ce qu'elle reçoit, calcule et transmet, puis ses équations. Chaque équation est suivie d'une phrase qui dit ce qu'elle veut dire et d'un tableau qui explique chaque terme : d'où il vient (une autre station) ou quelle constante il est.

**Étiquettes des constantes.** LIT : littérature · DER : dérivée d'autres grandeurs · PROP : proposition propre à ce modèle · HYP : choix simplificateur · MES : mesurée · CAL : ajustée sur les essais (toujours une grandeur physique qu'on pourrait mesurer). Toutes les valeurs, avec leur source et leur raison, sont dans `config/materiau_v6.json`.

## Station 0 — La pièce

**Question : qu'a-t-on au départ ?**

Tout part de la pièce telle qu'elle a été mesurée avant l'essai, et du protocole de la presse. Rien n'est calculé ici. Le modèle découpe l'épaisseur en 40 couches minces, resserrées près des plateaux, là où la chaleur arrive et où l'écrasement commence. Chaque couche garde sa masse de bois sec : quand elle s'écrase, elle s'amincit mais reste la même matière.

| Reçoit | Calcule | Transmet |
| --- | --- | --- |
| Mesures de la pièce : e0, L0, W0, ρ0, M0, T initiale ; pesées datées du conditionnement (facultatives) | Position des couches | T initiale et T des plateaux → 1 ; M0 et pesées → 2 ; ρ0 → 5 ; course imposée → 6 |

**Humidité initiale M0.** Pour une pièce passée à l'étuve, son humidité vraie. Sinon elle est estimée, et la masse sèche est corrigée pour que l'eau soit conservée. Sans cette correction, 11 des 16 pièces H1 et H2 séchées à fond à 170 °C perdaient plus d'eau qu'elles n'étaient censées en contenir (jusqu'à 2.1 points). Elles ressortent plus légères que leur masse sèche supposée : de la matière est partie pendant le conditionnement à 95 °C. La masse sèche est donc abaissée de cette perte (0.7 % en moyenne pour H1, 1.0 % pour H2), comme pour H0.

Pour H1 et H2, on prend ensuite la moyenne de l'échantillon, car la pesée pièce par pièce porte environ 1.4 point d'erreur. Cette correction se sert de masses pesées après l'essai : elle est provisoire, et la masse à l'étuve de chaque pièce la remplacera.

**Le découpage en couches (maillage de Tchebychev).** La position de la face k (k = 0 à n) dans l'épaisseur initiale e0 :

```latex
z_k = \frac{e_0}{2}\left(1 - \cos\frac{\pi k}{n}\right), \qquad n = 40
```

Les couches sont fines près des deux plateaux et plus épaisses au cœur. Avec 40 couches, la courbe calculée est à 0.003 au plus (en log10 σ) d'un calcul à 80 couches et à pas de temps plus fins, et l'épaisseur finale à environ 0.01 mm au plus.

| Terme | Sens | Origine |
| --- | --- | --- |
| e0 | épaisseur initiale de la pièce | mesurée (MES) |
| n | nombre de couches | 40, réglage numérique |
| ρ0 | masse volumique anhydre | mesurée ; ρr = ρ0/ρs est la part de paroi dans le volume, ρs = 1500 kg/m³ (LIT) |

## Station 1 — Chauffer

**Question : quelle est la température de chaque couche ?**

La chaleur entre par les faces en contact avec les plateaux et avance vers le cœur par conduction. Pendant la pose, seule la face du bas touche un plateau ; l'autre est à l'air. Le bois conduit mal la chaleur : une pièce froide H0 garde un cœur à 40 °C environ alors que ses faces sont à 170 °C. C'est ce gradient qui décide où l'écrasement commence. Quand l'eau s'évapore dans une couche, elle lui prend de la chaleur.

| Reçoit | Calcule | Transmet |
| --- | --- | --- |
| T initiale et T des plateaux (0) ; masse volumique et humidité de chaque couche (2, 7) ; eau évaporée (2) | T(z, t) | T → 2 (vapeur), 3 (ramollissement), 6 (vitesse d'écoulement) |

**Bilan d'énergie d'une couche**

```latex
\rho\,c\,\frac{\partial T}{\partial t} = \frac{\partial}{\partial z}\left(k\,\frac{\partial T}{\partial z}\right) - \Delta h_s\,\dot m_{evap}
```

La température d'une couche monte de ce que ses voisines plus chaudes lui envoient, moins ce que coûte l'eau qui s'évapore.

| Terme | Sens | Origine |
| --- | --- | --- |
| ρ c | capacité thermique par volume de la couche (bois + eau) | ρ : masse volumique actuelle de la couche (7) ; c : Wood Handbook 2010 (LIT), selon T et M |
| k | conductivité thermique transverse | Wood Handbook 2010 (LIT) : k = G(0.1941 + 0.004064 M%) + 0.01864 W/(m K), G = densité actuelle |
| Δh\_s | chaleur de désorption de l'eau liée | 1172 kJ/kg à sec, décroît avec M (LIT) |
| ṁ\_evap | eau qui quitte la couche par seconde | station 2 |

**Conditions aux faces.** Une face en contact avec un plateau prend sa température (contact parfait, HYP). Une face à l'air échange h = 20 W/(m² K) avec l'air de l'enceinte, qui est à la température des plateaux (HYP). Après la sortie, les deux faces refroidissent dans l'air du laboratoire à 20 °C, avec h = 10 W/(m² K) (HYP). L'équation est résolue de façon implicite, couplée à l'eau (station 2), à chaque pas.

## Station 2 — Sécher

**Question : combien d'eau reste dans chaque couche ?**

L'eau du bois est surtout de l'eau liée, accrochée aux parois. Chauffée, elle passe en vapeur, et la vapeur s'échappe par les vaisseaux encore ouverts vers les bords de la pièce (pas à travers les plateaux, qui sont étanches). Les bords sèchent donc d'abord, le milieu ensuite. L'humidité migre aussi d'une couche à l'autre, plus lentement. Quand les cellules s'écrasent, les vaisseaux se ferment et la vapeur reste piégée. Avant l'essai, la pièce n'est pas uniforme : son cœur est souvent plus humide que ses faces, ce que le modèle reconstruit depuis les pesées.

| Reçoit | Calcule | Transmet |
| --- | --- | --- |
| M0 et pesées (0) ; T (1) ; écrasement des couches (6, fermeture des vaisseaux) | M(z, t), vapeur sortie | M → 1 (chaleur, capacité), 3 (Tg), 5 (gonflement), 8 (fixation) |

**1. Équilibre eau liée ⇄ vapeur (isotherme de Hailwood–Horrobin)**

```latex
M = \frac{18}{W}\left(\frac{K_1 K_2\,h}{1 + K_1 K_2\,h} + \frac{K\,h}{1 - K\,h}\right), \qquad p_v = h\,p_{sat}(T)
```

À une humidité donnée, plus la couche est chaude, plus la vapeur pousse pour sortir.

| Terme | Sens | Origine |
| --- | --- | --- |
| M | humidité de la couche (kg d'eau / kg de bois sec) | état de la couche |
| h | humidité relative de l'air des pores (activité de l'eau a\_w) | calculée |
| W, K, K1, K2 | coefficients de l'isotherme, fonctions de T | Simpson 1973 (LIT) ; prolongés au-delà de 100 °C (voir ci-dessous) |
| p\_v, p\_sat | pression de vapeur, pression de vapeur saturante | calculées |

**Au-delà de 100 °C.** Les mesures de Simpson s'arrêtent vers 100 °C. Au-dessus, la baisse de l'humidité d'équilibre observée entre 80 et 100 °C est prolongée en ligne droite, à humidité relative fixée (PROP). Simpson & Rosen 1981 ont déjà prolongé la même isotherme, de 102 à 149 °C, avec au plus 2.1 points d'écart aux mesures (p. 157). Lenth note dans sa thèse que prolonger directement les équations donne des valeurs absurdes au-dessus de 155 °C (p. 17) : d'où la ligne droite.

Contrôle à 160 °C sous 1 atm de vapeur (h = 0.164) : Lenth & Kamke 2001 mesurent 0.39 et 0.74 % d'humidité sur du tremble. Le prolongement donne 0.34 %, une isotherme figée à 100 °C donnerait 1.68 %. Les auteurs préviennent que leurs mesures à 160 °C s'écartent de toute extrapolation des données froides : ce point reste incertain.

**2. Sortie de la vapeur**

La vapeur sort le long du fil par deux voies. Elle diffuse dans les vaisseaux ouverts, qui occupent 31 % du volume du peuplier (LIT ; coefficient de diffusion de Schirmer, LIT). Au-dessus de 1 atm, elle s'écoule aussi sous sa propre pression (loi de Darcy, perméabilité longitudinale 10⁻¹¹ m²).

Cette perméabilité est dans la plage publiée pour les peupliers (10⁻¹³ à 1.6·10⁻¹⁰ m²), et les pesées l'appuient : la diviser par 10 puis par 100 fait passer l'écart moyen sur l'eau perdue de −1.5 à −4.0 puis −6.5 points (essai fait avec la version 6.5). Le débit suit le cube de la part des vaisseaux encore ouverts (LIT adapté) : une couche écrasée garde sa vapeur.

**Bords secs, milieu humide.** Une loi de séchage simple répartit la perte sur toute la pièce et sous-estime l'eau partie au début, quand seuls les bords sèchent. Le modèle emploie donc la solution exacte de la diffusion dans une plaque (Crank 1975, éq. 4.17 et 4.18, p. 47–48), appliquée le long et en travers du fil :

```latex
\frac{M_{milieu}}{M_{ini}} = \frac{4}{\pi}\sum_{n=0}^{\infty}\frac{(-1)^n}{2n+1}\,e^{-(2n+1)^2\pi^2 Fo}, \qquad \frac{M_{moyenne}}{M_{ini}} = \frac{8}{\pi^2}\sum_{n=0}^{\infty}\frac{e^{-(2n+1)^2\pi^2 Fo}}{(2n+1)^2}, \qquad Fo = \int \frac{D\,dt}{l^2}
```

Le milieu garde son eau tant que le séchage des bords ne l'a pas atteint, alors que la moyenne de la pièce baisse tout de suite. Ces formules comptent l'humidité à partir de l'équilibre avec l'air.

L'humidité M du modèle est celle du milieu de la pièce : c'est elle qui règle la mécanique. Les bords secs ne comptent que dans l'eau perdue, comparée aux pesées. Hypothèse de ce modèle (PROP) : cette bordure sèche ne change pas la résistance moyenne de la pièce.

**3. Migration en travers du fil (loi de Siau)**

En travers du fil, l'humidité traverse tour à tour une paroi (eau liée) et un lumen (vapeur) : deux chemins en série. La même loi sert partout : pendant le conditionnement, d'une couche à l'autre pendant l'essai, et vers les bords latéraux.

```latex
D_T = \frac{1}{1 - v_a}\;\frac{D_p\,D_l}{D_p + (1 - \sqrt{v_a})\,D_l}, \qquad D_p = 7\cdot10^{-6}\,\exp\left(-\frac{38\,500 - 290\,M_\%}{R\,T}\right)\ \mathrm{m^2/s}
```

L'étape la plus lente commande : la vapeur traverse le lumen très vite, c'est l'épaisseur de paroi à franchir qui compte.

| Terme | Sens | Origine |
| --- | --- | --- |
| D\_T | coefficient de diffusion en travers du fil | formule de Siau, reprise par Suchomelová et al. 2019, éq. 5, p. 9791 (LIT) |
| v\_a | porosité de la couche | masse volumique et humidité de la couche (DER) |
| D\_p | diffusion de l'eau liée dans la paroi | Siau 1984 (LIT) |
| D\_l | diffusion de la vapeur dans le lumen, rapportée à l'eau de la paroi | Schirmer (LIT) et pente de l'isotherme (DER) |

Pour un bois à 365 kg/m³, D\_T vaut environ 30 fois D\_p à toutes les températures de l'essai. Aucune constante n'est ajustée. Les cernes sont parallèles aux plateaux (MES) : l'épaisseur est donc la direction radiale. La diffusion y est 1.5 fois plus rapide qu'en tangentiel d'après Suchomelová et al. (p. 9792) ; ce facteur est appliqué dans l'épaisseur.

**4. Profil d'humidité avant l'essai**

Pendant le conditionnement, l'eau diffuse dans l'épaisseur (loi de Fick, avec D\_T). L'humidité de surface est déduite de chaque pesée datée, puis le profil est recentré sur M0.

```latex
\frac{\partial M}{\partial t} = \frac{\partial}{\partial z}\left(D_T\,\frac{\partial M}{\partial z}\right)
```

L'eau migre du cœur humide vers les faces sèches, d'autant plus vite que le bois est chaud et humide.

## Station 3 — Ramollir

**Question : la paroi est-elle vitreuse ou caoutchoutique ?**

La paroi du bois est faite de fibrilles de cellulose, toujours raides, collées par une matrice de lignine et d'hémicelluloses. Ces deux polymères ont une température de transition vitreuse Tg : en dessous ils sont raides et cassants comme du verre, au-dessus ils deviennent mous comme du caoutchouc. L'eau abaisse fortement Tg : c'est pour cela que le bois humide se densifie plus facilement. Ce qui compte n'est donc pas T seule, mais l'écart T\* = T − Tg. Plus T\* est grand, plus les chaînes bougent vite : c'est le temps de mobilité τ.

| Reçoit | Calcule | Transmet |
| --- | --- | --- |
| T (1) ; M (2) | Tg de la lignine et des hémicelluloses, T\* = T − Tg, τ(T\*) | T\*, τ → 4 (raideur et seuil de la paroi) ; τ → 8 (fixation) |

**1. Tg abaissée par l'eau (équation de Kwei)**, pour chaque constituant :

```latex
T_g = \frac{w_1\,T_{g1} + k\,w_2\,T_{g2}}{w_1 + k\,w_2} + q\,w_1 w_2, \qquad T^* = T - T_g
```

La Tg du mélange polymère + eau est une moyenne pondérée des deux Tg, tirée vers celle de l'eau d'autant plus que k est grand.

| Terme | Sens | Origine |
| --- | --- | --- |
| w1, w2 | fractions massiques du polymère et de l'eau | w2 calculée depuis M (2) |
| Tg1 | Tg du polymère sec | lignine 205 °C, hémicelluloses 180 °C (LIT) |
| Tg2 | Tg de l'eau | −137 °C (LIT) |
| k | sensibilité de Tg à l'eau | k = f × k publié : lignine 0.69 × 10 = 6.9 ; hémicelluloses 0.69 × 13 = 9.0 |
| f | adaptation de cette sensibilité au peuplier étudié | **0.69 (CAL)**, commun aux deux polymères (PROP) |
| q | terme d'interaction | lignine 585 K, hémicelluloses 355 K (LIT) |

**Pourquoi un facteur f.** Les valeurs publiées (10 et 13) viennent des essais de Kelley, Rials & Glasser 1987, relevées dans la thèse de Morsing 2000. L'eau perdue par le bois pendant ces essais n'a pas été mesurée, et au-dessus de 15 % d'humidité leurs Tg tombent sous celles du bois saturé (Jakes et al. 2019, p. 30). Elles exagèrent donc l'effet de l'eau : on attend f < 1. Prendre un seul facteur pour les deux polymères est une hypothèse du modèle.

**Contrôle indépendant.** Avec f = 0.69, le modèle place le pic de tan δ du bois saturé à 86 °C, à 0.1 Hz. Placet et al. 2007 mesurent 74 et 78 °C sur du peuplier en radial (tab. 1, p. 33), ce qui donnerait f = 0.79 ± 0.03 ; d'autres peupliers saturés vont de 65 à 96 °C. L'ordre de grandeur est bon, pas le degré près. Une DMA de ce bois à plusieurs humidités mesurerait f directement.

Ordres de grandeur : à 9 % d'humidité, Tg vaut environ 118 °C pour la lignine et 65 °C pour les hémicelluloses ; à 17 %, environ 93 °C et 32 °C. Une pièce H2 à 95 °C a donc sa lignine juste à sa transition.

**2. Temps de mobilité τ (WLF au-dessus de Tg, Arrhenius en dessous)**

```latex
T^* > 0 : \quad \log_{10}\frac{\tau}{\tau_g} = -\frac{C_1\,T^*}{C_2 + T^*} \qquad\quad T^* < 0 : \quad \tau = \tau_g \exp\left[\frac{E_a}{R}\left(\frac{1}{T} - \frac{1}{T_g}\right)\right]
```

Au-dessus de Tg, chaque degré gagné accélère énormément les mouvements des chaînes ; en dessous, ils sont presque gelés. Sur du chêne et du hêtre verts, Placet et al. 2007 trouvent d'autres constantes (C1 de 23 à 27, C2 de 98 à 132 K, tab. 3), valables sur 30 °C au-dessus de Tg. Le modèle garde les constantes universelles, faute de mesure sur ce peuplier (HYP).

| Terme | Sens | Origine |
| --- | --- | --- |
| τ\_g | temps de mobilité à Tg | 100 s (LIT, définition usuelle de Tg) |
| C1, C2 | constantes universelles de WLF | 17.44 et 51.6 K (Williams, Landel & Ferry 1955, LIT) |
| E\_a | énergie d'activation sous Tg | 350 kJ/mol (Salmén 1984, LIT) ; chêne et hêtre verts : 299 à 341 (Placet et al. 2007, tab. 3) |

## Station 4 — La paroi

**Question : quelle raideur et quel seuil d'écoulement a la paroi ?**

La paroi est un composite : des fibrilles de cellulose (très raides) noyées dans la matrice lignine + hémicelluloses. En travers des fibrilles, c'est la matrice qui cède : la raideur de la paroi suit donc celle de la matrice. Chaque polymère de la matrice passe de son module vitreux à son module caoutchoutique selon le temps qu'on lui laisse pour réagir : sur 0.6 s (la réponse élastique), une paroi près de Tg paraît raide ; sur 60 s (la durée de l'effondrement), elle paraît molle.

| Reçoit | Calcule | Transmet |
| --- | --- | --- |
| T\*, τ de la lignine et des hémicelluloses (3) ; T (1) | Raideur de paroi Es à 0.6 s et à 60 s, rappel du réseau caoutchoutique E\_N, seuil σ\_ys | Es, E\_N, σ\_ys → 5 |

**1. Chaque constituant relaxe de vitreux vers caoutchoutique**

```latex
E_i(T^*, t) = r\,E_{g,i} + \frac{(1 - r)\,E_{g,i}}{1 + t/\tau(T^*)}
```

Si le temps d'observation t est court devant τ, le polymère répond comme un verre ; s'il est long, comme un caoutchouc.

| Terme | Sens | Origine |
| --- | --- | --- |
| E\_g,i | module vitreux du polymère dans la paroi, en travers des fibrilles | lignine 2.0 GPa, hémicelluloses 2.45 GPa à 12 % d'humidité (Bergander & Salmén 2002, tab. I, p. 152) ; ramenés à l'état de référence : 2.15 et 3.03 GPa (DER) |
| r | rapport caoutchouc/vitreux de la matrice, le même pour les deux polymères | **0.096 (CAL)** ; mesurable par DMA du bois humide |
| t | temps d'observation | 0.6 s (élastique), 60 s (effondrement) (DER, de la vitesse d'essai) |
| τ(T\*) | temps de mobilité | station 3 |

**Des modules pris dans la paroi, plus de facteur ajusté.** Jusqu'à la version 6.5, les modules venaient de polymères isolés (Cousins 1976 et 1978), corrigés par un facteur calibré de 0.32. Bergander & Salmén donnent directement les modules dans la paroi. Pour la lignine, leur valeur ramenée à l'état de référence (2.15 GPa) retrouve celle que la calibration donnait (2.14 GPa) : le facteur ajusté est donc supprimé.

Pour les hémicelluloses, les auteurs estiment deux cas, 3.5 et 1.4 GPa. Le modèle prend leur moyenne, 2.45 GPa : c'est un choix fait ici (PROP). Sous Tg, le module baisse de 0.25 % par degré (HYP).

**2. La matrice dans la paroi (Halpin–Tsai)**

```latex
E_m = x_L E_L + x_H E_H, \qquad E_s = E_m\,\frac{1 + \xi\,\eta\,V_c}{1 - \eta\,V_c}, \qquad \eta = \frac{E_c/E_m - 1}{E_c/E_m + \xi}
```

La raideur transverse de la paroi est celle de la matrice, renforcée par les fibrilles de cellulose.

| Terme | Sens | Origine |
| --- | --- | --- |
| x\_L, x\_H | parts de lignine et d'hémicelluloses dans la matrice | composition du peuplier (LIT) |
| E\_c | module de la cellulose | 27.2 GPa (LIT) |
| V\_c | fraction volumique de cellulose | composition (LIT) |
| ξ | paramètre de forme | 2 (Halpin & Kardos 1976, LIT) |

Quand toute la matrice a relaxé, ce calcul donne E\_N = 589 MPa : c'est le rappel à long terme du réseau lignine–hémicelluloses, qui sert à la station 5. La paroi n'a donc qu'un seul module caoutchoutique. Entièrement vitreuse, elle vaut E\_v = 6.1 GPa. Recoupement : Aimene & Nairn 2014 trouvent 5 à 9 GPa pour la paroi du peuplier en travers, en ajustant un autre modèle sur une courbe de compression (p. 8).

**3. Seuil d'écoulement de la paroi (loi d'Eyring)**

```latex
\sigma_{ys} = g\left[\sigma_0 - \frac{k_B T}{V^*}\,\ln\frac{k_B T/h}{\dot\varepsilon_{ref}}\right], \qquad g = \frac{E_s - E_N}{E_v - E_N}
```

Pour couler, les chaînes doivent franchir une barrière ; la chaleur les y aide, donc le seuil baisse quand T monte. Seule la part encore vitreuse de la paroi, g, coule ainsi : la part caoutchoutique rappelle, elle ne cède pas.

| Terme | Sens | Origine |
| --- | --- | --- |
| V\* | volume d'activation, le même qu'à la station 6 | **0.80 nm³ (CAL)** |
| k\_B T/h | fréquence des tentatives de franchissement | théorie d'Eyring 1936 (LIT) ; h est ici la constante de Planck |
| ε̇\_ref | vitesse de référence | 1/60 s⁻¹, vitesse nominale des essais (DER) |
| σ\_0 | seuil sans agitation thermique | 282 MPa, déduit de V\* : le seuil s'annule à 205 °C, Tg de la lignine sèche (PROP) |
| g | part encore vitreuse de la paroi (1 vitreuse, 0 caoutchoutique) | modules ci-dessus (PROP) |

Une paroi entièrement vitreuse a ainsi un seuil de 112 MPa à 20 °C, 64 MPa à 100 °C et 33 MPa à 150 °C. Aimene & Nairn 2014 trouvent 120 à 130 MPa pour la paroi du peuplier (p. 8), par leur propre ajustement. Contrôle de l'hypothèse sur σ\_0 (fait avec la version 6.5) : laissé libre, il se cale de lui-même pour que le seuil s'annule entre 185 et 211 °C selon la variante. Il n'a donc pas besoin d'être ajusté.

**Ce que donnent les stations 3 à 5, calculé avec le modèle** (bois à 365 kg/m³, 9 et 17 % d'humidité) :

*(Figure 3 du PDF : Tg, raideur de paroi et seuil d'effondrement calculés par le v6.6)*

(a) L'eau abaisse la Tg des deux polymères ; à 17 %, la lignine passe sa transition vers 93 °C. (b) La paroi perd sa raideur en deux marches : les hémicelluloses d'abord, la lignine ensuite ; vue sur 60 s (tirets), elle cède quelques degrés plus tôt que vue sur 0.6 s. (c) Le seuil d'effondrement des cellules baisse avec la température jusqu'à la transition de la lignine, puis reste au niveau du rappel du réseau caoutchoutique (≈ 1.2 MPa) : c'est le plateau bas des pièces chaudes et humides.

## Station 5 — Les cellules

**Question : à quelle contrainte les cellules s'effondrent-elles, et quand se touchent-elles ?**

Le bois est un empilement de cellules creuses. Comprimées en travers, leurs parois fléchissent d'abord (régime élastique), puis cèdent : soit elles flambent comme une règle qu'on comprime, soit des charnières plastiques se forment aux coins. Les cellules s'effondrent rangée par rangée, à contrainte presque constante : c'est le plateau. Quand toutes sont aplaties, les parois opposées se touchent et la contrainte remonte vite : c'est la densification.

| Reçoit | Calcule | Transmet |
| --- | --- | --- |
| Es, E\_N, σ\_ys (4) ; ρr de la couche (0, 7) ; M (2, gonflement) | E\* de la couche, σ\_c, ε\_D, part élastique ψ\_c | Loi de chaque couche → 6 |

**Quelles lois pour ces cellules ?** Gibson & Ashby donnent deux familles de lois : le nid d'abeilles, des tubes parfaitement alignés, et le solide à cellules ouvertes, une structure à trois dimensions. Jusqu'à la version 6.5, le seuil suivait le nid d'abeilles et le module suivait déjà la seconde famille. La version 6.6 emploie la seconde partout.

Quatre raisons appuient ce choix, qui reste une proposition de ce modèle (PROP) :

- **Le bois comprimé radialement n'est pas un nid d'abeilles parfait.** Ses rayons traversent l'épaisseur et la renforcent (Borrega & Gibson 2015, p. 82, sur le balsa ; Jakob & Gindl-Altmutter 2023, sur du peuplier).
- **Traiter le bois comme une mousse a un précédent direct.** Wolcott, Kasal, Kamke & Dillard 1989 (résumé lu) modélisent l'effondrement du bois comprimé en travers par les théories des matériaux cellulaires, pour le pressage à chaud.
- **Wolcott 1989 (thèse, ch. 4) emploie les mêmes lois de seuil** pour la compression transverse du yellow-poplar, avec un coefficient de flambement plus faible (0.015 au lieu de 0.05) et un module en ρr³.
- **Les pièces le montrent.** À condition égale, la contrainte suit la densité à la puissance 1.4 ± 0.4 à 10 % de déformation et 2.3 ± 0.3 à 50 %. Le nid d'abeilles prévoyait 3.1 à 3.6 ; la version 6.6 prévoit 2.0 et 2.5.

**Ce que ce changement apporte, isolé.** Les 7 tests d'extrapolation (station 9) ont été refaits avec la version 6.6 en ne changeant que la loi des cellules. Les cinq constantes sont recalibrées à chaque test (20 couches).

| Conditions jamais vues | Nid d'abeilles | Cellules ouvertes |
| --- | --- | --- |
| Courbe, moyenne des 7 tests (RMS log10 σ) | 0.082 | 0.078 |
| Planches denses, depuis les légères | 0.084 | 0.072 |
| Planches légères, depuis les denses | 0.081 | 0.067 |
| Biais selon la densité (log10 σ) | ± 0.049 | ± 0.022 |
| Épaisseur, moyenne des 7 tests (mm) | 0.30 | 0.31 |
| Maintiens, moyenne des 7 tests (RMS de r) | 0.047 | 0.048 |

Le gain moyen est faible ; il porte surtout sur la densité, où l'erreur systématique est divisée par deux. Le nid d'abeilles donne à la densité un exposant trop fort de 1.5 ± 0.4, les cellules ouvertes de 0.55 ± 0.4. Pour la température et l'humidité, la différence reste dans la dispersion entre planches.

Le changement n'ajoute aucune constante et ramène les lois à une seule famille. Il améliore aussi un essai extérieur : sur le peuplier baumier à 20 °C, de 2 à 12 % d'humidité (station 9), l'écart passe de 4 à 6 % à 2 % au plus.

**Comment on y est arrivé.** La remontée finale suit une loi de mousse depuis le v5, et le module une loi de cellules ouvertes depuis le v6.0. Seul l'effondrement gardait le nid d'abeilles, le choix habituel pour le bois. Le défaut était déjà visible dans le v5 : entre la pièce la plus légère et la plus dense (331 et 441 kg/m³), cette loi prévoyait un rapport de contrainte de 2.4, contre environ 1.1 mesuré. Il avait été corrigé par un exposant ajusté. Les cellules ouvertes réduisent cet écart sans constante ; elles ne le suppriment pas.

*(Figure 4 du PDF : Les états d'une cellule et la loi σ(x) d'une couche)*

Les trois équations ci-dessous donnent les trois parties de cette loi : la pente élastique, le plateau, la remontée.

**1. Régime élastique**

```latex
E^* = C_E\,E_s(0.6\ \mathrm{s})\;\rho_r^{\,2}
```

La raideur de la couche est celle de la paroi, réduite par le carré de la part de matière. L'exposant 2 est celui des solides à cellules ouvertes. Pour le bois en radial, la littérature en donne d'autres : 3 dans les cours de L. Gibson au MIT et chez Kamke & Kutnar 2010 (éq. 4), ou un mélange de 1 (rayons) et de 3 (fibres) chez Borrega & Gibson 2015 (éq. 9, p. 82).

| Terme | Sens | Origine |
| --- | --- | --- |
| C\_E | constante de forme | 1 pour les solides à cellules ouvertes (Gibson & Ashby 1997, LIT) ; appliqué au bois radial : PROP |
| E\_s(0.6 s) | raideur de paroi vue par la réponse élastique | station 4 |
| ρr | part de paroi dans le volume de la couche | stations 0 et 7 |

**2. Effondrement : le plus faible des deux mécanismes**

```latex
\sigma_{el} = 0.05\,E_s\,\rho_r^{\,2}, \quad \sigma_{pl} = 0.3\,\sigma_{ys}\,\rho_r^{\,3/2}, \quad \sigma_N = 0.05\,E_N\,\rho_r^{\,2}, \quad \sigma_c = \left[\sigma_{el}^{-n} + (\sigma_{pl} + \sigma_N)^{-n}\right]^{-1/n}
```

La cellule cède par le mécanisme qui demande le moins de contrainte : flambement de la paroi si elle est molle, charnières plastiques si elle est vitreuse ; le réseau caoutchoutique ajoute son rappel aux charnières. Quand les deux contraintes sont voisines, la cellule cède un peu avant chacune d'elles, comme un tube comprimé réel.

| Terme | Sens | Origine |
| --- | --- | --- |
| σ\_el | flambement élastique des parois | Gibson & Ashby 1997, coefficient 0.05 (LIT) ; E\_s à 60 s |
| σ\_pl | charnières plastiques aux coins | Gibson & Ashby 1997, coefficient 0.3 (LIT) ; σ\_ys (4) |
| σ\_N | rappel du réseau caoutchoutique | E\_N (4) |
| n | raccord entre les deux mécanismes | 2, forme utilisée pour l'écrasement des tubes (LIT adapté) |

**3. Contact des parois (densification)**

```latex
\sigma_d = \frac{\sigma_c}{D}\,\frac{x}{\varepsilon_D - x}, \qquad \varepsilon_D = 1 - \rho_r\left(1 + \min(M, 0.30)\,\frac{\rho_s}{\rho_w}\right) - a_r\,(M_0 - M)
```

Plus la couche s'approche de son écrasement maximal ε\_D, plus les parois se touchent et résistent. L'eau liée gonfle la paroi et avance ce moment ; le retrait déjà pris par la couche en séchant est retiré, pour ne pas le compter deux fois.

| Terme | Sens | Origine |
| --- | --- | --- |
| x | écrasement de la couche | station 6 |
| D | constante de densification | 2.3 (Gibson & Ashby 1997, LIT) |
| ε\_D | écrasement où tout le vide est fermé | compaction complète (DER) ; M plafonnée au point de saturation des fibres (30 %) |
| ρs, ρw | masse volumique de la paroi et de l'eau | 1500 et 1000 kg/m³ (LIT) |
| a\_r | retrait radial par unité d'humidité | 0.117 (station 6) |

**Ce que les données ont montré (v6.2–6.3).** Le coude mesuré est net : les cellules d'une couche s'effondrent toutes à la contrainte de la cellule moyenne, ce qui est la propagation par bandes de Papka & Kyriakides 1994. Une dispersion des épaisseurs de paroi donnerait un premier palier qu'on ne voit pas. La loi de blocage divergente de Gibson & Ashby (plateau plat puis mur) remonte trop vite : la forme additive ci-dessus reste la meilleure.

## Station 6 — Écraser

**Question : comment l'écrasement imposé par la presse se répartit-il entre les couches ?**

Les couches sont empilées entre les plateaux comme des ressorts en série : elles portent toutes la même contrainte σ, mais chacune s'écrase selon sa propre loi. Une couche chaude et molle s'écrase beaucoup, une couche froide presque pas. La presse elle-même est un ressort très raide en série avec la pièce. Dans chaque couche, la résistance a deux parts : une part dissipée (les charnières qui plient, définitivement) et une part élastique stockée, la **mémoire** σ\_B, qui voudrait faire revenir la cellule.

*(Figure 5 du PDF : Couches en série et les deux parts de la résistance d'une couche)*

| Reçoit | Calcule | Transmet |
| --- | --- | --- |
| Lois des couches : σ\_c, σ\_d, ψ\_c, E\* (5) ; T (1) ; course imposée (0) | σ commune, écrasement x et vitesse de chaque couche, mémoire σ\_B | σ(ε) → 9 ; x → 2, 7 ; σ\_B → 8 |

**1. Équilibre : même contrainte partout, épaisseurs qui s'additionnent**

```latex
\sigma_1 = \sigma_2 = \dots = \sigma, \qquad \Delta e_{imposée} = \sum_k h_k\,\varepsilon_k + \frac{F}{k_{presse}}, \qquad \varepsilon_k = x_k + \frac{\sigma\,(1 - x_k)^3}{E^*_k} + a_r\,(M_0 - M_k)
```

La course de la traverse est la somme de ce que cèdent les couches, plus le peu que cède la presse. Une couche s'amincit pour trois raisons : ses cellules s'écrasent (x), ses parois se déforment élastiquement, et elle se rétracte en séchant.

| Terme | Sens | Origine |
| --- | --- | --- |
| h\_k, x\_k | épaisseur initiale et écrasement de la couche k | stations 0 et 6 |
| (1 − x)³ | la part élastique se compte sur la couche actuelle, plus mince et plus dense | DER, de la loi de module en ρr² (5) |
| a\_r | retrait radial par unité d'humidité perdue | 0.117, déduit du retrait total des peupliers, 3.0 à 3.9 % (Wood Handbook, tab. 4-3, LIT) |
| F | force sur la pièce (σ × section) | — |
| k\_presse | raideur de la presse | 100 kN/mm (HYP) |

**2. Deux parts dans la résistance d'une couche (Boyce, Parks & Argon 1988)**

```latex
\sigma_B = \left(k_n\,\psi_c\,\sigma_c + k_c\,\sigma_d\right) f(x), \qquad \sigma_A = (1 - k_n\psi_c)\,\sigma_c + (1 - k_c)\,\sigma_d
```

La part σ\_B est stockée comme dans un ressort et pourra faire revenir la cellule ; la part σ\_A est le seuil à franchir pour écraser davantage.

| Terme | Sens | Origine |
| --- | --- | --- |
| ψ\_c | part élastique de l'effondrement (1 en flambement pur, σ\_N/(σ\_pl + σ\_N) en charnières) | station 5 |
| k\_c, k\_n | part non collée des contacts et des parois flambées | **0.57 (CAL)**, station 8 |
| f(x) | montée élastique de la mémoire avec l'écrasement | DER |

**3. Vitesse d'écrasement (écoulement d'Eyring dans les deux sens)**

```latex
\dot x = \dot\varepsilon_0\left[\exp\frac{(\sigma - \sigma_B) - \sigma_A}{\sigma_v} - \exp\frac{-(\sigma - \sigma_B) - \sigma_A}{\sigma_v}\right], \qquad \sigma_v = \frac{k_B T}{V^* \cdot 100\ \mathrm{MPa}}\,(\sigma_c + \sigma_d)
```

La couche s'écrase d'autant plus vite que la contrainte dépasse son seuil ; si la mémoire l'emporte, elle revient. La sensibilité à la vitesse σ\_v est la même fraction du seuil pour tous les états du bois, comme le montrent les maintiens mesurés.

| Terme | Sens | Origine |
| --- | --- | --- |
| ε̇\_0 | vitesse de référence | DER |
| k\_B T | énergie thermique | T de la couche (1) |
| V\* | volume d'activation | **0.80 nm³ (CAL)** ; valeur publiée pour le bois 0.83 nm³ (Hung et al. 2019) ; mesurable par sauts de vitesse |

**Mécanosorption.** Le séchage sous charge accélère l'écoulement du bois (LIT). Ces essais ne permettent pas d'en mesurer l'intensité : faire varier cette constante ne change ni les courbes, ni les maintiens, ni les épaisseurs. Le modèle ne compte donc pas cet effet.

## Station 7 — Pas suivant

**Question : comment avance-t-on dans le temps ?**

Le calcul avance par petits pas. À chaque pas, on refait les stations 1 à 6 avec l'état laissé par le pas précédent : une couche écrasée est plus dense, donc conduit mieux la chaleur, laisse moins sortir la vapeur et a un ρr plus grand.

| Reçoit | Calcule | Transmet |
| --- | --- | --- |
| État de chaque couche en fin de pas : T, M, x, mémoire | Nouvelle épaisseur et masse volumique de chaque couche | ρ et ρr → 1, 2, 5 ; état complet → pas suivant |

**La boucle d'un pas**

1. Chaleur et eau ensemble, de façon implicite (stations 1 et 2).
2. Tg, mobilité, paroi et cellules de chaque couche (stations 3 à 5).
3. Contrainte commune σ trouvée par Newton, l'écrasement de chaque couche étant intégré en Euler implicite (station 6).
4. Mise à jour : masse volumique de chaque couche ρ = ρ0/(1 − x), mémoire, fixation (station 8).

**Taille des pas** (réglages numériques, vérifiés par convergence) : 0.002 d'écrasement par pas pendant la charge, au plus 5 s pendant le maintien, 0.1 s pendant l'ouverture, 0.5 s pendant la pose. Le cœur du calcul est compilé (Numba) ; une pièce prend moins d'une seconde pour la charge.

## Station 8 — Maintenir et ouvrir

**Question : que garde la pièce une fois libérée ?**

Un seul mécanisme explique à la fois la relaxation pendant le maintien et le retour à l'ouverture : la mémoire σ\_B stockée pendant l'écrasement. Pendant le maintien, la chaleur et l'eau font céder les liaisons du réseau qui portent cette mémoire, puis elles se reforment dans la forme écrasée : c'est la **fixation**. La mémoire diminue, donc la force que la pièce exerce sur les plateaux diminue (relaxation). À l'ouverture, la mémoire qui reste ramène la pièce vers son épaisseur initiale. Les parois qui se sont touchées se sont en partie collées (liaisons hydrogène) : cette part ne revient jamais.

*(Figure 6 du PDF : Épaisseur et mémoire au fil de l'essai · schéma)*

| Reçoit | Calcule | Transmet |
| --- | --- | --- |
| Mémoire σ\_B (6) ; T (1) ; activité de l'eau a\_w (2) | Fixation de la mémoire, r(t), recouvrance, épaisseur après sortie | r(t) et épaisseurs → 9 |

**1. Fixation : la mémoire s'efface, plus vite avec l'eau et la chaleur**

```latex
\frac{d\sigma_B}{dt} = -\frac{\sigma_B}{\tau_{fix}}, \qquad \frac{1}{\tau_{fix}} = \frac{a_w}{\tau_{vap}(T)} + \frac{1}{120\,\tau_{vap}(T)}, \qquad \tau_{vap}(T) = \tau_{180}\,\exp\left[\frac{E_a}{R}\left(\frac{1}{T} - \frac{1}{453\ \mathrm{K}}\right)\right]
```

Sous vapeur la fixation est rapide ; à sec elle est 120 fois plus lente ; chaque degré l'accélère.

| Terme | Sens | Origine |
| --- | --- | --- |
| τ\_180 | temps de fixation sous vapeur à 180 °C | **15.8 s (CAL)** ; mesurable par relaxation à plusieurs températures |
| 120 | rapport sec / vapeur | LIT |
| E\_a | énergie d'activation de la fixation | 81 kJ/mol (LIT) |
| a\_w | activité de l'eau de la couche | station 2 |

**Ce que « fixation » veut dire ici.** Le temps τ\_180 mesure la vitesse à laquelle la contrainte stockée se relâche pendant que la pièce est tenue écrasée. L'énergie d'activation vient d'ailleurs d'essais de relaxation sur du peuplier (Yan, Cao et al. 2011).

Ce n'est pas la fixation permanente, celle qui résiste à l'eau. Inoue et al. 1993 mesurent cette dernière sur du sugi : la pièce ne reprend plus d'épaisseur après 8 min sous vapeur à 180 °C, 1 min à 200 °C, ou 20 h à sec à 180 °C (p. 227–228). C'est 30 fois plus long que τ\_180. Ils l'attribuent à la plastification du bois, et non à la dégradation des hémicelluloses (p. 225). Le modèle prévoit donc l'épaisseur à sec, pas la reprise d'épaisseur dans l'eau. Il reprend d'eux un seul nombre, l'ordre de grandeur du rapport entre sec et vapeur : 20 h contre 8 à 10 min, soit 120 à 150.

**Un seul temps de fixation.** Répartir les liaisons sur plusieurs temps suivrait un peu mieux les maintiens. Mais la largeur de cette répartition changeait d'un pli de validation à l'autre : ces essais ne la fixent pas. Le modèle garde un seul temps.

**2. Collage des parois**

Quand les parois se touchent (contacts de densification et parois opposées d'une cellule effondrée), une part de leur mémoire se colle définitivement. La part non collée k\_c vaut **0.57 (CAL)** ; elle se mesurerait par des essais de recouvrance libre. Ce collage est une hypothèse du modèle, inspirée de l'auto-collage du bois pressé à chaud (Navi & Sandberg 2012).

**3. Ouverture et sortie**

Le plateau remonte jusqu'à 200 N, reste 60 s, puis la pièce sort à l'air. Dans chaque couche, l'écoulement d'Eyring (station 6) repart dans l'autre sens, poussé par la mémoire restante. Une couche redevenue vitreuse en refroidissant garde sa mémoire gelée ; une couche chaude et humide reprend sa forme.

**Épaisseur donnée en plage.** Le modèle 1D prévoit l'épaisseur moyenne. Une pièce réelle varie jusqu'à 0.5 mm entre son ventre et ses côtés : l'épaisseur prévue est donc donnée comme une plage, prévue ± 0.25 mm.

## Station 9 — Comparer à la mesure

**Question : le modèle prévoit-il des pièces qu'il n'a jamais vues ?**

Sur des pièces jamais vues, le v6.6 prévoit la courbe à 0.070 en log10 σ (environ 17 % d'écart), au niveau de la dispersion entre planches (0.073), avec 5 constantes ajustées au lieu de 18. Il prévoit l'épaisseur finale à 0.29 mm, mieux que le v5 (0.40 mm).

Sur des conditions jamais vues, il fait presque aussi bien : 0.080 en moyenne sur 7 tests, contre 0.092 pour la version 6.5. Le v5 garde l'avantage sur la courbe (0.066), les maintiens et le déroulement de l'ouverture.

**Tests de cohérence.** Avant toute comparaison aux mesures, le modèle doit respecter des règles qui ne demandent aucune donnée. Les 9 tests sont réussis (`outils/coherence_v6.py`) :

- à course bloquée, la contrainte ne remonte jamais ;
- sur un cycle charge–ouverture, la pièce ne rend jamais plus de travail qu'elle n'en a reçu ;
- la paroi entièrement relâchée a le même module que le rappel du réseau ;
- la contrainte de plateau baisse quand l'humidité monte, et ne monte pas avec la température des plateaux (à 2 % près) ;
- elle monte avec la vitesse et avec la masse volumique (deux tests) ;
- après 10 h, la température est celle des plateaux, l'eau est partie et la contrainte est nulle ;
- aucune couche ne devient plus mince que sa matière.

**Calibration.** Les 5 constantes sont ajustées ensemble sur l'essai entier (courbe de charge, maintien, épaisseur après sortie), sur les pièces de la phase A à 20 mm/min, sans aucune constante par groupe. Il le faut, car le volume d'activation V\* règle à la fois le seuil, la vitesse et la relaxation. Chaque bloc de mesures est divisé par une échelle fixée à l'avance : 0.04 en log10 σ, 0.05 sur r, 0.30 mm. La reprise d'épaisseur pendant l'ouverture et le suivi et l'eau perdue ne sont pas ajustées : elles sont seulement comparées.

**Validation croisée.** Les 54 pièces de la phase A viennent de 18 planches (3 répétitions chacune). Trois fois, on calibre sur 36 pièces et on prévoit les 18 autres, dont la planche n'a pas servi. La dernière colonne du tableau prévoit chaque pièce par la moyenne des autres planches de sa condition, sans modèle : c'est un repère de la variabilité du bois.

| Pièces jamais vues | v6.6 | v6.5 | v5 (E14) | Dispersion entre planches |
| --- | --- | --- | --- | --- |
| Courbe de charge (RMS log10 σ) | 0.070 | 0.074 | 0.066 | 0.073 |
| Pente du plateau (critère de forme) | 0.334 | 0.336 | 0.335 | — |
| Contrainte au coude (log10) | 0.133 | 0.138 | 0.103 | — |
| Maintiens 1–600 s (RMS de r) | 0.047 | 0.047 | 0.024 | 0.012 |
| Épaisseur après sortie (RMS, mm) | 0.29 | 0.28 | 0.40 | 0.30 |
| Recouvrance pendant la remontée (RMS, mm) | 1.25 | 1.27 | 0.27 | 0.17 |
| Recouvrance pendant le suivi (RMS, mm) | 1.24 | 1.29 | 0.36 | 0.35 |
| Constantes ajustées | 5 | 6 | 18 | — |

Courbe par condition (RMS log10 σ, v6.6 / v5) : H0 130 °C 0.053 / 0.038 · H1 130 °C 0.079 / 0.062 · H2 130 °C 0.083 / 0.071 · H0 170 °C 0.056 / 0.050 · H1 170 °C 0.056 / 0.085 · H2 170 °C 0.085 / 0.074.

*(Figure 7 du PDF : v6.6 contre mesures, une couleur par planche)*

Chaque couleur est une planche : en tirets la moyenne de ses répétitions mesurées, en trait plein la moyenne des prévisions du v6.6 calibré sans cette planche. Le plateau puis la remontée sont rendus dans les six conditions. Les écarts sont surtout des décalages de niveau d'une planche ; la remontée commence un peu trop tôt pour H2.

*(Figure 8 du PDF : v6.6 contre v5 contre mesures)*

Moyenne des 9 pièces de chaque condition : mesure en noir, v5 en bleu tireté, v6.6 en orange. Le v6.6 fait mieux sur H1 à 170 °C ; le v5 fait mieux sur les cinq autres conditions.

**Eau perdue pendant l'essai.** Les masses avant et après essai contrôlent les stations 1 et 2 : elles ne servent pas à la calibration. En points d'humidité, prévu / mesuré :

| Pièces | sans maintien | 5 min | 10 min |
| --- | --- | --- | --- |
| H0, 130 °C | 1.5 / 3.0 | 5.6 / 5.2 | 6.9 / 5.8 |
| H0, 170 °C | 4.1 / 3.3 | 8.8 / 8.4 | 8.9 / 8.8 |
| H1, 130 °C | 3.2 / 4.1 | 7.2 / 7.7 | 8.4 / 9.1 |
| H1, 170 °C | 6.2 / 5.6 | 11.2 / 11.4 | 11.3 / 11.3 |
| H2, 130 °C | 5.3 / 10.2 | 10.5 / 13.8 | 13.8 / 15.8 |
| H2, 170 °C | 9.1 / 12.7 | 18.7 / 18.7 | 20.1 / 20.0 |

L'écart moyen est de −0.8 point (RMS 2.0), contre −1.2 (2.4) pour la version 6.5 : le gain vient des bords secs (station 2). À 170 °C avec maintien, l'accord vient en partie de la correction de la masse sèche (station 0), qui suppose ces pièces presque sèches à la fin.

**Ce qui manque encore pour H2 à 130 °C.** Ces pièces perdent 10.2 points sans maintien, 5 de plus que prévu. Un bilan de chaleur montre que le séchage dans la presse ne peut pas tout expliquer. Même si toute la chaleur donnée par les plateaux servait à évaporer l'eau, elle n'en ferait partir qu'environ 6 points pendant cet essai. Les 4 points restants ont une autre origine : la masse sèche estimée, ou la chaleur déjà stockée dans la pièce à 95 °C, qui évapore de l'eau à l'air. Les masses à l'étuve trancheront.

**Le cœur reste-t-il humide ?** Les pesées donnent des bornes, sans le modèle. Les pièces d'un même échantillon ne diffèrent que par la durée du maintien :

- **Sans maintien, de l'eau reste.** Les pièces H2 perdent encore au moins 5.6 points (130 °C) et 7.3 points (170 °C) si on les maintient 10 min : cette eau était donc encore dans la pièce à la fin de la charge.
- **Après 5 min à 170 °C, il n'en reste presque plus.** L'humidité moyenne est de 0 à 2 % : le cœur est sec aussi.
- **La répartition reste inconnue.** Pour H2 à 130 °C sans maintien, l'humidité moyenne est de 7.6 % : le cœur est donc entre 7.6 % (pièce uniforme) et 19 % (cœur encore intact). Le modèle prévoit 19 %, le haut de cette plage.

Le cœur humide est donc une prévision du modèle, pas une mesure. Une pesée donne un total ; même la masse à l'étuve ne dira pas où est l'eau. Un thermocouple au cœur, ou une pièce découpée en tranches et pesée tout de suite, le vérifierait.

**Épaisseur en plage.** Pour 67 % des pièces jamais vues, l'épaisseur mesurée tombe dans la plage prévue ± 0.25 mm (74 % avec la version 6.5) ; pour 94 %, l'écart est d'au plus 0.5 mm.

*(Figure 9 du PDF : Eau perdue et épaisseur, prévues contre mesurées, 54 pièces jamais vues)*

Chaque point est une pièce prévue par le modèle calibré sans sa planche. (a) Eau perdue pendant l'essai : les pièces H2 sans maintien ou à 130 °C perdent plus que prévu. (b) Épaisseur après sortie : la bande grise est la plage ± 0.25 mm.

**Hors du domaine de calibration.** Un modèle physique doit prévoir des conditions qu'il n'a pas vues, pas seulement des planches qu'il n'a pas vues. Le tableau suivant calibre sur une partie des conditions et prévoit les autres (courbe en RMS log10 σ, épaisseur en mm) :

| Condition prévue sans l'avoir vue | Pièces | Courbe v6.6 | Courbe v6.5 | Courbe v5 | Épaisseur v6.6 |
| --- | --- | --- | --- | --- | --- |
| Plateaux à 170 °C, depuis 130 °C | 27 | 0.080 | 0.080 | 0.077 | 0.25 |
| Plateaux à 130 °C, depuis 170 °C | 27 | 0.091 | 0.097 | non testé | 0.34 |
| Planches denses, depuis les légères | 27 | 0.072 | 0.087 | non testé | 0.32 |
| Planches légères, depuis les denses | 27 | 0.068 | 0.085 | non testé | 0.25 |
| Pièces froides H0, depuis H1 et H2 | 18 | 0.057 | 0.063 | 0.083 | 0.32 |
| Pièces humides H2, depuis H0 et H1 | 18 | 0.091 | 0.124 | 0.308 | 0.22 |
| Pièces sèches H0 et H1, depuis H2 | 36 | 0.098 | 0.107 | 0.122 | 0.44 |
| **Moyenne des 7 tests** |  | **0.080** | **0.092** | — | **0.31** |

La courbe s'extrapole donc presque aussi bien qu'elle se prévoit sur de nouvelles planches (0.070). L'humidité reste la direction la plus difficile (0.091 et 0.098) : ces essais n'ont que trois niveaux d'humidité, dont deux presque égaux.

**À dire dans le mémoire.** Ces 7 tests ont servi à choisir la forme du modèle, en écartant les variantes qui extrapolaient mal. Ils ne sont donc plus tout à fait aveugles pour la forme ; ils le restent pour les constantes, recalibrées à chaque test sans les conditions prévues.

**Autres vitesses et autres planches.** À 2 et 200 mm/min (7 pièces), la courbe est à 0.136 et l'épaisseur à 0.48 mm, un peu moins bien que la version 6.5 pour la courbe (0.120). Sur les phases B et C (9 pièces), 0.197 et 0.63 mm (0.214 et 0.65 en 6.5), avec des pièces H2 conditionnées en 1 à 2 jours dont l'histoire est mal connue.

**Contre les mesures d'autres laboratoires.** C'est le contrôle le plus sévère : d'autres peupliers, d'autres machines, aucune constante ajustée, et des seuils qui n'ont pas servi à choisir le modèle.

| Essai publié | Mesuré | Prévu par le v6.6 |
| --- | --- | --- |
| Peuplier baumier, radial, 20 °C, à 2, 7, 12 et 17 % d'humidité : seuil (Huang et al. 2020) | 5.9, 5.6, 5.3, 4.5 MPa | 6.0, 5.5, 5.3, 5.1 MPa |
| Même bois, 12 %, à 55, 90 et 125 °C, si le bois sèche pendant la chauffe | 4.8, 4.2, 3.7 MPa | 5.0, 4.2, 3.4 MPa |
| Même essai, si le bois garde son eau | idem | 3.2, 2.8, 1.3 MPa |
| Peuplier hybride, vapeur saturée à 150, 160 et 170 °C : seuil (Kamke & Kutnar 2010, tab. 1, p. 380) | 1.1, 0.57, 0.66 MPa | 1.2, 1.2, 1.2 MPa |
| Même essai : début de la densification | 2.3, 1.6, 1.3 MPa | 2.4, 2.4, 1.9 MPa |
| Tremble, radial, 12 % (Tabarsa & Chui 2001) | 2.6 ± 0.4 MPa | 5.3 MPa, à une densité supposée de 395 kg/m³ |
| Peuplier saturé, pic de tan δ à 0.1 Hz (Placet et al. 2007) | 74 et 78 °C | 86 °C |
| Peuplier saturé, module à 5 °C / module à 90 °C (Placet et al. 2007, tab. 2, p. 34) | 2.9 et 3.7 | 6.3 |

*(Figure 10 du PDF : Seuils en compression mesurés par d'autres laboratoires et prévus par le v6.6)*

Points : seuils publiés ; traits : v6.6 avec les constantes calibrées sur ces essais, sans aucun ajustement. (a) et (b) peuplier baumier (Huang et al. 2020) ; en (b), la zone colorée va du bois qui garde son eau au bois séché à l'air chaud. (c) peuplier hybride sous vapeur saturée (Kamke & Kutnar 2010).

Ce que ce tableau montre :

- **À froid et à sec, le niveau est juste.** Le seuil du peuplier baumier est prévu à 2 % près de 2 à 12 % d'humidité, et 15 % trop haut à 17 %.
- **À chaud, l'accord dépend d'une inconnue.** L'article ne dit pas si le bois a gardé son eau pendant la chauffe : les mesures sont proches du cas séché. Ce n'est pas une preuve.
- **Sous vapeur au-dessus de 150 °C, le modèle est environ deux fois trop résistant.** Il garde un palier caoutchoutique constant, alors que le bois continue de ramollir. C'est sa limite la plus nette.
- **Le tremble n'est pas prévu** (deux fois trop haut), mais l'article ne donne pas sa densité.

## Retirer une brique : ce que chacune apporte

**Question : si on retire une brique du modèle et qu'on garde tout le reste, qu'est-ce qui change ?**

Sur 29 briques, 17 sont indispensables, 8 sont utiles et 4 n'ont pas d'effet mesurable sur ces essais.

Chaque brique est d'abord retirée seule, sans toucher aux constantes : c'est son effet direct. Les constantes ajustées sont ensuite recalibrées sans elle : on voit si le reste du modèle peut la remplacer. Les règles de jugement ont été fixées avant de voir les résultats :

- **indispensable** : même après recalibration, au moins une erreur augmente de 25 % ou plus ;
- **utile** : au moins une erreur augmente de 5 à 25 %, ou le modèle prévoit moins bien des conditions jamais vues ;
- **sans effet mesurable** : rien de tout cela.

Une hausse ne compte que si elle sort du bruit : l'intervalle à 95 % de la différence, calculé en retirant au sort les 18 planches, ne doit pas contenir zéro.

*(Figure 11 du PDF : Erreur sans chaque brique, rapportée au modèle complet)*

Sur la figure, chaque ligne est une brique retirée. Cercle vide : constantes inchangées. Point plein : constantes recalibrées, en orange si l'erreur change d'au moins 5 % hors du bruit. Quand le point plein reste loin de 1, aucune autre brique ne remplace celle qu'on a retirée. La dernière colonne ne porte que sur les 12 briques qui ne sont pas indispensables ; un tiret veut dire « non testée ».

Erreurs sans la brique, après recalibration (54 pièces de la phase A, 20 couches). En gras : hausse d'au moins 5 %, hors du bruit.

| Brique retirée | St. | Courbe (log10 σ) | Maintiens (r) | Épaisseur (mm) | Eau (points) | Conclusion |
| --- | --- | --- | --- | --- | --- | --- |
| Aucune (modèle complet) | — | 0.068 | 0.046 | 0.28 | 2.0 | — |
| Gradient de température | 1 | **0.197** | **0.076** | **0.61** | **3.5** | indispensable |
| Chaleur prise par l'évaporation | 1 | **0.075** | **0.062** | 0.26 | 2.6 | indispensable |
| Préchauffage pendant la pose (35 s) | 1 | 0.068 | 0.044 | 0.30 | 2.1 | utile |
| Séchage pendant l'essai | 2 | **0.091** | **0.058** | 0.32 | **10.9** | indispensable |
| Vapeur chassée par la pression (Darcy) | 2 | **0.087** | **0.059** | 0.32 | **9.3** | indispensable |
| Bords secs, milieu humide | 2 | 0.068 | 0.046 | 0.28 | **2.4** | utile |
| Fermeture des vaisseaux écrasés | 2 | 0.068 | 0.047 | **0.32** | 1.8 | utile |
| Migration de l'eau entre couches | 2 | 0.068 | 0.046 | 0.28 | 2.1 | sans effet |
| Profil d'humidité avant l'essai | 2 | 0.068 | 0.046 | 0.28 | 2.0 | sans effet |
| Diffusion radiale × 1.5 | 2 | 0.068 | 0.046 | 0.28 | 2.0 | sans effet |
| Isotherme prolongée au-delà de 100 °C | 2 | 0.065 | 0.047 | 0.29 | **2.2** | utile |
| L'eau abaisse la Tg | 3 | **0.172** | **0.092** | **0.52** | 1.7 | indispensable |
| Facteur f sur l'effet de l'eau (f = 1) | 3 | **0.166** | 0.043 | **0.39** | 2.0 | indispensable |
| Deux polymères (une seule Tg) | 3 | 0.076 | **0.067** | **0.44** | 2.1 | indispensable |
| Ramollissement de la paroi à la Tg | 4 | **0.168** | **0.082** | **0.51** | 1.8 | indispensable |
| Raideur restante au-dessus de Tg (r) | 4 | **0.116** | **0.109** | **0.53** | **3.7** | indispensable |
| La chaleur abaisse le seuil de la paroi | 4 | 0.073 | **0.066** | **0.41** | **2.2** | indispensable |
| Flambement des parois | 5 | **0.073** | **0.053** | **0.33** | 1.9 | utile |
| Charnières plastiques | 5 | **0.236** | **0.087** | **0.52** | **4.5** | indispensable |
| Contact des parois (densification) | 5 | **0.130** | **0.062** | **0.50** | **5.6** | indispensable |
| Densité propre à chaque pièce | 5 | 0.074 | **0.050** | 0.29 | 2.0 | utile |
| Cellules ouvertes (remplacées par le nid d'abeilles) | 5 | 0.072 | 0.046 | 0.27 | 2.0 | sans effet |
| Retrait du bois qui sèche | 6 | 0.066 | **0.053** | **0.31** | 2.1 | utile |
| Sensibilité à la vitesse (Eyring) | 6 | 0.069 | **0.128** | **0.52** | 2.0 | indispensable |
| Mémoire élastique | 8 | 0.072 | **0.082** | **2.80** | **2.5** | indispensable |
| Fixation de la mémoire | 8 | 0.072 | **0.082** | **1.68** | 2.1 | indispensable |
| La vapeur accélère la fixation | 8 | 0.068 | 0.048 | 0.30 | 2.0 | utile |
| La chaleur accélère la fixation | 8 | 0.067 | 0.049 | **0.57** | **2.3** | indispensable |
| Collage des parois en contact | 8 | **0.104** | **0.078** | **0.46** | **2.8** | indispensable |

**Dans des conditions jamais vues.** Les 12 briques non indispensables ont aussi été retirées dans les 7 tests d'extrapolation de la station 9. C'est là que plusieurs montrent leur utilité :

| Sans cette brique, conditions jamais vues | Courbe (log10 σ) | Maintiens (r) | Épaisseur (mm) |
| --- | --- | --- | --- |
| Aucune (modèle complet) | 0.078 | 0.048 | 0.31 |
| Fermeture des vaisseaux écrasés | **0.101** | 0.049 | **0.36** |
| Flambement des parois | **0.097** | **0.055** | **0.38** |
| Densité propre à chaque pièce | **0.092** | 0.050 | 0.32 |
| Retrait du bois qui sèche | 0.072 | **0.057** | **0.39** |
| La vapeur accélère la fixation | 0.079 | **0.052** | **0.35** |
| Préchauffage pendant la pose (35 s) | 0.074 | 0.048 | **0.35** |
| Les 6 autres, une par une | 0.077 à 0.082 | 0.046 à 0.048 | 0.30 à 0.33 |

**Ce que ça montre :**

- **Les mécanismes centraux sont portés par les mesures.** Chaleur, départ de la vapeur, Tg abaissée par l'eau, charnières, contact des parois et mémoire : aucune recalibration ne les remplace.
- **Deux hypothèses propres au modèle passent le test.** Sans collage des parois, l'épaisseur passe de 0.28 à 0.46 mm et la courbe de 0.068 à 0.104. Avec f = 1, la courbe passe à 0.166.
- **Une brique peut sembler inutile et compter ailleurs.** Sans la fermeture des vaisseaux, la courbe calibrée ne change pas. Mais l'erreur sur les pièces H2, prévues depuis H0 et H1, passe de 0.092 à 0.224.
- **La sensibilité à la vitesse est prouvée par les maintiens, pas par les essais à 2 et 200 mm/min.** Sur ces 7 pièces, l'erreur est de 0.138 avec elle et de 0.140 sans elle.
- **Trois briques de la station 2 ne changent rien, même retirées ensemble :** migration entre couches, profil d'humidité initial, diffusion radiale × 1.5. Elles n'ajoutent aucune constante ajustée ; ces essais ne permettent ni de les prouver ni de les rejeter.
- **La loi des cellules ouvertes ne se voit pas dans la moyenne.** Son apport se limite à l'effet de la densité (station 5).

Sans leur brique, 12 variantes sur 29 perdent aussi au moins un des 9 tests de cohérence.

**Ce que ce test ne dit pas.** Une brique est indispensable dans ce modèle et pour ces essais : une autre loi pourrait jouer le même rôle. Deux briques sont réduites et non retirées, parce que le calcul échoue sans elles : r est ramené à 0.01 et la sensibilité à la vitesse est divisée par 10. Enfin, avec autant de comparaisons, quelques hausses proches de 5 % peuvent être dues au hasard.

Pour le refaire : `python main.py ablation` (environ 1 min), avec `--recalibrer` (environ 1 h) ou `--extrapoler` (plusieurs heures).

## v5 et v6 : lequel est le modèle physique

Le v6 est le modèle physique cohérent : chaque terme y est un mécanisme du bois avec une constante mesurable, alors que le v5 décrit plusieurs étapes par des lois ajustées sur ces essais. Le v5 reste plus précis sur la courbe, les maintiens et l'ouverture, justement parce qu'il a des lois taillées pour eux. Le v6 prévoit mieux l'épaisseur finale et les conditions jamais vues, avec 5 constantes au lieu de 18.

**Les deux modèles partagent la même charpente** : couches en série dans l'épaisseur, conduction de la chaleur, séchage et sortie de la vapeur par les bords, Tg abaissée par l'eau (Kwei), paroi en cellulose + matrice, lois des solides cellulaires de Gibson & Ashby, écoulement d'Eyring. Ils diffèrent sur la manière de décrire chaque étape :

| Étape | v5 (E14) | v6.6 |
| --- | --- | --- |
| Raideur de la paroi | Exponentielle ajustée : Es = Es\_v exp(−s T\* − s\_r …), 3 constantes ; un second jeu pour la réponse élastique | Modules publiés de la lignine et des hémicelluloses dans la paroi, qui relaxent selon la mobilité WLF ; élastique et effondrement diffèrent par le temps d'observation (0.6 s, 60 s) |
| Effondrement des cellules | σ\_c = κ E\* : proportionnel à la raideur, κ ajusté | Le plus faible du flambement et des charnières plastiques (Gibson & Ashby), seuil de paroi par la loi d'Eyring |
| Effet de la densité entre planches | Exposant n\_ρ ajusté, instable (0.27–0.93 selon le pli) | Exposants théoriques des solides à cellules ouvertes (2 et 3/2) ; aucun exposant ajusté |
| Longueur interne | ℓ = 2 mm imposée pour éviter les marches | Aucune : maillage convergé |
| Maintien | Viscosité C ajustée + mécanosorption μ = 14.3 (6 fois la littérature) | Même volume d'activation que le seuil (0.80 nm³, publié 0.83) + relâchement de la mémoire par la chaleur et l'eau |
| Ouverture | Loi propre : e\_après = e0 − u(1 − λ r), part instantanée φ, cinétique τ, β, p, q, poids M\_c : 7 constantes | Même mémoire que le maintien, qui repart à l'ouverture ; 1 constante (part non collée) |
| Eau | Séchage par les bords | Vapeur le long des vaisseaux, bords secs et milieu humide (Crank), migration en travers du fil par une seule loi, profil initial tiré des pesées, contrôle par les masses |
| Tg de la lignine | k et Tg sèche ajustés (Tg sèche en butée, 235 °C) | Tg sèches de la littérature ; un facteur ajusté sur la sensibilité à l'eau |
| Constantes ajustées | 18 | 5 |

**Ce que donnent les deux sur des pièces jamais vues**

| Critère | v5 | v6.6 | Meilleur |
| --- | --- | --- | --- |
| Courbe de charge (RMS log10 σ) | 0.066 | 0.070 | v5, de peu |
| Pente du plateau (forme) | 0.335 | 0.334 | égal |
| Maintiens (RMS r) | 0.024 | 0.047 | v5 |
| Épaisseur après sortie | 0.40 mm | 0.29 mm | v6 |
| Recouvrance pendant la remontée | 0.27 mm | 1.25 mm | v5 |
| Courbe sur des conditions jamais vues, moyenne des 4 tests communs | 0.148 | 0.082 | v6 |
| Constantes ajustées | 18 | 5 | v6 |
| Changement des constantes d'un pli à l'autre | 1–33 % | 1–15 % | v6 |

**Pourquoi le v6 est celui qui explique la densification.**

1. **Chaque terme a un sens physique et une mesure qui le vérifie.** Les 5 constantes du v6 sont des grandeurs du bois qu'on peut mesurer par DMA, sauts de vitesse, relaxation ou recouvrance libre. Celles du v5 sont pour moitié des coefficients de forme (κ, n\_ρ, ℓ, φ, τ, β, p, q, λ) qui n'existent que dans le modèle.
2. **Un seul mécanisme pour plusieurs effets.** Un même volume d'activation règle le seuil de la paroi, l'effet de la vitesse et une part de la relaxation. Une même mémoire explique le maintien et le retour à l'ouverture. Le v5 a une loi pour chacun.
3. **Rien n'est lié au protocole.** La loi d'ouverture du v5 a été ajustée sur ce protocole (remontée à 200 N, suivi de 60 s) ; elle n'a pas de sens pour une autre presse ou un autre cycle. Le v6 calcule n'importe quel cycle avec les mêmes équations.

**Pour d'autres conditions** (autres températures, humidités, vitesses, épaisseurs, cycles), le v6 est le seul des deux qui peut s'appliquer sans recalibration de principe, à condition de mesurer ses constantes. Deux réserves honnêtes :

- Sur les quatre tests d'extrapolation faits avec les deux modèles, le v6.6 fait nettement mieux sur l'humidité (0.091 contre 0.308 pour H2 ; 0.098 contre 0.122 pour H0 et H1) et sur les pièces froides (0.057 contre 0.083). De 130 vers 170 °C, ils se valent (0.080 et 0.077).
- Contre les mesures d'autres laboratoires (station 9), le v6 donne le bon niveau à froid et à sec, mais il est deux fois trop résistant sous vapeur au-dessus de 150 °C. Des essais à l'aveugle sur un autre peuplier, une autre humidité ou un autre cycle restent la prochaine étape, avec la DMA du bois à plusieurs humidités.

En résumé : pour décrire au mieux ces essais-ci, le v5 garde l'avantage sur la courbe et l'ouverture ; pour comprendre la densification et l'appliquer ailleurs, c'est le v6.

**Le critère de choix.** Le modèle retenu n'est pas celui qui reproduit le mieux les essais ayant servi à le calibrer, mais celui dont les lois sont cohérentes entre elles et qui prévoit le mieux des conditions non vues. Avec ce critère, la 6.6 est la meilleure version :

| Critère | v6.3.4 | v6.5 | v6.6 |
| --- | --- | --- | --- |
| Tests de cohérence réussis | 6 sur 9 | 9 sur 9 | 9 sur 9 |
| Constantes ajustées | 9, dont une par balayage | 6 | 5 |
| Plus forte corrélation entre deux constantes | 0.93 | 0.93 | 0.70 |
| Courbe, moyenne des 7 tests d'extrapolation | 0.083 | 0.092 | 0.080 |
| Épaisseur, moyenne des 7 tests (mm) | 0.51 | 0.29 | 0.31 |
| Courbe, nouvelles planches | 0.068 | 0.074 | 0.070 |
| Recouvrance pendant la remontée (mm) | 0.55 | 1.27 | 1.25 |

L'extrapolation est montrée entre 130 et 170 °C, de 9 à 17 % d'humidité et de 330 à 391 kg/m³. En dehors, elle est mitigée (essais d'autres laboratoires, station 9).

**Ce qui justifie le passage de la 6.5 à la 6.6.** Le but n'est pas d'abord un gain de précision, mais une meilleure justification physique :

| Changement | Problème en 6.5 | Ce que ça apporte | Origine |
| --- | --- | --- | --- |
| Raideur de la paroi prise dans la littérature | Un facteur ajusté compensait une autre constante, r | Une constante en moins ; r varie de 1 % entre plis au lieu de 21 % | Bergander & Salmén 2002 (LIT) ; moyenne des deux valeurs d'hémicelluloses : PROP |
| Loi des cellules ouvertes | Deux familles de lois mélangées ; effet de la densité trop fort | Biais de densité divisé par deux | Gibson & Ashby 1997 (LIT) ; appliquée au bois radial : PROP |
| Bords secs, milieu humide | Eau perdue au début sous-estimée | Écart moyen de −1.2 à −0.8 point | Crank 1975 (LIT) ; pas d'effet des bords sur la résistance : PROP |
| Diffusion radiale × 1.5 | Direction des cernes ignorée | Cohérent avec les pièces ; aucun effet mesurable sur ces essais | Suchomelová et al. 2019 (LIT) |

La 6.6 fait un peu moins bien que la 6.5 sur deux points : les autres vitesses (0.136 contre 0.120) et la part des épaisseurs prévues à ± 0.25 mm près (67 % contre 74 %).

## Les constantes ajustées

Cinq constantes viennent des essais ; toutes sont des grandeurs physiques qu'une mesure dédiée pourrait fixer à la place de la calibration. Les autres viennent de la littérature, de la géométrie ou d'un choix signalé, avec leur source et leur raison dans `config/materiau_v6.json`.

| Constante | Valeur | Écart entre plis | Station | Ce qu'elle représente | Repère publié | Mesure qui la remplacerait |
| --- | --- | --- | --- | --- | --- | --- |
| Volume d'activation V\* | 0.80 nm³ | 4 % | 4, 6 | Sensibilité à la contrainte : seuil, vitesse, relaxation | 0.83 nm³ (Hung et al. 2019, bois témoin, fluage) | Essais à sauts de vitesse |
| Rapport caoutchouc/vitreux r | 0.096 | 1 % | 4 | Raideur que la matrice garde au-dessus de Tg | Pas de mesure directe ; module du peuplier saturé divisé par 2.9 à 3.7 entre 5 et 90 °C (Placet et al. 2007) contre 6.3 au modèle | DMA du bois humide |
| Facteur d'eau f | 0.69 | 2 % | 3 | Sensibilité de Tg à l'eau pour ce peuplier / valeur publiée | 0.79 ± 0.03, déduit ici du pic de tan δ de Placet et al. 2007 | DMA du bois à plusieurs humidités |
| Temps τ\_180 | 15.8 s | 15 % | 8 | Relâchement de la contrainte stockée, sous vapeur à 180 °C | Aucun pour cette grandeur | Relaxation à plusieurs températures |
| Part non collée k\_c | 0.57 | 1 % | 8 | Part de la mémoire des parois en contact qui ne se colle pas | Aucun | Recouvrance libre après écrasement |

Les constantes ne changent presque plus d'un pli à l'autre : en version 6.5, r variait de 21 % et le facteur de matrice de 22 %, parce qu'ils se compensaient. Prendre les modules de la paroi dans la littérature a levé cette ambiguïté : la plus forte corrélation entre deux constantes est maintenant de 0.70, contre 0.93. Chaque constante a donc un effet propre sur les mesures.

**Ce qui est physique et ce qui est ajusté.** Le modèle est à base physique, mais il n'est pas sans ajustement : cinq constantes, communes à tous les essais, sont identifiées par calibration. Pour mesurer leur poids, elles ont été remplacées par des valeurs tirées de la littérature, sans rien recalibrer (54 pièces de la phase A, 20 couches) :

| Constantes employées | Courbe (RMS log10 σ) | Épaisseur (RMS, mm) |
| --- | --- | --- |
| Les cinq ajustées | 0.068 | 0.28 |
| V\* publié (0.83 nm³), les autres ajustées | 0.069 | 0.29 |
| V\*, f et r tirés de la littérature ; τ\_180 et k\_c ajustés | 0.233 | 0.43 |
| Aucune ajustée | 0.21 à 0.26 | 2.8 à 7.3 |

Les valeurs f = 0.79 et r = 0.066 sont déduites ici des DMA publiées par Placet et al. (2007 et 2008). La valeur τ\_180 = 200 s est tirée d'Inoue et al. 1993, pour une grandeur voisine. k\_c n'a pas de valeur publiée : il est pris à ses deux bornes, 0 et 1.

- **La courbe est surtout physique.** Sans aucun réglage sur ces essais, la contrainte prévue est environ 1.6 fois trop faible, mais dans le bon ordre de grandeur. Deux constantes, f et r, corrigent ce décalage ; elles sont mesurables par DMA.
- **L'épaisseur dépend davantage de l'ajustement.** Elle repose surtout sur τ\_180 et k\_c, qui n'ont pas de valeur publiée pour ces grandeurs, et le collage des parois est une hypothèse de ce modèle. Les deux mêmes valeurs servent pourtant pour toutes les pièces, de 7.9 à 14.4 mm, et l'écart reste de 0.31 mm sur des conditions jamais vues.
- **La forme des lois a aussi été choisie en regardant ces essais.** C'est un ajustement plus discret, à dire également.

**Le volume d'activation retrouve la valeur publiée.** La calibration part de 0.83 nm³ ; elle a donc été relancée depuis 0.3, 0.5, 2.0 et 3.0 nm³. Elle revient chaque fois à 0.80 nm³ (0.797 à 0.799), à 4 % de la valeur obtenue en fluage sur du bois témoin par Hung et al. 2019. Les quatre autres constantes reviennent aussi aux mêmes valeurs : le résultat ne dépend pas du point de départ. Cet accord appuie le sens physique de V\*, et c'est pourquoi il reste ajusté plutôt que fixé.

Deux réserves. Calibré sur une partie des conditions seulement, V\* va de 0.67 à 1.01 nm³. Et f et r ont le bon ordre de grandeur sans coïncider avec la littérature (0.69 contre 0.79 ; 0.096 contre 0.066).

## Hypothèses propres au modèle

Ces hypothèses ne se trouvent pas toutes faites dans la littérature. Elles ont été proposées par Claude, l'assistant IA utilisé pour construire le modèle, à partir des travaux cités et des essais. Dans un travail de recherche, elles sont à présenter comme des hypothèses de modélisation, avec leur contrôle, et non comme des résultats publiés.

| Hypothèse | Station | Pourquoi | Contrôle fait, ou à faire |
| --- | --- | --- | --- |
| La masse sèche des pièces H1 et H2 a baissé pendant le conditionnement | 0 | Sinon des pièces perdent plus d'eau qu'elles n'en contiennent | À remplacer par la masse à l'étuve |
| L'isotherme se prolonge en ligne droite au-delà de 100 °C | 2 | Pas de mesure sur ce peuplier au-dessus de 100 °C | Comparée au tremble à 160 °C (0.34 % contre 0.39 et 0.74 %) |
| L'humidité du milieu de la pièce règle la mécanique ; la bordure sèche ne change pas la résistance moyenne | 2 | Le modèle n'a qu'une dimension, l'épaisseur | Appliquer le séchage des bords à toute la couche faisait monter l'extrapolation à 0.124 ; pièce découpée en tranches à faire |
| Le cœur garde presque toute son eau pendant la charge | 2 | Résultat du calcul de diffusion, non mesuré | Compatible avec les pesées (station 9) ; thermocouple au cœur à faire |
| Un même facteur f adapte la sensibilité à l'eau de la lignine et des hémicelluloses | 3 | Une seule constante au lieu de deux | Stable à 2 % entre plis ; à mesurer par DMA à plusieurs humidités |
| Chaque polymère relaxe avec un seul temps, celui de sa mobilité | 4 | Forme la plus simple | Transitions étalées, comme en DMA, testées : extrapolation nettement moins bonne (0.112 à 0.118) |
| Le module des hémicelluloses est la moyenne des deux estimations publiées (3.5 et 1.4 GPa) | 4 | Les auteurs ne tranchent pas | Nano-indentation de la paroi |
| La lignine et les hémicelluloses ont le même rapport caoutchouc/vitreux | 4 | Une paroi ne peut avoir qu'un module caoutchoutique | Un rapport propre aux hémicelluloses n'améliore pas l'extrapolation (0.088) |
| Le palier caoutchoutique est constant au-dessus de Tg | 4 | Forme la plus simple | En défaut sous vapeur au-dessus de 150 °C (station 9) ; chêne saturé : 153 → 88 MPa de 100 à 135 °C (Placet et al. 2008, tab. 2) |
| Le seuil de la paroi s'annule à la Tg de la lignine sèche (205 °C) | 4 | Au-delà, plus rien n'est vitreux dans la paroi | Laissé libre (version 6.5), le seuil s'annule entre 185 et 211 °C |
| Seule la part vitreuse de la paroi coule ; la part caoutchoutique rappelle | 4, 5 | Un réseau caoutchoutique se déforme sans couler | Micro-compression de paroi à plusieurs températures |
| Les lois des solides à cellules ouvertes s'appliquent au bois comprimé radialement (exposants 2 et 3/2) | 5 | Les rayons font du bois une structure à trois dimensions ; même famille que Wolcott 1989 | Extrapolation améliorée dans les deux sens de densité ; exposant mesuré encore mal connu (± 0.4) |
| Le rappel du réseau s'ajoute aux charnières plastiques | 5 | Sans lui, une cellule molle n'aurait aucune résistance | C'est lui qui donne le plateau des pièces H2 |
| Flambement et charnières interagissent comme dans un tube comprimé (n = 2) | 5 | Une paroi réelle, imparfaite, cède avant la limite idéale | n = 4 donnait presque la même prévision en version 6.5 |
| La sensibilité à la vitesse est la même fraction du seuil pour tous les états du bois | 6 | Les maintiens mesurés ont la même forme dans tous les groupes | Sauts de vitesse sur plusieurs humidités |
| Seule la part élastique de l'écrasement est mise en mémoire | 6, 8 | Une charnière plastique ne revient pas | Accord avec Dwianto et al. 1999 ; essais charge–décharge à faire |
| Les parois qui se touchent se collent en partie, et ce collage est définitif | 8 | Auto-collage connu du bois pressé à chaud | Recouvrance libre, à sec puis dans l'eau |
| Le relâchement de la mémoire va à la vitesse a\_w/τ\_vap, plus une part sèche 120 fois plus lente | 8 | Forme la plus simple qui passe du sec à la vapeur saturée | Relaxation à plusieurs humidités et températures |

**Simplifications.** Contact parfait entre bois et plateaux ; échange de 20 W/(m² K) avec l'air chaud de l'enceinte ; presse à 100 kN/mm ; plateaux étanches ; aucun séchage entre la pesée et la presse ; retrait proportionnel à l'humidité perdue ; propriétés uniformes dans le plan de la pièce. La chaleur dégagée par l'écrasement et l'élargissement de la pièce sont laissés de côté par choix.

**Mécanismes testés puis écartés.** Ils restent en option dans `config/modele.json`, sauf les échanges par les bords, retirés du code.

| Mécanisme | Ce que l'essai a montré |
| --- | --- |
| Viscoélasticité avec mémoire complète de la paroi (éléments de Maxwell) | Courbe 0.075 → 0.083, autres vitesses 0.132 → 0.150 : l'écoulement d'Eyring décrit déjà cette relaxation, elle serait comptée deux fois |
| Échanges de chaleur et d'eau par les bords latéraux | Eau mieux prévue, mais courbe 0.077 → 0.084 |
| Retour des cellules au rythme de la mobilité WLF | Courbe 0.103, maintiens 0.129 : nettement moins bien |
| Contacts rugueux entre parois densifiées (Greenwood & Williamson) | Gains négligeables pour deux constantes supposées de plus |
| Plusieurs temps de fixation | Largeur de la répartition non fixée par ces essais |
| Mécanosorption | Aucun effet mesurable |
| Vaisseaux et fibres comme deux populations de cellules | Plateau beaucoup trop pentu |

Les chiffres ci-dessus sont obtenus sur les 54 pièces de la phase A après recalibration, sans validation croisée ; ils servent à comparer des variantes entre elles.

Pour la version 6.6, d'autres lois publiées ont été essayées et jugées sur l'extrapolation, moyenne des 7 tests sur la courbe, calculée avec 20 couches :

| Variante | Extrapolation | Décision |
| --- | --- | --- |
| Version 6.5 | 0.087 | point de départ |
| **Version 6.6** | **0.078** | retenue |
| Nid d'abeilles et rayons en parallèle (Borrega & Gibson 2015) | 0.082 | écartée : épaisseur à 0.54 mm, maintiens à 0.074 |
| Rapport caoutchouc/vitreux propre aux hémicelluloses | 0.088 | écartée : aucun gain |
| Paroi vitreuse affaiblie par l'eau (loi de Nissan 1977, établie sur la cellulose et le papier) | 0.106 | écartée |
| Facteur f fixé à la valeur déduite de Placet (0.79) | 0.100 à 0.113 | écartée |
| Transition étalée, comme dans les DMA publiées | 0.112 à 0.118 | écartée |
| Bords de la pièce chauffés par l'air de l'enceinte | 0.114 | écartée |

## Limites connues

Le v6.6 prévoit bien la courbe et l'épaisseur finale, même sur des conditions jamais vues. Ses points faibles sont le déroulement de l'ouverture, l'eau perdue par les pièces H2 et la résistance sous vapeur au-dessus de 150 °C.

- **Déroulement de l'ouverture.** L'épaisseur finale est juste, mais pas le moment où elle se reprend. Sans maintien, les pièces H0 et H1 reviennent trop tard (0.2 à 1.5 mm pendant la remontée, contre 1.8 à 2.9 mm mesurés) et les pièces H2 trop tôt (environ 5.2 mm contre 3.3 mm). Après 5 min de maintien, la reprise immédiate est presque nulle dans le modèle (au plus 0.05 mm) contre 0.3 à 0.5 mm mesurés. Il manque une loi de déchargement du bois densifié ; elle demande des essais de charge–décharge.
- **Eau des pièces H2.** À 130 °C sans maintien, elles perdent 5 points de plus que prévu, dont environ 4 que la chaleur de la presse ne peut pas expliquer. Les masses à l'étuve diront si la masse sèche estimée est en cause.
- **Humidité du cœur.** Prévue, pas mesurée.
- **Palier caoutchoutique constant.** Le bois réel continue de ramollir au-dessus de Tg ; le modèle est environ deux fois trop résistant sous vapeur à 160 et 170 °C (Kamke & Kutnar 2010).
- **Maintiens.** Deux fois moins précis que le v5 (0.047 contre 0.024).
- **Densité.** Les planches denses restent prévues un peu trop raides et les légères un peu trop molles, mais deux fois moins qu'en version 6.5 (biais de +0.02 et −0.02 en log10, contre ± 0.05).
- **Humidité.** Trois niveaux seulement, dont deux presque égaux : c'est la direction où le modèle extrapole le moins bien.
- **Autres vitesses.** Un peu moins bien que la version 6.5 (0.136 contre 0.120, sur 7 pièces).
- **Pas de reprise d'épaisseur dans l'eau.** Le modèle décrit la recouvrance à sec, pas la fixation permanente.
- **Une seule essence, un seul lot.** Toutes les entrées propres à l'arbre sont mesurables ; seuls des essais sur un autre peuplier prouveront que le modèle se transfère.

**Où en est la modélisation.** Pour la courbe et l'épaisseur, le modèle est au niveau de la variabilité du bois (0.070 contre 0.073 ; 0.29 mm contre 0.30 mm) : ces essais ne permettraient plus de prouver une amélioration. L'ouverture et les maintiens restent nettement au-dessus de cette variabilité, mais aucun des mécanismes testés n'apporte de vrai gain. La suite demande des mesures.

**Mesures les plus utiles, dans l'ordre :**

1. **Profil de densité aux rayons X d'une pièce H0 déjà densifiée.** Le modèle prévoit un cœur froid presque pas écrasé : c'est une prédiction forte, vérifiable sans nouvel essai de presse. À faire avant l'étuve, qui peut déformer ou fissurer les pièces.
2. **Masses à l'étuve de toutes les pièces.** Elles corrigent l'humidité de départ et diront d'où vient l'écart d'eau des pièces H2. Une seule recalibration suivra.
3. **DMA du peuplier non densifié, à plusieurs humidités si possible.** Elle vérifie f et r, deux des cinq constantes ajustées.
4. **Avec la presse :** charge–décharge du bois densifié (loi d'ouverture), thermocouple au cœur d'une pièce H2, sauts de vitesse, recouvrance libre, et quelques essais dont la prévision est écrite avant de les faire.

## Glossaire des symboles

| Symbole | Sens | Unité | Station |
| --- | --- | --- | --- |
| ε | déformation nominale de la pièce (écrasement / e0) | — | 6, 9 |
| σ | contrainte nominale (force / section initiale) | MPa | 6 |
| x | écrasement d'une couche | — | 6 |
| ρ0, ρr | masse volumique anhydre ; part de paroi dans le volume (ρ0/ρs) | kg/m³ ; — | 0, 5 |
| M, M0 | humidité (eau / bois sec) ; humidité avant l'essai | kg/kg | 0, 2 |
| a\_w | activité de l'eau (humidité relative d'équilibre) | — | 2 |
| D\_T | diffusion de l'humidité en travers du fil | m²/s | 2 |
| Tg, T\* | température de transition vitreuse ; écart T − Tg | °C | 3 |
| f | facteur sur la sensibilité de Tg à l'eau | — | 3 |
| τ | temps de mobilité des chaînes | s | 3 |
| E\_s, E\_N, E\_v | raideur de la paroi ; rappel du réseau caoutchoutique ; paroi entièrement vitreuse | MPa | 4 |
| r | rapport caoutchouc/vitreux de la matrice | — | 4 |
| σ\_ys, σ\_0 | seuil d'écoulement de la paroi ; seuil sans agitation thermique | MPa | 4 |
| g | part encore vitreuse de la paroi | — | 4 |
| Fo | avancement du séchage par les bords (∫ D dt / l²) | — | 2 |
| E\* | module de la couche (cellules intactes) | MPa | 5 |
| σ\_c | contrainte d'effondrement des cellules | MPa | 5 |
| ε\_D, σ\_d | écrasement de blocage ; contrainte de contact des parois | — ; MPa | 5 |
| a\_r | retrait radial par unité d'humidité perdue | — | 5, 6 |
| σ\_B, σ\_A | mémoire élastique ; seuil dissipatif | MPa | 6 |
| σ\_v, V\* | sensibilité à la vitesse ; volume d'activation | MPa ; nm³ | 4, 6 |
| τ\_fix | temps de relâchement de la mémoire | s | 8 |
| k\_c | part non collée des parois en contact | — | 8 |
| r(t) | force relative pendant le maintien, σ(t)/σ(0) | — | 8, 9 |

## Sources

Chaque loi et chaque mécanisme du modèle, avec son origine et la raison de ce choix. Le statut dit comment le justifier : **LIT**, la loi ou la valeur est publiée telle quelle ; **LIT adapté**, publiée pour un autre matériau et appliquée ici au bois ; **DER**, déduite d'autres grandeurs sans nouvelle hypothèse ; **PROP**, proposition propre à ce modèle ; **HYP**, choix simplificateur ; **CAL**, ajustée sur les essais ; **MES**, mesurée au laboratoire. Les PROP sont détaillées dans « Hypothèses propres au modèle ».

| Équation ou mécanisme | Station | Source | Pourquoi cette source | Statut | Lecture |
| --- | --- | --- | --- | --- | --- |
| Maillage de Tchebychev resserré près des plateaux | 0 | Choix numérique | Couches fines là où la chaleur entre ; convergence vérifiée à 80 couches | DER | — |
| L'effondrement se propage par bandes d'une rangée de cellules | 0, 5 | [Papka & Kyriakides 1994](https://doi.org/10.1016/0022-5096%2894%2990085-x) | Étude de référence de l'écrasement d'un nid d'abeilles dans son plan ; explique le plateau plat | LIT adapté | non lu |
| Masse sèche corrigée de la matière perdue | 0 | Pesées du laboratoire | L'eau perdue ne peut pas dépasser l'eau présente | DER ; provisoire | — |
| Raideur de la presse 100 kN/mm | 0, 6 | Aucune | Valeur à remplacer par celle du laboratoire | HYP | — |
| Conduction de Fourier ; k(ρ, M) et c(T, M) du bois | 1 | Wood Handbook 2010, ch. 4, éq. 4-15, 4-16a, 4-18 | Donne k et c selon la densité, l'humidité et la température : utilisable quand la couche se densifie | LIT | extraits |
| Contact parfait aux plateaux ; h = 20 W/(m² K) à l'air chaud | 1 | Aucune | Choix simplificateur | HYP | — |
| Isotherme de sorption | 2 | [Hailwood & Horrobin 1946](https://doi.org/10.1039/tf946420b084) ; coefficients du bois : Simpson 1973 | Sépare l'eau fixée et l'eau dissoute dans la paroi ; coefficients donnés en fonction de la température | LIT | non lus |
| Prolongement de l'isotherme au-delà de 100 °C | 2 | Simpson & Rosen 1981, p. 157 ; contrôle : Lenth & Kamke 2001, tab. 2 et 3, p. 112–113 | La première prolonge la même isotherme jusqu'à 149 °C ; la seconde mesure du tremble, un peuplier, à 160 °C | LIT adapté ; ligne droite : PROP | lus |
| Chaleur de sorption Q = 1172 exp(−0.14 M) | 2 | [Skaar 1988](https://doi.org/10.1007/978-3-642-73683-4), ch. 4 | Expression simple en fonction de l'humidité | LIT | non lu |
| Diffusion de l'eau liée dans la paroi, D\_p(T, M) | 2 | [Siau 1984](https://doi.org/10.1007/978-3-642-69213-0) | Coefficient propre à la paroi, selon T et M | LIT | non lu |
| Diffusion en travers du fil, paroi et lumen en série | 2 | Forme de [Suchomelová, Trcala & Tippner 2019](https://doi.org/10.15376/biores.14.4.9786-9805), éq. 5 et 8–12, p. 9791–9792, d'après [Siau 1984](https://doi.org/10.1007/978-3-642-69213-0) | Calcule la diffusion depuis la structure du bois, sans constante à ajuster ; les auteurs signalent une vérification par [Čermák & Trcala 2012](https://doi.org/10.1016/j.ijheatmasstransfer.2012.07.070) | LIT | lu |
| Diffusion radiale 1.5 fois plus rapide que la tangentielle | 2 | [Suchomelová et al. 2019](https://doi.org/10.15376/biores.14.4.9786-9805), p. 9792 ; cernes parallèles aux plateaux : laboratoire | Même source que la loi de diffusion | LIT ; orientation : MES | lu |
| Bords secs, milieu humide | 2 | Crank 1975, The Mathematics of Diffusion, éq. 4.17 et 4.18, p. 47–48 | Solution exacte de la diffusion dans une plaque | LIT ; sans effet sur la mécanique : PROP | seconde main |
| Diffusion de la vapeur dans l'air D(T, p) | 2 | Schirmer 1938, repris par [Siau 1984](https://doi.org/10.1007/978-3-642-69213-0) | Formule usuelle des modèles de séchage du bois | LIT | non lu |
| Écoulement de Darcy, perméabilité longitudinale 10⁻¹¹ m² | 2 | Plage publiée pour les peupliers (Efhami et al. 2011 ; Taghiyari et al., à vérifier) | Les vaisseaux du peuplier sont des tubes ouverts ; valeur recoupée par Hagen–Poiseuille et par les pesées | LIT | non lus |
| Débit ∝ ouverture³ quand les cellules se ferment | 2 | Écoulement de Poiseuille dans une fente (loi classique) | Un vaisseau aplati se comporte comme une fente | LIT adapté | — |
| Vaisseaux 31 % du volume ; cellulose, lignine, hémicelluloses | 2, 4 | Balatinecz & Kretschmann 2001, ch. 9 ; recoupement : Huda et al. 2012, tab. 4, p. 3788 (vaisseaux 27.5 %, fibres 54 %, rayons 18 % sur 7 clones) | Le premier donne l'anatomie et la chimie du genre Populus ; le second mesure des clones hybrides | LIT | Huda lu |
| Tg abaissée par l'eau | 3 | [Kwei 1984](https://doi.org/10.1002/pol.1984.130220603) ; dans le bois : [Kelley, Rials & Glasser 1987](https://doi.org/10.1007/bf01160778), paramètres repris de Morsing 2000 (thèse DTU), tab. 3.3, p. 36 | Kelley et al. montrent sur du bois que l'équation de Kwei décrit la Tg des deux polymères selon l'humidité | LIT | résumé |
| Facteur f = 0.69 sur l'effet de l'eau | 3 | Ajusté ; sens attendu : [Jakes et al. 2019](https://doi.org/10.3390/f10121084), p. 30 ; contrôle : [Placet et al. 2007](https://doi.org/10.1515/hf.2007.093), tab. 1, p. 33 | La première explique pourquoi les valeurs de Kelley exagèrent l'effet de l'eau ; la seconde mesure la transition du peuplier saturé, en radial | CAL ; facteur commun : PROP | lus |
| Tg sèches : lignine 205 °C, hémicelluloses 180 °C ; eau −137 °C | 3 | Back & Salmén 1982 et Irvine 1984, valeurs relevées dans [Børcsök & Pásztory 2020](https://doi.org/10.1007/s00107-020-01637-3) et Morsing 2000 ; eau : [Johari, Hallbrucker & Mayer 1987](https://doi.org/10.1038/330552a0) | Valeurs pour les constituants du bois ; Tg de l'eau vitreuse | LIT | seconde main |
| Mobilité WLF au-dessus de Tg (C1 = 17.44, C2 = 51.6 K) | 3 | [Williams, Landel & Ferry 1955](https://doi.org/10.1021/ja01619a008) ; comparaison : [Placet et al. 2007](https://doi.org/10.1515/hf.2007.093), tab. 3 | Loi de référence des polymères amorphes ; Placet trouve C1 = 23–27 et C2 = 98–132 K sur du chêne et du hêtre | LIT ; valeurs universelles : HYP | Placet lu |
| τ(Tg) = 100 s | 3 | [Angell 1995](https://doi.org/10.1126/science.267.5206.1924) | Convention qui définit la transition vitreuse | LIT | non lu |
| Arrhenius sous Tg, 350 kJ/mol | 3 | [Salmén 1984](https://doi.org/10.1007/bf01026988) ; [Placet et al. 2007](https://doi.org/10.1515/hf.2007.093), tab. 3 : 299 à 341 kJ/mol | Ordre de grandeur pour le bois humide ; peu d'effet sur les résultats | LIT | Placet lu |
| Modules vitreux dans la paroi : lignine 2.0 GPa, hémicelluloses 2.45 GPa, cellulose 27.2 GPa, en travers | 4 | [Bergander & Salmén 2002](https://doi.org/10.1023/a:1013115925679), tab. I, p. 152 | Donne les trois polymères dans la même direction que la compression, à 12 % d'humidité ; ces valeurs transverses sont en partie estimées par les auteurs | LIT ; moyenne des deux cas : PROP | lu |
| Cellulose noyée dans la matrice (Halpin–Tsai, ξ = 2) | 4 | [Halpin Affdl & Kardos 1976](https://doi.org/10.1002/pen.760160512) | Revue de référence de la formule ; donne ξ pour des fibres chargées en travers | LIT | non lu |
| Ordre de grandeur de la paroi en travers : 5–9 GPa, 120–130 MPa | 4 | [Aimene & Nairn 2014](https://doi.org/10.1007/s00226-014-0676-6), p. 8 | Même essence, comprimée en travers ; valeurs ajustées par les auteurs | contrôle | lu |
| Chaque polymère relaxe de vitreux à caoutchoutique | 4 | Forme à un seul temps (Debye) | La plus simple | PROP | — |
| Temps d'observation 0.6 s et 60 s | 4 | Vitesse d'essai de référence, 1/60 s⁻¹ | Durée pour atteindre 1 % de déformation, et inverse de la vitesse | DER | — |
| Rapport caoutchouc/vitreux 0.096, le même pour la lignine et les hémicelluloses | 4 | Ajusté ; comparaison : [Placet et al. 2007](https://doi.org/10.1515/hf.2007.093), tab. 2, p. 34 ; [Placet et al. 2008](https://doi.org/10.1007/s10853-008-2546-9), tab. 2 | Ils mesurent la perte de raideur du bois saturé à la transition, puis à plus de 100 °C | CAL ; rapport commun et palier constant : PROP | lus |
| Seuil d'écoulement de la paroi | 4 | [Eyring 1936](https://doi.org/10.1063/1.1749836) | Relie seuil, température et vitesse par une seule constante, déjà utilisée pour l'écoulement | LIT ; σ\_0 et g : PROP | non lu |
| Effondrement : flambement 0.05 Es ρr², charnières 0.3 σ\_ys ρr à la puissance 3/2 | 5 | [Gibson & Ashby 1997](https://doi.org/10.1017/cbo9781139878326) (formules lues dans les cours MIT 3.054 de L. Gibson, L7 et L16) ; bois : Wolcott 1989, ch. 4, et Wolcott, Kasal, Kamke & Dillard 1989 | Lois de référence des solides à cellules ouvertes, avec les deux mécanismes d'effondrement ; Wolcott emploie les mêmes pour le yellow-poplar | LIT ; appliquées au bois radial : PROP | cours et thèse lus en partie |
| Rôle des rayons en compression radiale | 5 | [Borrega & Gibson 2015](https://doi.org/10.1016/j.mechmat.2015.01.014), p. 82 ; [Jakob & Gindl-Altmutter 2023](https://doi.org/10.1007/s10853-022-08074-y) | Montrent, sur le balsa et sur le peuplier, que les rayons renforcent la direction radiale | LIT | lus |
| Module en ρr² en direction radiale | 5 | Même famille de lois ; la littérature du bois donne plutôt un exposant 3 | Cohérence avec les lois d'effondrement ; exposant mesuré sur ces pièces plus proche de 2 que de 3 | PROP | — |
| Interaction flambement–charnières, exposant 2 | 5 | Formule d'écrasement des tubes d'API RP 1111, vue dans des sources secondaires | Même question mécanique : une paroi comprimée qui peut flamber ou plastifier | LIT adapté | seconde main |
| Rappel du réseau caoutchoutique ajouté à l'effondrement | 5 | Aucune | Propre au modèle | PROP | — |
| Contact des parois : σ\_d = (σ\_c/D) x/(ε\_D − x), D = 2.3 | 5 | [Gibson & Ashby 1997](https://doi.org/10.1017/cbo9781139878326) | Loi de densification des mousses, reprise pour le bois | LIT adapté | livre non lu |
| Écrasement maximal ε\_D ; paroi à 1500 kg/m³ | 5 | Kellogg & Wangaard 1969 : 1497 à 1517 kg/m³ pour des feuillus | Mesure la masse volumique de la paroi de plusieurs bois | DER ; LIT | résumé |
| Retrait radial 0.117 | 5, 6 | Wood Handbook 2010, tab. 4-3 : 3.0, 3.5, 3.6 et 3.9 % pour quatre peupliers | Plusieurs peupliers mesurés de la même façon ; l'hybride étudié n'y figure pas | LIT | extraits |
| Résistance en deux parts : dissipée et stockée | 6 | [Boyce, Parks & Argon 1988](https://doi.org/10.1016/0167-6636%2888%2990003-8) | Sépare, dans un polymère vitreux, ce qui coule et ce qui rappelle | LIT adapté | non lu |
| Écoulement thermiquement activé, dans les deux sens | 6 | [Eyring 1936](https://doi.org/10.1063/1.1749836) | Décrit l'écoulement sous contrainte et l'effet de la vitesse avec une constante mesurable | LIT | non lu |
| Volume d'activation 0.80 nm³ | 4, 6 | Ajusté ; comparé au bois témoin de [Hung, Wu & Wu 2019](https://doi.org/10.3390/polym11071215), 0.83 nm³ | Valeur publiée pour du bois non traité, obtenue en fluage | CAL | extraits |
| Sensibilité à la vitesse proportionnelle au seuil | 6 | Forme identique des maintiens mesurés | Observation sur ces essais | PROP | — |
| Une même mémoire pour le maintien et le retour | 6, 8 | Appui : [Dwianto, Morooka, Norimoto & Kitajima 1999](https://doi.org/10.1515/HF.1999.089) | Sur du sugi comprimé sous vapeur, contrainte résiduelle et recouvrance suivent une même courbe | PROP, appuyée | résumé |
| Collage des parois en contact, part non collée 0.57 | 8 | Appui : [Navi & Sandberg 2012](https://doi.org/10.1201/b10143) | Décrit l'auto-collage du bois pressé à chaud | PROP ; CAL | non lu |
| Relâchement de la mémoire, plus rapide avec l'eau et la chaleur | 8 | Rapport 120 : Inoue et al. 1993, p. 227–228 ; sens de variation : Ohshima, Morooka & Norimoto 2002 | La première compare vapeur et chaleur sèche à 180 °C, pour la fixation à l'eau, une grandeur voisine mais différente | PROP ; rapport : LIT adapté | Inoue lu |
| Énergie d'activation 81 kJ/mol | 8 | [Yan, Cao, Gao & Zhou 2011](https://doi.org/10.1007/s00226-010-0322-x) | Essais de relaxation sur du peuplier, 120–180 °C : même essence et même grandeur | LIT, autre condition | résumé |
| Plage d'épaisseur ± 0.25 mm | 8 | Mesures du laboratoire | Écart entre le ventre et les côtés d'une même pièce | MES | — |
| Validation externe | 9 | [Huang et al. 2020](https://doi.org/10.1016/j.jobab.2020.10.005) ; Kamke & Kutnar 2010 ; Tabarsa & Chui 2001 | Compression radiale de peupliers, seuils donnés par température et humidité | comparaison seule | lus |

**Ce que veut dire la colonne « Lecture ».** Les références avec DOI ont été contrôlées dans Crossref le 22/12/2026 : elles existent, et aucune n'est signalée comme rétractée.

- **Lu** : texte intégral consulté par Claude, avec la page et la valeur notées. Placet et al. 2007 a été lu dans son PDF, Placet et al. 2008 aussi (résumé et tableaux). Les autres l'ont été par un outil qui rend compte du texte : rouvre la page avant d'en citer un chiffre.
- **Résumé** ou **extraits** : seule cette partie était accessible.
- **Seconde main** : valeur relevée dans un autre ouvrage, nommé dans le tableau ou plus bas.
- **Non lu** : citation usuelle pour cette loi, à ouvrir avant de la défendre.

**Points à vérifier avant le dépôt.**

- **Gibson & Ashby 1997.** Les formules viennent des cours en ligne de L. Gibson ; relever les numéros d'équation et de page dans le livre.
- **Wolcott 1989.** Exposants lus dans un texte numérisé, ch. 4, p. 85–88 : à confirmer.
- **Énergie d'activation (81 kJ/mol).** Yan et al. l'ont mesurée sur du peuplier imprégné de glycérine et sur du bois anhydre, pas sous vapeur.
- **Volume d'activation de Hung et al. 2019.** L'article porte sur des composites bois–SiO₂ et bois–TiO₂ ; 0.83 nm³ est la valeur du bois témoin.
- **Huang et al. 2020.** L'humidité pendant la chauffe n'est pas décrite ; l'épaisseur des éprouvettes (4 mm) est supposée dans notre calcul.
- **Kamke & Kutnar 2010.** L'humidité sous vapeur (16 %) est supposée dans notre calcul ; les auteurs la donnent seulement après l'essai (tab. 4, p. 384).
- **Placet et al. 2007 et 2008.** Pages du manuscrit déposé sur arXiv, pas de la revue.
- **Lenth & Kamke 2001.** Deux lignes de leur tableau 3 (tremble mature et pin mature) sont identiques : peut-être une erreur de l'article.
- **Retrait du Wood Handbook.** Les valeurs ont été lues dans des reproductions du tableau 4-3, pas dans l'ouvrage.
- **API RP 1111.** La norme n'a pas été consultée ; sa formule vient de sources secondaires.

## Références

- Aimene Y. E., Nairn J. A. (2014). Simulation of transverse wood compression using a large-deformation, hyperelastic–plastic material model. Wood Sci. Technol. 49, 21–39. [doi](https://doi.org/10.1007/s00226-014-0676-6)
- Angell C. A. (1995). Formation of glasses from liquids and biopolymers. Science 267, 1924–1935. [doi](https://doi.org/10.1126/science.267.5206.1924)
- Back E. L., Salmén N. L. (1982). Tappi 65(7), 107–110. Sans DOI, à vérifier.
- Balatinecz J. J., Kretschmann D. E. (2001). Dans Poplar Culture in North America, ch. 9. Sans DOI, à vérifier.
- Bergander A., Salmén L. (2002). Cell wall properties and their effects on the mechanical properties of fibers. J. Mater. Sci. 37, 151–156. [doi](https://doi.org/10.1023/a:1013115925679)
- Börcsök Z., Pásztory Z. (2020). The role of lignin in wood working processes using elevated temperatures: an abbreviated literature survey. Eur. J. Wood Wood Prod. 79, 511–526. [doi](https://doi.org/10.1007/s00107-020-01637-3)
- Borrega M., Gibson L. J. (2015). Mechanics of balsa (Ochroma pyramidale) wood. Mech. Mater. 84, 75–90. [doi](https://doi.org/10.1016/j.mechmat.2015.01.014)
- Boyce M. C., Parks D. M., Argon A. S. (1988). Large inelastic deformation of glassy polymers, part I. Mech. Mater. 7, 15–33. [doi](https://doi.org/10.1016/0167-6636%2888%2990003-8)
- Čermák P., Trcala M. (2012). Influence of uncertainty in diffusion coefficients on moisture field during wood drying. Int. J. Heat Mass Transfer 55, 7709–7717. [doi](https://doi.org/10.1016/j.ijheatmasstransfer.2012.07.070)
- Crank J. (1975). The Mathematics of Diffusion, 2e éd. Oxford University Press. Éq. 4.17 et 4.18, p. 47–48, relevées dans des ouvrages qui le citent.
- Cousins W. J. (1976). Elastic modulus of lignin as related to moisture content. Wood Sci. Technol. 10, 9–17. [doi](https://doi.org/10.1007/bf00376380)
- Cousins W. J. (1978). Young's modulus of hemicellulose as related to moisture content. Wood Sci. Technol. 12, 161–167. [doi](https://doi.org/10.1007/bf00372862)
- Dwianto W., Morooka T., Norimoto M., Kitajima T. (1999). Stress relaxation of sugi wood in radial compression under high temperature steam. Holzforschung 53, 541–546. [doi](https://doi.org/10.1515/HF.1999.089)
- Eyring H. (1936). Viscosity, plasticity, and diffusion as examples of absolute reaction rates. J. Chem. Phys. 4, 283–291. [doi](https://doi.org/10.1063/1.1749836)
- Forest Products Laboratory (2010). Wood Handbook. FPL-GTR-190, ch. 4.
- Gibson L. J., Ashby M. F. (1997). Cellular Solids, 2e éd. Cambridge University Press. [doi](https://doi.org/10.1017/cbo9781139878326)
- Hailwood A. J., Horrobin S. (1946). Absorption of water by polymers. Trans. Faraday Soc. 42, B084. [doi](https://doi.org/10.1039/tf946420b084)
- Halpin Affdl J. C., Kardos J. L. (1976). The Halpin–Tsai equations: a review. Polym. Eng. Sci. 16, 344–352. [doi](https://doi.org/10.1002/pen.760160512)
- Huang C., Chui Y., Gong M., Chana F. (2020). Mechanical behaviour of wood compressed in radial direction: Part II. Influence of temperature and moisture content. J. Bioresour. Bioprod. 5(4), 266–275. [doi](https://doi.org/10.1016/j.jobab.2020.10.005) (un [erratum commun à plusieurs articles](https://doi.org/10.1016/j.jobab.2023.01.002) a été publié en 2023 ; contenu non lu)
- Huda A. A., Koubaa A., Cloutier A., Hernández R. E., Périnet P. (2012). Anatomical properties of selected hybrid poplar clones grown in southern Quebec. BioResources 7(3), 3779–3799. [Article](https://bioresources.cnr.ncsu.edu/?p=1435)
- Hung K.-C., Wu T.-L., Wu J.-H. (2019). Long-term creep behavior prediction of sol-gel derived SiO₂- and TiO₂-wood composites. Polymers 11, 1215. [doi](https://doi.org/10.3390/polym11071215)
- Inoue M. et al. (1993). Steam or heat fixation of compressed wood. Wood Fiber Sci. 25, 224. Sans DOI, à vérifier.
- Irvine G. M. (1984). Tappi J. 67(5), 118–121. Sans DOI, à vérifier.
- Jakes J. E., Hunt C. G., Zelinka S. L., Ciesielski P. N., Plaza N. Z. (2019). Effects of moisture on diffusion in unmodified wood cell walls: a phenomenological polymer science approach. Forests 10, 1084. [doi](https://doi.org/10.3390/f10121084)
- Jakob M., Gindl-Altmutter W. (2023). The effect of partial delignification on the stress–strain relationship in transverse compression. J. Mater. Sci. 58, 1071–1085. [doi](https://doi.org/10.1007/s10853-022-08074-y)
- Johari G. P., Hallbrucker A., Mayer E. (1987). The glass–liquid transition of hyperquenched water. Nature 330, 552–553. [doi](https://doi.org/10.1038/330552a0)
- Kamke F. A., Kutnar A. (2010). Transverse compression behavior of wood in saturated steam at 150–170 °C. Wood Fiber Sci. 42(3), 377–387. [Article](https://wfs.swst.org/index.php/wfs/article/view/966)
- Kelley S. S., Rials T. G., Glasser W. G. (1987). Relaxation behaviour of the amorphous components of wood. J. Mater. Sci. 22, 617–624. [doi](https://doi.org/10.1007/bf01160778)
- Kellogg R. M., Wangaard F. F. (1969). Wood Fiber 1, 180–204. Sans DOI, à vérifier.
- Kwei T. K. (1984). The effect of hydrogen bonding on the glass transition temperatures of polymer mixtures. J. Polym. Sci. Polym. Lett. Ed. 22, 307–313. [doi](https://doi.org/10.1002/pol.1984.130220603)
- Lenth C. A., Kamke F. A. (2001). Wood Fiber Sci. 33(1), 104–118. Sans DOI.
- Lenth C. A. (1999). Wood material behavior in severe environments. Thèse, Virginia Tech. [Notice](https://vtechworks.lib.vt.edu/items/f0bcac27-6ebc-411d-a8d6-ea04019d451b). Lue en partie (p. 17).
- Morsing N. (2000). Thèse, Danmarks Tekniske Universitet (DTU), tab. 3.3, p. 36.
- Navi P., Sandberg D. (2012). Thermo-Hydro-Mechanical Wood Processing. [doi](https://doi.org/10.1201/b10143)
- Nissan A. H. (1977). Water effects on Young's modulus of H-bonded solids. Trans. 6th Fund. Res. Symp., Oxford, 609–629. [doi](https://doi.org/10.15376/frc.1977.1.609) (variante écartée)
- Ohshima, Morooka, Norimoto (2002). Kyoto ; référence à compléter.
- Papka S. D., Kyriakides S. (1994). In-plane compressive response and crushing of honeycomb. J. Mech. Phys. Solids 42, 1499–1532. [doi](https://doi.org/10.1016/0022-5096%2894%2990085-x)
- Placet V., Passard J., Perré P. (2007). Viscoelastic properties of green wood across the grain, 0–95 °C. Holzforschung 61, 548–557. [doi](https://doi.org/10.1515/hf.2007.093)
- Placet V., Passard J., Perré P. (2008). Viscoelastic properties of wood across the grain measured under water-saturated conditions up to 135 °C: evidence of thermal degradation. J. Mater. Sci. 43, 3210–3217. [doi](https://doi.org/10.1007/s10853-008-2546-9)
- Salmén L. (1984). Viscoelastic properties of in situ lignin under water-saturated conditions. J. Mater. Sci. 19, 3090–3096. [doi](https://doi.org/10.1007/bf01026988)
- Siau J. F. (1984). Transport Processes in Wood. Springer. [doi](https://doi.org/10.1007/978-3-642-69213-0)
- Simpson W. T. (1973). Predicting equilibrium moisture content of wood by mathematical models. Wood Fiber 5, 41. Sans DOI, à vérifier.
- Simpson W. T., Rosen H. N. (1981). Wood Fiber 13, 150. Sans DOI, à vérifier.
- Skaar C. (1988). Wood–Water Relations. Springer. [doi](https://doi.org/10.1007/978-3-642-73683-4)
- Suchomelová P., Trcala M., Tippner J. (2019). Numerical simulations of coupled moisture and heat transfer in wood during kiln drying. BioResources 14, 9786–9805. [doi](https://doi.org/10.15376/biores.14.4.9786-9805)
- Tabarsa T., Chui Y. H. (2001). Characterizing microscopic behavior of wood under transverse compression. Part II. Effect of species and loading direction. Wood Fiber Sci. 33(2), 223–232. [Article](https://wfs.swst.org/index.php/wfs/article/view/1294)
- Williams M. L., Landel R. F., Ferry J. D. (1955). The temperature dependence of relaxation mechanisms in amorphous polymers. J. Am. Chem. Soc. 77, 3701–3707. [doi](https://doi.org/10.1021/ja01619a008)
- Wolcott M. P. (1989). Modeling viscoelastic cellular materials for the pressing of wood composites. Thèse, Virginia Tech, ch. 3 et 4. [hdl:10919/54813](https://hdl.handle.net/10919/54813). Lue en partie.
- Wolcott M. P., Kasal B., Kamke F. A., Dillard D. A. (1989). Modeling wood as a polymeric foam: an application to wood-based composite manufacture. ASME, Applied Mechanics Division, AMD 99, 53–60. [Notice](https://pure.psu.edu/en/publications/modeling-wood-as-a-polymeric-foam-an-application-to-wood-based-co/). Résumé lu.
- Yan L., Cao J., Gao W., Zhou X. (2011). Interaction between glycerin and wood at various temperatures from stress relaxation approach. Wood Sci. Technol. 45, 215–222. [doi](https://doi.org/10.1007/s00226-010-0322-x)

**Citées de seconde main, à retrouver avant de les reprendre.** Efhami et al. 2011 et Taghiyari et al. (perméabilité du peuplier) ; Schirmer 1938 (via Siau) ; Sakurada et al. 1962 et Mark 1967 (module de la cellulose) ; API RP 1111 (écrasement des tubes).

**Pour un mécanisme écarté.** Greenwood J. A., Williamson J. B. P. (1966). Contact of nominally flat surfaces. Proc. R. Soc. London A 295, 300–319. [doi](https://doi.org/10.1098/rspa.1966.0242)

Toutes les valeurs, avec source et raison : `config/materiau_v6.json`. Chemin parcouru et décisions : `JOURNAL_V6.md`.
