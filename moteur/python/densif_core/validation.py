"""Validation croisée par réplicat (main.py valider de la référence) : toutes les simulations en C++.

Pour chaque réplicat r de la phase A : calibration sur les autres réplicats, prévision des pièces du réplicat r
(planches jamais vues) ; puis calibration sur toute la phase A, prévision des autres phases (s'il y en a à la
vitesse de calibration). Chaque pli reproduit cmd_valider (reference_python/main.py) :
  1. courbes : ``Calibration.calibrer`` (Levenberg-Marquardt C++) sur les pièces de calibration ;
  2. courbes des pièces test : ``Calibration.evaluer`` (RMS et biais en log10 σ, critères de forme) ;
  3. maintiens des pièces test : ``Calibration.relaxations`` contre la relaxation mesurée ;
  4. ouverture : constantes φ, τ, β, p ajustées sur les courbes d'ouverture MESURÉES des pièces de calibration
     (ouverture.calibrer_complete de la référence : aucune simulation), λ et M_c (``calibrer_ouverture``, C++),
     épaisseur après sortie et courbes d'ouverture prévues des pièces test (``etats_ouverture`` et
     ``ouverture_complete``, C++) ;
  5. essais complets (protocole standard, ``simuler_cycles``) des pièces test, pour les figures.

Le traitement des MESURES (courbe de charge mesurée, relaxation mesurée, recouvrances mesurées, découpage en
plis, critères de forme) reprend les fonctions de la référence (densif5) : ce sont des lectures de données, pas
des calculs du modèle. Le dossier reference_python doit être dans sys.path.
Pas de figures ni de rapport ici (application, J6) ; rien n'est écrit dans la configuration.
"""
from __future__ import annotations

import copy
import time

import numpy as np

from . import _noyau as _c


def _densif5():
    try:
        from densif5.analyse import forme, indicateurs
        from densif5.calibration import courbes, decoupage, maintien, ouverture
    except ImportError as exc:      # pragma: no cover - message pour l'utilisateur
        raise ImportError("densif_core.validation : le modèle de référence (dossier reference_python) doit être "
                          "dans sys.path pour lire les mesures") from exc
    return forme, indicateurs, courbes, decoupage, maintien, ouverture


def _rms(x) -> float:
    x = np.asarray(list(x), float)
    return float(np.sqrt(np.mean(np.square(x)))) if len(x) else float("nan")


def _entree_ou_creer(mat: dict, chemin: str) -> dict:
    """Entrée de configuration (créée vide si absente), comme main._entree_ou_creer."""
    d = mat
    for p in chemin.split("."):
        d = d.setdefault(p, {})
    d.setdefault("valeur", 0.0)
    return d


def lignes_essais(config: dict, journal=None) -> list[dict]:
    """Lignes minimales (essai, code, conditions, vitesse) des essais utilisables, comme exploration.explorer."""
    from densif5.donnees.chargement import charger_essais
    essais = charger_essais(config, journal or (lambda *a: None))
    return [{"essai": e, "code": e.code, "conditions": e.etiquette(avec_code=False), "v_mm_min": e.v_mm_min,
             "phase": e.phase} for e in essais if e.utilisable]


def donnees_mesurees(lignes: list[dict], config: dict, conjointe: bool) -> list[dict]:
    """Mesures de chaque pièce pour ``Calibration`` : courbe de charge mesurée et, si la pièce a un maintien, la
    relaxation mesurée sur la grille des maintiens. conjointe : maintiens comptés dans les résidus (calibration)."""
    _, ind, courbes, _, mt, _ = _densif5()
    w = courbes.poids_maintiens(config)
    out = []
    for l in lignes:
        e = l["essai"]
        em, sm = ind.courbe_charge(e, config["projet"]["mesure"])
        d = {"essai": e, "eps_mes": em, "sig_mes": sm,
             "maintien": bool(conjointe and w > 0 and courbes.a_un_maintien(e))}
        if mt.avec_maintien([l]):
            g = mt.grille_temps(e, mt.t_max_s(config))
            d["grille_maintien"], d["r_mes"] = g, mt.relaxation_mesuree(e, g)
        out.append(d)
    return out


def config_du_pli(config: dict, params: dict, k_o: dict | None = None, M_c: float | None = None,
                  lam: float | None = None) -> dict:
    """Configuration du pli (courbes._cfg_params + constantes d'ouverture E9, M_c et λ), comme cmd_valider."""
    _, _, courbes, _, _, ov = _densif5()
    cfg = courbes._cfg_params(config, params)
    if k_o is not None:
        for nm, ch in ov.CHEMINS_E9.items():
            _entree_ou_creer(cfg["materiau"], ch)["valeur"] = k_o[nm]
    if M_c is not None:
        _entree_ou_creer(cfg["materiau"], ov.CHEMIN_MC)["valeur"] = M_c
    if lam is not None:
        _entree_ou_creer(cfg["materiau"], ov.CHEMIN_LAMBDA)["valeur"] = lam
    return cfg


def _ligne_ouverture(e, s_: dict, o: dict, ov) -> dict:
    """Une ligne de ouverture.evaluer (prévu C++, mesuré lu sur la courbe de presse)."""
    ep = o["epaisseur_apres_mm"]
    row = {"code": e.code, "T": e.T_plateaux_C, "H": e.H, "t_maintien_min": e.t_maintien_min,
           "e_apres_prevu_mm": ep, "e_apres_mesure_mm": e.e_apres_mm, "r_ouv": s_["r_ouv"],
           "u_bois_mm": s_["u_bois_mm"], "ecart_mm": ep - e.e_apres_mm,
           "e_sans_recouvrance_mm": e.e0_mm - s_["u_bois_mm"]}
    m = ov.mesures(e)
    if m:
        T = ov.T_GRILLE_SUIVI
        row.update(instantane_prevu_mm=o["instantane_mm"], instantane_mesure_mm=m["instantane_mm"],
                   differe_prevu_mm=o["differe_suivi_mm"], differe_mesure_mm=m["differe_mm"])
        row["suivi_rms_mm"] = float(np.sqrt(np.mean((np.interp(T, o["suivi_t_s"], o["suivi_delta_mm"] - o["instantane_mm"])
                                                     - np.interp(T, m["t"], m["delta"])) ** 2)))
        dmax = min(m["rem_d"][-1], o["remontee_delta_mm"][-1])
        if dmax > 0.05 and len(o["remontee_delta_mm"]) > 1:
            g = np.linspace(0, dmax, 15)
            Fm = np.interp(g, m["rem_d"], m["rem_F"])
            Fp = np.interp(g, o["remontee_delta_mm"], o["remontee_F_N"])
            ok = (Fm > 50) & (Fp > 50)
            if ok.sum() > 3:
                row["remontee_rms_log"] = float(np.sqrt(np.mean(np.log10(Fp[ok] / Fm[ok]) ** 2)))
    return row


def synthese_ouverture(out: list[dict]) -> dict:
    """Statistiques de ouverture.evaluer sur les lignes d'ouverture."""
    d = np.array([o["ecart_mm"] for o in out]) if out else np.zeros(0)
    col = lambda a, b: [o[a] - o[b] for o in out if a in o]
    return {"lignes": out, "rms_mm": _rms(d), "biais_mm": float(np.mean(d)) if len(d) else float("nan"),
            "rms_sans_recouvrance_mm": _rms([o["e_sans_recouvrance_mm"] - o["e_apres_mesure_mm"] for o in out]),
            "instantane_rms_mm": _rms(col("instantane_prevu_mm", "instantane_mesure_mm")),
            "differe_rms_mm": _rms(col("differe_prevu_mm", "differe_mesure_mm")),
            "suivi_rms_mm": _rms([o["suivi_rms_mm"] for o in out if "suivi_rms_mm" in o]),
            "remontee_rms_log": _rms([o["remontee_rms_log"] for o in out if "remontee_rms_log" in o])}


def evaluer_pli(config: dict, cal_l: list[dict], test_l: list[dict], params: dict, nom: str = "",
                n_fils: int = 0, essais_complets: bool = True, toutes_lignes: list[dict] | None = None) -> dict:
    """Étapes 2 à 5 d'un pli (paramètres de courbe déjà calibrés) : dictionnaire « ev » de cmd_valider."""
    forme, _, _, _, _, ov = _densif5()
    proj = config["projet"]
    test_donnees = donnees_mesurees(test_l, config, conjointe=False)
    test = _c.Calibration(config, test_donnees)
    # 2. courbes des pièces test (calcul couplé complet)
    ev_c = test.evaluer(params, proj["calibration_courbes"]["eps"], n_fils)
    lignes = []
    for l, d, x in zip(test_l, test_donnees, ev_c):
        e = l["essai"]
        lignes.append({"code": e.code, "conditions": l["conditions"] + (f" — prévu sans l'avoir vue (pli {nom})" if nom else ""),
                       "groupe": (e.H, e.T_plateaux_C), "rms_log": x["rms_log"], "biais_log": x["biais_log"],
                       "eps_mes": d["eps_mes"], "sig_mes": d["sig_mes"], "eps_bois": x["eps_bois"],
                       "sigma_MPa": x["sigma_MPa"],
                       "forme": forme.ecarts_forme(x["eps_bois"], x["sigma_MPa"], d["eps_mes"], d["sig_mes"],
                                                   proj["indicateurs"])})
    v = np.array([o["rms_log"] for o in lignes])
    ev = {"lignes": lignes, "rms_log_moyen": float(np.sqrt(np.mean(v ** 2))),
          "biais_log_moyen": float(np.mean([o["biais_log"] for o in lignes])), "forme": forme.synthese(lignes)}
    # 3. maintiens des pièces test
    rel = test.relaxations(params, n_fils)
    lm = []
    for l, d, rp in zip(test_l, test_donnees, rel):
        if rp is None:
            continue
        e, rm = l["essai"], d["r_mes"]
        lm.append({"code": e.code, "conditions": l["conditions"], "groupe": (e.H, e.T_plateaux_C),
                   "t": d["grille_maintien"], "r_prevu": rp, "r_mesure": rm,
                   "rms": float(np.sqrt(np.mean((rp - rm) ** 2))), "biais": float(np.mean(rp - rm))})
    ev["maintiens"] = {"lignes": lm, "rms_moyen": float(np.mean([o["rms"] for o in lm])) if lm else float("nan"),
                       "biais_moyen": float(np.mean([o["biais"] for o in lm])) if lm else float("nan")}
    # 4. ouverture : constantes mesurées sur les pièces de calibration, λ (et M_c) calibrés en C++
    k_o = ov.calibrer_complete(cal_l)
    cfg = config_du_pli(config, params, k_o)
    cal_o = _c.Calibration(config, donnees_mesurees(cal_l, config, conjointe=False))
    e_ap = [l["essai"].e_apres_mm if l["essai"].courbe is not None else None for l in cal_l]
    o_c = cal_o.calibrer_ouverture(params, cfg, e_ap, n_fils=n_fils)
    lam = o_c["lambda"]
    if ov.reglage_humidite(cfg)["forme"] == "M_plus_Mc":
        cfg = config_du_pli(config, params, k_o, M_c=o_c["M_c_pct"])
    avec = [i for i, l in enumerate(test_l) if l["essai"].e_apres_mm is not None and l["essai"].courbe is not None]
    etats = test.etats_ouverture(params, cfg, n_fils=n_fils)
    out = []
    for i in avec:
        e = test_l[i]["essai"]
        o = _c.ouverture_complete(e, etats[i], cfg, lam)
        row = _ligne_ouverture(e, etats[i], o, ov)
        row["lambda"] = lam
        out.append(row)
    ev["ouverture"] = synthese_ouverture(out)
    toutes = toutes_lignes if toutes_lignes is not None else cal_l + test_l
    ev["ouverture"]["plancher_mm"] = ov.plancher_mm(toutes)
    ev["ouverture"]["planchers"] = ov.planchers_ouverture(toutes)
    ev["ouverture"]["constantes"] = k_o
    ev["ouverture"]["lambda"], ev["ouverture"]["M_c_pct"] = lam, o_c["M_c_pct"]
    # 5. essais complets (protocole standard) des pièces test, pour les figures
    ev["essais_complets"] = []
    if essais_complets:
        cfg_l = config_du_pli(config, params, k_o, M_c=o_c["M_c_pct"] if ov.reglage_humidite(cfg)["forme"] == "M_plus_Mc" else None,
                              lam=lam)
        t_min = proj["protocole"].get("maintien_minimal_s", 1.0)
        for i in avec:
            e = test_l[i]["essai"]
            ev["essais_complets"].append((e.code, _c.simuler_cycles(e, cfg_l, _c.protocole_standard(e, t_min))))
    return ev


def valider(config: dict, lignes: list[dict] | None = None, journal=print, n_fils: int = 0,
            max_evaluations: int | None = None, essais_complets: bool = True, plis: list[str] | None = None) -> dict:
    """Validation croisée par réplicat (cmd_valider). journal(texte) : avancement.
    plis : noms des plis à calculer (tous si None). Renvoie {"plis": [(nom, cal, ev)], "incertitudes", "duree_s"}."""
    _, _, _, decoupage, _, _ = _densif5()
    journal = journal or (lambda *a: None)
    t0 = time.perf_counter()
    if lignes is None:
        lignes = lignes_essais(config)
    noms = config["projet"]["calibration_courbes"]["parametres"]
    tous = list(decoupage.plis_replicats(lignes, config["projet"]))
    choisis = [p for p in tous if plis is None or p[0] in plis]
    journal(f"{len(choisis)} plis ; paramètres {noms}")
    res = []
    for k, (nom, cal_l, test_l) in enumerate(choisis, 1):
        tp = time.perf_counter()
        journal(f"pli « {nom} » ({k}/{len(choisis)}) : calibration sur {len(cal_l)} pièces, test sur {len(test_l)}")
        c = _c.Calibration(config, donnees_mesurees(cal_l, config, conjointe=True))
        cal = c.calibrer(noms, journal=lambda ev, rms: journal(f"  évaluation {ev} : RMS log10 {rms:.4f}"),
                         n_fils=n_fils, max_evaluations=max_evaluations)
        journal("  " + ", ".join(f"{n} = {v:.4g}" for n, v in cal["params"].items())
                + f" ; RMS log10 {cal['rms_log10']:.4f} ({cal['evaluations']} évaluations)")
        ev = evaluer_pli(config, cal_l, test_l, cal["params"], nom, n_fils, essais_complets, toutes_lignes=lignes)
        cal["duree_s"] = time.perf_counter() - tp
        journal(f"  test : RMS log10 {ev['rms_log_moyen']:.4f}, biais {ev['biais_log_moyen']:+.4f} ; "
                f"maintiens {ev['maintiens']['rms_moyen']:.4f} ; e_après RMS {ev['ouverture']['rms_mm']:.3f} mm "
                f"(λ {ev['ouverture']['lambda']:.3f}, M_c {ev['ouverture']['M_c_pct']:.1f} %) ; {cal['duree_s']:.0f} s")
        res.append((nom, cal, ev))
    return {"plis": res, "incertitudes": incertitudes(res), "duree_s": time.perf_counter() - t0}


def incertitudes(res: list) -> dict:
    """Erreurs de prédiction des plis « réplicat » (E10, comme le dictionnaire écrit par cmd_valider)."""
    plis_A = [(nom, cal, ev) for nom, cal, ev in res if nom.startswith("réplicat")]
    if not plis_A:
        return {}
    lignes_A = [o for _, _, ev in plis_A for o in ev["lignes"]]
    ouv = [o for _, _, ev in plis_A for o in ev["ouverture"]["lignes"]]
    mt_ = [ev["maintiens"]["rms_moyen"] for _, _, ev in plis_A if ev["maintiens"]["lignes"]]
    return {"courbe_log10": _rms([o["rms_log"] for o in lignes_A]),
            "courbe_log10_moyenne": float(np.mean([o["rms_log"] for o in lignes_A])),
            "maintien_r": float(np.mean(mt_)) if mt_ else float("nan"),
            "e_apres_mm": _rms([o["ecart_mm"] for o in ouv]),
            "instantane_mm": _rms([o["instantane_prevu_mm"] - o["instantane_mesure_mm"] for o in ouv if "instantane_prevu_mm" in o]),
            "differe_mm": _rms([o["differe_prevu_mm"] - o["differe_mesure_mm"] for o in ouv if "differe_prevu_mm" in o]),
            "parametres_plis": [cal["params"] for _, cal, _ in plis_A]}
