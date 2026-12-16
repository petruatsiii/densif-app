"""Briques de la v6.1 : profil d'humidité initial, maillage, mémoire."""
import numpy as np

from densif6.physique import conditionnement as cd
from densif6.resolution import simulation as sim


def test_diffusivite_siau_ordre_de_grandeur():
    D = cd.diffusivite_eau_liee(95.0, 18.0)
    assert 5e-11 < D < 5e-10                                   # 10⁻¹⁰ m²/s à 95 °C
    assert cd.diffusivite_eau_liee(95.0, 18.0) > cd.diffusivite_eau_liee(20.0, 18.0)


def test_profil_conserve_la_moyenne_et_sechage_coeur_humide():
    hist = [("2026-10-07T12:00:00", 20.0), ("2026-10-08T12:00:00", 14.0)]
    p = cd.profil_demi(hist, 14.0, 20.0, 95.0)
    assert abs(np.mean(p) - 14.0) < 1e-9
    assert p[0] > p[-1]                                        # après un séchage : cœur plus humide que la face


def test_maillage_tchebychev():
    h = sim.maillage(0.02, 20, "tchebychev")
    assert abs(h.sum() - 0.02) < 1e-12
    assert h[0] < h[10] and abs(h[0] - h[-1]) < 1e-15         # resserré et symétrique


def test_convergence_tchebychev(config, essais):
    e = [x for x in essais if x.code == "D8a.2"][0]
    r1 = sim.simuler(e, config, n=20)
    r2 = sim.simuler(e, config, n=60)
    e1, s1 = r1.charge
    e2, s2 = r2.charge
    g = np.linspace(0.005, 0.5, 30)
    assert np.sqrt(np.mean(np.log10(np.interp(g, e1, s1) / np.interp(g, e2, s2)) ** 2)) < 0.01


def test_maintien_efface_la_recouvrance(config, essais):
    import copy
    e = [x for x in essais if x.code == "C7a.1"][0]
    e0 = copy.copy(e)
    e0.t_maintien_min = 0.0
    e10 = copy.copy(e)
    e10.t_maintien_min = 10.0
    a = sim.simuler(e0, config).ouverture(e.aire0_mm2)
    b = sim.simuler(e10, config).ouverture(e.aire0_mm2)
    assert (a["e_apres_mm"] - a["e_min_mm"]) > 2 * (b["e_apres_mm"] - b["e_min_mm"])
