"""Simulation thermique seule d'un essai (E1), compression uniforme imposée.

En E3, l'intégrateur couplé remplacera la compression uniforme par la déformation de chaque
couche calculée par la mécanique ; ce module reste l'outil de diagnostic thermique.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import conduction_1d as cd
from ..donnees.essai import Essai
from ..resolution import protocole


@dataclass
class HistoireThermique:
    t_s: np.ndarray          # (n_t,)
    T_C: np.ndarray          # (n_t, N)
    z0_mm: np.ndarray        # (N,) position matérielle initiale des centres (depuis la face du bas)
    epaisseur_mm: np.ndarray  # (n_t,)
    phase: list[str]
    flux_bas_W_m2: np.ndarray
    flux_haut_W_m2: np.ndarray

    def a_l_instant(self, t: float) -> np.ndarray:
        i = int(np.clip(np.searchsorted(self.t_s, t), 0, len(self.t_s) - 1))
        return self.T_C[i]


def simuler(e: Essai, config: dict, n: int | None = None, dt: float | None = None,
            props: cd.ProprietesConstantes | None = None, t_fin_s: float | None = None,
            protocole_modifie: dict | None = None) -> HistoireThermique:
    proj = config["projet"]
    if protocole_modifie:
        proj = {**proj, "protocole": {**proj["protocole"], **protocole_modifie}}
    n = n or proj["numerique"]["n_couches"]
    dt = dt or proj["numerique"]["dt_s"]
    ph = protocole.phases(e, proj)
    p = cd.Plaque.uniforme(e.e0_mm, e.rho0, e.M0_pct, e.T_initiale_C, n)
    t = ph[0].t_debut_s
    t_end = ph[-1].t_fin_s if t_fin_s is None else t_fin_s
    ts, Ts, ep, noms, fb, fh = [t], [p.T_C.copy()], [p.epaisseur_mm], [ph[0].nom], [0.0], [0.0]
    for f in ph:
        while t < min(f.t_fin_s, t_end) - 1e-9:
            pas = min(dt, f.t_fin_s - t, t_end - t)
            t += pas
            cd.comprimer_uniforme(p, e.e0_mm - f.course(t))
            qb, qh = cd.pas_implicite(p, f.bas, f.haut, pas, config["materiau"], props)
            ts.append(t); Ts.append(p.T_C.copy()); ep.append(p.epaisseur_mm); noms.append(f.nom)
            fb.append(qb); fh.append(qh)
    z0 = np.cumsum(p.h0_mm) - 0.5 * p.h0_mm
    return HistoireThermique(np.array(ts), np.array(Ts), z0, np.array(ep), noms, np.array(fb), np.array(fh))


def T_front(e: Essai, hist: HistoireThermique, eps, eps_D: float, n: int) -> np.ndarray:
    """🟠 Température de la couche qui s'effondre à la déformation ε (fraction ε/ε_D de l'épaisseur
    initiale, couches triées de la plus chaude à la plus froide), à l'instant où ε est atteinte."""
    out = []
    for x in np.atleast_1d(eps):
        t = x * e.e0_mm / (e.v_mm_min / 60.0)
        p = cd.Plaque.uniforme(e.e0_mm, e.rho0, e.M0_pct, 0.0, n)
        p.T_C = hist.a_l_instant(t).copy()
        out.append(cd.T_a_la_fraction(p, x / eps_D))
    return np.array(out)
