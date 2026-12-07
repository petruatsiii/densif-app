# s_rE — transition du module élastique de la paroi (E14)

## Sens physique
Texte repris de `reference_python/documentation/MODELE_PHYSIQUE.md, § 4b (E14)` :

> Es_el = Es_v · exp(−s_E (T* − T*_ref) − s_rE · w · ln(1 + e^(T*/w)))      (module élastique, cellules intactes)

> | s_rE (transition de l'élastique) | 0.068 /°C (plis 0.064–0.073) | 🟢 ; à mesurer : DMA transverse d'une lamelle humide 60–150 °C |

**Source** : `reference_python/documentation/MODELE_PHYSIQUE.md, § 4b (E14)`.

## Effet d'une variation
Mesuré par le moteur C++ sur la pièce choisie (bouton « Effet de ±10 % » de la page) ; aucun texte de la littérature n'est repris ici.

*Valeur actuelle : celle de `materiau_peuplier.json` (calibration E14). Les valeurs citées ci-dessus sont celles de la version indiquée dans le texte cité.*
