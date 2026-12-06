"""Thermique analytique : solution de référence, symétrie, limites."""
import numpy as np
from scipy.special import erf

from densif5.thermique import estimation_analytique as th


def test_temps_nul_temperature_initiale():
    xi = np.linspace(0.05, 0.95, 19)
    assert np.allclose(th.theta(xi, 0.0), 1.0)


def test_symetrie_deux_faces():
    xi = np.linspace(0, 1, 101)
    th_ = th.theta(xi, 0.02)
    assert np.allclose(th_, th_[::-1], atol=1e-10)


def test_temps_long_equilibre():
    assert np.max(np.abs(th.theta(np.linspace(0, 1, 51), 2.0))) < 1e-6


def test_temps_court_egale_milieu_semi_infini():
    """Aux temps courts, près d'une face, la plaque se comporte comme un milieu semi-infini :
    θ = erf(x / (2 sqrt(a t))) (Carslaw & Jaeger)."""
    Fo = 1e-3
    xi = np.linspace(0.001, 0.1, 50)
    assert np.allclose(th.theta(xi, Fo, n_termes=400), erf(xi / (2 * np.sqrt(Fo))), atol=2e-3)


def test_convergence_nombre_de_termes():
    xi = np.linspace(0, 1, 41)
    assert np.allclose(th.theta(xi, 0.01, 60), th.theta(xi, 0.01, 400), atol=1e-6)


def test_fourier_sans_compression():
    """Vitesse très faible : Fo = a t / e0²."""
    Fo = th.fourier_compression(10.0, 20.0, 1e-6, 1.3e-7, 0.6)
    assert abs(Fo - 1.3e-7 * 10.0 / 0.02 ** 2) / Fo < 1e-3


def test_compression_accelere_le_chauffage():
    Fo_c = th.fourier_compression(30.0, 20.0, 20.0, 1.3e-7, 0.6)
    assert Fo_c > 1.3e-7 * 30.0 / 0.02 ** 2
