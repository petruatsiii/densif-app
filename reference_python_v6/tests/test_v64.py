"""v6.4 : contacts élastiques non fixés (contact_memoire) et densité porteuse."""
import copy

import numpy as np

from densif6.resolution import simulation as sim
from densif6.resolution.simulation import config_avec


def _piece(essais, code="C1a.2"):
    return [e for e in essais if e.code == code][0]


def test_contact_memoire_sans_rugosite_redonne_le_modele(config, essais):
    e = _piece(essais)
    c0 = copy.deepcopy(config)
    c0["modele"]["contact_memoire"] = False
    c0["modele"]["contact_rugueux"] = False
    c1 = config_avec(c0, {"contacts.rugosite_paroi_um": 1e-9})
    c1["modele"]["contact_memoire"] = True
    r0, r1 = sim.simuler(e, c0), sim.simuler(e, c1)
    assert abs(r0.epaisseur_apres_mm - r1.epaisseur_apres_mm) < 1e-3


def test_contact_memoire_rend_une_reprise_instantanee(config, essais):
    e = _piece(essais)
    c0 = copy.deepcopy(config)
    c0["modele"]["contact_memoire"] = False
    c1 = config_avec(c0, {"contacts.rugosite_paroi_um": 0.1})
    c1["modele"]["contact_memoire"] = True
    o0 = sim.simuler(e, c0).ouverture(e.aire0_mm2)
    o1 = sim.simuler(e, c1).ouverture(e.aire0_mm2)
    assert o1["instantane_mm"] > o0["instantane_mm"]
    assert np.isfinite(o1["e_apres_mm"])
