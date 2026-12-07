# s — pente vitreuse de la paroi en place (effondrement)

## Sens physique
Texte repris de `reference_python/documentation/MODELE_PHYSIQUE.md, § 4 (loi retenue E3b, E4f)` :

> **E4f : la pente vitreuse s de la paroi EN PLACE est calibrée (s = −0.0056 /°C)** : la valeur reprise de la lignine
> isolée (−0.0129, plastification par l'eau convertie en température par Kwei) rendait les couches chaudes 2.4 fois
> trop molles par 100 °C. Conséquences corrigées d'un coup : coude trop bas, plateau qui monte, remontée finale trop
> douce, effet de vitesse de H0 surestimé.

> | **s (pente vitreuse en place)** | **−0.0082 /°C ± 4 %** (E6 ; E4g −0.0081, E4f −0.0056) | 🟢 E4f (`ramollissement_vitreux_par_C`) ; 🟣 lignine isolée −0.0129 (Cousins 1976, Kwei) rejetée ; à mesurer par DMA transverse d'une lamelle sèche 20–120 °C |

**Source** : `reference_python/documentation/MODELE_PHYSIQUE.md, § 4 (loi retenue E3b, E4f)`.

## Effet d'une variation
Mesuré par le moteur C++ sur la pièce choisie (bouton « Effet de ±10 % » de la page) ; aucun texte de la littérature n'est repris ici.

*Valeur actuelle : celle de `materiau_peuplier.json` (calibration E14). Les valeurs citées ci-dessus sont celles de la version indiquée dans le texte cité.*
