"""v6.5 : cohérence physique du modèle (aucune mesure, aucune calibration) et mécanismes ajoutés le 22/12/2026."""
import copy
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils"))

import coherence_v6 as coh  # noqa: E402

from densif6.physique import eau, paroi  # noqa: E402
from densif6.physique import parametres as prm  # noqa: E402
from densif6.physique.parametres import I  # noqa: E402
from densif6.resolution import simulation as sim  # noqa: E402


def test_neuf_tests_de_coherence(config):
    dits = []
    ok = coh.main(config, dire=dits.append)
    assert len(ok) == 9 and all(ok), "\n".join(dits)


def test_seuil_eyring_nul_a_la_tg_seche(config):
    """σ_0 est déduit de V* : le terme d'Eyring s'annule à 205 °C, sans constante propre."""
    p = prm.construire(config)
    V = p[I["Vact_m3"]]
    T = 205.0 + 273.15
    k, h = 1.380649e-23, 6.62607015e-34
    assert abs(p[I["sig_0"]] - k * T / V * 1e-6 * math.log(k * T / h * 60.0)) < 1e-6 * p[I["sig_0"]]


def test_un_seul_module_caoutchoutique(config):
    p = prm.construire(config)
    a = paroi.module_paroi(200.0, 200.0, 250.0, 1e12, p)
    assert abs(a / paroi.module_paroi_caoutchouc(p) - 1.0) < 0.02


def test_diffusion_transverse_forme_publiee(config):
    """D_T = D_p D_l / [(1 − va)(D_p + (1 − √va) D_l)] : croît avec T ; le lumen (vapeur) accélère le transport par
    rapport à l'eau liée seule, sans dépasser la limite « lumen infiniment rapide » D_p / [(1 − va)(1 − √va)]."""
    p = prm.construire(config)
    tab = eau.table_selon(True)
    va = 1.0 - 365.0 / 1500.0
    d = [float(eau.diffusivite_transverse(0.10, T, va, 1500.0, p, tab, 200.0)) for T in (20.0, 60.0, 95.0, 150.0)]
    assert np.all(np.diff(d) > 0)
    for T, D in zip((20.0, 60.0, 95.0, 150.0), d):
        assert 0.0 < D <= float(eau.diffusivite_eau_liee(T, 0.10)) / ((1 - va) * (1 - math.sqrt(va))) * 1.001


def test_bilan_de_masse_d_eau_sans_perte(config):
    """À plateaux froids et sans temps, la pièce ne perd pas d'eau : le bilan d'eau du modèle est fermé."""
    e = coh.piece(T_plateaux_C=20.0, T_initiale_C=20.0, M0_pct=10.0)
    r = sim.simuler(e, config, segments=[{"type": "pose", "duree_s": 1.0}, {"type": "charge", "taux": 0.3, "vitesse_mm_min": 200.0}])
    w = r.poids_couches
    assert abs(((r.M_debut - r.fin["M_moyenne"][-1]) * w).sum()) < 5e-4


def test_retrait_reduit_l_epaisseur_seche(config):
    e = coh.piece(T_plateaux_C=170.0, M0_pct=16.0)
    c0 = copy.deepcopy(config)
    c0["modele"]["retrait"] = False
    assert sim.simuler(e, config).epaisseur_apres_mm < sim.simuler(e, c0).epaisseur_apres_mm + 0.02


def test_constantes_calibrees_documentees(config):
    """Toute constante a une source et une raison ; la calibration n'en ajuste que cinq (six avant la v6.6 : la raideur de la
    matrice en place vient désormais de la littérature)."""
    from densif6.configuration import parcourir
    noms = [p for et in config["projet"]["calibration"]["etapes"] for p in et["parametres"]]
    assert len(noms) == 5
    for ch, e in parcourir(config["materiau"]):
        assert e.get("source"), ch
        if e.get("etiquette") == "CAL" and not e.get("inactive"):
            assert e.get("raison") and ch in noms, ch
