"""Corrections des entrées sans nouvel essai (acquis v4, étape R0).

Humidité initiale des pièces H0 estimées (9 % supposé dans l'Excel) : une pièce
H0 restée 10 min à 170 °C ressort presque anhydre, donc
    M0 >= m_avant / m_apres - 1      (borne par bilan de masse)
On ajoute une humidité résiduelle M_res [HYP, config] ; la valeur vaut pour les
3 pièces de l'échantillon (même planche, même ambiance). Échantillon sans pièce
de référence : moyenne des échantillons de référence.
"""
from __future__ import annotations

import statistics
from collections import defaultdict

from .essai import Essai


def bilan_masse_H0(essais: list[Essai], H_ambiante_pct: float, M_res_pct: float,
                   journal=print) -> dict:
    est_estimee = [e for e in essais if e.H == "H0" and e.M0_pct is not None
                   and abs(e.M0_pct - H_ambiante_pct) < 1e-6]
    refs = defaultdict(list)
    for e in est_estimee:
        if (not e.exclu and e.m_avant_g and e.m_apres_g and e.T_plateaux_C >= 165.0
                and e.t_maintien_min >= 10.0):
            refs[e.echantillon].append(100.0 * (e.m_avant_g / e.m_apres_g - 1.0))
    if not refs:
        journal("  correction H0 : aucune pièce de référence, humidités inchangées")
        return {"applique": False}
    M_ech = {k: statistics.mean(v) + M_res_pct for k, v in refs.items()}
    M_grp = statistics.mean(M_ech.values())
    u_grp = statistics.stdev(M_ech.values()) if len(M_ech) > 1 else 0.5
    for e in est_estimee:
        M, src = (M_ech[e.echantillon], f"bilan de masse (échantillon {e.echantillon})") \
            if e.echantillon in M_ech else (M_grp, "bilan de masse (moyenne H0)")
        e.M0_pct, e.M0_source = M, src
        e.M0_incertitude_pct = 0.3 if e.echantillon in M_ech else u_grp
        if e.m_avant_g:
            e.m0_g = e.m_avant_g / (1.0 + M / 100.0)
            e.rho0 = 1e6 * e.m0_g / (e.L0_mm * e.W0_mm * e.e0_mm)
    journal(f"  correction H0 par bilan de masse : {len(est_estimee)} pièces, "
            f"M0 = {M_grp:.2f} ± {u_grp:.2f} % (Excel : {H_ambiante_pct:.1f} % supposé)")
    return {"applique": True, "M_echantillons": M_ech, "M_groupe": M_grp, "u_groupe": u_grp}


def bilan_masse_H1H2(essais: list[Essai], M_res_pct: float, journal=print) -> dict:
    """E4b 🟠 : masse sèche RÉELLE des pièces conditionnées (H1, H2) au moment de l'essai.

    La masse anhydre m0 est pesée AVANT le conditionnement (étuve), puis les pièces restent plusieurs jours à
    95 °C / ≈ 98 % HR. Les pièces restées ≥ 5 min à 170 °C ressortent presque anhydres : si elles pèsent moins
    que m0 (1 + M_res), la différence est de la matière perdue pendant le conditionnement (dégradation des
    hémicelluloses, extractibles) : δ = 1 − m_après / (m0 (1 + M_res)). La masse sèche réelle de l'échantillon
    est m0 (1 − δ) ; l'humidité réelle M0 = m_avant / (m0 (1 − δ)) − 1 et ρ0 baissent d'autant.
    Échantillon sans pièce de référence : δ moyen du groupe (H1 ou H2). δ < 0 (reprise d'eau) : pas de correction.
    """
    refs = defaultdict(list)
    for e in essais:
        if (e.H in ("H1", "H2") and not e.exclu and e.m_apres_g and e.m0_g and e.T_plateaux_C >= 165.0
                and e.t_maintien_min >= 5.0):
            refs[(e.H, e.echantillon)].append(1.0 - e.m_apres_g / (e.m0_g * (1.0 + M_res_pct / 100.0)))
    if not refs:
        journal("  correction H1/H2 : aucune pièce de référence")
        return {"applique": False}
    d_ech = {k: statistics.mean(v) for k, v in refs.items()}
    d_grp = {H: statistics.mean([v for (h, _), v in d_ech.items() if h == H]) for H in ("H1", "H2")
             if any(h == H for h, _ in d_ech)}
    n = 0
    for e in essais:
        if e.H not in d_grp or not (e.m0_g and e.m_avant_g):
            continue
        d = max(d_ech.get((e.H, e.echantillon), d_grp[e.H]), 0.0)
        m0 = e.m0_g * (1.0 - d)
        e.M0_pct = 100.0 * (e.m_avant_g / m0 - 1.0)
        e.M0_source = f"bilan de masse H1/H2 (matière perdue au conditionnement δ = {100 * d:.1f} %)"
        e.m0_g = m0
        e.rho0 = 1e6 * m0 / (e.L0_mm * e.W0_mm * e.e0_mm)
        n += 1
    journal("  correction H1/H2 par bilan de masse : " + ", ".join(f"{H} δ = {100 * v:.1f} %" for H, v in d_grp.items())
            + f" ({n} pièces)")
    return {"applique": True, "delta_echantillons": d_ech, "delta_groupes": d_grp}


def humidite_par_echantillon(essais: list[Essai], journal=print) -> dict:
    """E4b 🟠 : humidité initiale = moyenne de l'échantillon pour les pièces conditionnées (H1, H2).

    Les pièces d'un échantillon (même planche) sont conditionnées ensemble : leur humidité d'équilibre est la
    même. La dispersion mesurée à l'intérieur d'un échantillon (jusqu'à 5 points) n'a aucun effet détectable
    sur les courbes (E0 : +0.004 ± 0.005 log10/point, contre −0.045 entre groupes) : c'est un bruit de mesure
    (évaporation entre la sortie de l'enceinte et la pesée). La moyenne de l'échantillon le réduit.
    ρ0 (masse anhydre / volume) reste celle de chaque pièce.
    """
    G = defaultdict(list)
    for e in essais:
        if e.H in ("H1", "H2") and e.M0_pct is not None and not e.exclu and not getattr(e, "m0_etuve", False):
            G[(e.H, e.echantillon)].append(e.M0_pct)
    ecarts = []
    for e in essais:
        k = (e.H, e.echantillon)
        if k in G and e.M0_pct is not None and not getattr(e, "m0_etuve", False):
            m = statistics.mean(G[k])
            ecarts.append(e.M0_pct - m)
            e.M0_pct, e.M0_source = m, f"moyenne de l'échantillon {e.echantillon} ({len(G[k])} pièces)"
    s = statistics.pstdev(ecarts) if ecarts else 0.0
    journal(f"  humidité H1/H2 moyennée par échantillon : {len(G)} échantillons, écart pièce − moyenne {s:.2f} points (retiré)")
    return {"applique": True, "ecart_type_retire": s}
