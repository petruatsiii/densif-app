"""Protocole d'un essai : suite de phases avec leurs conditions aux limites thermiques
et la course imposée par la presse.

Phases (temps t = 0 au début de la COMPRESSION, la mise en place est en temps négatif) :
  mise_en_place : pièce posée sur le plateau inférieur chaud, face haute à l'air de
                  l'enceinte, aucune compression (durée config, 30-40 s, 🟤 utilisateur) ;
  charge        : les deux plateaux touchent, course à vitesse constante jusqu'au taux visé ;
  maintien      : course bloquée pendant la durée prévue ;
  ouverture     : (E5) remontée du plateau supérieur.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..donnees.essai import Essai
from ..thermique import conditions_limites as cl


@dataclass
class Phase:
    nom: str
    t_debut_s: float
    duree_s: float
    bas: object
    haut: object
    course_debut_mm: float
    course_fin_mm: float

    @property
    def t_fin_s(self) -> float:
        return self.t_debut_s + self.duree_s

    def course(self, t_s: float) -> float:
        if self.duree_s <= 0:
            return self.course_fin_mm
        f = min(max((t_s - self.t_debut_s) / self.duree_s, 0.0), 1.0)
        return self.course_debut_mm + f * (self.course_fin_mm - self.course_debut_mm)


def phases(e: Essai, projet: dict, taux: float | None = None, avec_maintien: bool = True,
           mat: dict | None = None) -> list[Phase]:
    """Phases d'un essai d'après ses CONDITIONS INITIALES (consignes du plan).
    E4e : résistance thermique de contact plateau-bois lue dans materiau (contact.resistance_m2K_W) si présente."""
    pr = projet["protocole"]
    Tp = e.T_plateaux_C
    R_c = pr.get("resistance_contact_m2K_W", 0.0)
    if mat is not None and "contact" in mat:
        R_c = mat["contact"]["resistance_m2K_W"]["valeur"]
    contact = cl.Contact(Tp, R_c)
    # pendant la mise en place, la pièce repose sous son seul poids : contact plateau-bois imparfait
    h_pose = pr.get("h_contact_pose_W_m2K")
    contact_pose = cl.Convection(Tp, h_pose) if h_pose else contact
    if mat is not None and "contact" in mat and "resistance_pose_m2K_W" in mat["contact"]:
        # E4e : pendant la mise en place, la pièce est simplement posée (sans pression) : contact plus résistant
        contact_pose = cl.Contact(Tp, mat["contact"]["resistance_pose_m2K_W"]["valeur"])
    air = cl.Convection(Tp, pr.get("h_air_W_m2K", 20.0))
    taux = taux if taux is not None else (getattr(e, "taux_compression", None) or 0.60)
    course_max = taux * e.e0_mm
    t_mp = pr.get("mise_en_place_s", 0.0)
    t_ch = course_max / (e.v_mm_min / 60.0)
    out = []
    if t_mp > 0:
        out.append(Phase("mise_en_place", -t_mp, t_mp, contact_pose, air, 0.0, 0.0))
    out.append(Phase("charge", 0.0, t_ch, contact, contact, 0.0, course_max))
    if avec_maintien and e.t_maintien_min > 0:
        out.append(Phase("maintien", t_ch, 60.0 * e.t_maintien_min, contact, contact, course_max, course_max))
    return out
