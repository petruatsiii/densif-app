"""E4f : calcul parallèle portable (Windows : démarrage « spawn », pas de « fork »)."""
import multiprocessing as mp

import numpy as np

from densif5.analyse import exploration
from densif5.calibration import courbes
from densif5.configuration import charger_tout


def test_spawn_identique_au_calcul_serie(monkeypatch):
    C = charger_tout()
    R = exploration.explorer(C, lambda *a: None)
    lignes = [l for l in R["lignes"] if l["essai"].phase == "A" and l["v_mm_min"] == 20][:2]
    noms = ["Es_v_MPa", "kappa"]
    params = {k: courbes.valeur(C["materiau"], courbes.CHEMINS[k]) for k in noms}
    pieces = courbes.preparer(lignes, C, params)
    x = [np.log(params[k]) for k in noms]
    serie = np.concatenate([courbes.ecarts_piece(p, C, params) for p in pieces])
    monkeypatch.setattr(mp, "get_all_start_methods", lambda: ["spawn"])      # comme sous Windows
    pool = courbes._pool(2, pieces, C, noms, "couches")
    try:
        par = np.concatenate(pool.map(courbes._res_piece, [(i, x) for i in range(len(pieces))]))
    finally:
        pool.close()
        pool.join()
    assert np.allclose(serie, par, atol=1e-9)
