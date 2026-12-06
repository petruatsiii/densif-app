"""E7 : profil d'humidité initial dans l'épaisseur, reconstruit depuis l'historique des pesées 🔵/🟠.

Constat : avant l'essai, les pièces H1/H2 passent 1 à 2 jours à 95 °C pendant lesquels leur humidité MOYENNE change de
plusieurs points (H1 : ≈ 6 → 20 → 10 % ; D11b.2 : 19 → 8.5 %). Le bois ne s'équilibre pas en un jour sur 20 mm :
au moment de l'essai, les faces et le cœur n'ont pas la même humidité. L'humidité mesurée n'est que la moyenne.

Modèle 🔵 : diffusion de Fick dans l'épaisseur (les deux grandes faces échangent, 1D, symétrique), coefficient D
(m²/s) constant 🔵 (ordre de grandeur de la diffusion transverse de l'eau liée à 95 °C : 10⁻¹⁰ à 10⁻⁹ m²/s).
Pour chaque intervalle entre deux pesées, l'humidité de surface M_s (l'ambiance vue par la pièce, inconnue) est
calculée pour que la moyenne prévue retrouve la pesée suivante (inversion exacte, M_s bornée à [0, 30] %). Départ :
profil uniforme à la première pesée. Le profil final est décalé pour que sa moyenne soit exactement M0 (la masse
avant densification). ⚪ Essai supposé juste après la dernière pesée (l'heure de l'essai n'est pas notée).
Aucun paramètre calibré si D est pris dans la littérature.
"""
from __future__ import annotations

import datetime as dt

import numpy as np


def _pas_fick(M, Ms, D, h, dt_s):
    """Euler implicite, demi-épaisseur (symétrie au centre, surface imposée à Ms au dernier nœud + 1/2)."""
    n = len(M)
    a = D * dt_s / h ** 2
    A = np.zeros((3, n))
    A[1, :] = 1 + 2 * a
    A[0, 1:] = -a
    A[2, :-1] = -a
    A[1, 0] = 1 + a                       # centre : flux nul
    A[1, -1] = 1 + 3 * a                  # face : demi-maille jusqu'à la surface
    b = M.copy()
    b[-1] += 2 * a * Ms
    from scipy.linalg import solve_banded
    return solve_banded((1, 1), A, b)


def _evoluer(M, Ms, D, h, duree_s, n_pas=40):
    if duree_s <= 0:
        return M.copy()
    dt_s = duree_s / n_pas
    for _ in range(n_pas):
        M = _pas_fick(M, Ms, D, h, dt_s)
    return M


def profil(historique: list[tuple[str, float]], M0: float, e0_mm: float, D_m2_s: float, n: int = 20,
           M_max: float = 30.0) -> np.ndarray | None:
    """Profil d'humidité (%) sur la DEMI-épaisseur, du centre (indice 0) vers la face. None si pas d'historique
    exploitable (moins de deux pesées) : la pièce reste uniforme."""
    if historique is None or len(historique) < 2 or D_m2_s <= 0:
        return None
    h = 0.5 * e0_mm * 1e-3 / n
    t = [dt.datetime.fromisoformat(a) for a, _ in historique]
    Mm = [b for _, b in historique]
    M = np.full(n, Mm[0], float)
    for k in range(1, len(t)):
        d = (t[k] - t[k - 1]).total_seconds()
        lo, hi = 0.0, M_max
        for _ in range(50):                  # la moyenne finale croît avec Ms
            mid = 0.5 * (lo + hi)
            if np.mean(_evoluer(M, mid, D_m2_s, h, d)) < Mm[k]:
                lo = mid
            else:
                hi = mid
        M = _evoluer(M, 0.5 * (lo + hi), D_m2_s, h, d)
    return M + (M0 - np.mean(M))


def sur_couches(prof_demi: np.ndarray, z_rel: np.ndarray) -> np.ndarray:
    """Profil aux couches (z_rel ∈ [0, 1] du bas vers le haut ; symétrique)."""
    n = len(prof_demi)
    r = np.abs(2 * np.asarray(z_rel) - 1.0)          # 0 au centre, 1 aux faces
    x = (np.arange(n) + 0.5) / n
    return np.interp(r, x, prof_demi)
