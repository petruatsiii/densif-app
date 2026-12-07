# κ — rapport contrainte d'effondrement / module du solide cellulaire

## Sens physique
Texte repris de `reference_python/documentation/MODELE_PHYSIQUE.md, § 4 (loi retenue E3b) et § 4b (E14)` :

> E* = 1.50 Es ρr_ref³ (ρr/ρr_ref)^n_ρ ; σ_c = κ E*.

> | κ | 0.031 (E13b : 0.018) | 🟢 ; κ·Es_v (niveau de l'effondrement) inchangé |

(§ 4b, tableau des constantes E14.)

**Source** : `reference_python/documentation/MODELE_PHYSIQUE.md, § 4 (loi retenue E3b) et § 4b (E14)`.

## Effet d'une variation
Mesuré par le moteur C++ sur la pièce choisie (bouton « Effet de ±10 % » de la page) ; aucun texte de la littérature n'est repris ici.

*Valeur actuelle : celle de `materiau_peuplier.json` (calibration E14). Les valeurs citées ci-dessus sont celles de la version indiquée dans le texte cité.*
