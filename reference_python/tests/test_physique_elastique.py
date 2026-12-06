"""E4g : partie élastique — compensation du pied de courbe, indicateurs du coude, objectivité vis-à-vis du maillage."""
import copy

import numpy as np
import pytest

from densif5.analyse import forme, indicateurs as ind
from densif5.donnees.chargement import charger_essais
from densif5.resolution import integrateur


def _courbe_avec_pied(pied=0.002, E=200.0, sy=3.0):
    e = np.linspace(0.0, 0.4, 4001)
    lin = E * (e - pied)
    raccord = np.where(e < 2 * pied, E * e ** 2 / (4 * pied), lin)       # pied parabolique, raccord C1 en 2·pied
    return e, np.minimum(np.maximum(raccord, 0.0), sy) + 2.0 * e


def test_pied_retrouve():
    e, s = _courbe_avec_pied(0.002)
    assert ind.pied_de_courbe(e, s) == pytest.approx(0.002, abs=4e-4)


def test_compensation_ramene_le_pied_a_zero():
    e, s = _courbe_avec_pied(0.003)
    e2, s2 = ind.compenser_pied(e, s)
    assert e2[0] == 0.0 and s2[0] == 0.0
    assert abs(ind.pied_de_courbe(e2, s2)) < 5e-4
    assert np.all(np.diff(e2) > 0)


def test_compensation_sans_pied_ne_change_rien():
    e = np.linspace(0, 0.3, 3001)
    s = np.minimum(200 * e, 3.0)
    e2, s2 = ind.compenser_pied(e, s)
    assert np.allclose(np.interp(0.1, e2, s2), np.interp(0.1, e, s), rtol=1e-3)


def test_indicateurs_du_coude():
    e = np.linspace(0, 0.3, 6001)
    s = np.minimum(200 * e, 3.0) + 2.0 * e          # coude net à ε = 0.015
    f = forme.elastique(e, s)
    assert f["E_el"] == pytest.approx(202.0, rel=0.02)
    assert f["eps_coude"] == pytest.approx(0.015, abs=0.002)
    assert f["sigma_coude"] == pytest.approx(3.03, rel=0.03)
    assert f["larg_coude"] < 0.006


def test_coude_independant_du_maillage_avec_bande(config):
    """Sans épaisseur de bande, le coude d'une pièce chauffée par une face dépend du nombre de couches (la couche
    de surface, de plus en plus mince et chaude, cède seule) ; avec ℓ > 0, il converge."""
    e = next(x for x in charger_essais(config, journal=lambda *a: None) if x.code == "B7a.1")
    cfg = copy.deepcopy(config)
    cfg["materiau"]["solide_cellulaire"]["longueur_bande_mm"]["valeur"] = 1.5
    sc = [forme.elastique(r.eps_bois, r.sigma_MPa)["sigma_coude"]
          for r in (integrateur.simuler_charge(e, cfg, n=n) for n in (60, 120))]
    assert sc[1] == pytest.approx(sc[0], rel=0.08)
    cfg["materiau"]["solide_cellulaire"]["longueur_bande_mm"]["valeur"] = 0.0
    loc = [forme.elastique(r.eps_bois, r.sigma_MPa)["sigma_coude"]
           for r in (integrateur.simuler_charge(e, cfg, n=n) for n in (60, 120))]
    assert loc[1] < 0.8 * loc[0]          # modèle local : le coude chute quand on raffine
