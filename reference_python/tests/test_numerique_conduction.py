"""Solveur thermique volumes finis : solutions analytiques, convergence, conservation de l'énergie."""
import numpy as np
import pytest

from densif5.thermique import conditions_limites as cl
from densif5.thermique import conduction_1d as cd
from densif5.thermique import estimation_analytique as th

PROPS = cd.ProprietesConstantes(k_W_mK=0.12, rho_c_J_m3K=0.12 / 1.2e-7)   # a = 1.2e-7 m2/s
A = 1.2e-7


def _plaque(n=60, e0=20.0, T0=20.0):
    return cd.Plaque.uniforme(e0, 370.0, 10.0, T0, n)


def _avancer(p, bas, haut, t_fin, dt, compression=None):
    t, E, flux = 0.0, [], 0.0
    while t < t_fin - 1e-12:
        pas = min(dt, t_fin - t)
        t += pas
        if compression:
            cd.comprimer_uniforme(p, compression(t))
        qb, qh = cd.pas_implicite(p, bas, haut, pas, None, PROPS)
        flux += (qb + qh) * pas
    return p, flux


def test_analytique_deux_faces_chaudes():
    """Plaque fixe, deux faces à 170 °C : écart à la série de Fourier < 0.3 °C."""
    p, _ = _avancer(_plaque(), cl.Contact(170.0), cl.Contact(170.0), 40.0, 0.02)
    xi = p.z_mm / p.epaisseur_mm
    ref = 170.0 + (20.0 - 170.0) * th.theta(xi, A * 40.0 / 0.02 ** 2, 200)
    assert np.max(np.abs(p.T_C - ref)) < 0.3


@pytest.mark.parametrize("n_grossier, n_fin", [(30, 120)])
def test_convergence_maillage(n_grossier, n_fin):
    T = {}
    for n in (n_grossier, n_fin):
        p, _ = _avancer(_plaque(n), cl.Contact(170.0), cl.Convection(170.0, 20.0), 30.0, 0.02)
        T[n] = np.interp(np.linspace(1, 19, 19), p.z_mm, p.T_C)
    assert np.max(np.abs(T[n_grossier] - T[n_fin])) < 1.0


def test_convergence_pas_de_temps():
    T = {}
    for dt in (0.1, 0.01):
        p, _ = _avancer(_plaque(60), cl.Contact(170.0), cl.Contact(170.0), 30.0, dt)
        T[dt] = p.T_C
    assert np.max(np.abs(T[0.1] - T[0.01])) < 0.5


def test_energie_adiabatique_conservee():
    p = _plaque()
    p.T_C = np.linspace(20, 150, len(p.T_C))
    E0 = p.energie_J_m2(None, PROPS)
    _avancer(p, cl.Adiabatique(), cl.Adiabatique(), 60.0, 0.1)
    assert abs(p.energie_J_m2(None, PROPS) - E0) / E0 < 1e-10


def test_bilan_energie_avec_flux():
    p = _plaque()
    E0 = p.energie_J_m2(None, PROPS)
    p, flux = _avancer(p, cl.Contact(170.0), cl.Convection(170.0, 20.0), 50.0, 0.05)
    assert abs(p.energie_J_m2(None, PROPS) - E0 - flux) / flux < 1e-9


def test_regime_permanent_convection():
    """Face du bas à 100 °C, face du haut vers de l'air à 0 °C (h = 20) : profil linéaire,
    flux q = 100 / (e/k + 1/h)."""
    p = _plaque(T0=50.0)
    p, _ = _avancer(p, cl.Contact(100.0), cl.Convection(0.0, 20.0), 20000.0, 20.0)
    e = 0.02
    q = 100.0 / (e / PROPS.k_W_mK + 1.0 / 20.0)
    ref = 100.0 - q * (p.z_mm * 1e-3) / PROPS.k_W_mK
    assert np.max(np.abs(p.T_C - ref)) < 0.05


def test_compression_uniforme_maillage_materiel():
    """Compression uniforme à 20 mm/min jusqu'à 60 %, propriétés constantes : la solution exacte
    est la série de Fourier avec Fo = ∫ a dt / (λ e0²), λ = e/e0 (masse et capacité conservées)."""
    e0, v = 20.0, 20.0 / 60.0
    t_fin = 0.6 * e0 / v
    p, _ = _avancer(_plaque(80, e0), cl.Contact(170.0), cl.Contact(170.0), t_fin, 0.01,
                    compression=lambda t: e0 - v * t)
    tt = np.linspace(0, t_fin, 20001)
    Fo = np.trapezoid(A / ((e0 - v * tt) / e0 * (e0 * 1e-3) ** 2), tt)
    xi = (np.arange(80) + 0.5) / 80
    ref = 170.0 + (20.0 - 170.0) * th.theta(xi, Fo, 200)
    assert np.max(np.abs(p.T_C - ref)) < 0.5


def test_mise_en_place_asymetrique(config, essais):
    """Pendant la mise en place, la face posée sur le plateau chauffe beaucoup plus que la face à l'air."""
    from densif5.thermique import simulation as si
    e = next(x for x in essais if x.code == "C1a.2")
    h = si.simuler(e, config, t_fin_s=0.0)
    T = h.T_C[-1]
    assert T[0] > T[-1] + 30.0 and T[len(T) // 2] < 25.0


def test_symetrie_conditions_symetriques():
    """Test de symétrie : mêmes conditions sur les deux faces (et compression uniforme)
    -> profil symétrique par rapport au plan médian, à la précision machine."""
    e0, v = 20.0, 20.0 / 60.0
    p, _ = _avancer(_plaque(61, e0), cl.Contact(170.0), cl.Contact(170.0), 30.0, 0.05,
                    compression=lambda t: e0 - v * t)
    assert np.max(np.abs(p.T_C - p.T_C[::-1])) < 1e-9


def test_symetrie_bois_reel(config, essais):
    """Même test avec les propriétés réelles du bois et le protocole SANS mise en place."""
    from densif5.thermique import simulation as si
    e = next(x for x in essais if x.code == "C1a.2")
    h = si.simuler(e, config, t_fin_s=30.0, protocole_modifie={"mise_en_place_s": 0.0})
    T = h.T_C[-1]
    assert np.max(np.abs(T - T[::-1])) < 1e-8


def test_asymetrie_mise_en_place(config, essais):
    """Avec la mise en place, la symétrie est rompue : la moitié basse est plus chaude."""
    from densif5.thermique import simulation as si
    e = next(x for x in essais if x.code == "C1a.2")
    T = si.simuler(e, config, t_fin_s=30.0).T_C[-1]
    n = len(T)
    assert T[: n // 2].mean() > T[n - n // 2:].mean() + 3.0


def test_principe_du_maximum():
    """Sans source de chaleur, la température reste entre la plus froide et la plus chaude des valeurs
    imposées (initiale, plateau, air)."""
    p, _ = _avancer(_plaque(40), cl.Contact(170.0), cl.Convection(130.0, 20.0), 40.0, 0.1)
    assert p.T_C.min() >= 20.0 - 1e-9 and p.T_C.max() <= 170.0 + 1e-9


@pytest.mark.lent
def test_convergence_front_reglages_projet(config, essais):
    """Les réglages de config/projet.json (n_couches, dt_s) donnent la température du front à moins de
    1 °C d'un calcul 4 fois plus fin en espace et 10 fois plus fin en temps."""
    from densif5.thermique import simulation as si
    e = next(x for x in essais if x.code == "C1a.2")
    eps = np.linspace(0.1, 0.3, 9)
    n, dt = config["projet"]["numerique"]["n_couches"], config["projet"]["numerique"]["dt_s"]
    t_fin = 0.31 * e.e0_mm / (e.v_mm_min / 60.0)
    Tf = si.T_front(e, si.simuler(e, config, t_fin_s=t_fin), eps, 0.66, n)
    Tf_fin = si.T_front(e, si.simuler(e, config, n=4 * n, dt=dt / 10, t_fin_s=t_fin), eps, 0.66, 4 * n)
    assert np.max(np.abs(Tf - Tf_fin)) < 1.0
