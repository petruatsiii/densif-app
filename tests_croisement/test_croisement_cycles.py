"""Protocoles libres (E12) : moteur C++ (densif_core.simuler_cycles) contre resolution/cycles.simuler.
Exemples du projet (config/exemple_cycles.json), protocole standard des pièces de la phase A, et protocoles
construits pour passer par chaque branche : recharge après décharge, décharge partielle et fluage à force
constante, recharge partielle suivie d'une décharge, sortie directe (décharge complète ajoutée)."""
import numpy as np
import pytest

import densif_core as dc
from densif5.configuration import RACINE
from densif5.resolution import cycles

from outils_croisement import proche
from test_croisement_pieces import CONFIG, PHASE_A

EXEMPLES = cycles.lire_protocoles(RACINE / "config" / "exemple_cycles.json")


def comparer(res, ref):
    smax = float(np.max(ref.sigma_MPa))
    assert len(res["t_s"]) == len(ref.t_s)
    proche(res["t_s"], ref.t_s, atol=1e-9)
    np.testing.assert_array_equal(res["segment"], ref.segment)
    assert np.max(np.abs(res["sigma_MPa"] - np.asarray(ref.sigma_MPa))) <= 1e-9 * smax
    proche(res["course_mm"], ref.course_mm, atol=1e-9)
    proche(res["ecrasement_mm"], ref.ecrasement_mm, atol=1e-9)
    if ref.epaisseur_finale_mm is None:
        assert res["epaisseur_finale_mm"] is None
    else:
        assert abs(res["epaisseur_finale_mm"] - ref.epaisseur_finale_mm) <= 1e-9
    assert len(res["fin_segments"]) == len(ref.fin_segments)
    for a, b in zip(res["fin_segments"], ref.fin_segments):
        assert a["segment"] == b["segment"] and a["t_s"] == pytest.approx(b["t_s"], abs=1e-12)
        for k in ("T_C", "M", "eps", "h_mm", "rho_kg_m3"):
            proche(a[k], b[k], atol=1e-9)


@pytest.mark.parametrize("i", range(len(EXEMPLES)), ids=lambda i: EXEMPLES[i][0].code)
def test_exemples(i):
    e, seg, _ = EXEMPLES[i]
    comparer(dc.simuler_cycles(e, CONFIG, seg), cycles.simuler(e, CONFIG, seg))


@pytest.mark.parametrize("e", PHASE_A[::9], ids=lambda e: e.code)
def test_protocole_standard(e):
    seg = cycles.protocole_standard(e)
    assert dc.protocole_standard(e) == seg
    comparer(dc.simuler_cycles(e, CONFIG, seg), cycles.simuler(e, CONFIG, seg))


CONSTRUITS = {
    "decharge_partielle_fluage_recharge": [
        {"type": "charge", "taux": 0.45}, {"type": "decharge", "force_N": 3000.0},
        {"type": "maintien_force", "duree_s": 20.0}, {"type": "charge", "taux": 0.6},
        {"type": "maintien", "duree_s": 30.0}, {"type": "decharge", "force_N": 200.0},
        {"type": "maintien_force", "duree_s": 20.0}, {"type": "sortie", "delai_s": 5.0}],
    "recharge_partielle_puis_decharge": [
        {"type": "charge", "taux": 0.6}, {"type": "decharge", "force_N": 200.0},
        {"type": "maintien_force", "duree_s": 10.0}, {"type": "maintien", "duree_s": 15.0},
        {"type": "decharge", "force_N": 100.0}, {"type": "maintien_force", "duree_s": 10.0},
        {"type": "sortie"}],
    "sortie_directe": [{"type": "charge", "taux": 0.5, "vitesse_mm_min": 30.0}, {"type": "maintien", "duree_s": 20.0},
                       {"type": "sortie", "delai_s": 10.0}],
    "sans_sortie": [{"type": "charge", "taux": 0.3}, {"type": "charge", "taux": 0.2},
                    {"type": "maintien", "duree_s": 10.0}],
}


@pytest.mark.parametrize("nom", CONSTRUITS)
def test_protocoles_construits(nom):
    e = PHASE_A[7]
    seg = CONSTRUITS[nom]
    comparer(dc.simuler_cycles(e, CONFIG, seg, n=30), cycles.simuler(e, CONFIG, seg, n=30))


@pytest.mark.parametrize("seg, message", [
    ([{"type": "inconnu"}], "inconnu"),
    ([{"type": "charge"}], "taux"),
    ([{"type": "maintien"}], "duree_s"),
    ([{"type": "decharge"}], "force_N"),
    ([{"type": "sortie"}, {"type": "charge", "taux": 0.5}], "dernier"),
])
def test_segments_refuses(seg, message):
    with pytest.raises(ValueError, match=message):
        cycles.lire_segments(seg)
    with pytest.raises(ValueError, match=message):
        dc.simuler_cycles(PHASE_A[0], CONFIG, seg)
