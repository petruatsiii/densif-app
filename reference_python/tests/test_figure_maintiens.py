"""E14c : la figure des maintiens en validation croisée se construit à partir des lignes de maintien des plis."""
import numpy as np

from densif5.analyse import figures


def test_figure_maintiens_validation_croisee(tmp_path):
    t = np.logspace(0, np.log10(600), 40)
    lignes = []
    for H in ("H0", "H1", "H2"):
        for T in (130.0, 170.0):
            r = 0.5 + 0.5 * np.exp(-t / 60)
            lignes.append({"groupe": (H, T), "t": t, "r_mesure": r, "r_prevu": r * 1.02, "rms": 0.01})
    f = figures.relaxation_prevue({"lignes": lignes}, tmp_path, "essai", "15_maintiens_validation_croisee.png")
    assert f.exists() and f.stat().st_size > 10_000
