"""E4b : transition vitreuse de la paroi, activité de l'eau, humidité par échantillon, caloduc (testé, désactivé)."""
import copy

import numpy as np
import pytest

from densif5.hydrique.sechage import M_isotherme, activite_eau, conductivite_vapeur
from densif5.materiau import paroi


def test_pente_plus_forte_au_dessus_de_Tg(config):
    """ln Es décroît avec la pente vitreuse sous Tg, plus vite au-dessus (pente supplémentaire s_r)."""
    mat, mod = config["materiau"], config["modele"]
    s = paroi.pente_vitreuse_en_place(mat)
    s_r = mat["paroi_en_place"]["pente_transition_par_C"]["valeur"]
    from densif5.materiau import tg
    c = mat["paroi_en_place"]
    Tg = float(tg.kwei(tg.fraction_eau(10.0), c["Tg_sec_C"]["valeur"], mat["eau"]["Tg_C"]["valeur"],
                       c["k_lignine_en_place"]["valeur"], mat["tg_lignine"]["q"]["valeur"]))
    lnE = lambda T: float(np.log(paroi.module_paroi_en_place(T, 10.0, mat, mod)))
    sous = (lnE(Tg - 30) - lnE(Tg - 40)) / 10.0
    dessus = (lnE(Tg + 40) - lnE(Tg + 30)) / 10.0
    assert sous == pytest.approx(s, rel=0.02)
    assert dessus == pytest.approx(s - s_r, rel=0.05)


def test_activite_eau_inverse_l_isotherme():
    T = np.array([25.0, 60.0, 95.0])
    for h in (0.2, 0.5, 0.8):
        M = M_isotherme(h, T)
        assert np.allclose(activite_eau(M, T), h, atol=1e-4)
    assert np.all(activite_eau(np.full(3, 40.0), T) == 1.0)


def test_caloduc_nul_si_desactive_et_croissant_en_T():
    T = np.array([80.0, 120.0, 160.0])
    assert np.all(conductivite_vapeur(T, 12.0, 1.0, 0.0) == 0)
    k = conductivite_vapeur(T, np.full(3, 12.0), 1.0, 1e-6)
    assert np.all(np.diff(k) > 0)


def test_humidite_par_echantillon(config):
    from densif5.donnees.chargement import charger_essais
    cfg = copy.deepcopy(config)
    cfg["projet"]["entrees"]["humidite_par_echantillon"] = True
    E = charger_essais(cfg, journal=lambda *a: None)
    par = {}
    for e in E:
        if e.H in ("H1", "H2") and not e.exclu:
            par.setdefault((e.H, e.echantillon), set()).add(round(e.M0_pct, 9))
    assert par and all(len(v) == 1 for v in par.values())


def test_plis_replicats_disjoints(exploration, config):
    """Validation croisée : 3 plis de réplicats + autres phases ; jamais le même échantillon en calibration et en test."""
    from densif5.calibration import decoupage
    plis = decoupage.plis_replicats(exploration["lignes"], config["projet"])
    assert sum(p[0].startswith("réplicat") for p in plis) == 3
    for _, cal, test in plis:
        assert test and not ({l["essai"].echantillon for l in cal} & {l["essai"].echantillon for l in test})


def test_exposant_densite_3_redonne_gibson_ashby(config):
    import copy as cp
    from densif5.mecanique import elastique
    m = cp.deepcopy(config["materiau"])
    m["solide_cellulaire"]["exposant_densite"]["valeur"] = 3.0
    assert elastique.module(1000.0, 0.3, m) == pytest.approx(m["solide_cellulaire"]["C_module"]["valeur"] * 1000 * 0.3 ** 3)
    m["solide_cellulaire"]["exposant_densite"]["valeur"] = 1.0
    r = elastique.module(1000.0, 0.3, m) / elastique.module(1000.0, 0.15, m)
    assert r == pytest.approx(2.0)
