"""Données : lecture identique au v5, humidité par pièce (décision v6)."""
from collections import defaultdict


def test_pieces_phase_A(essais):
    A = [e for e in essais if e.utilisable and e.phase == "A" and e.v_mm_min == 20]
    assert len(A) == 54


def test_humidite_par_piece(essais):
    G = defaultdict(set)
    for e in essais:
        if e.utilisable and e.H in ("H1", "H2") and not e.m0_etuve:
            G[e.echantillon].add(round(e.M0_pct, 3))
    assert any(len(v) > 1 for v in G.values())     # pas de moyenne par échantillon


def test_temperature_T1_corrigee(essais):
    assert all(e.T_plateaux_C in (130.0, 170.0) for e in essais if e.utilisable and e.phase == "A")
