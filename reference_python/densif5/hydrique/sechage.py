"""Séchage des couches chaudes, limité par la chaleur disponible (E3b, aucun paramètre ajusté).

Physique :
  - 🔵 Isotherme de Hailwood-Horrobin à deux hydrates, coefficients de Simpson (1973), Wood Fiber 5:41-49,
    repris par le Wood Handbook 2010 (éq. 4-5) ; ajustée jusqu'à ~100 °C : évaluée à min(T, 100 °C) (⚪).
  - ⚪ La vapeur s'échappe à la pression atmosphérique : au-dessus de 100 °C, l'humidité relative dans les
    pores vaut h = p_atm / p_sat(T) (0.37 à 130 °C, 0.13 à 170 °C) ; la couche tend vers M_eq(h).
    Recoupement des humidités d'équilibre à haute température : Lenth & Kamke (2001), Wood Fiber Sci. 33(1) 🔎.
  - 🟣 Le séchage consomme la chaleur latente L(T) : une couche ne peut évaporer que l'eau correspondant à
    sa chaleur sensible au-dessus de 100 °C, puis sa température redescend vers 100 °C. Le séchage est donc
    piloté par l'apport de chaleur des plateaux (front de séchage).
  - 🟣 Cinétique (E3b) : la vapeur doit s'échapper par les côtés (plateaux étanches). Diffusion 2D dans le plan
    W × L de la pièce, bords à la pression ambiante : temps du premier mode
        τ_v = 1 / (π² D_v (1/W² + 1/L²)),
    D_v = diffusivité effective de la vapeur, propriété INTRINSÈQUE du bois (config : hydrique.diffusivite_vapeur_m2_s).
    Une pièce plus grande sèche donc plus lentement, sans aucune constante propre à une taille de pièce.
    ΔM = (M − M_eq)(1 − exp(−dt/τ_v)), toujours dans la limite de la chaleur disponible.
  - ⚪ Pas de recondensation au cœur, pas de surpression de vapeur, pas de transport d'humidité liquide.
Conséquence mécanique : une couche qui sèche voit sa Tg remonter (Kwei), donc elle ramollit moins.
"""
from __future__ import annotations

import numpy as np

P_ATM_KPA = 101.325
T_EBULLITION_C = 100.0


def p_sat_kPa(T_C):
    """Pression de vapeur saturante (Antoine, eau)."""
    T = np.asarray(T_C, float)
    bas = 0.133322 * 10.0 ** (8.07131 - 1730.63 / (233.426 + T))
    haut = 0.133322 * 10.0 ** (8.14019 - 1810.94 / (244.485 + T))
    return np.where(T < 99.0, bas, haut)


def M_isotherme(h, T_C):
    """Humidité d'équilibre (%) à l'humidité relative h et à T (°C, plafonnée à 100 °C)."""
    T = 1.8 * np.minimum(np.asarray(T_C, float), 100.0) + 32.0
    W = 330.0 + 0.452 * T + 0.00415 * T * T
    K = 0.791 + 4.63e-4 * T - 8.44e-7 * T * T
    K1 = 6.34 + 7.75e-4 * T - 9.35e-5 * T * T
    K2 = 1.09 + 2.84e-2 * T - 9.04e-5 * T * T
    Kh = K * np.asarray(h, float)
    return 1800.0 / W * (Kh / (1.0 - Kh) + (K1 * Kh + 2.0 * K1 * K2 * Kh * Kh) / (1.0 + K1 * Kh + K1 * K2 * Kh * Kh))


def M_equilibre_vapeur_atm(T_C):
    """Humidité vers laquelle tend une couche à T > 100 °C (vapeur à p_atm) ; +inf en dessous."""
    T = np.asarray(T_C, float)
    h = np.clip(P_ATM_KPA / p_sat_kPa(np.maximum(T, T_EBULLITION_C + 1e-6)), 0.0, 0.999)
    return np.where(T > T_EBULLITION_C, M_isotherme(h, T), np.inf)


def temps_echappement_s(W_mm: float, L_mm: float, D_v_m2_s: float) -> float:
    """τ_v (s) d'une pièce de largeur W et de longueur L (mm), plateaux étanches."""
    W, L = W_mm * 1e-3, L_mm * 1e-3
    return 1.0 / (np.pi ** 2 * D_v_m2_s * (1.0 / W ** 2 + 1.0 / L ** 2))


def chaleur_latente_J_kg(T_C):
    return (2501.0 - 2.42 * np.asarray(T_C, float)) * 1000.0


def facteur_porosite(eps: np.ndarray, eps_D: float, exposant: float = 2.0) -> np.ndarray:
    """Fraction de la diffusivité de vapeur qui reste dans une couche comprimée (E4).
    Les lumens se ferment à ε_D (parois en contact) : chemin de vapeur ∝ porosité ouverte restante
    (ε_D − ε)/ε_D, exposant 2 🔵 (percolation / loi d'Archie, conductivité en 3D, t ≈ 2 ; Stauffer & Aharony 1994).
    🟠 application à la vapeur dans le bois comprimé. Aucun paramètre ajusté."""
    f = np.clip((eps_D - np.asarray(eps, float)) / eps_D, 0.0, 1.0) ** exposant
    return np.maximum(f, 1e-6)


def secher(plaque, mat: dict, dt_s: float = 0.0, tau_s: float | None = None) -> float:
    """Évapore, dans chaque couche, une part de l'eau au-dessus de l'équilibre (cinétique τ_v), dans la limite
    de la chaleur sensible au-dessus de 100 °C. Modifie plaque.M et plaque.T_C. Renvoie l'eau évaporée (kg/m²)."""
    M_eq = M_equilibre_vapeur_atm(plaque.T_C)
    exces = np.clip(plaque.M - M_eq, 0.0, None)                       # points d'humidité
    if tau_s is None:
        raise ValueError("secher : tau_s doit être calculé depuis les dimensions de la pièce (temps_echappement_s)")
    tau = np.asarray(tau_s, float)
    if np.any(tau > 0):
        exces = exces * (1.0 - np.exp(-dt_s / np.maximum(tau, 1e-12)))
    if not np.any(exces > 0):
        return 0.0
    C = plaque.capacite_J_m2K(mat, None)
    m0 = plaque.m0_kg_m2
    L = chaleur_latente_J_kg(plaque.T_C)
    dM_max = C * np.clip(plaque.T_C - T_EBULLITION_C, 0.0, None) * 100.0 / (m0 * L)
    dM = np.minimum(exces, dM_max)
    plaque.T_C = plaque.T_C - m0 * dM / 100.0 * L / C
    plaque.M = plaque.M - dM
    return float(np.sum(m0 * dM / 100.0))


def activite_eau(M_pct, T_C, iterations: int = 30):
    """Humidité relative d'équilibre a_w(M, T) : inverse de l'isotherme (dichotomie vectorisée), 1 au-delà
    de la saturation des parois."""
    M = np.asarray(M_pct, float)
    T = np.asarray(T_C, float)
    lo, hi = np.zeros_like(M), np.full_like(M, 0.999)
    sature = M >= M_isotherme(hi, T)
    for _ in range(iterations):
        mi = 0.5 * (lo + hi)
        plus = M_isotherme(mi, T) < M
        lo, hi = np.where(plus, mi, lo), np.where(plus, hi, mi)
    return np.where(sature, 1.0, 0.5 * (lo + hi))


def rho_vapeur_sat(T_C):
    """Masse volumique de la vapeur saturante (kg/m³), gaz parfait."""
    T = np.asarray(T_C, float)
    return p_sat_kPa(T) * 1e3 * 0.018015 / (8.314 * (T + 273.15))


def conductivite_vapeur(T_C, M_pct, ouvert, D_vt_m2_s: float):
    """Conductivité thermique apparente due à la vapeur (effet caloduc, 🔵 de Vries 1958) :
    k_v = h_fg · D_v,⊥ · a_w · dρ_sat/dT · (fraction de porosité ouverte).
    L'eau s'évapore du côté chaud, la vapeur diffuse vers le froid et s'y condense : la chaleur latente
    traverse la pièce bien plus vite que par conduction dans le bois humide et chaud.
    ⚪ La redistribution de l'humidité qui accompagne ce transport est négligée (couches minces, temps court)."""
    if D_vt_m2_s <= 0:
        return np.zeros_like(np.asarray(T_C, float))
    T = np.asarray(T_C, float)
    drho = (rho_vapeur_sat(T + 0.5) - rho_vapeur_sat(T - 0.5))
    return chaleur_latente_J_kg(T) * D_vt_m2_s * activite_eau(M_pct, T) * drho * np.asarray(ouvert, float)


P_ATM_KPA = 101.325


def pression_pores_MPa(T_C, M_pct, eps, eps_D: float, biot: float):
    """E4f 🔵/🟠 surpression de vapeur dans les lumens FERMÉS (contrainte effective de Terzaghi/Biot).
    La vapeur des lumens est à a_w(M, T)·p_sat(T) (équilibre avec l'eau liée) ; tant que les lumens communiquent
    avec l'extérieur elle s'échappe (p ≈ p_atm) ; quand ils se ferment, la surpression reste piégée et porte une
    partie de la charge : σ = σ' + b (p − p_atm). Fraction piégée = 1 − facteur_porosite(ε) (même loi de
    fermeture que le séchage, exposant de percolation 2). b ≈ 1 (Biot, solide très poreux) 🔵.
    Aucun paramètre ajusté. Comme en pressage de panneaux (pression de vapeur au cœur, Thoemen & Humphrey)."""
    if biot <= 0:
        return np.zeros_like(np.asarray(eps, float))
    pv = activite_eau(M_pct, T_C) * p_sat_kPa(T_C)
    sur = np.maximum(pv - P_ATM_KPA, 0.0) / 1000.0
    return biot * sur * (1.0 - facteur_porosite(eps, eps_D))
