"""Conduction 1D transitoire sur TOUTE l'épaisseur, en couches matérielles.

🟣 [DER] Volumes finis, Euler implicite (stable quel que soit le pas). Couches
numérotées du bas (0, plateau inférieur fixe) vers le haut (plateau mobile).
Chaque couche garde sa masse anhydre ; son épaisseur h_i diminue quand elle se
densifie. Donc :
  - capacité thermique par unité de surface C_i = m0_i (1 + M_i/100) c(T_i, M_i), J/(m² K)
    (constante en compression : même masse à chauffer) ;
  - conductivité k_i = k(ρ0_local = m0_i / h_i, M_i) : une couche densifiée conduit mieux
    (🔵 Wood Handbook 2010 éq. 4-15 : k croît avec la densité) ;
  - conductance entre couches 1 / (h_i/(2 k_i) + h_{i+1}/(2 k_{i+1})).
Chaque face a sa propre condition aux limites : PAS d'hypothèse de symétrie (le cas
symétrique est un cas particulier, vérifié par test.py).

⚪ [HYP] E1 : humidité constante dans chaque couche, pas de chaleur latente ni de
transport de vapeur ; propriétés évaluées au début du pas (semi-implicite).
Bilan discret exact : Σ C_i (T_i^fin - T_i^début) = dt (q_bas + q_haut), flux en fin de pas.

Unités : épaisseurs en mm à l'interface (cohérent avec le reste du projet), SI à l'intérieur.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.linalg import solve_banded

from .conditions_limites import conductance_bord


@dataclass(frozen=True)
class ProprietesConstantes:
    """Propriétés fixes (tests) : k (W/(m K)) et capacité volumique ρc rapportée au volume
    INITIAL (J/(m³ K)), donc conservée en compression comme la masse."""
    k_W_mK: float
    rho_c_J_m3K: float


@dataclass
class Plaque:
    """État thermique de la pièce (une colonne 1D de couches matérielles)."""
    h0_mm: np.ndarray        # épaisseurs initiales des couches
    h_mm: np.ndarray         # épaisseurs actuelles
    rho0: float              # masse volumique anhydre initiale (kg/m³)
    M: np.ndarray            # humidité de chaque couche (%)
    T_C: np.ndarray          # température de chaque couche (°C)

    @classmethod
    def uniforme(cls, e0_mm: float, rho0: float, M_pct: float, T0_C: float, n: int) -> "Plaque":
        h0 = np.full(n, e0_mm / n)
        return cls(h0_mm=h0, h_mm=h0.copy(), rho0=float(rho0), M=np.full(n, float(M_pct)),
                   T_C=np.full(n, float(T0_C)))

    @property
    def epaisseur_mm(self) -> float:
        return float(self.h_mm.sum())

    @property
    def z_mm(self) -> np.ndarray:
        """Position actuelle du centre de chaque couche, depuis le plateau inférieur."""
        return np.cumsum(self.h_mm) - 0.5 * self.h_mm

    @property
    def m0_kg_m2(self) -> np.ndarray:
        return self.rho0 * self.h0_mm * 1e-3

    def capacite_J_m2K(self, mat: dict | None, props: ProprietesConstantes | None) -> np.ndarray:
        if props is not None:
            return props.rho_c_J_m3K * self.h0_mm * 1e-3
        from ..materiau import proprietes_thermiques as pt
        return self.m0_kg_m2 * (1.0 + self.M / 100.0) * pt.chaleur_massique(self.T_C, self.M, mat)

    def conductivite_W_mK(self, mat: dict | None, props: ProprietesConstantes | None) -> np.ndarray:
        if props is not None:
            return np.full(len(self.T_C), props.k_W_mK)
        from ..materiau import proprietes_thermiques as pt
        rho_local = self.rho0 * self.h0_mm / self.h_mm
        k = np.asarray(pt.conductivite(rho_local, self.M, mat), dtype=float)
        D_vt = mat.get("hydrique", {}).get("diffusivite_vapeur_transverse_m2_s", {}).get("valeur", 0.0)
        if D_vt > 0:   # E4b : transport de chaleur par la vapeur (caloduc), coupé quand les lumens se ferment
            from ..hydrique.sechage import conductivite_vapeur, facteur_porosite
            eD = 1.0 - mat["solide_cellulaire"]["alpha_densification"]["valeur"] * self.rho0 / mat["rho_paroi"]["valeur"]
            k = k + conductivite_vapeur(self.T_C, self.M, facteur_porosite(1.0 - self.h_mm / self.h0_mm, eD), D_vt)
        return k

    def energie_J_m2(self, mat: dict | None, props: ProprietesConstantes | None) -> float:
        """Σ C_i T_i (référence 0 °C), avec la capacité actuelle."""
        return float(np.sum(self.capacite_J_m2K(mat, props) * self.T_C))


def comprimer_uniforme(p: Plaque, epaisseur_mm: float) -> None:
    """⚪ [HYP] (E1 seulement) toutes les couches se déforment de la même façon.
    En E3, la mécanique donnera la déformation de chaque couche."""
    p.h_mm = p.h0_mm * (epaisseur_mm / p.h0_mm.sum())


def pas_implicite(p: Plaque, bas, haut, dt_s: float, mat: dict | None,
                  props: ProprietesConstantes | None = None) -> tuple[float, float]:
    """Avance la plaque de dt. Renvoie les flux entrants (W/m²) par le bas et par le haut."""
    n = len(p.T_C)
    h = p.h_mm * 1e-3
    k = p.conductivite_W_mK(mat, props)
    C = p.capacite_J_m2K(mat, props)
    G = 1.0 / (h[:-1] / (2 * k[:-1]) + h[1:] / (2 * k[1:]))
    Ub, Uh = conductance_bord(bas, h[0], k[0]), conductance_bord(haut, h[-1], k[-1])
    diag = C / dt_s
    diag[:-1] += G
    diag[1:] += G
    diag[0] += Ub
    diag[-1] += Uh
    rhs = C / dt_s * p.T_C
    rhs[0] += Ub * bas.T_ext_C
    rhs[-1] += Uh * haut.T_ext_C
    ab = np.zeros((3, n))
    ab[0, 1:] = -G
    ab[1] = diag
    ab[2, :-1] = -G
    p.T_C = solve_banded((1, 1), ab, rhs)
    return float(Ub * (bas.T_ext_C - p.T_C[0])), float(Uh * (haut.T_ext_C - p.T_C[-1]))


def T_a_la_fraction(p: Plaque, f: float) -> float:
    """🟠 Température de la couche qui borne la fraction f (en masse, donc en épaisseur
    initiale) des couches LES PLUS CHAUDES. Sert à estimer la couche qui s'effondre
    quand une fraction f de la pièce s'est déjà effondrée (les couches chaudes, plus
    molles, cèdent d'abord : couches en série, même contrainte)."""
    f = min(max(f, 0.0), 1.0)
    ordre = np.argsort(p.T_C)[::-1]
    w = p.h0_mm[ordre] / p.h0_mm.sum()
    milieux = np.cumsum(w) - 0.5 * w          # fraction cumulée au centre de chaque couche triée
    return float(np.interp(f, milieux, p.T_C[ordre]))
