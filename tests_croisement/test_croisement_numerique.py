"""Briques numériques : C++ contre scipy (utilisé par la référence Python). Tolérance : 1e-12 relatif."""
import numpy as np
import pytest
from scipy.linalg import solve_banded

import densif_core


def _systeme_conduction(n, rng):
    """Système du pas implicite de conduction de la référence (densif5/thermique/conduction_1d.py)."""
    C = rng.uniform(1e2, 1e4, n)
    G = rng.uniform(1e1, 1e3, n - 1)
    dt = 0.1
    diag = C / dt
    diag[:-1] += G
    diag[1:] += G
    diag[0] += 500.0
    diag[-1] += 20.0
    rhs = C / dt * rng.uniform(20, 170, n)
    return np.r_[0.0, -G], diag, np.r_[-G, 0.0], rhs


@pytest.mark.parametrize("n", [1, 2, 3, 21, 41, 200])
def test_tridiagonal_comme_scipy(n):
    rng = np.random.default_rng(n)
    a, b, c, d = _systeme_conduction(n, rng)
    ab = np.zeros((3, n))
    ab[0, 1:] = c[:-1]
    ab[1] = b
    ab[2, :-1] = a[1:]
    ref = solve_banded((1, 1), ab, d)
    x = densif_core.tridiagonal(a, b, c, d)
    assert np.allclose(x, ref, rtol=1e-12, atol=0)


def test_tridiagonal_tailles_incoherentes():
    with pytest.raises(ValueError):
        densif_core.tridiagonal([0.0], [1.0, 2.0], [0.0, 0.0], [1.0, 1.0])


def test_versions():
    import densif5
    assert densif_core.version_modele() == densif5.VERSION
