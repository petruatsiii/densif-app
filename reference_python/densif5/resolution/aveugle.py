"""E10 : prédiction à l'aveugle, scellée, puis comparaison avec les essais réalisés ensuite.

Démarche (validation la plus forte d'un modèle prédictif) :
 1. `python main.py aveugle -f plan.json` : pour chaque essai PRÉVU (données initiales, comme « simuler »), le modèle
    gelé (calibration de référence) prédit la courbe de chargement, le maintien, l'ouverture et le profil de densité,
    avec un intervalle à 95 %. Le dossier est SCELLÉ : empreinte SHA-256 des prédictions, de la configuration et du
    code, date et version. On envoie / archive ce dossier AVANT de faire les essais.
 2. Faire les essais. Ajouter dans chaque cas du plan « code_essai » = code de la pièce dans l'Excel.
 3. `python main.py comparer -f resultats/aveugle_...` : vérifie que le sceau est intact, puis compare les mesures
    aux prédictions (erreur, part des points dans l'intervalle à 95 %).
"""
from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
from pathlib import Path

import numpy as np

from ..analyse import incertitude
from ..calibration import courbes, ouverture
from ..configuration import RACINE, valeur
from . import integrateur

GRILLE_EPS = np.round(np.arange(0.01, 0.585, 0.01), 3)


def profil_densite(e, r) -> dict:
    """Profil de masse volumique anhydre prévu en fin de charge, couche par couche (sans élargissement latéral)."""
    eps = np.asarray(r.eps_couches[-1])
    n = len(eps)
    h0 = e.e0_mm / n
    z0 = (np.arange(n) + 0.5) * h0
    h = h0 * (1 - eps)
    z = np.cumsum(h) - 0.5 * h
    rho = e.rho0 / np.maximum(1 - eps, 1e-6)
    k = max(1, n // 10)
    return {"z0_mm": z0, "z_mm": z, "rho_kg_m3": rho,
            "rapport_faces_coeur": float(np.mean(np.r_[rho[:k], rho[-k:]]) / np.mean(rho[n // 2 - k // 2:n // 2 + k // 2 + 1]))}


def profil_densite_apres(e, etat: dict, config: dict) -> dict | None:
    """E11 : profil de masse volumique anhydre APRÈS la sortie (10 s), couche par couche : chaque couche rend sa
    propre recouvrance (pondérée par son humidité à l'ouverture). À comparer à une densitométrie de la pièce."""
    if etat.get("eps_couches") is None:
        return None
    o = integrateur.ouverture_couches(e, config, etat["h0_mm"], etat["eps_couches"], etat["M_couches"],
                                      etat["sigma_max_MPa"], etat["sigma_ouv_MPa"])
    h = o["h_couches_apres_mm"]
    z = np.cumsum(h) - 0.5 * h
    rho = o["rho_couches_apres_kg_m3"]
    n = len(rho)
    k = max(1, n // 10)
    return {"z_mm": z, "rho_kg_m3": rho, "epaisseur_mm": o["epaisseur_apres_mm"],
            "rapport_faces_coeur": float(np.mean(np.r_[rho[:k], rho[-k:]]) / np.mean(rho[n // 2 - k // 2:n // 2 + k // 2 + 1]))}


def predire_cas(e, config: dict, inc: dict | None = None) -> dict:
    inc = inc or incertitude.charger()
    dt_ = 0.01 if e.v_mm_min > 100 else None
    r = integrateur.simuler_charge(e, config, avec_maintien=e.t_maintien_min > 0, dt=dt_)
    eps_max = float(r.eps_bois.max())
    g = GRILLE_EPS[GRILLE_EPS <= eps_max - 0.005]
    s = np.interp(g, r.eps_bois, r.sigma_MPa)

    def sim(cfg):
        rr = integrateur.simuler_charge(e, cfg, dt=dt_)
        return rr.eps_bois, rr.sigma_MPa
    b = incertitude.bande_courbe(e, config, g, s, inc, sim)
    lam = valeur(config["materiau"], ouverture.CHEMIN_LAMBDA)
    so = ouverture.etat_ouverture_complet(e, config)
    oo = ouverture.ouverture_complete(e, so, config, lam)
    # incertitude des paramètres sur l'épaisseur finale (écart entre plis)
    ea = [ouverture.ouverture_complete(e, ouverture.etat_ouverture_complet(e, courbes._cfg_params(config, p)),
                                       config, lam)["epaisseur_apres_mm"] for p in inc.get("parametres_plis") or []]
    u_ea = float(np.sqrt(inc["e_apres_mm"] ** 2 + (np.std(ea, ddof=1) ** 2 if len(ea) > 1 else 0.0)))
    pd = profil_densite(e, r)
    out = {"eps": g.tolist(), "sigma_MPa": s.tolist(), "sigma_bas_MPa": b["bas"].tolist(),
           "sigma_haut_MPa": b["haut"].tolist(), "u_param_log10_max": float(np.max(b["u_param_log10"])) if len(g) else 0.0,
           "sigma_max_MPa": float(r.sigma_MPa[-1]), "epaisseur_min_mm": float(e.e0_mm - r.course_bois_mm[-1]),
           "ouverture": {"recouvrance_remontee_mm": oo["instantane_mm"], "recouvrance_suivi_mm": oo["differe_suivi_mm"],
                         "epaisseur_fin_suivi_mm": oo["epaisseur_fin_suivi_mm"], "epaisseur_apres_mm": oo["epaisseur_apres_mm"],
                         "epaisseur_apres_95pct_mm": [oo["epaisseur_apres_mm"] - incertitude.K95 * u_ea,
                                                      oo["epaisseur_apres_mm"] + incertitude.K95 * u_ea]},
           "densite": {"z_mm": pd["z_mm"].tolist(), "rho_kg_m3": pd["rho_kg_m3"].tolist(),
                       "rapport_faces_coeur": pd["rapport_faces_coeur"]}}
    pa = profil_densite_apres(e, so, config)
    if pa:
        out["densite_apres_sortie"] = {"z_mm": pa["z_mm"].tolist(), "rho_kg_m3": pa["rho_kg_m3"].tolist(),
                                       "rapport_faces_coeur": pa["rapport_faces_coeur"]}
    if r.t_maintien_s is not None:
        out["maintien"] = {"t_s": r.t_maintien_s.tolist(), "r": (r.sigma_maintien_MPa / r.sigma_MPa[-1]).tolist(),
                           "u_r": inc["maintien_r"]}
    return out


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def sceller(dossier: Path, version: str) -> Path:
    fich = {"predictions": dossier / "PREDICTIONS.json"}
    for c in ("materiau_peuplier.json", "modele.json", "projet.json", "calibration_reference.json", "incertitudes.json"):
        p = RACINE / "config" / c
        if p.exists():
            fich[f"config/{c}"] = p
    code = hashlib.sha256()
    for p in sorted((RACINE / "densif5").rglob("*.py")):
        code.update(p.read_bytes())
    s = {"date": dt.datetime.now().isoformat(timespec="seconds"), "version_modele": version,
         "empreintes_sha256": {k: _sha(p) for k, p in fich.items()}, "empreinte_code": code.hexdigest(),
         "_aide": "Sceau de la prédiction à l'aveugle. « comparer » vérifie que PREDICTIONS.json n'a pas été modifié."}
    p = dossier / "SCELLE.json"
    p.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def verifier_sceau(dossier: Path) -> tuple[bool, str]:
    s = json.loads((dossier / "SCELLE.json").read_text(encoding="utf-8"))
    ok = _sha(dossier / "PREDICTIONS.json") == s["empreintes_sha256"]["predictions"]
    return ok, (f"sceau du {s['date']} (modèle {s['version_modele']}) : "
                + ("INTACT" if ok else "ROMPU — PREDICTIONS.json a été modifié après le scellement"))


def comparer_cas(p: dict, e) -> dict:
    """Mesure de la pièce e contre la prédiction p (grille commune)."""
    c = e.courbe
    db = c.d_bois if c.d_bois is not None else c.d
    i0 = c.i_fin_charge
    em, sm = db[:i0 + 1] / e.e0_mm, c.F[:i0 + 1] / e.aire0_mm2
    g = np.array(p["eps"])
    g = g[g <= em.max() - 0.005]
    n = len(g)
    m = np.interp(g, em, sm)
    sp, lo, hi = (np.array(p[k][:n]) for k in ("sigma_MPa", "sigma_bas_MPa", "sigma_haut_MPa"))
    d = np.log10(np.maximum(sp, 1e-9) / np.maximum(m, 1e-9))
    out = {"rms_log10": float(np.sqrt(np.mean(d ** 2))), "biais_log10": float(np.mean(d)),
           "part_dans_intervalle": float(np.mean((m >= lo) & (m <= hi)))}
    if e.e_apres_mm is not None:
        a, b = p["ouverture"]["epaisseur_apres_95pct_mm"]
        out.update(e_apres_mesure_mm=e.e_apres_mm, e_apres_prevu_mm=p["ouverture"]["epaisseur_apres_mm"],
                   e_apres_dans_intervalle=bool(a <= e.e_apres_mm <= b))
    return out
