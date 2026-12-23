"""Étude d'ablation (v6.7) : retirer UNE brique du modèle, garder tout le reste, et regarder ce qui change.

Trois niveaux, du plus rapide au plus sévère :
  1. brut         la brique est retirée, les constantes restent celles du modèle complet : son effet direct ;
  2. recalibré    les constantes ajustées sont recalibrées sans la brique : le reste du modèle peut-il la remplacer ?
  3. extrapolé    7 fois, on calibre sur une partie des conditions et on prédit celles jamais vues : la brique aide-t-elle
                  à sortir du domaine connu ? (le critère de choix du modèle)

Une brique dont le retrait ne change rien au niveau 1 n'agit pas sur ces essais. Une brique dont l'effet disparaît au
niveau 2 est compensée par les constantes : ces essais ne prouvent pas qu'elle est nécessaire. Une brique qui compte
aux niveaux 2 ou 3 est portée par les mesures.

Bruit : les 54 pièces viennent de 18 planches. Pour chaque écart, on retire au sort les planches (2000 fois, avec
remise) et on garde l'intervalle à 95 % de la DIFFÉRENCE avec le modèle complet, pièce par pièce (même planche, même
tirage) : une différence dont l'intervalle contient zéro est dite non mesurable ; sous 5 %, elle est négligée.

Règles de verdict, fixées avant de voir les résultats (niveau 2 s'il est calculé, sinon niveau 1) ; mesures jugées :
courbe, maintiens, épaisseur (calibrées) et eau perdue (jamais calibrée) :
  indispensable   au moins une erreur augmente de 25 % ou plus, hors du bruit ;
  utile           au moins une erreur augmente de 5 à 25 %, hors du bruit ;
  gênante         aucune n'augmente et au moins une baisse de 5 % ou plus, hors du bruit ;
  sans effet      rien de mesurable avec ces essais (la brique peut rester pour une raison physique : le dire).
"""
from __future__ import annotations

import copy
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

V, R, F = "paroi.volume_activation_nm3", "paroi.rapport_caoutchouc_paroi", "transition_vitreuse.facteur_eau_en_place"
TAU, KC = "memoire.tau_fixation_vapeur_180C_s", "memoire.fraction_contacts_elastiques"
TV = "transition_vitreuse."

# (clé, station, brique, ce qui la remplace, réglages). figer : constantes qui n'ont plus de sens sans la brique
BRIQUES = [
    ("gradient", 1, "Gradient de température", "toute la pièce à la température des plateaux",
     {"facteurs": {"thermique.conductivite_A": 1e4, "thermique.conductivite_B": 1e4, "thermique.conductivite_C": 1e4}}),
    ("evaporation", 1, "Chaleur prise par l'évaporation", "l'eau part sans refroidir le bois", {"modele": {"chaleur_evaporation": False}}),
    ("pose", 1, "Préchauffage pendant la pose (35 s)", "charge immédiate", {"protocole": {"mise_en_place_s": 0.5}}),
    ("sechage", 2, "Séchage pendant l'essai", "aucune eau ne sort", {"modele": {"sechage": False}}),
    ("darcy", 2, "Vapeur chassée par la pression (Darcy)", "diffusion seule", {"valeurs": {"eau.permeabilite_longitudinale_m2": 1e-30}}),
    ("bords", 2, "Bords secs, milieu humide", "séchage réparti sur toute la pièce (v6.5)", {"modele": {"diffusion_temps_courts": False}}),
    ("fermeture", 2, "Fermeture des vaisseaux écrasés", "vaisseaux toujours ouverts", {"modele": {"fermeture_vaisseaux": False}}),
    ("migration", 2, "Migration de l'eau entre couches", "chaque couche garde son eau", {"modele": {"migration_eau": False}}),
    ("profil", 2, "Profil d'humidité avant l'essai", "humidité uniforme au départ", {"modele": {"profil_humidite_initial": False}}),
    ("radiale", 2, "Diffusion radiale plus rapide (× 1.5)", "diffusion tangentielle", {"modele": {"diffusion_radiale": False}}),
    ("isotherme", 2, "Isotherme prolongée au-delà de 100 °C", "isotherme figée à 100 °C", {"modele": {"isotherme_prolongee": False}}),
    ("eau_tg", 3, "L'eau abaisse la Tg", "Tg du bois sec",
     {"valeurs": {F: 1e-9, TV + "lignine_q_K": 0.0, TV + "hemicelluloses_q_K": 0.0}, "figer": [F]}),
    ("facteur_f", 3, "Facteur f sur l'effet de l'eau", "valeurs publiées brutes (f = 1)", {"valeurs": {F: 1.0}, "figer": [F]}),
    ("deux_polymeres", 3, "Deux polymères (lignine, hémicelluloses)", "une seule Tg, celle de la lignine",
     {"valeurs": {TV + "hemicelluloses_Tg_sec_C": 205.0, TV + "hemicelluloses_k": 10.0, TV + "hemicelluloses_q_K": 585.0}}),
    ("ramollissement", 4, "Ramollissement de la paroi à la Tg", "paroi toujours vitreuse", {"valeurs": {"mobilite.tau_Tg_s": 1e40}}),
    ("reseau", 4, "Raideur restante au-dessus de Tg (r)", "paroi chaude 10 fois plus molle (r = 0.01, bas de la plage)", {"valeurs": {R: 0.01}, "figer": [R]}),
    ("seuil_chaud", 4, "La chaleur abaisse le seuil de la paroi", "seuil figé à sa valeur à 20 °C", {"modele": {"seuil_thermique": False}}),
    ("flambement", 5, "Flambement des parois", "charnières et réseau seuls", {"modele": {"flambement": False}}),
    ("charnieres", 5, "Charnières plastiques", "flambement seul", {"modele": {"charnieres": False}}),
    ("contact", 5, "Contact des parois (densification)", "pas de remontée finale", {"valeurs": {"cellules.D_densification": 1e9}}),
    ("densite", 5, "Densité propre à chaque pièce", "toutes les pièces à 365 kg/m³",
     {"modele": {"densite_porteuse": True}, "valeurs": {"cellules.exposant_densite_porteuse": 0.0}}),
    ("cellules", 5, "Loi des cellules ouvertes", "loi du nid d'abeilles (v6.5)", {"modele": {"effondrement": "nid_abeilles"}}),
    ("retrait", 6, "Retrait du bois qui sèche", "aucun retrait", {"modele": {"retrait": False}}),
    ("vitesse", 6, "Sensibilité à la vitesse (Eyring)", "10 fois moins sensible à la vitesse", {"modele": {"sensibilite_vitesse": False}}),
    ("memoire", 8, "Mémoire élastique", "tout l'écrasement est définitif", {"valeurs": {KC: 1e-6}, "figer": [KC, TAU]}),
    ("fixation", 8, "Fixation de la mémoire", "la mémoire ne s'efface jamais", {"modele": {"fixation": False}, "figer": [TAU]}),
    ("fixation_vapeur", 8, "La vapeur accélère la fixation", "même vitesse à sec", {"valeurs": {"memoire.rapport_sec_vapeur": 1.0}}),
    ("fixation_chaleur", 8, "La chaleur accélère la fixation", "même vitesse à toute température", {"valeurs": {"memoire.Ea_fixation_kJ_mol": 0.0}}),
    ("collage", 8, "Collage des parois en contact", "aucune paroi ne se colle", {"valeurs": {KC: 1.0}, "figer": [KC]}),
]
STATIONS = {1: "Chauffer", 2: "Sécher", 3: "Ramollir (Tg)", 4: "Paroi", 5: "Cellules", 6: "Écraser", 8: "Maintenir et ouvrir", 9: "Plusieurs briques retirées ensemble"}
# mesure : (nom, unité, champ de synthese, valeur par pièce, moyenne quadratique ?)
MESURES = {
    "courbe": ("Courbe", "RMS log10 σ", "courbe_rms_log", lambda o: o.get("rms_log"), True),
    "maintien": ("Maintiens", "RMS de r", "maintien_rms", lambda o: o.get("maintien_rms"), False),
    "epaisseur": ("Épaisseur", "RMS, mm", "e_apres_rms_mm", lambda o: o.get("ecart_mm"), True),
    "eau": ("Eau perdue", "RMS, points", "eau_rms_pts",
            lambda o: o["eau_prevue_pts"] - o["eau_mesuree_pts"] if "eau_mesuree_pts" in o else None, True),
}
CONTROLE = {"ouverture": ("instantane_rms_mm", lambda o: o["instantane_prevu_mm"] - o["instantane_mesure_mm"]
                          if "instantane_mesure_mm" in o else None)}
EXTRA = [("densités hautes", lambda e, m: e.rho0 < m), ("densités basses", lambda e, m: e.rho0 >= m),
         ("170 °C", lambda e, m: e.T_plateaux_C == 130.0), ("130 °C", lambda e, m: e.T_plateaux_C == 170.0),
         ("H2", lambda e, m: e.H != "H2"), ("H0 et H1", lambda e, m: e.H == "H2"), ("H0", lambda e, m: e.H != "H0")]
SEUIL_FORT, SEUIL = 0.25, 0.05


def brique(cle: str) -> tuple:
    """Une brique, ou plusieurs retirées ENSEMBLE (clés séparées par « + »)."""
    par = {b[0]: b for b in BRIQUES}
    if "+" not in cle:
        return par[cle]
    L = [par[k] for k in cle.split("+")]
    o = {}
    for b in L:
        for g, v in b[4].items():
            o[g] = {**o.get(g, {}), **v} if isinstance(v, dict) else o.get(g, []) + v
    return (cle, 9, "Ensemble : " + ", ".join(cle.split("+")), "chaque remplacement ci-dessus", o)


def _faites(D: dict, niveau: str) -> list[tuple]:
    """Briques calculées à ce niveau : dans l'ordre des stations, puis les retraits groupés."""
    cles = [b[0] for b in BRIQUES] + [k for k in D if "+" in k]
    return [brique(k) for k in cles if niveau in D.get(k, {})]


def retirer(config: dict, reglages: dict) -> dict:
    """Copie de la configuration sans la brique."""
    from ..configuration import entree, valeur
    from ..resolution.simulation import config_avec
    v = dict(reglages.get("valeurs", {}))
    v.update({k: f * valeur(config["materiau"], k) for k, f in reglages.get("facteurs", {}).items()})
    c = config_avec(config, v)
    c["modele"].update(reglages.get("modele", {}))
    c["projet"]["protocole"].update(reglages.get("protocole", {}))
    for q in reglages.get("figer", []):
        entree(c["materiau"], q)["fige"] = True
    return c


def _resume(L: list[dict]) -> dict:
    from . import evaluation as ev
    s = {k: v for k, v in ev.synthese(L).items() if k != "forme"}
    f = {**{k: m[3] for k, m in MESURES.items()}, **{k: c[1] for k, c in CONTROLE.items()}}
    # contrainte qui perd plus de 20 % d'un pas à l'autre pendant la charge : calcul instable, la variante n'est pas jugeable
    s["instables"] = [o["code"] for o in L if np.any(np.diff(o["sigma"]) < -0.2 * o["sigma"][:-1])]
    s["pieces"] = {o["code"]: {k: (None if g(o) is None else float(g(o))) for k, g in f.items()} for o in L}
    return s


def _coherence(c: dict) -> list[str]:
    """Noms des tests de cohérence que la variante ne respecte plus (outils/coherence_v6.py)."""
    from ..configuration import RACINE
    sys.path.insert(0, str(RACINE / "outils"))
    import coherence_v6
    lignes = []
    try:
        coherence_v6.main(c, lignes.append)
    except Exception as err:                       # une variante peut rendre un test incalculable : c'est un échec
        lignes.append(f"[NON] calcul impossible ({type(err).__name__}) : ")
    return [x.split("] ", 1)[1].split(" : ")[0] for x in lignes if x.startswith("[NON]")]


def _tache(args):
    """Un calcul indépendant : (clé, niveau, numéro du test) ; exécuté dans un processus séparé."""
    cle, niveau, k, config, reglages, essais = args
    os.environ["DENSIF6_COEURS"] = "1"
    from ..calibration import identification as idf
    from ..resolution.simulation import config_avec
    from . import evaluation as ev
    c = retirer(config, reglages)
    if niveau == "coherence":
        return cle, niveau, k, {"echecs": _coherence(c)}
    if niveau.startswith("vitesses"):                      # pièces à 2 et 200 mm/min, jamais calibrées ; k : constantes
        c = config_avec(c, k or {})
        return cle, niveau, 0, _resume(ev.evaluer(essais, c))
    cal = test = essais
    if niveau == "extrapole":
        m = float(np.median([e.rho0 for e in essais]))
        cal = [e for e in essais if EXTRA[k][1](e, m)]
        test = [e for e in essais if not EXTRA[k][1](e, m)]
    P, butee = {}, []
    if niveau != "brut":
        r = idf.calibrer(cal, c, lambda *a: None)
        P, butee = r["params"], sorted({b for h in r["etapes"] for b in h.get("en_butee", [])})
        c = config_avec(c, P)
    s = _resume(ev.evaluer(test, c))
    s.update(params=P, butee=butee)
    return cle, niveau, k, s


def _tache_sure(args):
    """Une variante incalculable (ex. une couche totalement écrasée) est signalée, sans arrêter les autres calculs."""
    try:
        return _tache(args)
    except Exception as err:
        return args[0], args[1], args[2], {"erreur": f"{type(err).__name__} : {err}"}


def lancer(essais, config: dict, dossier: Path, briques=None, recalibrer=False, extrapoler=None, autres=(), journal=print) -> dict:
    """Calcule tout ce qui manque dans dossier/ablation.json (un calcul interrompu reprend où il s'est arrêté)."""
    from .evaluation import n_coeurs
    f = Path(dossier) / "ablation.json"
    D = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    B = [("reference", 0, "Modèle complet", "", {})] + [brique(k) for k in (briques or [b[0] for b in BRIQUES])]
    taches = []
    for cle, _, _, _, o in B:
        niveaux = [("brut", 0), ("coherence", 0)] + ([("recalibre", 0)] if recalibrer else [])
        if extrapoler is not None and (cle == "reference" or cle in extrapoler):
            niveaux += [("extrapole", k) for k in range(len(EXTRA))]
        taches += [(cle, n, k, config, o, essais) for n, k in niveaux if f"{n}{k}" not in D.get(cle, {})]
    # les calculs courts d'abord : les premiers résultats arrivent vite
    taches.sort(key=lambda t: ["brut", "coherence", "recalibre", "extrapole"].index(t[1]))
    _executer(taches, D, f, journal, n_coeurs())
    # contrôle : autres vitesses (jamais calibrées), avec les constantes de chaque niveau
    if autres:
        taches = [(cle, f"vitesses_{n}", D[cle][f"{n}0"]["params"], config, o, autres) for cle, _, _, _, o in B
                  for n in ("brut", "recalibre") if f"{n}0" in D.get(cle, {}) and f"vitesses_{n}0" not in D[cle]]
        _executer(taches, D, f, journal, n_coeurs())
    return D


def _executer(taches, D, f, journal, coeurs):
    from ..avancement import Avancement
    if taches:
        av = Avancement(len(taches), "ablation", journal)
        with ProcessPoolExecutor(min(coeurs, len(taches))) as P:
            for x in as_completed([P.submit(_tache_sure, t) for t in taches]):
                cle, n, k, s = x.result()
                if "erreur" in s:
                    journal(f"  ! {cle} ({n}) n'a pas pu être calculé : {s['erreur']}")
                else:
                    D.setdefault(cle, {})[f"{n}{k}"] = s
                    f.write_text(json.dumps(D, ensure_ascii=False), encoding="utf-8")
                av.pas(f"{cle} ({n})" + (f" {EXTRA[k][0]}" if n == "extrapole" else ""))


# ---------------------------------------------------------------------------------------------- analyse des résultats
def _agrege(v, quad):
    v = np.asarray(v, float)
    return np.sqrt(np.mean(v ** 2, axis=-1)) if quad else np.mean(v, axis=-1)


def comparer(sans: dict, avec: dict, planche: dict, mesure: str, n=2000) -> dict:
    """Erreur avec et sans la brique, et intervalle à 95 % de la différence (tirage des planches)."""
    quad = MESURES[mesure][4]
    P = [c for c in avec["pieces"] if avec["pieces"][c][mesure] is not None and sans["pieces"].get(c, {}).get(mesure) is not None]
    a, s = np.array([avec["pieces"][c][mesure] for c in P]), np.array([sans["pieces"][c][mesure] for c in P])
    a, s = np.nan_to_num(a, nan=9.9), np.nan_to_num(s, nan=9.9)
    G = sorted({planche[c] for c in P})
    I = [np.array([j for j, c in enumerate(P) if planche[c] == g]) for g in G]
    # tirage de planches entières : sommes par planche, puis moyenne sur les planches tirées
    g = (lambda x: x ** 2) if quad else (lambda x: x)
    S = np.array([[g(a[i]).sum(), g(s[i]).sum(), len(i)] for i in I])
    k = np.random.default_rng(0).integers(0, len(G), (n, len(G)))
    T = S[k].sum(1)
    A, B = T[:, 0] / T[:, 2], T[:, 1] / T[:, 2]
    d = np.sqrt(B) - np.sqrt(A) if quad else B - A
    va, vs = float(_agrege(a, quad)), float(_agrege(s, quad))
    lo, hi = np.percentile(d, [2.5, 97.5])
    return {"avec": va, "sans": vs, "delta": vs - va, "lo": float(lo), "hi": float(hi), "rel": vs / va - 1.0}


def signe(c: dict) -> str:
    """↑ ou ↓ : l'erreur change d'au moins 5 %, hors du bruit ; = sinon."""
    return "↑" if c["lo"] > 0 and c["rel"] >= SEUIL else "↓" if c["hi"] < 0 and c["rel"] <= -SEUIL else "="


def juger(sans: dict, avec: dict, planche: dict) -> dict:
    C = {m: comparer(sans, avec, planche, m) for m in MESURES}
    pire = [m for m, c in C.items() if signe(c) == "↑"]
    fort = [m for m in pire if C[m]["rel"] >= SEUIL_FORT]
    mieux = [m for m, c in C.items() if signe(c) == "↓"]
    v = "indispensable" if fort else "utile" if pire else "gênante" if mieux else "sans effet"
    return {"mesures": C, "verdict": v, "pire": pire, "mieux": mieux}


def extrapolation(d: dict) -> dict | None:
    """Moyenne des 7 tests (courbe, biais absolu, maintiens, épaisseur) ; None si le niveau 3 n'est pas complet."""
    T = [d.get(f"extrapole{k}") for k in range(len(EXTRA))]
    if any(t is None for t in T):
        return None
    m = lambda c: float(np.mean([t[c] for t in T]))
    return {"courbe": m("courbe_rms_log"), "biais": float(np.mean([abs(t["courbe_biais_log"]) for t in T])),
            "maintien": m("maintien_rms"), "epaisseur": m("e_apres_rms_mm"), "tests": T}


def comparer_extrapolation(sans: dict, avec: dict, planche: dict) -> dict:
    """Différence de la moyenne des 7 tests, et son intervalle à 95 % (tirage des planches, communes aux 7 tests)."""
    A, S = extrapolation(avec), extrapolation(sans)
    G = sorted(set(planche.values()))
    k = np.random.default_rng(0).integers(0, len(G), (2000, len(G)))
    W = np.stack([(k == j).sum(1) for j in range(len(G))], 1)             # nombre de fois où chaque planche est tirée
    out = {}
    for m, quad in (("courbe", True), ("maintien", False), ("epaisseur", True)):
        d = np.zeros((len(EXTRA), 2000))
        for q, (a, s) in enumerate(zip(A["tests"], S["tests"])):
            T = np.zeros((len(G), 3))
            for c in a["pieces"]:
                x, y = a["pieces"][c][m], s["pieces"][c][m]
                if x is not None and y is not None:
                    T[G.index(planche[c])] += (x * x, y * y, 1) if quad else (x, y, 1)
            U = W @ T
            with np.errstate(invalid="ignore", divide="ignore"):
                x, y = U[:, 0] / U[:, 2], U[:, 1] / U[:, 2]
            d[q] = np.sqrt(y) - np.sqrt(x) if quad else y - x
        lo, hi = np.nanpercentile(np.nanmean(d, 0), [2.5, 97.5])
        out[m] = {"avec": A[m], "sans": S[m], "rel": S[m] / A[m] - 1.0, "lo": float(lo), "hi": float(hi)}
    return out


def bilan(D: dict, planche: dict) -> list[dict]:
    """Une ligne par brique : verdict du niveau 2 (sinon 1), effet hors du domaine calibré (niveau 3), conclusion."""
    ref, L = D["reference"], []
    niv = "recalibre0" if "recalibre0" in ref else "brut0"
    for cle, st, nom, _, _ in _faites(D, niv):
        d = D[cle]
        v = "calcul instable" if d[niv].get("instables") else juger(d[niv], ref[niv], planche)["verdict"]
        x = None
        if extrapolation(d) and extrapolation(ref):
            c = comparer_extrapolation(d, ref, planche)
            x = {m: signe(c[m]) for m in c}
        fin = v
        if x and "↑" in x.values() and v in ("sans effet", "gênante"):
            fin = "utile"
        L.append({"cle": cle, "station": st, "nom": nom, "verdict": v, "extrapolation": x, "conclusion": fin})
    return L


NOMS_C = {V: "V*", R: "r", F: "f", TAU: "τ_180", KC: "k_c"}


def compensation(d: dict, ref: dict) -> str:
    """Constantes qui bougent d'au moins 30 % quand on recalibre sans la brique, et celles en butée."""
    if "recalibre0" not in d:
        return ""
    P, P0 = d["recalibre0"]["params"], ref["recalibre0"]["params"]
    t = [f"{NOMS_C[q]} {P0[q]:.3g} → {v:.3g}" + (" (butée)" if q in d["recalibre0"]["butee"] else "")
         for q, v in P.items() if abs(np.log(v / P0[q])) > np.log(1.3) or q in d["recalibre0"]["butee"]]
    return ", ".join(t)


def rapport(D: dict, planche: dict, version: str, n_couches: int) -> str:
    ref = D["reference"]
    recal = "recalibre0" in ref
    T = [f"# Étude d'ablation du v6 ({version})", "",
         "Une brique est retirée à la fois, tout le reste est gardé. " + __doc__.split("Règles de verdict")[0].split("\n\n", 1)[1].strip(), "",
         f"{len(planche)} pièces de la phase A, {n_couches} couches. ↑ : l'erreur augmente d'au moins 5 % sans la brique, hors du bruit ; "
         "↓ : elle baisse d'au moins 5 %, hors du bruit ; = : différence plus petite ou non mesurable. Recouvrance et autres "
         "vitesses (7 pièces à 2 et 200 mm/min) : contrôles, jamais calibrés, hors du verdict.", ""]

    def case(c):
        return f"{c['sans']:.3g} {signe(c)}"

    def vit(d, niv):
        x = d.get(f"vitesses_{niv}")
        return f"{x['courbe_rms_log']:.3g}" if x else "—"

    T += ["## Bilan", "", "| Conclusion | Briques |", "|---|---|"]
    L = bilan(D, planche)
    for v in ("indispensable", "utile", "sans effet", "gênante", "calcul instable"):
        n = [b["nom"] + (" (aussi hors du domaine calibré)" if b["extrapolation"] and "↑" in b["extrapolation"].values() else "")
             for b in L if b["conclusion"] == v]
        if n:
            T.append(f"| {v} ({len(n)}) | {' ; '.join(n)} |")
    T += ["", "La conclusion est le verdict du niveau le plus élevé calculé ; une brique « sans effet » au niveau 2 mais dont le "
          "retrait dégrade les conditions jamais vues (niveau 3) est classée « utile ».", ""]

    for niv, titre in (("brut0", "Niveau 1 : brique retirée, constantes inchangées"),
                       ("recalibre0", "Niveau 2 : brique retirée, constantes recalibrées")):
        if niv not in ref:
            continue
        r = ref[niv]
        T += [f"## {titre}", "",
              "| Station | Brique retirée | Remplacée par | Courbe (log10 σ) | Maintiens (r) | Épaisseur (mm) | Eau (points) | Recouvrance à la remontée (mm) | Autres vitesses (log10 σ) | "
              + ("Cohérence | Verdict |" if niv == "brut0" else "Constantes qui compensent | Verdict |"),
              "|---|---|---|---|---|---|---|---|---|---|---|",
              "| | **Modèle complet** | | " + " | ".join(f"**{r[MESURES[m][2]]:.3g}**" for m in MESURES)
              + f" | **{r['instantane_rms_mm']:.3g}** | **{vit(ref, niv)}** | " + (f"{9 - len(ref['coherence0']['echecs'])}/9" if niv == "brut0" else "") + " | |"]
        for cle, st, nom, rempl, _ in _faites(D, niv):
            j = juger(D[cle][niv], r, planche)
            fin = (f"{9 - len(D[cle]['coherence0']['echecs'])}/9" if "coherence0" in D[cle] else "—") if niv == "brut0" else compensation(D[cle], ref) or "—"
            T.append(f"| {st if st < 9 else '—'} | {nom} | {rempl} | " + " | ".join(case(j["mesures"][m]) for m in MESURES)
                     + f" | {D[cle][niv]['instantane_rms_mm']:.3g} | {vit(D[cle], niv)} | {fin} | "
                     + (f"calcul instable ({len(D[cle][niv]['instables'])} pièces) |" if D[cle][niv].get("instables") else f"{j['verdict']} |"))
        T.append("")
    if extrapolation(ref):
        r = extrapolation(ref)
        T += ["## Niveau 3 : conditions jamais vues (moyenne de 7 tests, constantes recalibrées à chaque test)", "",
              "| Brique retirée | Courbe (log10 σ) | Biais absolu | Maintiens (r) | Épaisseur (mm) |", "|---|---|---|---|---|",
              f"| **Modèle complet** | **{r['courbe']:.3f}** | **{r['biais']:.3f}** | **{r['maintien']:.3f}** | **{r['epaisseur']:.2f}** |"]
        for cle, _, nom, _, _ in _faites(D, "brut0"):
            x = extrapolation(D[cle])
            if x:
                c = comparer_extrapolation(D[cle], ref, planche)
                T.append(f"| {nom} | {x['courbe']:.3f} {signe(c['courbe'])} | {x['biais']:.3f} | {x['maintien']:.3f} {signe(c['maintien'])} | "
                         f"{x['epaisseur']:.2f} {signe(c['epaisseur'])} |")
        T.append("")
    ech = [(b[2], D[b[0]]["coherence0"]["echecs"]) for b in _faites(D, "coherence0") if D[b[0]]["coherence0"]["echecs"]]
    T += ["## Tests de cohérence perdus sans la brique", ""] + ([f"- {n} : {' ; '.join(e)}" for n, e in ech] or ["Aucun."])
    T += ["", "Règles de verdict" + __doc__.split("Règles de verdict")[1].rstrip()]
    return "\n".join(T)


def figure(D: dict, planche: dict, chemin: Path) -> None:
    """Pour chaque brique : erreur sans la brique / erreur du modèle complet, avant et après recalibration ; à droite, la
    courbe dans des conditions jamais vues (tiret : brique non testée à ce niveau)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ref = D["reference"]
    recal = "recalibre0" in ref
    B = _faites(D, "brut0")
    y, pos, yt, st = 0.0, {}, [], None
    for b in B:
        if b[1] != st:
            y += 1.0
            yt.append((y - 0.05, STATIONS[b[1]], b[1]))
            st = b[1]
            y += 0.95
        pos[b[0]] = y
        y += 1.0
    M = ["courbe", "maintien", "epaisseur", "eau"]
    x3 = extrapolation(ref) is not None
    fig, axs = plt.subplots(1, 5 if x3 else 4, figsize=(7.2, 0.172 * y + 1.0), sharey=True)
    orange, gris, noir = "#c4561a", "#8a8a8a", "#222222"
    def style(ax, titre):
        ax.axvline(1.0, color=noir, lw=0.8, zorder=1)
        ax.set_xscale("log")
        ax.set_xlim(0.68, 16)
        ax.set_xticks([1, 2, 5, 10])
        ax.set_xticklabels(["1", "2", "5", "10"])
        ax.xaxis.set_minor_locator(plt.NullLocator())
        ax.set_title(titre, fontsize=8, loc="left", linespacing=1.1)
        ax.tick_params(labelsize=7, length=2.5)
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x", color="#e8e8e8", lw=0.6)
        ax.set_axisbelow(True)
        for k in ("top", "right", "left"):
            ax.spines[k].set_visible(False)

    for ax, m in zip(axs, M):
        for b in B:
            c1 = comparer(D[b[0]]["brut0"], ref["brut0"], planche, m)
            c2 = comparer(D[b[0]]["recalibre0"], ref["recalibre0"], planche, m) if recal and "recalibre0" in D[b[0]] else None
            r1 = float(np.clip(c1["sans"] / c1["avec"], 0.72, 14.0))
            yy = pos[b[0]]
            ax.plot(r1, yy, "o", ms=3.6, mfc="white", mec=gris, mew=0.9, zorder=3)
            if c2:
                r2 = float(np.clip(c2["sans"] / c2["avec"], 0.72, 14.0))
                net = signe(c2) != "="
                ax.plot([1.0, r2], [yy, yy], color=orange if net else "#c9c9c9", lw=1.6, zorder=2, solid_capstyle="butt")
                ax.plot(r2, yy, "o", ms=4.2, color=orange if net else "#b5b5b5", zorder=4)
        style(ax, MESURES[m][0])
    if x3:
        for b in B:
            if not extrapolation(D[b[0]]):
                axs[4].plot(1.0, pos[b[0]], marker="_", ms=5, color="#b5b5b5", mew=0.9, zorder=3)      # non testée
                continue
            c = comparer_extrapolation(D[b[0]], ref, planche)["courbe"]
            net = signe(c) != "="
            axs[4].plot([1.0, 1 + c["rel"]], [pos[b[0]]] * 2, color=orange if net else "#c9c9c9", lw=1.6, zorder=2, solid_capstyle="butt")
            axs[4].plot(1 + c["rel"], pos[b[0]], "o", ms=4.2, color=orange if net else "#b5b5b5", zorder=4)
        style(axs[4], "Courbe extrapolée")
    axs[0].set_yticks([pos[b[0]] for b in B])
    axs[0].set_yticklabels([b[2] for b in B], fontsize=7)
    for yy, nom, s in yt:
        axs[0].text(-0.03, yy, f"Station {s} · {nom}" if s < 9 else nom, transform=axs[0].get_yaxis_transform(), ha="right", va="center",
                    fontsize=7, fontweight="bold")
    axs[0].set_ylim(y - 0.2, 0.4)
    h = [plt.Line2D([], [], marker="o", ls="", ms=3.6, mfc="white", mec=gris, label="constantes inchangées")]
    if recal:
        h += [plt.Line2D([], [], marker="o", color=orange, lw=1.6, ms=4.2, label="recalibrées : 5 % ou plus, hors du bruit"),
              plt.Line2D([], [], marker="o", color="#b5b5b5", lw=1.6, ms=4.2, label="recalibrées : effet négligeable")]
    fig.legend(handles=h, loc="upper center", ncol=3, fontsize=7, frameon=False, bbox_to_anchor=(0.6, 1.0), handletextpad=0.5,
               columnspacing=1.4)
    fig.tight_layout(rect=(0, 0.018, 1, 0.975), w_pad=0.6)
    fig.supxlabel("erreur sans la brique / erreur du modèle complet (1 = aucun effet)", fontsize=8, y=0.004)
    fig.savefig(chemin, dpi=300)
    plt.close(fig)
