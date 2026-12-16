"""Solveurs : conduction contre la solution exacte, conservation de l'énergie, convergence en maillage."""
import math

import numpy as np

from densif6.physique.thermique import conduction_implicite


def test_conduction_serie_de_fourier():
    # plaque 20 mm, a = 1e-7 m²/s, 20 °C, faces portées à 150 °C : température du milieu à t = 60 s
    n, e, a = 200, 0.02, 1e-7
    h = np.full(n, e / n)
    k = np.full(n, 0.1)
    C = h * 0.1 / a
    T = np.full(n, 20.0)
    dt, t = 0.05, 0.0
    while t < 60.0 - 1e-9:
        T = conduction_implicite(T, C, h, k, dt, 0, 150.0, 0.0, 0, 150.0, 0.0)
        t += dt
    Fo = a * 60.0 / (e / 2) ** 2
    th = sum(4 / math.pi * (-1) ** m / (2 * m + 1) * math.exp(-((2 * m + 1) * math.pi / 2) ** 2 * Fo) for m in range(50))
    Tex = 150.0 - 130.0 * th
    assert abs(0.5 * (T[n // 2 - 1] + T[n // 2]) - Tex) < 0.5


def test_conduction_adiabatique_conserve_energie():
    n = 30
    h = np.full(n, 1e-3)
    k = np.linspace(0.1, 0.3, n)
    C = np.linspace(1e3, 3e3, n)
    T = np.linspace(20, 150, n)
    E0 = float(np.dot(C, T))
    for _ in range(200):
        T = conduction_implicite(T, C, h, k, 0.5, 2, 0.0, 0.0, 2, 0.0, 0.0)
    assert abs(float(np.dot(C, T)) / E0 - 1) < 1e-10


def test_convergence_maillage(config, essais):
    from densif6.resolution import simulation as sim
    e = [x for x in essais if x.code == "D8a.2"][0]
    r1 = sim.simuler(e, config, n=20)
    r2 = sim.simuler(e, config, n=40)
    e1, s1 = r1.charge
    e2, s2 = r2.charge
    g = np.linspace(0.005, 0.5, 30)
    # convergence en 1/N (localisation dans la couche de surface) : à 20 couches, ≤ 0.03 en log10 (le cinquième de
    # l'erreur de prédiction, journal V3)
    assert np.sqrt(np.mean(np.log10(np.interp(g, e1, s1) / np.interp(g, e2, s2)) ** 2)) < 0.02
    assert abs(r1.epaisseur_apres_mm - r2.epaisseur_apres_mm) < 0.1
