"""Eau liée, vapeur et sorption.

- Équilibre local entre l'eau liée de la paroi et la vapeur des lumens : isotherme de Hailwood–Horrobin (Simpson
  1973), au-delà de 100 °C la courbe à 100 °C en humidité relative (HYP, comme le v5). L'inverse (activité de l'eau
  a_w(M, T)) est tabulée une fois puis interpolée (rapide dans le noyau).
- Pression de vapeur saturante : Antoine (eau). Vapeur : gaz parfait.
- Chaleur pour sortir 1 kg d'eau liée : vaporisation (2501 − 2.42 T kJ/kg) + chaleur différentielle de sorption
  (Skaar 1988 : 1172 exp(−0.14 M%) kJ/kg).
- Diffusion de la vapeur dans l'air : D = 2.20·10⁻⁵ (T/273.15)^1.75 m²/s (Schirmer 1938).
"""
from __future__ import annotations

import math

import numpy as np

from ._jit import jit
from .parametres import P_Qs0, P_Qs_dec, P_Dva0

P_ATM = 101325.0
M_EAU = 0.018015
R_GAZ = 8.314


@jit
def p_sat_Pa(T_C):
    if T_C < 99.0:
        return 133.322 * 10.0 ** (8.07131 - 1730.63 / (233.426 + T_C))
    return 133.322 * 10.0 ** (8.14019 - 1810.94 / (244.485 + T_C))


def _M_simpson(h, T_C):
    """Hailwood–Horrobin, coefficients de Simpson (1973), établis jusqu'à 100 °C (T en °F)."""
    T = 1.8 * np.minimum(np.asarray(T_C, float), 100.0) + 32.0
    W = 330.0 + 0.452 * T + 0.00415 * T * T
    K = 0.791 + 4.63e-4 * T - 8.44e-7 * T * T
    K1 = 6.34 + 7.75e-4 * T - 9.35e-5 * T * T
    K2 = 1.09 + 2.84e-2 * T - 9.04e-5 * T * T
    Kh = K * np.asarray(h, float)
    return 18.0 / W * (Kh / (1.0 - Kh) + (K1 * Kh + 2.0 * K1 * K2 * Kh * Kh) / (1.0 + K1 * Kh + K1 * K2 * Kh * Kh))


EXTRAPOLATION_CHAUDE = False   # option modele.json « isotherme_prolongee » (journal A11/CV2 : rejetée)


def M_isotherme(h, T_C):
    """Humidité d'équilibre (kg/kg). Au-delà de 100 °C : prolongement LINÉAIRE de la baisse observée entre 80 et
    100 °C à humidité relative fixée (démarche de Simpson & Rosen 1981, Wood Fiber 13:150–158 🔎), plancher à 20 %
    de la valeur à 100 °C. Sans prolongement (option) : la courbe à 100 °C (v6.0)."""
    T = np.asarray(T_C, float)
    M100 = _M_simpson(h, 100.0)
    if not EXTRAPOLATION_CHAUDE:
        return _M_simpson(h, T)
    pente = (M100 - _M_simpson(h, 80.0)) / 20.0
    chaud = np.maximum(M100 + (T - 100.0) * pente, 0.2 * M100)
    return np.where(T > 100.0, chaud, _M_simpson(h, T))


# table a_w(M, T) : M de 0 à 0.40 kg/kg, T de 0 à 200 °C
TAB_M = np.linspace(0.0, 0.40, 401)
TAB_T = np.linspace(0.0, 200.0, 101)


_TABLES = {}


def table_selon(prolongee: bool) -> np.ndarray:
    global EXTRAPOLATION_CHAUDE
    if prolongee not in _TABLES:
        ancien = EXTRAPOLATION_CHAUDE
        EXTRAPOLATION_CHAUDE = prolongee
        _TABLES[prolongee] = table_activite()
        EXTRAPOLATION_CHAUDE = ancien
    return _TABLES[prolongee]


def table_activite() -> np.ndarray:
    h = np.linspace(0.0, 0.9999, 4001)
    tab = np.empty((len(TAB_T), len(TAB_M)))
    for j, T in enumerate(TAB_T):
        Mh = M_isotherme(h, T)
        tab[j] = np.interp(TAB_M, Mh, h, right=1.0)
    return tab


TABLE_AW = table_activite()


@jit
def activite(M, T_C, tab, T_iso_max):
    """a_w(M, T) par interpolation bilinéaire de la table (T plafonnée à T_iso_max)."""
    T = T_C
    if T > T_iso_max:
        T = T_iso_max
    if T < 0.0:
        T = 0.0
    x = M / 0.001
    if x < 0.0:
        x = 0.0
    if x > 399.999:
        return 1.0
    y = T / 2.0
    if y > 99.999:
        y = 99.999
    i = int(x)
    j = int(y)
    fx = x - i
    fy = y - j
    a = tab[j, i] * (1 - fx) + tab[j, i + 1] * fx
    b = tab[j + 1, i] * (1 - fx) + tab[j + 1, i + 1] * fx
    return a * (1 - fy) + b * fy


@jit
def rho_vapeur(M, T_C, tab, T_iso_max):
    """Masse volumique de la vapeur des lumens en équilibre avec l'eau liée (kg/m³)."""
    return activite(M, T_C, tab, T_iso_max) * p_sat_Pa(T_C) * M_EAU / (R_GAZ * (T_C + 273.15))


@jit
def rho_vapeur_patm(T_C):
    """Vapeur pure à la pression atmosphérique (kg/m³) : au-delà, elle s'échappe par écoulement (Darcy)."""
    return P_ATM * M_EAU / (R_GAZ * (T_C + 273.15))


@jit
def chaleur_desorption_J_kg(T_C, M, p):
    return (2501.0 - 2.42 * T_C) * 1e3 + p[P_Qs0] * 1e3 * math.exp(-p[P_Qs_dec] * 100.0 * M)


@jit
def diffusivite_vapeur_air(T_C, p):
    return p[P_Dva0] * ((T_C + 273.15) / 273.15) ** 1.75
