"""Moteur C++ du modèle de densification du peuplier.

Le calcul est dans l'extension compilée ``densif_core._noyau`` (pybind11), réexportée ici telle quelle :
``import densif_core`` donne accès à toutes ses fonctions et classes. Le sous-module ``densif_core.validation``
orchestre la validation croisée par réplicat (plis, assemblage des résultats, statistiques sur les mesures) ;
toutes les simulations y passent par le C++.
"""
from ._noyau import *  # noqa: F401,F403
from ._noyau import __doc__ as _doc_noyau  # noqa: F401
