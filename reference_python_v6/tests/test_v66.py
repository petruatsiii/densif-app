"""v6.6 : lois et constantes reprises de la littérature après lecture des textes (22/12/2026)."""
import copy
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outils"))

import coherence_v6 as coh  # noqa: E402

from densif6.physique import cellules, eau, paroi  # noqa: E402
from densif6.physique import parametres as prm  # noqa: E402
from densif6.physique.parametres import I  # noqa: E402
from densif6.resolution import simulation as sim  # noqa: E402


def _serie(Fo, milieu):
    n = np.arange(400)
    k = 2 * n + 1
    if milieu:
        return 4 / math.pi * np.sum((-1.0) ** n / k * np.exp(-k ** 2 * math.pi ** 2 * Fo))
    return 8 / math.pi ** 2 * np.sum(np.exp(-k ** 2 * math.pi ** 2 * Fo) / k ** 2)


def test_plaque_de_crank():
    """Moyenne et milieu d'une plaque séchée par ses deux faces : série complète retrouvée à 0.1 % près."""
    for Fo in (1e-4, 1e-3, 0.01, 0.049, 0.051, 0.1, 0.3, 1.0):
        assert abs(eau.reste_plaque(Fo) / _serie(Fo, False) - 1) < 1e-3
        assert abs(eau.coeur_plaque(Fo) / _serie(Fo, True) - 1) < 2e-3
    assert abs(eau.taux_coeur(0.7, 0.01) - math.pi ** 2) < 1e-9
    assert eau.taux_coeur(0.0, 1e-3) == 0.0                        # le milieu ne sent pas encore le bord
    assert abs(eau.part_bord(1.0) - 2 / math.pi) < 1e-6


def test_taux_cumule_redonne_la_solution():
    """Le séchage du milieu intégré pas à pas redonne la solution exacte (aucune dérive numérique)."""
    M, Fo = 1.0, 0.0
    for _ in range(500):
        M *= math.exp(-eau.taux_coeur(Fo, 1e-3) * 1e-3)
        Fo += 1e-3
    assert abs(M / _serie(Fo, True) - 1) < 5e-3


def test_exposants_de_densite(config):
    """Lois des cellules ouvertes : réseau et flambement en ρr², charnières en ρr^1.5."""
    p = prm.construire(config)
    assert p[I["C_el"]] == 0.05 and p[I["C_pl"]] == 0.3
    a, b = 0.20, 0.30
    f = lambda rr, sys_, EN: cellules.proprietes(0.2, rr, 1e9, EN, sys_, 0.1, 100.0, 1e9, p)[0]
    assert abs(math.log(f(b, 100.0, 1e-9) / f(a, 100.0, 1e-9)) / math.log(b / a) - 1.5) < 0.01
    assert abs(math.log(f(b, 1e-9, 500.0) / f(a, 1e-9, 500.0)) / math.log(b / a) - 2.0) < 0.01


def test_modules_en_place_publies(config):
    """À 12 % d'eau et 20 °C, la matrice du modèle a les modules de Bergander & Salmén 2002 (tab. I) : 2.0 et 2.45 GPa."""
    from densif6.physique.transition_vitreuse import tg_hemicelluloses_C, tg_lignine_C
    p = prm.construire(config)
    s = lambda E, tg: p[I[E]] * math.exp(-p[I["s_g"]] * (20.0 - tg(0.12, p) - p[I["Tref_star"]]))
    assert abs(s("EL_g", tg_lignine_C) - 2000.0) < 40.0
    assert abs(s("EH_g", tg_hemicelluloses_C) - 2450.0) < 60.0


def test_bords_secs_comptes_dans_la_masse(config):
    """Les bords secs augmentent l'eau perdue ; le milieu de la pièce garde son humidité pendant la charge."""
    e = coh.piece(T_plateaux_C=130.0, T_initiale_C=95.0, M0_pct=19.0)
    c0 = copy.deepcopy(config)
    c0["modele"]["diffusion_temps_courts"] = False
    r, r0 = sim.simuler(e, config), sim.simuler(e, c0)
    w = r.poids_couches
    perte = lambda q: float(((q.M_debut - q.fin["M_moyenne"][-1]) * w).sum())
    assert perte(r) > perte(r0)
    jc = [s["type"] for s in r.segments].index("charge")
    assert r.fin["M"][jc][len(w) // 2] > 0.99 * 0.19
    assert np.all(r.fin["M_moyenne"] <= r.fin["M"] + 1e-12)
