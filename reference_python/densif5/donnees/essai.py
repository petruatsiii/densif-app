"""Structures de données : un essai (pièce + conditions + mesures) et sa courbe de presse."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


@dataclass
class Courbe:
    """Courbe de presse d'une pièce, origine au contact plateau-pièce.

    t : temps (s) ; d : course mesurée depuis le contact (mm, compression > 0) ;
    F : force tarée (N, compression > 0) ; d_bois : course corrigée de la
    déformation de la machine (mm). Indices des phases :
      i_fin_charge : fin de la compression (course maximale atteinte) ;
      i_ouverture  : fin du maintien, début de la remontée du plateau ;
      i_suivi      : la force est retombée (< 200 N), la presse suit le bois ;
    """
    fichier: str
    t: np.ndarray
    d: np.ndarray
    F: np.ndarray
    d_bois: np.ndarray | None = None
    i_fin_charge: int = 0
    i_ouverture: int = 0
    i_suivi: int = 0
    suivi_valide: bool = False
    raideur_machine_kN_mm: float | None = None

    @property
    def duree_maintien_s(self) -> float:
        return float(self.t[self.i_ouverture] - self.t[self.i_fin_charge])


@dataclass
class Essai:
    """Une pièce densifiée. Conditions (entrées du modèle) et mesures (validation)."""
    code: str
    echantillon: str
    phase: str
    replicat: float | None
    H: str                      # niveau d'humidité du plan (H0, H1, H2)
    T_niv: str
    v_niv: str
    t_niv: str
    # --- conditions initiales (entrées du modèle) ---
    T_plateaux_C: float          # corrigée (T1 = 130 °C)
    T_initiale_C: float          # température de la pièce au début de l'essai
    v_mm_min: float
    t_maintien_min: float
    e0_mm: float
    L0_mm: float
    W0_mm: float
    m_avant_g: float | None
    m0_g: float | None           # masse anhydre
    M0_pct: float | None         # humidité initiale (base anhydre)
    rho0: float | None           # masse volumique anhydre (m0 / V0), kg/m3
    # --- traçabilité ---
    T_excel_C: float | None = None
    M0_source: str = "Excel"
    M0_incertitude_pct: float | None = None
    # --- mesures après essai (validation secondaire) ---
    F_max_excel_kN: float | None = None
    e_apres_mm: float | None = None      # pied à coulisse, 10 s après la sortie
    W_apres_mm: float | None = None
    L_apres_mm: float | None = None
    m_apres_g: float | None = None
    # --- état ---
    exclu: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    courbe: Courbe | None = None
    taux_compression: float | None = None   # course max / e0 (défaut du protocole : 0.60)
    historique_M: list | None = None        # E7 : pesées datées [(iso, M %)] avant l'essai (profil d'humidité)
    m0_etuve: bool = False                  # E10 : masse anhydre mesurée à l'étuve après essai (donnees/masses_anhydres_etuve.csv)

    @property
    def aire0_mm2(self) -> float:
        return self.L0_mm * self.W0_mm

    @property
    def utilisable(self) -> bool:
        return not self.exclu and self.courbe is not None

    def etiquette(self, avec_code: bool = True, courte: bool = False) -> str:
        """Désignation par les conditions initiales, code entre parenthèses.
        Ex. « H2 18.4 % · 130 °C · 20 mm/min · maintien 5 min (D8a.2) »."""
        M = f"{self.M0_pct:.1f} %" if self.M0_pct is not None else "? %"
        v = f"{self.v_mm_min:g} mm/min"
        tm = f"maintien {self.t_maintien_min:g} min" if not courte else f"{self.t_maintien_min:g} min"
        if courte:
            txt = f"{self.H} {M} · {self.T_plateaux_C:.0f} °C · {v} · {tm}"
        else:
            txt = (f"{self.H} {M} · {self.T_plateaux_C:.0f} °C (pièce à {self.T_initiale_C:.0f} °C) · "
                   f"{v} · {tm}")
        return f"{txt} ({self.code})" if avec_code else txt
