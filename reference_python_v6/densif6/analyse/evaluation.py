"""Évaluation d'un modèle sur des pièces : mêmes grandeurs et mêmes définitions que la validation du v5 (E14).

Pour chaque pièce, UNE simulation de l'essai entier depuis ses conditions initiales, puis :
  courbe      log10(σ_prévu/σ_mesuré) sur 28 points de ε = 0.005 à min(0.55, fin des deux courbes) (grille du v5 :
              un tiers des points avant ε = 0.05), RMS et biais ; critères de forme (mesure/forme.py, copie du v5) ;
  maintien    r(t) = F(t)/F(fin de charge), 15 instants de 1 s à min(600 s, durée − 1 s), RMS sur r ;
  ouverture   épaisseur après sortie (pied à coulisse, 10 s), recouvrance pendant la remontée (« instantanée ») et
              pendant le suivi de 60 s (« différée »), courbe du suivi (12 instants), force pendant la remontée.
Le calcul des pièces est réparti sur les cœurs disponibles.
"""
from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from ..mesure import forme
from ..mesure import indicateurs as ind
from ..resolution import simulation as sim

T_GRILLE_SUIVI = np.array([0.5, 1, 2, 3, 5, 7, 10, 15, 20, 30, 45, 59])


def grille(lo: float, hi: float, n: int) -> np.ndarray:
    k = n // 3
    return np.concatenate([np.linspace(lo, 0.05, k, endpoint=False), np.linspace(0.05, hi, n - k)])


def relaxation_mesuree(e, g):
    c = e.courbe
    i0, i1 = c.i_fin_charge, c.i_ouverture
    t = c.t[i0:i1 + 1] - c.t[i0]
    return np.interp(g, t, c.F[i0:i1 + 1] / c.F[i0])


def a_maintien(e) -> bool:
    return e.t_maintien_min > 0 and e.courbe is not None and e.courbe.duree_maintien_s > 30.0


def grille_maintien(e, t_max=600.0):
    return np.logspace(0.0, np.log10(min(t_max, e.courbe.duree_maintien_s - 1.0)), 15)


def mesures_ouverture(e) -> dict | None:
    """Recouvrances mesurées par la presse (copie de la définition du v5, calibration/ouverture.mesures)."""
    c = e.courbe
    if c is None or not getattr(c, "suivi_valide", False):
        return None
    db = c.d_bois if c.d_bois is not None else c.d
    i1, i2 = c.i_ouverture, c.i_suivi
    ins, dele = float(db[i1] - db[i2]), float(db[i2] - db[-1])
    if abs(dele) > 3.0 or ins < 0:
        return None
    ts = c.t[i2:] - c.t[i2]
    if ts[-1] < 59:
        return None
    return {"instantane_mm": ins, "differe_mm": dele, "t": ts, "delta": db[i2] - db[i2:],
            "rem_d": db[i1] - db[i1:i2 + 1], "rem_F": c.F[i1:i2 + 1]}


def evaluer_piece(e, config: dict, parties=("courbe", "maintien", "ouverture"), garder=False) -> dict:
    proj = config["projet"]
    cal = proj["calibration"]
    segs = sim.protocole_standard(e, proj)
    if "ouverture" not in parties:
        fin = "maintien" if "maintien" in parties else "charge"
        segs = segs[:[s["type"] for s in segs].index(fin) + 1]
    r = sim.simuler(e, config, segments=segs)
    out = {"code": e.code, "conditions": e.etiquette(avec_code=False), "groupe": (e.H, e.T_plateaux_C),
           "H": e.H, "T": e.T_plateaux_C, "t_maintien_min": e.t_maintien_min, "phase": e.phase,
           "replicat": e.replicat}
    eps_p, sig_p = r.charge
    if "courbe" in parties:
        eps_m, sig_m = ind.courbe_charge(e, proj["mesure"])
        lo, hi = cal["eps"]
        g = grille(lo, min(hi, eps_p[-1] - 1e-3, eps_m[-1]), cal["n_points_courbe"])
        d = np.log10(np.maximum(np.interp(g, eps_p, sig_p), 1e-6) / np.interp(g, eps_m, sig_m))
        out.update(ecarts_courbe=d, rms_log=float(np.sqrt(np.mean(d ** 2))), biais_log=float(np.mean(d)),
                   forme=forme.ecarts_forme(eps_p, sig_p, eps_m, sig_m, proj["indicateurs"]),
                   eps=eps_p, sigma=sig_p)
    if "maintien" in parties and a_maintien(e):
        g = grille_maintien(e, cal["t_max_maintien_s"])
        tm, sm = r.maintien
        rp, rm = np.interp(g, tm, sm / sm[0]), relaxation_mesuree(e, g)
        out.update(t_maintien=g, r_prevu=rp, r_mesure=rm, maintien_rms=float(np.sqrt(np.mean((rp - rm) ** 2))),
                   maintien_biais=float(np.mean(rp - rm)))
    if "ouverture" in parties:
        o = r.ouverture(e.aire0_mm2)
        out.update(e_apres_prevu_mm=o["e_apres_mm"], e_apres_mesure_mm=e.e_apres_mm,
                   ecart_mm=(o["e_apres_mm"] - e.e_apres_mm) if e.e_apres_mm else None,
                   instantane_prevu_mm=o["instantane_mm"], differe_prevu_mm=o["differe_mm"], r_ouv=o["r_ouv"],
                   suivi_t=o["suivi_t"], suivi_delta=o["suivi_delta"], rem_d=o["rem_d"], rem_F=o["rem_F"])
        m = mesures_ouverture(e)
        if m:
            out.update(instantane_mesure_mm=m["instantane_mm"], differe_mesure_mm=m["differe_mm"])
            pred = np.interp(T_GRILLE_SUIVI, o["suivi_t"], o["suivi_delta"])
            out["suivi_rms_mm"] = float(np.sqrt(np.mean((pred - np.interp(T_GRILLE_SUIVI, m["t"], m["delta"])) ** 2)))
            dmax = min(m["rem_d"][-1], o["rem_d"][-1])
            if dmax > 0.05 and len(o["rem_d"]) > 1:
                gg = np.linspace(0, dmax, 15)
                Fm = np.interp(gg, m["rem_d"], m["rem_F"])
                Fp = np.interp(gg, o["rem_d"], o["rem_F"])
                ok = (Fm > 50) & (Fp > 50)
                if ok.sum() > 3:
                    out["remontee_rms_log"] = float(np.sqrt(np.mean(np.log10(Fp[ok] / Fm[ok]) ** 2)))
        # bilan d'eau : perte pendant l'essai (points d'humidité), pesées « avant » et « après » (10 s après la sortie)
        if e.m_avant_g and e.m_apres_g and e.m0_g:
            w = r.poids_couches
            out.update(eau_prevue_pts=100.0 * float(((r.M_debut - r.fin["M_moyenne"][-1]) * w).sum()),
                       eau_mesuree_pts=100.0 * (e.m_avant_g - e.m_apres_g) / e.m0_g)
    if garder:
        out["resultat"] = r
    return out


def _travail(args):
    e, config, parties, garder = args
    return evaluer_piece(e, config, parties, garder)


def n_coeurs() -> int:
    return max(1, int(os.environ.get("DENSIF6_COEURS", os.cpu_count() or 1)))


_POOL = None


def pool():
    global _POOL
    if _POOL is None and n_coeurs() > 1:
        _POOL = ProcessPoolExecutor(n_coeurs())
    return _POOL


def evaluer(essais, config: dict, parties=("courbe", "maintien", "ouverture"), garder=False, avancement=None) -> list[dict]:
    """Évalue chaque pièce (en parallèle si plusieurs cœurs)."""
    taches = [(e, config, parties, garder) for e in essais]
    P = pool()
    out = []
    if P is None or garder:
        for t in taches:
            out.append(_travail(t))
            if avancement:
                avancement.pas(t[0].code)
        return out
    for o in P.map(_travail, taches, chunksize=max(1, len(taches) // (4 * n_coeurs()))):
        out.append(o)
        if avancement:
            avancement.pas(o["code"])
    return out


def rms(x):
    x = [v for v in x if v is not None and np.isfinite(v)]
    return float(np.sqrt(np.mean(np.square(x)))) if x else float("nan")


def synthese(lignes: list[dict]) -> dict:
    """Erreurs globales, définies comme dans le rapport du v5."""
    s = {"n": len(lignes),
         "courbe_rms_log": rms([o.get("rms_log") for o in lignes]),
         "courbe_biais_log": float(np.mean([o["biais_log"] for o in lignes if "biais_log" in o])) if lignes else float("nan"),
         "maintien_rms": float(np.mean([o["maintien_rms"] for o in lignes if "maintien_rms" in o]))
         if any("maintien_rms" in o for o in lignes) else float("nan"),
         "e_apres_rms_mm": rms([o.get("ecart_mm") for o in lignes]),
         "e_apres_biais_mm": float(np.mean([o["ecart_mm"] for o in lignes if o.get("ecart_mm") is not None]))
         if any(o.get("ecart_mm") is not None for o in lignes) else float("nan"),
         "instantane_rms_mm": rms([o["instantane_prevu_mm"] - o["instantane_mesure_mm"] for o in lignes
                                   if "instantane_mesure_mm" in o]),
         "differe_rms_mm": rms([o["differe_prevu_mm"] - o["differe_mesure_mm"] for o in lignes if "differe_mesure_mm" in o]),
         "suivi_rms_mm": rms([o.get("suivi_rms_mm") for o in lignes]),
         "remontee_rms_log": rms([o.get("remontee_rms_log") for o in lignes])}
    de = [o["eau_prevue_pts"] - o["eau_mesuree_pts"] for o in lignes if "eau_mesuree_pts" in o]
    s["eau_biais_pts"] = float(np.mean(de)) if de else float("nan")
    s["eau_rms_pts"] = rms(de)
    fl = [o for o in lignes if "forme" in o]
    if fl:
        s["forme"] = forme.synthese(fl)
    return s
