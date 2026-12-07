# C — paramètre de l'écoulement d'Eyring (viscosité)

## Sens physique
Texte repris de `reference_python/documentation/MODELE_PHYSIQUE.md, § 5 (E4)` :

> ε̇_p = ε̇_ref exp((σ/σ_y(ε_p) − 1)/C) 🔵 écoulement d'Eyring ; σ_y(ε_p) = squelette d'E3b ; ε̇_ref = 1/60 s⁻¹
> (vitesse nominale de la phase A, convention).

> Pendant un maintien : relaxation ≈ logarithmique (perte ≈ 2.3 C par décade de temps), accélérée par le
> ramollissement des couches qui chauffent (H0), sans paramètre de plus.

**Source** : `reference_python/documentation/MODELE_PHYSIQUE.md, § 5 (E4)`.

## Effet d'une variation
Mesuré par le moteur C++ sur la pièce choisie (bouton « Effet de ±10 % » de la page) ; aucun texte de la littérature n'est repris ici.

*Valeur actuelle : celle de `materiau_peuplier.json` (calibration E14). Les valeurs citées ci-dessus sont celles de la version indiquée dans le texte cité.*
