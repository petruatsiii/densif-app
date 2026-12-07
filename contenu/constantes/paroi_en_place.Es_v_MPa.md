# Es_v — module de la paroi vitreuse en place (à T* = T*_ref)

## Sens physique
Texte repris de `reference_python/documentation/MODELE_PHYSIQUE.md, § 4 (loi retenue E3b) et § 4b (E14)` :

> **Es(T, M) = Es_v · exp(s (T* − T*_ref) − s_r · w · ln(1 + e^(T*/w)))**, T* = T − Tg_lignine en place(M) (Kwei) :
> pente vitreuse s sous Tg, pente s − s_r au-dessus (zone de transition, 🔵 forme WLF / DMA), raccord lisse w = 5 °C ⚪.

> | Es_v | 9.3 GPa (E13b : 14.6) | 🟢 ; proche du module de paroi impliqué par la pente mesurée (E2 : 9.4 GPa) |

(§ 4b, tableau des constantes E14.)

**Source** : `reference_python/documentation/MODELE_PHYSIQUE.md, § 4 (loi retenue E3b) et § 4b (E14)`.

## Effet d'une variation
Mesuré par le moteur C++ sur la pièce choisie (bouton « Effet de ±10 % » de la page) ; aucun texte de la littérature n'est repris ici.

*Valeur actuelle : celle de `materiau_peuplier.json` (calibration E14). Les valeurs citées ci-dessus sont celles de la version indiquée dans le texte cité.*
