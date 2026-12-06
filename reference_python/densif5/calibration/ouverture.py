"""E5 : épaisseur de la pièce APRÈS l'ouverture de la presse (pied à coulisse, 10 s après la sortie).

Constat sur les 54 pièces de la phase A (à l'ouverture, 0 / 5 / 10 min de maintien) : la déformation recouvrée
(e_après − e_min) / e0 est proportionnelle au rapport r_ouv = σ(ouverture) / σ(fin de charge) (corrélation 0.96),
et non à la contrainte absolue (0.76) ni à son logarithme (0.80).

Loi 🟠 (hors références, à vérifier) : à la fin de la charge, les parois effondrées sont en contact par des jonctions
dont l'aire réelle est fixée par la contrainte atteinte (aire ∝ charge, Bowden et Tabor) ; la raideur de décharge du
réseau de contacts est donc proportionnelle à σ_max : K = σ_max / λ. À l'ouverture, la contrainte encore stockée
σ_ouv se libère élastiquement : Δε = σ_ouv / K = λ r_ouv, par unité de déformation de compression (λ sans
dimension, recouvrance maximale sans maintien). Le maintien efface la recouvrance parce qu'il relaxe la contrainte
stockée : la même viscosité (Eyring) qui prévoit le maintien prévoit la recouvrance.
    e_après = e0 − u_bois (1 − λ r_ouv)
u_bois et r_ouv sont PRÉVUS par le modèle (charge + maintien) depuis les seules conditions initiales ; seul λ est
calibré (moindres carrés, forme fermée) sur les e_après des pièces de calibration.
"""
from __future__ import annotations

import copy

import numpy as np

from ..configuration import valeur
from ..mecanique import recouvrance
from ..resolution import integrateur

CHEMIN_LAMBDA = "solide_cellulaire.recouvrance_contacts"


def etat_ouverture(e, cfg: dict) -> tuple[float, float]:
    """(u_bois en mm, r_ouv) prévus. Maintien « 0 min » : ouverture après la durée minimale du protocole (1 s)."""
    e2 = copy.copy(e)
    t_min = cfg["projet"]["protocole"].get("maintien_minimal_s", 1.0) / 60.0
    e2.t_maintien_min = max(e.t_maintien_min, t_min)
    r = integrateur.simuler_charge(e2, cfg, avec_maintien=True)
    s_ouv = r.sigma_maintien_MPa[-1] if r.sigma_maintien_MPa is not None and len(r.sigma_maintien_MPa) else r.sigma_MPa[-1]
    return float(r.course_bois_mm[-1]), float(s_ouv / max(r.sigma_MPa[-1], 1e-9))


def epaisseur_apres(e, u_bois: float, r_ouv: float, lam: float) -> float:
    return float(e.e0_mm - u_bois * (1.0 - lam * r_ouv))


def _avec_mesure(lignes):
    return [l for l in lignes if l["essai"].e_apres_mm is not None and l["essai"].courbe is not None]


def calibrer(lignes: list[dict], cfg: dict) -> dict:
    """λ (recouvrance totale, E9) par moindres carrés sur e_après (forme fermée), φ, τ, β, p de la configuration.
    E11 : si la recouvrance pondérée par l'humidité est active (forme M_plus_Mc), M_c est ajusté en même temps."""
    k = constantes(cfg)
    k["humidite"] = reglage_humidite(cfg)
    L = _avec_mesure(lignes)
    n = len(L)
    if not n:
        return {"lambda": valeur(cfg["materiau"], CHEMIN_LAMBDA), "n_pieces": 0, "M_c_pct": k["humidite"]["M_c_pct"]}
    etats = {l["essai"].code: etat_ouverture_complet(l["essai"], cfg) for l in L}
    if k["humidite"]["forme"] == "M_plus_Mc":
        Mc, lam = calibrer_M_c(L, cfg, k, etats)
    else:
        Mc, lam = k["humidite"]["M_c_pct"], calibrer_lambda_complete(L, cfg, k, etats)
    return {"lambda": lam, "n_pieces": n, "M_c_pct": Mc}


def evaluer(lignes: list[dict], cfg: dict, lam: float) -> dict:
    """E9 : épaisseur après sortie ET courbes d'ouverture (remontée, suivi), prévues sans voir la pièce."""
    k = constantes(cfg)
    k["humidite"] = reglage_humidite(cfg)
    out = []
    for l in _avec_mesure(lignes):
        e = l["essai"]
        s_ = etat_ouverture_complet(e, cfg)
        o = ouverture_complete(e, s_, cfg, lam, k)
        ep = o["epaisseur_apres_mm"]
        row = {"code": e.code, "T": e.T_plateaux_C, "H": e.H, "t_maintien_min": e.t_maintien_min,
               "e_apres_prevu_mm": ep, "e_apres_mesure_mm": e.e_apres_mm, "r_ouv": s_["r_ouv"],
               "u_bois_mm": s_["u_bois_mm"], "ecart_mm": ep - e.e_apres_mm,
               "e_sans_recouvrance_mm": e.e0_mm - s_["u_bois_mm"]}
        m = mesures(e)
        if m:
            row.update(instantane_prevu_mm=o["instantane_mm"], instantane_mesure_mm=m["instantane_mm"],
                       differe_prevu_mm=o["differe_suivi_mm"], differe_mesure_mm=m["differe_mm"])
            row["suivi_rms_mm"] = float(np.sqrt(np.mean((np.interp(T_GRILLE_SUIVI, o["suivi_t_s"], o["suivi_delta_mm"] - o["instantane_mm"])
                                                         - np.interp(T_GRILLE_SUIVI, m["t"], m["delta"])) ** 2)))
            dmax = min(m["rem_d"][-1], o["remontee_delta_mm"][-1])
            if dmax > 0.05 and len(o["remontee_delta_mm"]) > 1:
                g = np.linspace(0, dmax, 15)
                Fm = np.interp(g, m["rem_d"], m["rem_F"]); Fp = np.interp(g, o["remontee_delta_mm"], o["remontee_F_N"])
                ok = (Fm > 50) & (Fp > 50)
                if ok.sum() > 3:
                    row["remontee_rms_log"] = float(np.sqrt(np.mean(np.log10(Fp[ok] / Fm[ok]) ** 2)))
        out.append(row)
    d = np.array([o["ecart_mm"] for o in out]) if out else np.zeros(0)
    rms = lambda x: float(np.sqrt(np.mean(np.square(x)))) if len(x) else float("nan")
    col = lambda a, b: np.array([o[a] - o[b] for o in out if a in o])
    return {"lignes": out, "rms_mm": rms(d), "biais_mm": float(np.mean(d)) if len(d) else float("nan"),
            "rms_sans_recouvrance_mm": rms([o["e_sans_recouvrance_mm"] - o["e_apres_mesure_mm"] for o in out]),
            "instantane_rms_mm": rms(col("instantane_prevu_mm", "instantane_mesure_mm")),
            "differe_rms_mm": rms(col("differe_prevu_mm", "differe_mesure_mm")),
            "suivi_rms_mm": rms([o["suivi_rms_mm"] for o in out if "suivi_rms_mm" in o]),
            "remontee_rms_log": rms([o["remontee_rms_log"] for o in out if "remontee_rms_log" in o])}


def planchers_ouverture(lignes: list[dict]) -> dict:
    """Dispersion entre planches (mêmes conditions) des recouvrances mesurées par la presse."""
    from collections import defaultdict
    g = defaultdict(list)
    for l in lignes:
        m = mesures(l["essai"]) if l["essai"].courbe is not None else None
        e = l["essai"]
        if m:
            g[(e.T_plateaux_C, e.H, e.t_maintien_min, e.v_mm_min)].append(m)
    def pl(f):
        v = [np.var([f(m) for m in ms], ddof=1) for ms in g.values() if len(ms) > 1]
        return float(np.sqrt(np.mean(v))) if v else float("nan")
    v = []
    for ms in g.values():
        if len(ms) > 1:
            cur = np.array([np.interp(T_GRILLE_SUIVI, m["t"], m["delta"]) for m in ms]); dev = cur - cur.mean(0)
            v += list(np.sqrt(np.mean(dev ** 2, 1)) * np.sqrt(len(ms) / (len(ms) - 1)))
    return {"instantane_mm": pl(lambda m: m["instantane_mm"]), "differe_mm": pl(lambda m: m["differe_mm"]),
            "suivi_mm": float(np.sqrt(np.mean(np.square(v)))) if v else float("nan")}


def plancher_mm(lignes: list[dict]) -> float:
    """Dispersion de e_après entre planches à conditions identiques (RMS des écarts-types intra-condition)."""
    from collections import defaultdict
    g = defaultdict(list)
    for l in _avec_mesure(lignes):
        e = l["essai"]
        g[(e.T_plateaux_C, e.H, e.t_maintien_min, e.v_mm_min)].append(e.e_apres_mm)
    v = [np.var(x, ddof=1) for x in g.values() if len(x) > 1]
    return float(np.sqrt(np.mean(v))) if v else float("nan")


# ---------------------------------------------------------------------------------------------------------------
# E9 : ouverture COMPLÈTE (remontée du plateau, suivi à 200 N, sortie)
#
# Mesuré (54 pièces) : sans maintien, ≈ 60 % de la recouvrance est instantanée (pendant la remontée), ≈ 40 % est
# différée (pendant le suivi de 60 s) ; après la sortie il ne reste presque rien.
#  - Remontée : le déplacement recouvré suit le LOGARITHME de la contrainte, Δ ∝ ln(σ_ouv/σ) : raideur de décharge
#    proportionnelle à la charge, signature d'un contact rugueux à distribution exponentielle des aspérités 🔵
#    (Greenwood & Williamson 1966). Cohérent avec la raideur des jonctions de la loi E5.
#  - Suivi : recouvrance différée en exponentielle étirée 🔵 (Kohlrausch–Williams–Watts ; même forme que la
#    relaxation des maintiens, E0), f(t) = 1 − exp(−(t/τ)^β).
# Modèle : R = λ r_ouv u_bois (E5) ; part instantanée φ R, part différée (1 − φ) R f(t).
#    remontée : F(Δ) = F_ouv (F_suivi/F_ouv)^(Δ/(φR)),  0 ≤ Δ ≤ φR
#    suivi    : Δ(t) = φR + (1 − φ) R f(t)
#    e_après  = e0 − u_bois + R (φ + (1 − φ) f(t_suivi + t_sortie))
# φ, τ, β : constantes du matériau, mesurées sur les courbes d'ouverture des pièces de calibration (essais de presse).
# ---------------------------------------------------------------------------------------------------------------

CHEMINS_E9 = {"phi": "solide_cellulaire.fraction_recouvrance_instantanee",
              "tau": "solide_cellulaire.temps_recouvrance_differee_s",
              "beta": "solide_cellulaire.exposant_recouvrance_differee",
              "p": "solide_cellulaire.exposant_forme_remontee",
              "q": "solide_cellulaire.exposant_recouvrance_differee_r",
              "contact_log": "solide_cellulaire.recouvrance_instantanee_loi_contact"}
# E11 : recouvrance pondérée par l'humidité des couches écrasées à l'ouverture
CHEMIN_HUM = "solide_cellulaire.recouvrance_humidite"
CHEMIN_MC = "solide_cellulaire.recouvrance_humidite.M_c_pct"
Q_DEFAUT = 0.84      # E13 : part différée ∝ r^q (mesuré E10 ; retenu avec les maintiens E13)
T_GRILLE_SUIVI = np.array([0.5, 1, 2, 3, 5, 7, 10, 15, 20, 30, 45, 59])


def kww(t, tau, beta):
    return 1.0 - np.exp(-(np.maximum(np.asarray(t, float), 0.0) / tau) ** beta)


def constantes(cfg: dict) -> dict:
    m = cfg["materiau"]
    k = {k: (valeur(m, c) if _existe(m, c) else d) for (k, c), d in zip(CHEMINS_E9.items(), (0.62, 6.9, 0.72, 1.4, 1.0, 1.0))}
    k["humidite"] = reglage_humidite(cfg)          # E11
    return k


def _existe(m, chemin):
    d = m
    for p in chemin.split("."):
        if not isinstance(d, dict) or p not in d:
            return False
        d = d[p]
    return True


def etat_ouverture_complet(e, cfg: dict) -> dict:
    e2 = copy.copy(e)
    t_min = cfg["projet"]["protocole"].get("maintien_minimal_s", 1.0) / 60.0
    e2.t_maintien_min = max(e.t_maintien_min, t_min)
    r = integrateur.simuler_charge(e2, cfg, avec_maintien=True)
    s_max = float(r.sigma_MPa[-1])
    s_ouv = float(r.sigma_maintien_MPa[-1]) if r.sigma_maintien_MPa is not None and len(r.sigma_maintien_MPa) else s_max
    ef = r.etat_fin or {}
    # E11 : écrasement du bois À L'OUVERTURE (fin du maintien). En E10 : fin de charge ; pendant le maintien, la
    # traverse est bloquée mais la presse se détend quand σ relaxe (Δσ A / k) et le bois s'écrase d'autant.
    u_ouv = float(np.dot(ef["h0_mm"], ef["eps"])) if ef else float(r.course_bois_mm[-1])
    return {"u_bois_mm": u_ouv, "r_ouv": s_ouv / max(s_max, 1e-9), "sigma_ouv_MPa": s_ouv,
            "sigma_max_MPa": s_max,
            # E11 : état des couches à l'ouverture (écrasement h0·ε et humidité de chaque couche)
            "h0_eps_mm": (ef["h0_mm"] * ef["eps"]) if ef else None, "M_couches": ef.get("M") if ef else None,
            "T_couches": ef.get("T_C") if ef else None, "h0_mm": ef.get("h0_mm") if ef else None,
            "eps_couches": ef.get("eps") if ef else None}


def reglage_humidite(cfg: dict) -> dict:
    """E11 : {"forme": "aucune" | "M" | "M_plus_Mc", "M_c_pct", "M_ref_pct"} (absent = aucune, comme E10)."""
    d = cfg["materiau"].get("solide_cellulaire", {}).get("recouvrance_humidite", {})
    Mc = d.get("M_c_pct", 0.0)
    return {"forme": d.get("forme", "aucune"), "M_c_pct": float(Mc["valeur"] if isinstance(Mc, dict) else Mc),
            "M_ref_pct": float(d.get("M_ref_pct", 10.0))}


def facteur_humidite(etat: dict, reglage: dict) -> float:
    """E11 🟠 : recouvrance pondérée par l'eau liée des couches écrasées à l'ouverture (voir mecanique/recouvrance.py).
    Facteur = moyenne de (M_i + M_c)/(M_ref + M_c) pondérée par l'écrasement h0_i ε_i (1 si la brique est coupée)."""
    if reglage.get("forme", "aucune") == "aucune" or etat.get("h0_eps_mm") is None:
        return 1.0
    return recouvrance.facteur(etat["h0_eps_mm"], etat["M_couches"], reglage)


def ouverture_complete(e, etat: dict, cfg: dict, lam: float, k: dict | None = None) -> dict:
    """Courbes d'ouverture prévues. Δ = déplacement recouvré par le bois (mm)."""
    k = k or constantes(cfg)
    pr = cfg["projet"]["protocole"]
    F_s = pr.get("force_suivi_N", 200.0)
    t_s = pr.get("duree_suivi_s", 60.0)
    t_o = pr.get("delai_mesure_epaisseur_s", 10.0)
    F_o = etat["sigma_ouv_MPa"] * e.aire0_mm2
    Ri, Rd = parts(e, etat, cfg, lam, k)
    R = Ri + Rd
    if F_o > F_s and Ri > 0:
        d = np.linspace(0.0, Ri, 41)
        F = F_o * (F_s / F_o) ** ((d / Ri) ** (1.0 / k.get("p", 1.0)))   # Δ/Ri = [ln(F_o/F)/ln(F_o/F_s)]^p
    else:                                   # force déjà sous le seuil de suivi : pas de remontée
        d, F = np.array([0.0]), np.array([F_o])
    t = np.linspace(0.0, t_s, 121)
    Dt = Ri + Rd * kww(t, k["tau"], k["beta"])
    return {"remontee_delta_mm": d, "remontee_F_N": F, "suivi_t_s": t, "suivi_delta_mm": Dt, "R_mm": R,
            "instantane_mm": Ri, "differe_suivi_mm": float(Dt[-1] - Ri),
            "epaisseur_fin_suivi_mm": float(e.e0_mm - etat["u_bois_mm"] + Dt[-1]),
            "epaisseur_apres_mm": float(e.e0_mm - etat["u_bois_mm"] + Ri + Rd * kww(t_s + t_o, k["tau"], k["beta"]))}


def _g_contact(e, etat, cfg):
    """E10 : facteur de la loi de contact pour la part instantanée. Le déplacement recouvré pendant la remontée
    suit ln(F_ouv/F) jusqu'à F_suivi (Greenwood & Williamson) : son amplitude est ∝ ln(F_ouv/F_suivi), rapportée à
    l'ouverture sans relaxation (F_ouv = F_max). Après un maintien, F_ouv baisse : la part instantanée baisse plus vite
    que r (mesuré : ∝ r^1.34 ; part différée ∝ r^0.82)."""
    F_s = cfg["projet"]["protocole"].get("force_suivi_N", 200.0)
    F_max = etat["sigma_max_MPa"] * e.aire0_mm2
    F_o = etat["sigma_ouv_MPa"] * e.aire0_mm2
    if F_max <= F_s * 1.0001:
        return 1.0
    return max(np.log(max(F_o, F_s) / F_s), 0.0) / np.log(F_max / F_s)


def parts(e, etat: dict, cfg: dict, lam: float, k: dict) -> tuple[float, float]:
    """(part instantanée, part différée) de la recouvrance, en mm."""
    u, r = etat["u_bois_mm"], etat["r_ouv"]
    gi = _g_contact(e, etat, cfg) if k.get("contact_log", 0.0) else 1.0
    fh = facteur_humidite(etat, k["humidite"]) if "humidite" in k else facteur_humidite(etat, reglage_humidite(cfg))
    return lam * u * k["phi"] * r * gi * fh, lam * u * (1 - k["phi"]) * r ** k.get("q", 1.0) * fh


def mesures(e) -> dict | None:
    """Recouvrances mesurées par la presse (mm) : remontée, suivi (courbe), et forme de la remontée."""
    c = e.courbe
    if c is None or not getattr(c, "suivi_valide", False):
        return None
    db = c.d_bois if c.d_bois is not None else c.d
    i1, i2 = c.i_ouverture, c.i_suivi
    ins, dele = float(db[i1] - db[i2]), float(db[i2] - db[-1])
    if abs(dele) > 3.0 or ins < 0:          # suivi aberrant (une pièce : +9.5 puis −9.3 mm)
        return None
    ts = c.t[i2:] - c.t[i2]
    if ts[-1] < 59:
        return None
    return {"instantane_mm": ins, "differe_mm": dele, "t": ts, "delta": db[i2] - db[i2:],
            "rem_d": db[i1] - db[i1:i2 + 1], "rem_F": c.F[i1:i2 + 1]}


def calibrer_complete(lignes: list[dict]) -> dict:
    """φ, τ, β depuis les courbes d'ouverture MESURÉES des pièces sans maintien (recouvrance nette)."""
    from scipy.optimize import least_squares
    M = [m for l in lignes if l["essai"].t_maintien_min == 0 for m in [mesures(l["essai"])] if m and m["instantane_mm"] > 0.5]
    if not M:
        return {"phi": 0.62, "tau": 6.9, "beta": 0.72, "p": 1.4, "q": 1.0, "contact_log": 1.0, "n": 0}
    phi = float(np.sum([m["instantane_mm"] for m in M]) / np.sum([m["instantane_mm"] + m["differe_mm"] for m in M]))
    S = np.mean([np.interp(T_GRILLE_SUIVI, m["t"], m["delta"]) / max(m["delta"][-1], 1e-9) for m in M], axis=0)
    # S(t) = f(t)/f(t_fin) : normalisé à la fin du suivi
    t_fin = 59.0
    res = least_squares(lambda p: kww(T_GRILLE_SUIVI, p[0], p[1]) / kww(t_fin, p[0], p[1]) - S, [7.0, 0.7],
                        bounds=([0.2, 0.2], [300.0, 1.5]))
    # forme de la remontée : Δ/Δ_fin = [ln(F_o/F)/ln(F_o/F_fin)]^p, ajusté sur F/F_o = 0.5, 0.3, 0.15, 0.08, 0.04
    X, Y = [], []
    for m in M:
        F, d = m["rem_F"], m["rem_d"]
        if F[0] < 1000 or d[-1] <= 0:
            continue
        for q in (0.5, 0.3, 0.15, 0.08, 0.04):
            Fq = q * F[0]
            if Fq <= F[-1] * 1.05:
                continue
            i = int(np.argmax(F <= Fq))
            X.append(np.log(np.log(F[0] / Fq) / np.log(F[0] / F[-1]))); Y.append(np.log(max(d[i] / d[-1], 1e-6)))
    p = float(np.dot(X, Y) / np.dot(X, X)) if X else 1.4
    # q (part différée ∝ r^q) : testé en E10 (q mesuré 0.84), sans gain : fixé à 1. Loi de contact pour la part
    # instantanée : retenue (E10).
    # E13 : q (part différée ∝ r^q) = valeur de la configuration (0.84, mesurée en E10 sur les parts différées
    # des pièces maintenues) ; elle ne se mesure pas sur les seules pièces sans maintien (r = 1).
    return {"phi": phi, "tau": float(res.x[0]), "beta": float(res.x[1]), "p": p, "q": Q_DEFAUT, "contact_log": 1.0,
            "n": len(M)}


def calibrer_lambda_complete(lignes: list[dict], cfg: dict, k: dict, etats: dict | None = None) -> float:
    """λ avec la recouvrance totale R = λ r u, dont seule la part atteinte à t_suivi + t_sortie est mesurée.
    etats : {code: état d'ouverture} déjà simulés (E11, évite de refaire les simulations)."""
    pr = cfg["projet"]["protocole"]
    X, Y = [], []
    fd = kww(pr.get("duree_suivi_s", 60.0) + pr.get("delai_mesure_epaisseur_s", 10.0), k["tau"], k["beta"])
    for l in _avec_mesure(lignes):
        e = l["essai"]
        s = etats[e.code] if etats and e.code in etats else etat_ouverture_complet(e, cfg)
        ri, rd = parts(e, s, cfg, 1.0, k)
        X.append(ri + rd * fd); Y.append(e.e_apres_mm - (e.e0_mm - s["u_bois_mm"]))
    X, Y = np.array(X), np.array(Y)
    return float(np.dot(X, Y) / np.dot(X, X))


def calibrer_M_c(lignes: list[dict], cfg: dict, k: dict, etats: dict) -> tuple[float, float]:
    """E11 : M_c (et λ) minimisant l'erreur RMS sur e_après des pièces de calibration (λ en forme fermée pour
    chaque M_c ; M_c balayé de 0 à 30 %). Renvoie (M_c, λ)."""
    pr = cfg["projet"]["protocole"]
    fd = kww(pr.get("duree_suivi_s", 60.0) + pr.get("delai_mesure_epaisseur_s", 10.0), k["tau"], k["beta"])
    L = [l for l in _avec_mesure(lignes) if l["essai"].code in etats]
    best = None
    for Mc in np.concatenate([np.arange(0.0, 10.0, 0.5), np.arange(10.0, 31.0, 2.0)]):
        k2 = dict(k, humidite=dict(k.get("humidite", {}), forme="M_plus_Mc", M_c_pct=float(Mc)))
        X, Y = [], []
        for l in L:
            e = l["essai"]; s = etats[e.code]
            ri, rd = parts(e, s, cfg, 1.0, k2)
            X.append(ri + rd * fd); Y.append(e.e_apres_mm - (e.e0_mm - s["u_bois_mm"]))
        X, Y = np.array(X), np.array(Y)
        lam = float(np.dot(X, Y) / np.dot(X, X))
        err = float(np.sqrt(np.mean((lam * X - Y) ** 2)))
        if best is None or err < best[0]:
            best = (err, float(Mc), lam)
    return best[1], best[2]
