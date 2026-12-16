"""Propriétés thermiques du bois (Wood Handbook 2010, FPL-GTR-190, ch. 4) et solveur de conduction.

Conductivité (éq. 4-15) : k = G (B + C M%) + A, G = masse anhydre / volume ACTUEL / 1000 (la couche densifiée
conduit mieux). Chaleur massique (éq. 4-16a à 4-18) par kg de bois humide.
Conduction : volumes finis sur les couches matérielles (dont l'épaisseur diminue), Euler implicite (algorithme de
Thomas), conditions de Dirichlet (plateau) ou de Robin (air).
"""
from __future__ import annotations

import numpy as np

from ._jit import jit
from .parametres import P_kA, P_kB, P_kC, P_c0a, P_c0b, P_c_eau, P_Ab1, P_Ab2, P_Ab3


@jit
def conductivite(rho_sec_actuelle, M, p):
    Mp = 100.0 * M
    if Mp > 25.0:
        Mp = 25.0
    return rho_sec_actuelle / 1000.0 * (p[P_kB] + p[P_kC] * Mp) + p[P_kA]


@jit
def chaleur_massique(T_C, M, p):
    """J/(kg de bois humide · K)."""
    TK = T_C + 273.15
    Mp = 100.0 * M
    if Mp > 30.0:
        Mp = 30.0
    c0 = p[P_c0a] + p[P_c0b] * TK
    Ac = Mp * (p[P_Ab1] + p[P_Ab2] * TK + p[P_Ab3] * Mp)
    return 1000.0 * ((c0 + 0.01 * Mp * p[P_c_eau]) / (1.0 + 0.01 * Mp) + Ac)


@jit
def conduction_implicite(T, C, h, k, dt, type_bas, T_bas, h_bas, type_haut, T_haut, h_haut):
    """Un pas implicite. T (°C), C capacité (J/(m² K)), h épaisseurs (m), k conductivités.
    type : 0 = Dirichlet (plateau à T_x), 1 = Robin (air à T_x, coefficient h_x), 2 = adiabatique."""
    n = T.shape[0]
    a = np.zeros(n)
    b = np.zeros(n)
    c = np.zeros(n)
    d = np.zeros(n)
    for i in range(n):
        b[i] = C[i] / dt
        d[i] = C[i] / dt * T[i]
    for i in range(n - 1):
        G = 1.0 / (0.5 * h[i] / k[i] + 0.5 * h[i + 1] / k[i + 1])
        b[i] += G
        b[i + 1] += G
        c[i] -= G
        a[i + 1] -= G
    # faces : i = 0 en bas, i = n - 1 en haut
    for face in range(2):
        i = 0 if face == 0 else n - 1
        ty = type_bas if face == 0 else type_haut
        Tx = T_bas if face == 0 else T_haut
        hx = h_bas if face == 0 else h_haut
        if ty == 0:
            G = 2.0 * k[i] / h[i]
        elif ty == 1:
            G = 1.0 / (1.0 / hx + 0.5 * h[i] / k[i])
        else:
            G = 0.0
        b[i] += G
        d[i] += G * Tx
    # Thomas
    for i in range(1, n):
        m = a[i] / b[i - 1]
        b[i] -= m * c[i - 1]
        d[i] -= m * d[i - 1]
    out = np.empty(n)
    out[n - 1] = d[n - 1] / b[n - 1]
    for i in range(n - 2, -1, -1):
        out[i] = (d[i] - c[i] * out[i + 1]) / b[i]
    return out
