"""Conditions aux limites thermiques d'une face de la pièce.

Chaque condition fournit un milieu extérieur à T_ext et une conductance surfacique
U (W/(m² K)) entre ce milieu et la FACE de la pièce. Le solveur y ajoute la
demi-couche de bord (résistance h/(2k)) :
    q_entrant = (T_ext - T_couche_bord) / (1/U + h/(2k))
  Contact(T_plateau, R_contact) : plateau chaud ; R_contact = 0 -> contact parfait
                                  (⚪ [HYP], config « resistance_contact_m2K_W »).
  Convection(T_air, h)          : air de l'enceinte ; h effectif = convection naturelle
                                  + rayonnement linéarisé (⚪/🟣, config « h_air_W_m2K »).
  Adiabatique()                 : aucun flux (plan de symétrie, face isolée).
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Contact:
    T_ext_C: float
    resistance_m2K_W: float = 0.0
    nom: str = "contact"

    @property
    def U_W_m2K(self) -> float:
        return math.inf if self.resistance_m2K_W <= 0 else 1.0 / self.resistance_m2K_W


@dataclass(frozen=True)
class Convection:
    T_ext_C: float
    h_W_m2K: float
    nom: str = "convection"

    @property
    def U_W_m2K(self) -> float:
        return self.h_W_m2K


@dataclass(frozen=True)
class Adiabatique:
    T_ext_C: float = 0.0
    nom: str = "adiabatique"

    @property
    def U_W_m2K(self) -> float:
        return 0.0


def conductance_bord(cl, h_m: float, k_W_mK: float) -> float:
    """Conductance (W/(m² K)) entre le milieu extérieur et le centre de la couche de bord."""
    U = cl.U_W_m2K
    if U == 0.0:
        return 0.0
    return 1.0 / (h_m / (2.0 * k_W_mK) + (0.0 if math.isinf(U) else 1.0 / U))
