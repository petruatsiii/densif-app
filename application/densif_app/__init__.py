"""Application de modélisation de la densification du peuplier (interface PySide6).

Règle : aucun calcul physique dans l'interface. Les calculs passent par le moteur C++ (module densif_core) ;
le moteur Python de référence (densif5) ne sert qu'à la comparaison (non-régression, gain de vitesse).
"""
VERSION = "0.5.0"
