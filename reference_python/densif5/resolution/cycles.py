"""E12 : protocoles LIBRES — paliers, maintiens intermédiaires, décharges partielles, recharges, cycles.

Un protocole est une suite de segments (fichier JSON, voir config/exemple_cycles.json) :
    {"type": "charge", "taux": 0.3, "vitesse_mm_min": 20}      course de la traverse jusqu'à taux·e0 (charge ou
                                                                 recharge, selon l'état des couches)
    {"type": "maintien", "duree_s": 300}                         course bloquée (pièce chargée)
    {"type": "decharge", "force_N": 200}                         remontée du plateau jusqu'à la force indiquée
    {"type": "maintien_force", "duree_s": 60}                    force constante (suivi), recouvrance différée
    {"type": "sortie", "delai_s": 10}                            sortie de la presse ; épaisseur après le délai
La mise en place (pièce posée sur le plateau inférieur, config/projet.json) précède toujours le premier segment.

Physique de la charge et du maintien : celle de integrateur.simuler_charge (mêmes opérations, même ordre ; un
protocole « charge + maintien » redonne exactement ses résultats, test).

Décharge et recharge d'une couche (🟠 extension des lois E10–E11, mêmes constantes, aucun paramètre de plus) :
  • à la décharge depuis σ_o (contrainte de toute la pile au début de la décharge), chaque couche k rend
        instantanément  R_i,k(σ) = A_i,k [ln(σ_o/σ)/ln(σ_o/σ_s)]^p,  A_i,k = λ φ r g h0_k ε_k w_k
        en différé      R_d,k(t) = A_d,k a(σ_u) f(t − t_u),       A_d,k = λ (1 − φ) r h0_k ε_k w_k
    avec r = σ_o/σ_max (σ_max : plus forte contrainte de l'histoire), g = ln(σ_o/σ_s)/ln(σ_max/σ_s) (loi de contact,
    E10), w_k = (M_k + M_c)/(M_ref + M_c) (eau liée de la couche, E11), σ_s = F_suivi/A0 (sous σ_s le contact est
    entièrement ouvert : la loi sature), a(σ_u) = [ln(σ_o/σ_u)/ln(σ_o/σ_s)]^p (décharge partielle jusqu'à σ_u :
    part différée en proportion de la part instantanée libérée), f = KWW (τ, β). Pour la décharge standard
    (σ_u = σ_s), c'est exactement la loi E11.
  • à la recharge depuis σ_min, la recouvrance accumulée R_k(σ_min) (instantanée + différée, figée) est refermée
    par les mêmes contacts, sur la même loi logarithmique (contact élastique de Greenwood–Williamson, réversible) :
        R_k(σ) = R_k(σ_min) [ln(σ_o/σ)/ln(σ_o/σ_min)]^p,   σ_min ≤ σ ≤ σ_o.
    Au-delà de σ_o, la couche a retrouvé son état d'avant la décharge et la loi élasto-viscoplastique reprend
    (le seuil d'écoulement garde la mémoire de l'écrasement atteint : recharge raide jusqu'à l'écoulement).
  • les couches sont en série avec les contacts pendant la recharge : si elles recommencent à s'écouler avant que
    les contacts soient refermés (couches réchauffées pendant la décharge), la contrainte plafonne et une partie de
    la recouvrance reste ouverte ; une nouvelle décharge part alors de la géométrie courante (recouvrance restante
    intégrée à ε et ε_p).
  • à force constante (suivi, décharge partielle), les couches continuent de fluer (Eyring à σ fixée, fluage
    mécanosorptif) : négligeable à 200 N, sensible à mi-charge. Thermique et séchage continuent.
"""
from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from ..configuration import valeur
from ..hydrique.sechage import facteur_porosite, secher, temps_echappement_s
from ..mecanique import loi_couche, recouvrance, viscosite
from ..thermique import conduction_1d as cd
from . import protocole

TYPES = ("charge", "maintien", "decharge", "maintien_force", "sortie")


@dataclass
class ResultatCycles:
    t_s: list = field(default_factory=list)
    course_mm: list = field(default_factory=list)          # traverse
    ecrasement_mm: list = field(default_factory=list)      # e0 − épaisseur de la pièce
    sigma_MPa: list = field(default_factory=list)
    segment: list = field(default_factory=list)            # indice du segment (−1 : mise en place)
    fin_segments: list = field(default_factory=list)       # état des couches à la fin de chaque segment
    epaisseur_finale_mm: float | None = None
    e0_mm: float = 0.0
    z0_mm: np.ndarray | None = None

    def eps_bois(self) -> np.ndarray:
        return np.asarray(self.ecrasement_mm) / self.e0_mm


def lire_segments(segments: list[dict]) -> list[dict]:
    out = []
    for i, s in enumerate(segments):
        t = s.get("type")
        if t not in TYPES:
            raise ValueError(f"segment {i + 1} : type « {t} » inconnu ({', '.join(TYPES)})")
        if t == "charge" and "taux" not in s:
            raise ValueError(f"segment {i + 1} (charge) : donner « taux » (course visée / e0)")
        if t in ("maintien", "maintien_force") and "duree_s" not in s:
            raise ValueError(f"segment {i + 1} ({t}) : donner « duree_s »")
        if t == "decharge" and "force_N" not in s:
            raise ValueError(f"segment {i + 1} (decharge) : donner « force_N »")
        out.append(dict(s))
    for a, b in zip(out, out[1:]):
        if a["type"] == "sortie":
            raise ValueError("« sortie » doit être le dernier segment")
    return out


def protocole_standard(e, maintien_minimal_s: float = 1.0) -> list[dict]:
    """Le protocole des essais : charge au taux visé, maintien, décharge à 200 N, suivi 60 s, sortie 10 s.
    Un maintien « 0 min » dure en réalité ≈ 1 s avant que le plateau remonte (projet.protocole.maintien_minimal_s,
    comme dans calibration/ouverture.py) ; sans lui, la décharge partait à r = 1 au lieu de ≈ 0.75 et la recouvrance
    des pièces sans maintien était surestimée d'environ 1.4 mm (corrigé en E14b)."""
    seg = [{"type": "charge", "taux": getattr(e, "taux_compression", None) or 0.60, "vitesse_mm_min": e.v_mm_min}]
    duree = max(60.0 * e.t_maintien_min, maintien_minimal_s)
    if duree > 0:
        seg.append({"type": "maintien", "duree_s": duree})
    return seg + [{"type": "decharge", "force_N": 200.0}, {"type": "maintien_force", "duree_s": 60.0},
                  {"type": "sortie", "delai_s": 10.0}]


def est_standard(segments: list[dict]) -> bool:
    """Protocole des essais (seul validé) : une charge à 55–62 %, un maintien de 10 min au plus, décharge à 200 N,
    suivi, sortie."""
    ty = [s["type"] for s in segments]
    if ty not in (["charge", "maintien", "decharge", "maintien_force", "sortie"],
                  ["charge", "decharge", "maintien_force", "sortie"]):
        return False
    m = [s for s in segments if s["type"] == "maintien"]
    return (0.55 <= segments[0]["taux"] <= 0.62 and abs(segments[ty.index("decharge")]["force_N"] - 200.0) < 1e-6
            and (not m or m[0]["duree_s"] <= 600.0))


def simuler(e, config: dict, segments: list[dict], dt: float | None = None, n: int | None = None,
            journal=None) -> ResultatCycles:
    proj, mat, mod = config["projet"], config["materiau"], config["modele"]
    if mod.get("viscosite", "aucune") != "eyring_log" or mod.get("contacts_elastiques", False):
        raise ValueError("protocoles libres : modèle visqueux d'Eyring (défaut) requis")
    if mat["hydrique"].get("coefficient_biot", {}).get("valeur", 0.0) > 0 or \
            mat["hydrique"].get("retrait_par_pct", {}).get("valeur", 0.0) > 0:
        raise ValueError("protocoles libres : options surpression de vapeur / retrait hydrique non prises en charge")
    segments = lire_segments(segments)
    n = n or proj["numerique"]["n_couches"]
    dt = dt or proj["numerique"]["dt_s"]
    dt_m = proj["numerique"].get("dt_maintien_max_s", 2.0)
    k = proj["machine"]["raideur_kN_mm"]
    k_N_mm = k * 1000.0 if k else None
    souple = e.aire0_mm2 / k_N_mm if k_N_mm else 0.0          # mm/MPa
    rr = e.rho0 / valeur(mat, "rho_paroi")
    p = cd.Plaque.uniforme(e.e0_mm, e.rho0, e.M0_pct, e.T_initiale_C, n)
    A = e.aire0_mm2
    ph = protocole.phases(e, proj, avec_maintien=False, mat=mat)
    mp = ph[0] if ph[0].nom == "mise_en_place" else None
    contact = next(f for f in ph if f.nom == "charge").bas
    sechage = mod.get("hydrique", "constante") == "sechage_surface"
    tau_v = temps_echappement_s(e.W0_mm, e.L0_mm, valeur(mat, "hydrique.diffusivite_vapeur_m2_s")) if sechage else None
    eD0 = 1.0 - valeur(mat, "solide_cellulaire.alpha_densification") * rr
    Cv = valeur(mat, "viscosite.C")
    m_ms = mat["viscosite"].get("mecanosorption", {}).get("valeur", 0.0)
    E_ms = None
    if mat["viscosite"].get("mecanosorption_module", "couche") == "vitreux":     # E13, comme l'intégrateur
        from ..mecanique import elastique as _el
        E_ms = float(_el.module(valeur(mat, "paroi_en_place.Es_v_MPa"), rr, mat))
    M_gonfl = p.M.copy() if mod.get("gonflement_paroi") == "initiale" else None
    # constantes de recouvrance (E10–E11)
    from ..calibration import ouverture as ov
    kr = ov.constantes(config)
    lam = valeur(mat, ov.CHEMIN_LAMBDA)
    s_s = proj["protocole"].get("force_suivi_N", 200.0) / A
    pexp = kr.get("p", 1.0)

    eps, ps, q, s_prec = np.zeros(n), np.zeros(n), None, 0.0
    s_meca = 0.0
    dM_prec = np.zeros(n)
    R = ResultatCycles(e0_mm=e.e0_mm, z0_mm=np.cumsum(p.h0_mm) - 0.5 * p.h0_mm)
    etat = {"charge": True, "s_max": 0.0, "u": 0.0, "t": 0.0}
    dech = None          # état de décharge : σ_o, amplitudes, t_u, σ_u, R figée (recharge)

    def thermique_sechage(pas, bas, haut, R_couches):
        nonlocal dM_prec
        p.h_mm = p.h0_mm * (1.0 - eps) + R_couches
        cd.pas_implicite(p, bas, haut, pas, mat)
        if sechage:
            M_av = p.M.copy()
            eps_eff = np.clip(eps - R_couches / p.h0_mm, 0.0, None)
            secher(p, mat, pas, tau_v / facteur_porosite(eps_eff, eD0))
            dM_prec = np.abs(p.M - M_av)

    def recouvre(sig, t):
        """Recouvrance de chaque couche (mm) dans l'état déchargé, à la contrainte sig et au temps t."""
        d = dech
        if d["recharge"] is not None:                 # recharge : la recouvrance accumulée se referme
            Rm, smin = d["recharge"]
            if sig >= d["s_o"] or d["s_o"] <= smin:
                return np.zeros(n)
            x = np.log(d["s_o"] / max(sig, smin)) / np.log(d["s_o"] / smin)
            return Rm * x ** pexp
        if d["s_o"] <= s_s:
            return np.zeros(n)
        x = np.log(d["s_o"] / max(sig, s_s)) / np.log(d["s_o"] / s_s)
        Ri = d["Ai"] * min(x, 1.0) ** pexp
        Rd = d["Ad"] * d["a_u"] * recouvrance.kww(t - d["t_u"], kr["tau"], kr["beta"]) if d["t_u"] is not None else 0.0
        return Ri + Rd

    def noter(t, u, sig, iseg, R_couches):
        R.t_s.append(t); R.course_mm.append(u); R.sigma_MPa.append(sig); R.segment.append(iseg)
        R.ecrasement_mm.append(float(np.dot(p.h0_mm, eps) - np.sum(R_couches)))

    def pas_meca(u, pas):
        nonlocal eps, ps, q, s_prec
        et = loi_couche.etats_couches(p.T_C, p.M, rr, mat, mod, None, h_mm=p.h0_mm, M_gonflement=M_gonfl)
        if m_ms > 0 and s_prec > 0:
            et.d_ms = m_ms * s_prec / (E_ms if E_ms else np.maximum(et.E, 1e-6)) * dM_prec / 100.0
        s, ps, eps, q = viscosite.pas(u, p.h0_mm, eps, ps, s_prec, et, A, k_N_mm, pas, Cv, q)
        s_prec = s
        etat["s_max"] = max(etat["s_max"], s)
        return s

    def fluage_force(sig, pas):
        """À force constante (suivi, décharge partielle), les couches continuent de fluer : écoulement d'Eyring à σ
        fixée (explicite) et fluage mécanosorptif. Négligeable à 200 N, sensible après une décharge partielle."""
        nonlocal eps, ps
        et = loi_couche.etats_couches(p.T_C, p.M, rr, mat, mod, None, h_mm=p.h0_mm, M_gonflement=M_gonfl)
        sy, _ = viscosite.limite(ps, et)
        d = viscosite.EPS_REF_PAR_S * pas * np.exp(np.minimum((sig / np.maximum(sy, 1e-9) - 1.0) / Cv, 50.0))
        if m_ms > 0:
            d = d + m_ms * sig / (E_ms if E_ms else np.maximum(et.E, 1e-6)) * dM_prec / 100.0
        d = np.minimum(d, 0.5 * np.maximum(et.eD - 1e-6 - ps, 0.0))
        eps, ps = eps + d, ps + d

    def pas_recharge(u, pas, t):
        """Recharge (ou course bloquée) d'une pile déchargée : couches élasto-viscoplastiques en série avec les
        contacts qui se referment. σ tel que la pile, déplacée de u + ΣR(σ), porte σ : bissection sur g(σ) − σ,
        décroissante. Quand σ atteint σ_o, les contacts sont refermés et la couche reprend sa loi seule."""
        nonlocal eps, ps, q, s_prec, s_meca, dech
        et = loi_couche.etats_couches(p.T_C, p.M, rr, mat, mod, None, h_mm=p.h0_mm, M_gonflement=M_gonfl)

        def essai(s_):
            Rk = recouvre(s_, t)
            return viscosite.pas(u + float(np.sum(Rk)), p.h0_mm, eps, ps, s_meca, et, A, k_N_mm, pas, Cv, q), Rk
        lo = dech["recharge"][1]
        (s_hi, *_), _ = essai(lo)
        hi = max(s_hi, lo)
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            (s_m, *_), _ = essai(mid)
            lo, hi = (mid, hi) if s_m > mid else (lo, mid)
            if hi - lo < 1e-9 * (1.0 + hi):
                break
        (s, ps, eps, q), Rc = essai(0.5 * (lo + hi))
        s_meca = s_prec = s
        if s >= dech["s_o"]:
            etat["charge"], dech = True, None
            etat["s_max"] = max(etat["s_max"], s)
            Rc = np.zeros(n)
        return s, Rc

    # ---- mise en place (aucune compression) ----
    t = mp.t_debut_s if mp else 0.0
    if mp:
        while t < mp.t_fin_s - 1e-9:
            pas = min(dt, mp.t_fin_s - t)
            t += pas
            thermique_sechage(pas, mp.bas, mp.haut, np.zeros(n))
    t = 0.0
    u = 0.0
    zero = np.zeros(n)
    for iseg, sg in enumerate(segments):
        ty = sg["type"]
        if ty == "charge":
            v = float(sg.get("vitesse_mm_min", e.v_mm_min)) / 60.0
            u_fin = float(sg["taux"]) * e.e0_mm
            if u_fin <= u + 1e-12:
                continue
            t0, u0 = t, u
            duree = (u_fin - u0) / v
            while t < t0 + duree - 1e-9:
                pas = min(dt, t0 + duree - t)
                t += pas
                u = u0 + v * (t - t0)
                Rc = zero
                if not etat["charge"]:
                    s, Rc = pas_recharge(u, pas, t)
                else:
                    s = pas_meca(u, pas)
                noter(t, u, s, iseg, Rc)
                thermique_sechage(pas, contact, contact, Rc)
        elif ty == "maintien":
            if not etat["charge"] and dech["recharge"] is None:
                dech["recharge"] = (recouvre(dech["s_u"], t), max(dech["s_u"], s_s))
            t0 = t
            duree = float(sg["duree_s"])
            while t < t0 + duree - 1e-9:
                pas = min(min(dt * (1.0 + (t - t0) / 2.0), dt_m), t0 + duree - t)
                t += pas
                if etat["charge"]:
                    s, Rc = pas_meca(u, pas), zero
                else:
                    s, Rc = pas_recharge(u, pas, t)
                noter(t, u, s, iseg, Rc)
                thermique_sechage(pas, contact, contact, Rc)
        elif ty == "decharge":
            if not etat["charge"] and (dech is None or dech["recharge"] is None):
                raise ValueError(f"segment {iseg + 1} : décharge d'une pièce déjà déchargée")
            if not etat["charge"]:
                # recharge partielle (les couches ont recommencé à s'écouler avant que les contacts se referment) :
                # la recouvrance restante est intégrée à la géométrie courante (ε et ε_p réduits d'autant), puis
                # la décharge part de cet état, comme une première décharge.
                Rn = recouvre(s_prec, t) / p.h0_mm
                eps = eps - Rn
                ps = np.maximum(ps - Rn, 0.0)
                etat["charge"], dech = True, None
            s_o = s_prec
            s_u = max(float(sg["force_N"]) / A, 0.0)
            r = s_o / max(etat["s_max"], 1e-12)
            st = {"u_bois_mm": float(np.dot(p.h0_mm, eps)), "r_ouv": r, "sigma_ouv_MPa": s_o,
                  "sigma_max_MPa": etat["s_max"]}
            g = ov._g_contact(e, st, config) if kr.get("contact_log", 0.0) else 1.0
            w = recouvrance.poids_humidite(p.M, kr["humidite"])
            base = lam * r * p.h0_mm * eps * w
            a_u = 1.0 if s_o <= s_s else min(np.log(s_o / max(s_u, s_s)) / np.log(s_o / s_s), 1.0) ** pexp
            s_meca = s_o
            dech = {"s_o": s_o, "Ai": kr["phi"] * g * base,
                    "Ad": (1.0 - kr["phi"]) * base * max(r, 1e-12) ** (kr.get("q", 1.0) - 1.0), "a_u": a_u,
                    "t_u": t, "s_u": s_u, "recharge": None}
            etat["charge"] = False
            s_prec = s_u
            # remontée du plateau (instantanée à l'échelle de l'essai) : points de la loi de contact pour les courbes
            for s_ in np.geomspace(s_o, max(s_u, 1e-6), 25)[1:]:
                Rc = recouvre(s_, t)
                u = float(np.dot(p.h0_mm, eps) - np.sum(Rc)) + s_ * souple
                noter(t, u, float(s_), iseg, Rc)
        elif ty == "maintien_force":
            if etat["charge"]:
                raise ValueError(f"segment {iseg + 1} : « maintien_force » après une décharge seulement")
            t0 = t
            duree = float(sg["duree_s"])
            while t < t0 + duree - 1e-9:
                pas = min(min(dt * (1.0 + (t - t0) / 2.0), dt_m), t0 + duree - t)
                t += pas
                fluage_force(dech["s_u"], pas)
                Rc = recouvre(dech["s_u"], t)
                u = float(np.dot(p.h0_mm, eps) - np.sum(Rc)) + dech["s_u"] * souple
                noter(t, u, dech["s_u"], iseg, Rc)
                thermique_sechage(pas, contact, contact, Rc)
        elif ty == "sortie":
            if etat["charge"]:          # sortie directe : décharge complète (la loi sature sous σ_s)
                return simuler(e, config, segments[:iseg] + [{"type": "decharge", "force_N": 0.0}] + segments[iseg:],
                               dt=dt, n=n, journal=journal)
            t_m = t + float(sg.get("delai_s", 10.0))
            Rc = recouvre(dech["s_u"], t_m)
            R.epaisseur_finale_mm = float(e.e0_mm - np.dot(p.h0_mm, eps) + np.sum(Rc))
            R.fin_segments.append(_photo(iseg, t_m, p, eps, Rc, e))
            return R
        # recharge à venir : figer la recouvrance accumulée (instantanée + différée)
        if not etat["charge"] and dech is not None and dech["recharge"] is None and iseg + 1 < len(segments) \
                and segments[iseg + 1]["type"] == "charge":
            dech["recharge"] = (recouvre(dech["s_u"], t), max(dech["s_u"], s_s))
        R.fin_segments.append(_photo(iseg, t, p, eps, recouvre(s_prec, t) if not etat["charge"] else zero, e))
    R.epaisseur_finale_mm = None
    return R


def _photo(iseg, t, p, eps, Rc, e) -> dict:
    h = p.h0_mm * (1.0 - eps) + Rc
    return {"segment": iseg, "t_s": float(t), "T_C": p.T_C.copy(), "M": p.M.copy(), "eps": eps.copy(),
            "h_mm": h.copy(), "rho_kg_m3": e.rho0 * p.h0_mm / np.maximum(h, 1e-12)}


def lire_protocoles(chemin: Path) -> list[tuple]:
    """Fichier {"cas": [{... données de la pièce (comme « simuler ») ..., "segments": [...]}]}."""
    from .simulation_libre import lire_cas
    d = json.loads(Path(chemin).read_text(encoding="utf-8"))
    cas = d["cas"]
    pieces = lire_cas(chemin)
    out = []
    for (e, hors), c in zip(pieces, cas):
        seg = c.get("segments") or protocole_standard(e)
        taux = max([s.get("taux", 0.0) for s in seg if s.get("type") == "charge"] or [0.6])
        e = copy.copy(e)
        e.taux_compression = taux
        hors = [h for h in hors if not h.startswith("taux_compression")]
        if not 0.55 <= taux <= 0.62:
            hors.append(f"taux de compression maximal = {taux:g} (essais : 0.55 à 0.62)")
        out.append((e, lire_segments(seg), hors))
    return out
