# ℓ — épaisseur minimale d'une bande d'effondrement (seuil non local)

## Sens physique
Texte repris de `reference_python/documentation/MODELE_PHYSIQUE.md, § 4 (seuil d'effondrement non local, E4g)` :

> **seuil d'effondrement non local (E4g) 🟠** : le seuil σ_c d'une couche est la moyenne des seuils locaux sur une
> épaisseur ℓ = 2 mm (noyau gaussien, tronqué aux faces). Une couche plus mince que ℓ ne peut pas s'effondrer seule.
> *Pourquoi* : avec un seuil local, la couche de surface chauffée par le plateau cède seule, la courbe fait des
> marches et le coude dépend du nombre de couches du calcul (H0 170 °C : contrainte au coude 2.55 → 0.96 MPa de 20 à
> 240 couches ; le plateau ne bouge pas). Avec ℓ, il converge (2.0 MPa, mesuré 1.9) et les marches disparaissent.
> ℓ joue le rôle de la longueur interne des modèles de plasticité à gradient. ℓ = 1 mm laisse de petites marches ;
> calibré librement, ℓ monte vers 4 mm en corrigeant surtout le NIVEAU de H1 : fixé à 2 mm.

**Source** : `reference_python/documentation/MODELE_PHYSIQUE.md, § 4 (seuil d'effondrement non local, E4g)`.

## Effet d'une variation
Mesuré par le moteur C++ sur la pièce choisie (bouton « Effet de ±10 % » de la page) ; aucun texte de la littérature n'est repris ici.

*Valeur actuelle : celle de `materiau_peuplier.json` (calibration E14). Les valeurs citées ci-dessus sont celles de la version indiquée dans le texte cité.*
