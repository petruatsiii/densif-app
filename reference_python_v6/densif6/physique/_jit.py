"""Compilation Numba si disponible (vitesse proche du C++), sinon Python pur (beaucoup plus lent, mêmes résultats)."""
try:
    from numba import njit as _njit

    def jit(f):
        return _njit(cache=False, fastmath=False)(f)

    NUMBA = True
except ImportError:  # pragma: no cover
    def jit(f):
        return f

    NUMBA = False
