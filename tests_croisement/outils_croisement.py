"""Outils communs aux tests de croisement C++ / Python."""
import copy

import numpy as np

import densif_core
from densif5.configuration import charger_tout
from densif5.thermique import conditions_limites as cl

RTOL = 1e-9          # bloc isolé : 1e-9 relatif (PLAN.md, « Tolérances »)
ATOL = 1e-12         # plancher absolu pour les valeurs qui passent par zéro


def proche(cpp, ref, rtol=RTOL, atol=ATOL):
    cpp, ref = np.asarray(cpp, float), np.asarray(ref, float)
    if ref.ndim == 0 and cpp.ndim > 0:       # la référence renvoie parfois un zéro scalaire (ex. biot = 0)
        ref = np.broadcast_to(ref, cpp.shape)
    np.testing.assert_array_equal(np.isinf(cpp), np.isinf(ref))
    fini = np.isfinite(ref)
    np.testing.assert_allclose(cpp[fini], ref[fini], rtol=rtol, atol=atol)


def ecart_relatif_max(cpp, ref):
    cpp, ref = np.asarray(cpp, float), np.asarray(ref, float)
    return float(np.max(np.abs(cpp - ref) / np.maximum(np.abs(ref), 1e-300)))


def config_de_reference():
    return charger_tout()


def variante(config, modele=None, materiau=None):
    """Copie de la configuration avec des choix de lois (modele) ou des valeurs matériau modifiés.
    materiau : {"chemin.pointé": valeur} (remplace le champ 'valeur' s'il existe)."""
    c = copy.deepcopy(config)
    for cle, v in (modele or {}).items():
        obj = c["modele"]
        *chemin, fin = cle.split(".")
        for k in chemin:
            obj = obj.setdefault(k, {})
        obj[fin] = v
    for cle, v in (materiau or {}).items():
        obj = c["materiau"]
        *chemin, fin = cle.split(".")
        for k in chemin:
            obj = obj[k]
        if isinstance(obj.get(fin), dict):
            obj[fin]["valeur"] = v
        else:
            obj[fin] = {"valeur": v}
    return c


def cl_cpp(c):
    """Condition aux limites Python (densif5) → C++."""
    if isinstance(c, cl.Contact):
        return densif_core.ConditionLimite.contact(c.T_ext_C, c.resistance_m2K_W)
    if isinstance(c, cl.Convection):
        return densif_core.ConditionLimite.convection(c.T_ext_C, c.h_W_m2K)
    return densif_core.ConditionLimite.adiabatique(c.T_ext_C)


def plaque_cpp(p):
    """Copie C++ d'une densif5.thermique.conduction_1d.Plaque."""
    q = densif_core.Plaque.uniforme(1.0, p.rho0, 0.0, 0.0, len(p.T_C))
    q.h0_mm, q.h_mm, q.M, q.T_C = p.h0_mm, p.h_mm, p.M, p.T_C
    return q


CHAMPS_VECTEURS = ("E", "sc", "eD", "b_dens", "ep_voisin", "p_pores", "p_pores_prec", "d_ms", "d_libre", "E_r")
CHAMPS_SCALAIRES = ("m", "D", "delta", "rho_rel", "alpha", "dispersion", "loi", "beta", "eps_t", "pic", "l_bande_mm",
                    "fermeture_lumens")


def etats_cpp(et):
    """Copie C++ d'un densif5.mecanique.couches_serie.EtatsCouches."""
    c = densif_core.EtatsCouches()
    for k in CHAMPS_VECTEURS:
        v = getattr(et, k, None)
        setattr(c, k, None if v is None else np.broadcast_to(np.asarray(v, float), np.shape(et.E)))
    for k in CHAMPS_SCALAIRES:
        setattr(c, k, getattr(et, k))
    return c


def comparer_etats(c, et):
    for k in CHAMPS_VECTEURS:
        v = getattr(et, k, None)
        if v is None:
            assert getattr(c, k) is None, k
        else:
            proche(getattr(c, k), np.broadcast_to(np.asarray(v, float), np.shape(et.E)))
    for k in CHAMPS_SCALAIRES:
        assert getattr(c, k) == getattr(et, k), k
