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
def diffusivite_eau_liee(T_C, M):
    """Eau liée en travers de la paroi (m²/s) : 7·10⁻⁶ exp(−(38 500 − 290 M%)/(R T)) (Siau 1984)."""
    Mp = 100.0 * M
    if Mp > 30.0:
        Mp = 30.0
    return 7e-6 * math.exp(-(38500.0 - 290.0 * Mp) / (R_GAZ * (T_C + 273.15)))


@jit
def diffusivite_transverse(M, T_C, va, rho_s, p, tab, T_iso_max):
    """Diffusion de l'humidité en travers du bois (m²/s, gradient de M) : la paroi (eau liée) et le lumen (vapeur en
    équilibre avec la paroi) sont traversés EN SÉRIE, cellule carrée de porosité va, côté du lumen √va. Modèle de
    Siau (1984, 1995), forme de Suchomelová, Trcala & Tippner 2019 (BioResources 14:9786, éq. 5, p. 9791) :

        D_T = 1/(1 − va) · D_p D_l / (D_p + (1 − √va) D_l)

    D_p : eau liée ; D_l : vapeur du lumen rapportée à la concentration de la paroi, D_air (∂ρ_v/∂M)/ρ_paroi, avec
    le facteur d'écoulement de Stefan. AUCUNE constante ajustée (remplace le facteur 10 choisi par balayage)."""
    if va < 0.01:
        va = 0.01
    m1 = M - 0.004
    if m1 < 0.0:
        m1 = 0.0
    m2 = M + 0.004
    pente = (rho_vapeur(m2, T_C, tab, T_iso_max) - rho_vapeur(m1, T_C, tab, T_iso_max)) / (m2 - m1)
    if pente < 1e-6:
        pente = 1e-6
    sec = 1.0 - rho_vapeur(M, T_C, tab, T_iso_max) / rho_vapeur_patm(T_C)
    if sec < 0.02:
        sec = 0.02
    Dl = diffusivite_vapeur_air(T_C, p) / sec * pente * (1.0 + M * rho_s / 1000.0) / rho_s
    Dp = diffusivite_eau_liee(T_C, M)
    a = math.sqrt(va)
    return Dp * Dl / (Dp + (1.0 - a) * Dl) / (1.0 - va)


@jit
def reste_plaque(Fo):
    """Part de l'eau encore dans une plaque séchée par ses deux faces, Fo = D t/l² (Crank 1975, The Mathematics of
    Diffusion) : solution exacte, forme des temps courts 1 − 4 √(Fo/π) puis série."""
    if Fo < 0.05:
        return 1.0 - 4.0 * math.sqrt(Fo / math.pi)
    s = 0.0
    for n in range(4):
        k = (2 * n + 1) ** 2
        s += math.exp(-k * math.pi ** 2 * Fo) / k
    return 8.0 / math.pi ** 2 * s


@jit
def coeur_plaque(Fo):
    """Humidité au milieu de la même plaque, rapportée à l'initiale (Crank 1975, solution en série) : reste à 1 tant que
    le séchage des bords n'a pas atteint le milieu, puis décroît comme exp(−π² Fo)."""
    if Fo < 0.03:
        return 1.0
    s = 0.0
    for n in range(6):
        k = 2 * n + 1
        s += (1.0 if n % 2 == 0 else -1.0) / k * math.exp(-k * k * math.pi ** 2 * Fo)
    c = 4.0 / math.pi * s
    return c if c < 1.0 else 1.0


@jit
def taux_coeur(Fo, dFo):
    """Vitesse moyenne de séchage du MILIEU de la pièce par les bords sur le pas, −ln(C(Fo + dFo)/C(Fo))/dFo : nulle aux
    temps courts, π² (premier mode) aux temps longs."""
    if Fo > 0.6 or dFo < 1e-14:
        return math.pi ** 2 if Fo > 0.6 else 0.0
    return -math.log(coeur_plaque(Fo + dFo) / coeur_plaque(Fo)) / dFo


@jit
def part_bord(Fo):
    """Humidité moyenne de la plaque / humidité de son milieu : 1 au départ, 2/π aux temps longs (bords plus secs)."""
    return reste_plaque(Fo) / coeur_plaque(Fo)


@jit
def diffusivite_vapeur_air(T_C, p):
    return p[P_Dva0] * ((T_C + 273.15) / 273.15) ** 1.75
