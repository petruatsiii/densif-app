"""Prédiction à l'aveugle scellée (E10 de la référence : resolution/aveugle.py, main.py aveugle et comparer) :
toutes les simulations en C++.

Démarche (validation la plus forte d'un modèle prédictif) :
 1. pour chaque essai PRÉVU (conditions initiales seulement), le modèle gelé (calibration de référence) prédit la
    courbe de chargement, le maintien, l'ouverture et le profil de densité, avec un intervalle à 95 % ; le dossier
    est SCELLÉ (empreintes SHA-256 des prédictions, de la configuration et du code, date et version), à archiver
    AVANT les essais ;
 2. on fait les essais et on ajoute « code_essai » (code de la pièce dans l'Excel) dans chaque cas du plan ;
 3. comparaison : le sceau est vérifié, puis les mesures sont comparées aux prédictions (erreur, part des points
    dans l'intervalle à 95 %).

Chaque fonction reproduit celle de la référence ligne à ligne ; seuls les appels à integrateur.simuler_charge,
ouverture.etat_ouverture_complet, ouverture.ouverture_complete et integrateur.ouverture_couches sont remplacés par
le moteur C++ (simuler_charge, etat_ouverture, ouverture_complete, simuler_charge(avec_ouverture=True)).
La lecture du plan, des incertitudes (config/incertitudes.json), de la configuration et des mesures reprend les
fonctions de la référence (densif5) : ce sont des lectures, pas des calculs du modèle. Le dossier reference_python
doit être dans sys.path.
"""
from __future__ import annotations

import csv
import dataclasses
import datetime as dt
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from . import _noyau as _c

GRILLE_EPS = np.round(np.arange(0.01, 0.585, 0.01), 3)
K95 = 1.96          # comme analyse/incertitude.K95
FICHIERS_CONFIG = ("materiau_peuplier.json", "modele.json", "projet.json", "calibration_reference.json",
                   "incertitudes.json")


def _densif5():
    try:
        from densif5.analyse import incertitude
        from densif5.calibration import courbes, ouverture
        from densif5.configuration import RACINE, valeur
    except ImportError as exc:      # pragma: no cover - message pour l'utilisateur
        raise ImportError("densif_core.aveugle : le modèle de référence (dossier reference_python) doit être "
                          "dans sys.path pour lire la configuration et les mesures") from exc
    return incertitude, courbes, ouverture, RACINE, valeur


def incertitudes() -> dict:
    """Incertitudes livrées (config/incertitudes.json, écrit par « valider ») ou DEFAUT, comme incertitude.charger."""
    return _densif5()[0].charger()


def _rapport_faces_coeur(rho: np.ndarray) -> float:
    n = len(rho)
    k = max(1, n // 10)
    return float(np.mean(np.r_[rho[:k], rho[-k:]]) / np.mean(rho[n // 2 - k // 2:n // 2 + k // 2 + 1]))


def profil_densite(e, r: dict) -> dict:
    """Profil de masse volumique anhydre prévu en fin de charge, couche par couche (sans élargissement latéral).
    r : résultat de densif_core.simuler_charge."""
    eps = np.asarray(r["eps_couches"][-1])
    n = len(eps)
    h0 = e.e0_mm / n
    z0 = (np.arange(n) + 0.5) * h0
    h = h0 * (1 - eps)
    z = np.cumsum(h) - 0.5 * h
    rho = e.rho0 / np.maximum(1 - eps, 1e-6)
    return {"z0_mm": z0, "z_mm": z, "rho_kg_m3": rho, "rapport_faces_coeur": _rapport_faces_coeur(rho)}


def _essai_ouverture(e, config: dict):
    """Pièce dont le maintien dure au moins maintien_minimal_s (comme etat_ouverture_complet)."""
    t_min = config["projet"]["protocole"].get("maintien_minimal_s", 1.0) / 60.0
    return dataclasses.replace(e, t_maintien_min=max(e.t_maintien_min, t_min))


def profil_densite_apres(e, config: dict) -> dict | None:
    """E11 : profil de masse volumique anhydre APRÈS la sortie (10 s), couche par couche : chaque couche rend sa
    propre recouvrance (pondérée par son humidité à l'ouverture). Calcul C++ : charge, maintien d'au moins
    maintien_minimal_s, puis ouverture couche par couche (integrateur.ouverture_couches)."""
    r = _c.simuler_charge(_essai_ouverture(e, config), config, avec_maintien=True, avec_ouverture=True)
    o = r.get("ouverture")
    if o is None or "h_couches_apres_mm" not in o:
        return None
    h = np.asarray(o["h_couches_apres_mm"])
    z = np.cumsum(h) - 0.5 * h
    rho = np.asarray(o["rho_couches_apres_kg_m3"])
    return {"z_mm": z, "rho_kg_m3": rho, "epaisseur_mm": o["epaisseur_apres_mm"],
            "rapport_faces_coeur": _rapport_faces_coeur(rho)}


def _carte(f, args: list, n_fils: int) -> list:
    if n_fils and n_fils > 1 and len(args) > 1:
        with ThreadPoolExecutor(max_workers=n_fils) as ex:
            return list(ex.map(f, args))
    return [f(a) for a in args]


def bande_courbe(e, config: dict, eps: np.ndarray, sigma_central: np.ndarray, inc: dict, dt_=None,
                 n_fils: int = 0) -> dict:
    """Bande à 95 % sur log10 σ(ε) (incertitude.bande_courbe) : u² = u_VC² + u_param², u_param = écart-type des
    prédictions C++ avec les paramètres des plis de la validation croisée."""
    courbes = _densif5()[1]
    u_par = np.zeros_like(eps)
    jeux = inc.get("parametres_plis") or []
    if jeux:
        def un(p):
            rr = _c.simuler_charge(e, courbes._cfg_params(config, p), dt=dt_)
            return np.log10(np.maximum(np.interp(eps, rr["course_bois_mm"] / rr["e0_mm"], rr["sigma_MPa"]), 1e-9))
        L = np.array(_carte(un, jeux, n_fils))
        u_par = L.std(axis=0, ddof=1) if len(L) > 1 else np.zeros_like(eps)
    u = np.sqrt(inc["courbe_log10"] ** 2 + u_par ** 2)
    return {"bas": sigma_central / 10 ** (K95 * u), "haut": sigma_central * 10 ** (K95 * u), "u_log10": u,
            "u_param_log10": u_par}


def predire_cas(e, config: dict, inc: dict | None = None, n_fils: int = 0) -> dict:
    """Prédiction d'un essai prévu (aveugle.predire_cas) : courbe σ(ε) sur GRILLE_EPS avec sa bande à 95 %, contrainte
    et épaisseur en fin de charge, ouverture (remontée, suivi, épaisseur après sortie avec intervalle à 95 %),
    profils de densité en fin de charge et après la sortie, relaxation pendant le maintien."""
    _, courbes, _, _, valeur = _densif5()
    inc = inc or incertitudes()
    dt_ = 0.01 if e.v_mm_min > 100 else None
    r = _c.simuler_charge(e, config, avec_maintien=e.t_maintien_min > 0, dt=dt_)
    eps_bois = r["course_bois_mm"] / r["e0_mm"]
    eps_max = float(eps_bois.max())
    g = GRILLE_EPS[GRILLE_EPS <= eps_max - 0.005]
    s = np.interp(g, eps_bois, r["sigma_MPa"])
    b = bande_courbe(e, config, g, s, inc, dt_, n_fils)
    lam = valeur(config["materiau"], "solide_cellulaire.recouvrance_contacts")      # ouverture.CHEMIN_LAMBDA
    so = _c.etat_ouverture(e, config)
    oo = _c.ouverture_complete(e, so, config, lam)
    # incertitude des paramètres sur l'épaisseur finale (écart entre plis)
    ea = _carte(lambda p: _c.ouverture_complete(e, _c.etat_ouverture(e, courbes._cfg_params(config, p)),
                                                config, lam)["epaisseur_apres_mm"],
                inc.get("parametres_plis") or [], n_fils)
    u_ea = float(np.sqrt(inc["e_apres_mm"] ** 2 + (np.std(ea, ddof=1) ** 2 if len(ea) > 1 else 0.0)))
    pd = profil_densite(e, r)
    out = {"eps": g.tolist(), "sigma_MPa": s.tolist(), "sigma_bas_MPa": b["bas"].tolist(),
           "sigma_haut_MPa": b["haut"].tolist(), "u_param_log10_max": float(np.max(b["u_param_log10"])) if len(g) else 0.0,
           "sigma_max_MPa": float(r["sigma_MPa"][-1]), "epaisseur_min_mm": float(e.e0_mm - r["course_bois_mm"][-1]),
           "ouverture": {"recouvrance_remontee_mm": oo["instantane_mm"], "recouvrance_suivi_mm": oo["differe_suivi_mm"],
                         "epaisseur_fin_suivi_mm": oo["epaisseur_fin_suivi_mm"], "epaisseur_apres_mm": oo["epaisseur_apres_mm"],
                         "epaisseur_apres_95pct_mm": [oo["epaisseur_apres_mm"] - K95 * u_ea,
                                                      oo["epaisseur_apres_mm"] + K95 * u_ea]},
           "densite": {"z_mm": pd["z_mm"].tolist(), "rho_kg_m3": pd["rho_kg_m3"].tolist(),
                       "rapport_faces_coeur": pd["rapport_faces_coeur"]}}
    pa = profil_densite_apres(e, config)
    if pa:
        out["densite_apres_sortie"] = {"z_mm": pa["z_mm"].tolist(), "rho_kg_m3": pa["rho_kg_m3"].tolist(),
                                       "rapport_faces_coeur": pa["rapport_faces_coeur"]}
    if r["t_maintien_s"] is not None:
        out["maintien"] = {"t_s": r["t_maintien_s"].tolist(),
                           "r": (r["sigma_maintien_MPa"] / r["sigma_MPa"][-1]).tolist(), "u_r": inc["maintien_r"]}
    return out


# ------------------------------------------------------------------------------------------------ plan et sceau

def lire_plan(chemin) -> list[tuple]:
    """Plan d'essais (même format que config/exemple_plan_aveugle.json) : [(essai, hors_domaine, données du cas)]."""
    from densif5.resolution import simulation_libre
    plan = json.loads(Path(chemin).read_text(encoding="utf-8"))
    cas = plan["cas"] if isinstance(plan, dict) and "cas" in plan else (plan if isinstance(plan, list) else [plan])
    return [(e, hors, c) for (e, hors), c in zip(simulation_libre.lire_cas(Path(chemin)), cas)]


def predire_plan(chemin_plan, config: dict, inc: dict | None = None, n_fils: int = 0, avancement=None) -> dict:
    """Prédictions de tous les cas du plan (cmd_aveugle) ; avancement(i, n, nom) après chaque cas."""
    inc = inc or incertitudes()
    cas = lire_plan(chemin_plan)
    out = {"plan": str(chemin_plan), "cas": []}
    for i, (e, hors, c) in enumerate(cas):
        p = predire_cas(e, config, inc, n_fils)
        p.update(nom=e.code, donnees=c, hors_domaine=hors)
        out["cas"].append(p)
        if avancement:
            avancement(i + 1, len(cas), e.code)
    return out


def _sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def empreinte_code() -> str:
    """Empreinte SHA-256 du code du modèle de référence (densif5/*.py, comme aveugle.sceller)."""
    RACINE = _densif5()[3]
    code = hashlib.sha256()
    for p in sorted((RACINE / "densif5").rglob("*.py")):
        code.update(p.read_bytes())
    return code.hexdigest()


def ecrire_predictions(dossier, P: dict) -> list[Path]:
    """PREDICTIONS.json et PREDICTIONS.csv (« ; », point décimal, UTF-8 avec BOM), comme cmd_aveugle."""
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    pj = dossier / "PREDICTIONS.json"
    pj.write_text(json.dumps(P, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    pc = dossier / "PREDICTIONS.csv"
    with pc.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["cas", "eps", "sigma_prevu_MPa", "sigma_bas_95_MPa", "sigma_haut_95_MPa"])
        for p in P["cas"]:
            for i, x in enumerate(p["eps"]):
                w.writerow([p["nom"], f"{x:.3f}", f"{p['sigma_MPa'][i]:.4f}", f"{p['sigma_bas_MPa'][i]:.4f}",
                            f"{p['sigma_haut_MPa'][i]:.4f}"])
    return [pj, pc]


def sceller(dossier, version: str, date: str | None = None) -> Path:
    """SCELLE.json (aveugle.sceller) : date, version du modèle, empreintes SHA-256 de PREDICTIONS.json et des
    fichiers de configuration de la référence, empreinte du code ; plus la version du moteur C++ qui a calculé."""
    dossier = Path(dossier)
    RACINE = _densif5()[3]
    fich = {"predictions": dossier / "PREDICTIONS.json"}
    for c in FICHIERS_CONFIG:
        p = RACINE / "config" / c
        if p.exists():
            fich[f"config/{c}"] = p
    s = {"date": date or dt.datetime.now().isoformat(timespec="seconds"), "version_modele": version,
         "moteur": f"densif_core {_c.version()} (C++)",
         "empreintes_sha256": {k: _sha(p) for k, p in fich.items()}, "empreinte_code": empreinte_code(),
         "_aide": "Sceau de la prédiction à l'aveugle. « comparer » vérifie que PREDICTIONS.json n'a pas été modifié."}
    p = dossier / "SCELLE.json"
    p.write_text(json.dumps(s, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def verifier_sceau(dossier) -> tuple[bool, str]:
    dossier = Path(dossier)
    s = json.loads((dossier / "SCELLE.json").read_text(encoding="utf-8"))
    ok = _sha(dossier / "PREDICTIONS.json") == s["empreintes_sha256"]["predictions"]
    return ok, (f"sceau du {s['date']} (modèle {s['version_modele']}) : "
                + ("INTACT" if ok else "ROMPU — PREDICTIONS.json a été modifié après le scellement"))


# ------------------------------------------------------------------------------------------------ comparaison

def comparer_cas(p: dict, e) -> dict:
    """Mesure de la pièce e contre la prédiction p (grille commune), comme aveugle.comparer_cas (aucune simulation)."""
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


def comparer(dossier, essais: list) -> dict:
    """Comparaison d'un dossier scellé aux essais réalisés (cmd_comparer) : sceau vérifié, une ligne par cas
    (« code_essai » du plan) ; écrit COMPARAISON.md dans le dossier. essais : pièces lues par la référence."""
    dossier = Path(dossier)
    ok, msg = verifier_sceau(dossier)
    P = json.loads((dossier / "PREDICTIONS.json").read_text(encoding="utf-8"))
    E = {e.code: e for e in essais}
    lignes = ["# Comparaison prédiction à l'aveugle / essais", "", f"{msg}", "",
              "| cas | essai | RMS log10 | biais | points dans l'intervalle 95 % | e_après mesuré / prévu (mm) | dans l'intervalle |",
              "|---|---|---|---|---|---|---|"]
    R, absents = [], []
    for p in P["cas"]:
        code = (p.get("donnees") or {}).get("code_essai")
        e = E.get(code) if code else None
        if e is None or e.courbe is None:
            absents.append(p["nom"])
            continue
        c = comparer_cas(p, e)
        c.update(nom=p["nom"], code=code)
        R.append(c)
        ea = (f"{c['e_apres_mesure_mm']:.2f} / {c['e_apres_prevu_mm']:.2f}", "oui" if c["e_apres_dans_intervalle"] else "NON") \
            if "e_apres_mesure_mm" in c else ("—", "—")
        lignes.append(f"| {p['nom']} | {code} | {c['rms_log10']:.3f} | {100 * (10 ** c['biais_log10'] - 1):+.0f} % | "
                      f"{100 * c['part_dans_intervalle']:.0f} % | {ea[0]} | {ea[1]} |")
    ens = None
    if R:
        ens = {"rms_log10": float(np.sqrt(np.mean([c["rms_log10"] ** 2 for c in R]))),
               "part_dans_intervalle": float(np.mean([c["part_dans_intervalle"] for c in R]))}
        lignes += ["", f"**Ensemble ({len(R)} essai{'s' if len(R) > 1 else ''})** : RMS log10 {ens['rms_log10']:.3f} ; "
                   f"points dans l'intervalle à 95 % : {100 * ens['part_dans_intervalle']:.0f} % "
                   "(attendu ≈ 95 % si les intervalles sont justes)."]
    rapport = dossier / "COMPARAISON.md"
    rapport.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    return {"sceau_intact": ok, "message_sceau": msg, "cas": R, "sans_essai": absents, "ensemble": ens,
            "rapport": rapport}
