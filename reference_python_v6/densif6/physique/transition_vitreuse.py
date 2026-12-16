"""Transition vitreuse de la lignine et des hémicelluloses en place, plastifiées par l'eau (loi de Kwei).

    Tg(M) = (w1 Tg1 + k w2 Tg2) / (w1 + k w2) + q w1 w2,   w2 = M/(1 + M)  (fraction massique d'eau)

Tg1 : constituant sec ; Tg2 : eau (−137 °C) ; k, q : interaction eau–polymère (Kelley, Rials & Glasser 1987).
La variable d'état de la paroi est la température réduite T* = T − Tg(M) de chaque constituant : sous 0 le
constituant est vitreux, au-dessus il est caoutchoutique. La chaleur et l'eau agissent par le même mécanisme.
"""
from __future__ import annotations

from ._jit import jit
from .parametres import P_Tg_eau_K, P_TgL_K, P_kL, P_qL, P_TgH_K, P_kH, P_qH


@jit
def tg_kwei_C(M, Tg1_K, k, q, Tg_eau_K):
    """Tg (°C) d'un constituant à l'humidité M (kg/kg, base anhydre du bois)."""
    if M < 0.0:
        M = 0.0
    w2 = M / (1.0 + M)
    w1 = 1.0 - w2
    return (w1 * Tg1_K + k * w2 * Tg_eau_K) / (w1 + k * w2) + q * w1 * w2 - 273.15


@jit
def tg_lignine_C(M, p):
    return tg_kwei_C(M, p[P_TgL_K], p[P_kL], p[P_qL], p[P_Tg_eau_K])


@jit
def tg_hemicelluloses_C(M, p):
    return tg_kwei_C(M, p[P_TgH_K], p[P_kH], p[P_qH], p[P_Tg_eau_K])
