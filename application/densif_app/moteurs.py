"""Accès aux deux moteurs : C++ (calcul) et Python de référence (comparaison). L'interface passe par ici."""
from __future__ import annotations

import time
from dataclasses import dataclass

from . import chemins


@dataclass
class Versions:
    application: str
    moteur_cpp: str | None
    modele_cpp: str | None
    reference_python: str | None
    erreur: str | None = None


def versions() -> Versions:
    from . import VERSION
    erreur, v_cpp, m_cpp, v_py = None, None, None, None
    try:
        import densif_core
        v_cpp, m_cpp = densif_core.version(), densif_core.version_modele()
    except ImportError as e:                       # moteur non compilé
        erreur = f"moteur C++ introuvable : {e}"
    try:
        chemins.activer_reference()
        import densif5
        v_py = densif5.VERSION
    except ImportError as e:
        erreur = (erreur + " ; " if erreur else "") + f"référence Python introuvable : {e}"
    return Versions(VERSION, v_cpp, m_cpp, v_py, erreur)


@dataclass
class Chrono:
    brique: str
    n: int
    repetitions: int
    t_cpp_s: float
    t_python_s: float
    ecart_max_rel: float

    @property
    def gain(self) -> float:
        return self.t_python_s / self.t_cpp_s if self.t_cpp_s > 0 else float("nan")


def comparer_tridiagonal(n: int = 41, repetitions: int = 2000) -> Chrono:
    """Même système (pas implicite de conduction) résolu par le C++ et par scipy (référence) ; temps et écart."""
    import numpy as np
    from scipy.linalg import solve_banded
    import densif_core
    rng = np.random.default_rng(0)
    G = rng.uniform(1e1, 1e3, n - 1)
    b = rng.uniform(1e3, 1e5, n)
    b[:-1] += G
    b[1:] += G
    a, c, d = np.r_[0.0, -G], np.r_[-G, 0.0], rng.uniform(1e5, 1e6, n)
    ab = np.zeros((3, n))
    ab[0, 1:], ab[1], ab[2, :-1] = -G, b, -G
    t0 = time.perf_counter()
    for _ in range(repetitions):
        x_cpp = densif_core.tridiagonal(a, b, c, d)
    t1 = time.perf_counter()
    for _ in range(repetitions):
        x_py = solve_banded((1, 1), ab, d)
    t2 = time.perf_counter()
    return Chrono("système tridiagonal (conduction)", n, repetitions, t1 - t0, t2 - t1,
                  float(np.max(np.abs(x_cpp / x_py - 1))))


# ---------------------------------------------------------------------------------------------------------------
# Données et configuration (lecture par le modèle de référence : Excel, courbes, JSON ; aucun calcul du modèle)
# ---------------------------------------------------------------------------------------------------------------
_CACHE: dict = {}


def configuration() -> dict:
    """Configuration de référence (reference_python/config, calibration E14)."""
    if "config" not in _CACHE:
        chemins.activer_reference()
        from densif5.configuration import charger_tout
        _CACHE["config"] = charger_tout()
    return _CACHE["config"]


def essais() -> list:
    """Essais utilisables (Excel et courbes de presse de la référence)."""
    if "essais" not in _CACHE:
        chemins.activer_reference()
        from densif5.donnees.chargement import charger_essais
        _CACHE["essais"] = [e for e in charger_essais(configuration(), journal=lambda *a: None) if e.utilisable]
    return _CACHE["essais"]


def libelle_essai(e) -> str:
    """Pièce désignée par ses conditions, code entre parenthèses (comme indicateurs.csv)."""
    return f"{e.etiquette(avec_code=False)} ({e.code})"


def simulation(essai, avec_maintien: bool = True):
    """Simulation C++ reprenable d'une pièce (charge + maintien) avec la configuration de référence."""
    import densif_core
    return densif_core.Simulation(essai, configuration(), avec_maintien=avec_maintien)


def duree_reference(essai, avec_maintien: bool = True) -> float:
    """Durée (s) du même calcul par le moteur Python de référence (comparaison seulement)."""
    chemins.activer_reference()
    from densif5.resolution import integrateur
    t0 = time.perf_counter()
    integrateur.simuler_charge(essai, configuration(), avec_maintien=avec_maintien)
    return time.perf_counter() - t0
