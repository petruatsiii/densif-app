"""Audit du v6 : diagnostics par pièce avec les constantes actuelles (aucune calibration).

Pour chaque pièce : écarts de la courbe par phase (élastique, coude, plateau, densification), maintien, ouverture,
perte d'eau prévue pendant l'essai contre perte mesurée ((m_avant − m_après)/m0), températures prévues.
Usage : python outils/audit_v6.py SORTIE.json [n_couches] [options JSON]
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from densif6.analyse import evaluation as ev  # noqa: E402
from densif6.configuration import charger_tout  # noqa: E402
from densif6.donnees.chargement import charger_essais  # noqa: E402
from densif6.mesure import indicateurs as ind  # noqa: E402
from densif6.resolution.simulation import config_avec  # noqa: E402

BANDES = {"elastique": (0.0, 0.03), "coude": (0.03, 0.10), "plateau": (0.10, 0.40), "densification": (0.40, 0.70)}
CONFIG = None


def _init(cfg):
    global CONFIG
    CONFIG = cfg


def _piece(e):
    cfg = CONFIG
    try:
        o = ev.evaluer_piece(e, cfg, garder=True)
    except Exception as x:  # noqa: BLE001
        return {"code": e.code, "erreur": repr(x)}
    r = o.pop("resultat")
    em, sm = ind.courbe_charge(e, cfg["projet"]["mesure"])
    ep, sp = np.asarray(o["eps"]), np.asarray(o["sigma"])
    bandes = {}
    for nom, (a, b) in BANDES.items():
        hi = min(b, em[-1], ep[-1])
        if hi - a < 0.01:
            continue
        g = np.linspace(max(a, 0.003), hi, 25)
        sm_g = np.interp(g, em, sm)
        sp_g = np.interp(g, ep, sp)
        ok = (sm_g > 0.02) & (sp_g > 0.02)
        if ok.sum() < 5:
            continue
        d = np.log10(sp_g[ok] / sm_g[ok])
        bandes[nom] = {"biais": float(d.mean()), "rms": float(np.sqrt((d ** 2).mean()))}
    # eau : couches lagrangiennes de même masse sèche par unité d'épaisseur initiale
    from densif6.resolution.simulation import maillage
    h0 = maillage(e.e0_mm, r.M.shape[1], cfg["projet"]["numerique"].get("maillage", "tchebychev"))
    w = h0 / h0.sum()
    js = [j for j, s in enumerate(r.segments) if s["type"] == "sortie"][-1]
    jc = [j for j, s in enumerate(r.segments) if s["type"] == "charge"][-1]
    M_fin = float((r.fin["M_moyenne"][js] * w).sum())
    M_ini = float((r.M[0] * w).sum())
    dM_prevu = 100 * (M_ini - M_fin)
    dM_mes = None
    if e.m_avant_g and e.m_apres_g and e.m0_g:
        dM_mes = 100 * (e.m_avant_g - e.m_apres_g) / e.m0_g
    Tfc = r.fin["T"][jc]
    out = {k: v for k, v in o.items() if not isinstance(v, (list, np.ndarray))}
    out.update(code=e.code, H=e.H, T=e.T_plateaux_C, v=e.v_mm_min, tm=e.t_maintien_min, M0=e.M0_pct, rho0=e.rho0,
               phase=e.phase, echantillon=e.echantillon, m0_etuve=bool(e.m0_etuve), bandes=bandes,
               dM_prevu_pts=dM_prevu, dM_mesure_pts=dM_mes, T_coeur_fin_charge=float(Tfc[len(Tfc) // 2]),
               T_moy_fin_charge=float((Tfc * w).sum()), M_coeur_fin_charge=float(100 * r.fin["M"][jc][len(Tfc) // 2]))
    return out


def lancer(essais, cfg, n_proc=2):
    with Pool(n_proc, initializer=_init, initargs=(cfg,)) as pool:
        return pool.map(_piece, essais, chunksize=1)


def charger(selection=None):
    cfg = charger_tout()
    E = charger_essais(cfg, lambda *a: None)
    E = [e for e in E if e.utilisable]
    if selection:
        E = [e for e in E if e.code in selection]
    return cfg, E


if __name__ == "__main__":
    sortie = Path(sys.argv[1])
    cfg, E = charger()
    if len(sys.argv) > 2 and sys.argv[2] != "-":
        cfg["projet"]["numerique"]["n_couches"] = int(sys.argv[2])
    if len(sys.argv) > 3:
        opts = json.loads(sys.argv[3])
        cfg = config_avec(cfg, opts.get("valeurs", {}))
        for k, v in opts.get("modele", {}).items():
            cfg["modele"][k] = v
        for k, v in opts.get("numerique", {}).items():
            cfg["projet"]["numerique"][k] = v
        for k, v in opts.get("protocole", {}).items():
            cfg["projet"]["protocole"][k] = v
        if opts.get("selection"):
            E = [e for e in E if e.code in opts["selection"]]
    L = lancer(E, cfg)
    sortie.write_text(json.dumps(L, indent=1, default=float), encoding="utf-8")
    print(f"{len(L)} pièces → {sortie}")
