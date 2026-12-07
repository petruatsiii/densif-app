"""J5 : essai à conditions libres (simulateur). Recopié d'une pièce réelle, il donne le même calcul C++ au bit près ;
une condition changée change le calcul dans le sens attendu."""
import numpy as np
import pytest

import densif_core as dc
from densif_app import moteurs


@pytest.fixture(scope="module")
def base():
    return next(e for e in moteurs.essais() if e.phase == "A" and e.t_maintien_min > 0)


def test_copie_identique(base):
    cfg = moteurs.configuration()
    libre = moteurs.essai_libre(base, **moteurs.conditions_de(base))
    assert libre.code == "libre" and libre.courbe is None and libre.e_apres_mm is None
    a = dc.simuler_charge(base, cfg, avec_maintien=True)
    b = dc.simuler_charge(libre, cfg, avec_maintien=True)
    for k in ("t_s", "sigma_MPa", "course_bois_mm", "sigma_maintien_MPa", "T_couches", "M_couches"):
        np.testing.assert_array_equal(a[k], b[k], err_msg=k)


def test_condition_changee(base):
    cfg = moteurs.configuration()
    chaud = moteurs.essai_libre(base, T_plateaux_C=base.T_plateaux_C + 20.0)
    a = dc.simuler_charge(base, cfg)
    b = dc.simuler_charge(chaud, cfg)
    assert b["T_couches"][-1].mean() > a["T_couches"][-1].mean()


def test_conditions_refusees(base):
    with pytest.raises(ValueError):
        moteurs.essai_libre(base, inconnue=1.0)
    with pytest.raises(ValueError):
        moteurs.essai_libre(base, v_mm_min=0.0)
