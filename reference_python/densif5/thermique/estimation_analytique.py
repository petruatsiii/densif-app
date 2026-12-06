"""Estimations thermiques analytiques pour l'exploration E0 (pas le modèle final).

Plaque d'épaisseur e chauffée sur ses deux faces à Tp (enceinte et plateaux
chauds), température initiale uniforme Ti. Solution en série de Fourier
(Carslaw & Jaeger 1959, §3.3) avec ξ = x / e ∈ [0, 1] :
    θ(ξ, Fo) = (T - Tp)/(Ti - Tp) = Σ 4/((2n+1)π) sin((2n+1)π ξ) exp(-(2n+1)² π² Fo)

🟣 [DER] La plaque s'amincit pendant la compression. En coordonnée matérielle
ξ et pour une déformation uniforme, l'équation de la chaleur garde la même
forme avec Fo(t) = ∫ a dt / e(t)², e(t) = e0 - v t. ⚪ [HYP] déformation
uniforme dans l'épaisseur, diffusivité a constante, pas d'évaporation (puits de
chaleur latente négligé : l'estimation surestime légèrement l'échauffement),
contact parfait.

🟠 [PROP] Température du « front d'effondrement » : les couches en série
portent la même contrainte, la plus chaude (la plus molle) s'effondre d'abord.
À la déformation ε, une fraction f ≈ ε / ε_D de l'épaisseur s'est effondrée
(ε_D : déformation de début de densification). La couche qui s'effondre à ε est
donc la plus froide de cette fraction : elle est à la profondeur f/2 depuis
chaque face. Sa température pilote la contrainte de plateau à ε.
"""
from __future__ import annotations

import numpy as np


def theta(xi, Fo, n_termes: int = 60):
    """Température réduite (T - Tp)/(Ti - Tp) dans une plaque chauffée sur deux faces."""
    xi = np.asarray(xi, dtype=float)
    Fo = max(float(Fo), 0.0)
    if Fo < 1e-6:
        out = np.ones_like(xi)
        out[(xi <= 0) | (xi >= 1)] = 0.0
        return out
    m = 2 * np.arange(n_termes) + 1
    termes = (4.0 / (m * np.pi))[:, None] * np.sin(np.outer(m * np.pi, xi)) \
        * np.exp(-(m * np.pi) ** 2 * Fo)[:, None]
    return termes.sum(axis=0)


def fourier_compression(t_s, e0_mm: float, v_mm_min: float, a_m2_s: float, eps_max: float):
    """Fo(t) = ∫ a dt / e(t)², e(t) = e0 (1 - min(v t / e0, eps_max)) ; t en s."""
    t = np.asarray(t_s, dtype=float)
    e0 = e0_mm * 1e-3
    v = v_mm_min / 60.0 * 1e-3
    t_fin = eps_max * e0 / v
    tc = np.minimum(t, t_fin)
    Fo = a_m2_s / v * (1.0 / (e0 - v * tc) - 1.0 / e0)          # ∫0^tc a dt/(e0 - v t)²
    Fo = Fo + a_m2_s * np.maximum(t - t_fin, 0.0) / (e0 * (1 - eps_max)) ** 2
    return Fo


def temperature(xi, t_s, e0_mm, v_mm_min, a_m2_s, eps_max, Ti, Tp):
    Fo = float(fourier_compression(t_s, e0_mm, v_mm_min, a_m2_s, eps_max))
    return Tp + (Ti - Tp) * theta(xi, Fo)


def T_front_effondrement(eps, e0_mm, v_mm_min, a_m2_s, eps_D, Ti, Tp):
    """Température (°C) de la couche qui s'effondre à la déformation ε (voir module)."""
    eps = np.atleast_1d(np.asarray(eps, dtype=float))
    out = []
    for e in eps:
        t = e * e0_mm / (v_mm_min / 60.0)
        f = min(max(e / eps_D, 1e-3), 1.0)
        out.append(float(temperature(np.array([f / 2.0]), t, e0_mm, v_mm_min, a_m2_s, 0.6, Ti, Tp)[0]))
    return np.array(out)


def T_moyenne(t_s, e0_mm, v_mm_min, a_m2_s, eps_max, Ti, Tp, n=201):
    xi = np.linspace(0, 1, n)
    return float(np.trapezoid(temperature(xi, t_s, e0_mm, v_mm_min, a_m2_s, eps_max, Ti, Tp), xi))


def fraction_au_dessus(seuil_C, t_s, e0_mm, v_mm_min, a_m2_s, eps_max, Ti, Tp, n=401):
    """Fraction de l'épaisseur dont la température dépasse seuil_C."""
    xi = np.linspace(0, 1, n)
    return float(np.mean(temperature(xi, t_s, e0_mm, v_mm_min, a_m2_s, eps_max, Ti, Tp) > seuil_C))
