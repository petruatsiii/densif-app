"""Module d'Young TRANSVERSE de la paroi cellulaire, Es(T, M), depuis ses constituants.

1. Chaque polymère amorphe (hémicelluloses, lignine) a son propre T* = T - Tg(M) (Kwei).
   Son module passe d'un plateau vitreux E_g à un plateau caoutchoutique E_r :
       ln E = ln E_r + (ln E_g(T*) - ln E_r) · S(T*),   S = 1 / (1 + exp(T*/w))
   🟠 [PROP] forme sigmoïde en log (allure classique d'une transition vitreuse en DMA) ;
   E_g(T*) = E_g,réf · exp(s (T* - T*_réf)) : plastification lente à l'état vitreux,
   s 🟣 [DER] des deux points de Cousins (1976) pour la lignine.
   Valeurs : 🔵 Cousins 1976 (lignine), Cousins 1978 (hémicelluloses).
2. Matrice = hémicelluloses + lignine. ⚪ en série (Reuss) par défaut : le plus mou domine,
   ce qui rejoint Bergander & Salmén (2002) : le transverse est surtout piloté par les
   hémicelluloses. Option « voigt » (en parallèle) pour encadrer.
3. Fibrilles de cellulose (non ramollies) dans la matrice, module transverse par
   Halpin-Tsai, ξ = 2 (🔵 Halpin & Kardos 1976).
→ Loi « constituants » (E2) : aucun paramètre calibré, mais niveau 0 trop mou à chaud (×5 à ×100) :
  les polymères isolés ne se comportent pas comme dans la paroi.

Loi « en_place » (E2b, choix par défaut, config/modele.json → paroi.loi) :
   ln Es = ln E_r + (ln Es_g(T*) − ln E_r) · S(T*),   S = 1/(1 + exp(T*/w)),
   Es_g(T*) = Es_v · exp(s (T* − T*_ref))   (branche vitreuse, plastification),
   E_r = r · Es_g(0)                          (plancher caoutchoutique constant au-dessus de Tg).
   T* de la transition choisie (lignine par défaut). Es_v, r, w : 🟢 [CAL] sur les courbes de presse
   seulement, bornés par leur plage de littérature ; s : 🟣 (même plastification vitreuse que la lignine
   isolée, Cousins 1976).
Unités : MPa, °C, %.
"""
from __future__ import annotations

import numpy as np

from ..configuration import valeur
from . import tg

CLES_TG = {"lignine": "tg_lignine", "hemicelluloses": "tg_hemicelluloses"}


def fractions_volumiques(mat: dict) -> dict:
    f = {c: valeur(mat, f"composition.{c}") for c in ("cellulose", "hemicelluloses", "lignine")}
    s = sum(f.values())
    return {c: v / s for c, v in f.items()}


def module_constituant(T_C, M_pct, constituant: str, mat: dict, modele: dict):
    """E (MPa) d'un polymère amorphe à la température T et à l'humidité du bois M."""
    c = "constituants"
    if constituant == "lignine":
        E_g_ref, E_r = valeur(mat, f"{c}.lignine_E_sec_MPa"), valeur(mat, f"{c}.lignine_E_caoutchouc_MPa")
        M_ref = valeur(mat, f"{c}.reference_mesures.M_lignine_pct")
    elif constituant == "hemicelluloses":
        E_g_ref, E_r = valeur(mat, f"{c}.hemicelluloses_E_sec_MPa"), valeur(mat, f"{c}.hemicelluloses_E_caoutchouc_MPa")
        M_ref = valeur(mat, f"{c}.reference_mesures.M_hemicelluloses_pct")
    else:
        raise ValueError(f"constituant amorphe inconnu : {constituant}")
    T_ref = valeur(mat, f"{c}.reference_mesures.T_C")
    Ts_ref = T_ref - tg.Tg(M_ref, constituant, mat, modele)
    Ts = np.asarray(T_C, float) - tg.Tg(M_pct, constituant, mat, modele)
    s, w = valeur(mat, f"{c}.pente_vitreuse_par_C"), valeur(mat, f"{c}.largeur_transition_C")
    lnEg = np.log(E_g_ref) + s * (Ts - Ts_ref)
    S = 1.0 / (1.0 + np.exp(np.clip(Ts / w, -60, 60)))
    lnE = np.log(E_r) + (np.maximum(lnEg, np.log(E_r)) - np.log(E_r)) * S
    return np.exp(lnE)


def halpin_tsai(E_f, E_m, phi, xi):
    r = E_f / E_m
    eta = (r - 1.0) / (r + xi)
    return E_m * (1.0 + xi * eta * phi) / (1.0 - eta * phi)


def module_matrice(E_h, E_l, f_h, f_l, mode: str):
    a, b = f_h / (f_h + f_l), f_l / (f_h + f_l)
    if mode == "reuss":
        return 1.0 / (a / E_h + b / E_l)
    if mode == "voigt":
        return a * E_h + b * E_l
    raise ValueError(f"matrice inconnue : {mode} (reuss ou voigt)")


def pente_vitreuse_en_place(mat: dict, params: dict | None = None) -> float:
    """d ln Es / dT* sous Tg pour la paroi EN PLACE (négative). E4f : ramollissement_vitreux_par_C (calibré)."""
    c = mat["paroi_en_place"]
    if "ramollissement_vitreux_par_C" in c:
        return -float((params or {}).get("s_v", c["ramollissement_vitreux_par_C"]["valeur"]))
    return float(c["pente_vitreuse_par_C"]["valeur"])


def module_paroi_en_place(T_C, M_pct, mat: dict, modele: dict, params: dict | None = None):
    """Es transverse (MPa), loi en place. params : surcharge {Es_v_MPa, r, w_C} (calibration)."""
    c = "paroi_en_place"
    p = params or {}
    Es_v = p.get("Es_v_MPa", valeur(mat, f"{c}.Es_v_MPa"))
    r = p.get("r", valeur(mat, f"{c}.r"))
    w = p.get("w_C", valeur(mat, f"{c}.w_C"))
    s = pente_vitreuse_en_place(mat, p)                  # E4f : pente vitreuse calibrée
    trans = mat[c].get("transition", "lignine")
    cle = tg.CLES_TG[trans] if hasattr(tg, "CLES_TG") else ("tg_lignine" if trans == "lignine" else "tg_hemicelluloses")
    # Tg sèche de la lignine EN PLACE (paroi_en_place.Tg_sec_C, calibrable) ; à défaut, valeur de la lignine isolée
    Tg_sec = p.get("Tg_sec_C", mat[c]["Tg_sec_C"]["valeur"] if "Tg_sec_C" in mat[c] else valeur(mat, f"{cle}.Tg_sec_C"))
    k_kw = p.get("k_lig", mat[c]["k_lignine_en_place"]["valeur"] if "k_lignine_en_place" in mat[c] else valeur(mat, f"{cle}.k"))
    Tg = tg.kwei(tg.fraction_eau(M_pct), Tg_sec, valeur(mat, "eau.Tg_C"), k_kw, valeur(mat, f"{cle}.q"))
    Ts = np.asarray(T_C, float) - Tg
    Tref = valeur(mat, f"{c}.T_star_ref_C")
    lnEg = np.log(Es_v) + s * (Ts - Tref)                 # branche vitreuse (plastification)
    # E4b : au-dessus de Tg, pente supplémentaire s_r (transition vitreuse → caoutchoutique), raccord lisse
    s_r = p.get("s_r", mat[c].get("pente_transition_par_C", {}).get("valeur", 0.0))
    if s_r > 0:
        wt = mat[c].get("largeur_transition_C", {}).get("valeur", 5.0)
        lnEg = lnEg - s_r * wt * np.logaddexp(0.0, Ts / wt)
    lnEr = np.log(r) + np.log(Es_v) + s * (0.0 - Tref)    # plancher caoutchoutique = r × module à Tg (constant)
    if r >= 1.0:                                          # pas de plancher : exponentielle pure (E2b, E3)
        return np.exp(lnEg)
    S = 1.0 / (1.0 + np.exp(np.clip(Ts / w, -60, 60)))
    return np.exp(lnEr + (np.maximum(lnEg, lnEr) - lnEr) * S)


def module_paroi(T_C, M_pct, mat: dict, modele: dict, params: dict | None = None) -> dict:
    """Es transverse (MPa) selon la loi choisie (config/modele.json → paroi.loi)."""
    if modele.get("paroi", {}).get("loi", "constituants") == "en_place":
        return {"Es_MPa": module_paroi_en_place(T_C, M_pct, mat, modele, params)}
    return module_paroi_constituants(T_C, M_pct, mat, modele)


def module_paroi_constituants(T_C, M_pct, mat: dict, modele: dict) -> dict:
    """Es transverse (MPa) et détail des constituants."""
    f = fractions_volumiques(mat)
    E_h = module_constituant(T_C, M_pct, "hemicelluloses", mat, modele)
    E_l = module_constituant(T_C, M_pct, "lignine", mat, modele)
    E_m = module_matrice(E_h, E_l, f["hemicelluloses"], f["lignine"], modele.get("paroi", {}).get("matrice", "reuss"))
    E_c = valeur(mat, "constituants.cellulose_E_transverse_MPa")
    Es = halpin_tsai(E_c, E_m, f["cellulose"], valeur(mat, "constituants.halpin_tsai_xi"))
    return {"Es_MPa": Es, "E_matrice_MPa": E_m, "E_hemicelluloses_MPa": E_h, "E_lignine_MPa": E_l}
