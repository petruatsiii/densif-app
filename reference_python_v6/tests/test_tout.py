"""Commande « tout » : sorties complètes depuis une validation (données synthétiques, sans calcul de modèle)."""
import numpy as np

from densif6.analyse import rapport_complet as rc


def test_nom_fichier_sur():
    n = rc._nom_fichier("H2 17.8 % · 130 °C (pièce à 95 °C) · 20 mm/min · maintien 5 min (D8a.2)")
    assert "/" not in n and "%" not in n and "(" not in n and "·" not in n
    assert "D8a.2" in n


def test_moyenne_sur_grille_commune():
    e1, e2 = np.linspace(0, 0.6, 50), np.linspace(0, 0.5, 40)
    C = [(e1, 2 * e1), (e2, 4 * e2)]
    g = rc._grille_commune(C)
    assert g[-1] <= 0.5 + 1e-12
    assert np.allclose(rc._moyenne(C, g), 3 * g)


def test_rms_log_nul_si_identique():
    a = np.array([1.0, 2.0, 3.0])
    assert rc._rms_log(a, a) == 0.0
