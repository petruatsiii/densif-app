# n_ρ — exposant de densité entre pièces

## Sens physique
Texte repris de `reference_python/documentation/MODELE_PHYSIQUE.md, § 4 (loi retenue E3b, E4c)` :

> E* = 1.50 Es ρr_ref³ (ρr/ρr_ref)^n_ρ ; σ_c = κ E*. **n_ρ = 0.63** (E4c) : entre planches, la densité change peu
> la contrainte (mesuré dans les groupes : 0.24 à 1.1). Gibson–Ashby (n_ρ = 3, parois homothétiques) donnait un
> facteur 2.4 entre la pièce la plus légère et la plus dense (331 et 441 kg/m³), alors que les mesures montrent ≈ 1.1 :
> la densité d'un peuplier varie par la proportion de vaisseaux, de fibres et de bois de tension.

**Source** : `reference_python/documentation/MODELE_PHYSIQUE.md, § 4 (loi retenue E3b, E4c)`.

## Effet d'une variation
Mesuré par le moteur C++ sur la pièce choisie (bouton « Effet de ±10 % » de la page) ; aucun texte de la littérature n'est repris ici.

*Valeur actuelle : celle de `materiau_peuplier.json` (calibration E14). Les valeurs citées ci-dessus sont celles de la version indiquée dans le texte cité.*
