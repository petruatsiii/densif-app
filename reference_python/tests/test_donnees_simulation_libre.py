"""Commande simuler : lecture des données initiales libres, domaine, cohérence avec un essai réel."""
import json

import numpy as np
import pytest

from densif5.resolution import integrateur, simulation_libre


def test_lecture_et_domaine(tmp_path):
    f = tmp_path / "cas.json"
    f.write_text(json.dumps({"cas": [
        {"nom": "a", "humidite_pct": 14, "masse_volumique_anhydre_kg_m3": 365, "epaisseur_mm": 20, "largeur_mm": 31,
         "longueur_mm": 83, "T_piece_C": 95, "T_plateaux_C": 150, "vitesse_mm_min": 20},
        {"nom": "b", "humidite_pct": 25, "masse_anhydre_g": 18.8, "epaisseur_mm": 20, "largeur_mm": 31,
         "longueur_mm": 83, "T_piece_C": 95, "T_plateaux_C": 200, "vitesse_mm_min": 20, "taux_compression": 0.5}]}))
    (a, ha), (b, hb) = simulation_libre.lire_cas(f)
    assert ha == [] and a.rho0 == 365 and a.taux_compression is None
    assert b.rho0 == pytest.approx(1e6 * 18.8 / (20 * 31 * 83))
    assert any("humidite_pct" in h for h in hb) and any("T_plateaux_C" in h for h in hb)
    with pytest.raises(ValueError):
        f.write_text(json.dumps({"cas": [{"nom": "c", "humidite_pct": 10}]}))
        simulation_libre.lire_cas(f)


def test_meme_resultat_qu_un_essai_reel(tmp_path, config, essais):
    """Une pièce réelle retranscrite en données libres donne la même courbe prévue."""
    e = next(x for x in essais if x.code == "D8a.1")
    f = tmp_path / "cas.json"
    f.write_text(json.dumps({"cas": [{"nom": "copie", "humidite_pct": e.M0_pct, "masse_volumique_anhydre_kg_m3": e.rho0,
                                      "epaisseur_mm": e.e0_mm, "largeur_mm": e.W0_mm, "longueur_mm": e.L0_mm,
                                      "T_piece_C": e.T_initiale_C, "T_plateaux_C": e.T_plateaux_C,
                                      "vitesse_mm_min": e.v_mm_min}]}))
    (c, _), = simulation_libre.lire_cas(f)
    r1, r2 = integrateur.simuler_charge(e, config), integrateur.simuler_charge(c, config)
    assert np.allclose(r1.sigma_MPa, r2.sigma_MPa, rtol=1e-9)


def test_taux_de_compression(config, essais):
    import dataclasses
    e = next(x for x in essais if x.code == "D8a.1")
    r = integrateur.simuler_charge(dataclasses.replace(e, taux_compression=0.5), config)
    assert r.course_mm[-1] == pytest.approx(0.5 * e.e0_mm)
