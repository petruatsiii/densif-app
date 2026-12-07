"""Suivi du calcul (J4) : panneau temps réel (temps par bloc, pas, itérations de Newton), pas à pas (pas suivant,
sous-calcul suivant), inspecteur (ce que chaque bloc reçoit et renvoie, couche par couche). Le calcul tourne dans
un QThread ; l'interface ne fait que lire Simulation.etat() et Simulation.chronos() du moteur C++."""
from .calcul import Controleur  # noqa: F401
from .page import PageSuivi  # noqa: F401
