"""Accès aux deux moteurs : C++ (calcul) et Python de référence (comparaison). L'interface passe par ici."""
from __future__ import annotations

import time
from dataclasses import dataclass

from . import chemins


@dataclass
class Versions:
    application: str
    moteur_cpp: str | None
    modele_cpp: str | None
    reference_python: str | None
    erreur: str | None = None


def versions() -> Versions:
    from . import VERSION
    erreur, v_cpp, m_cpp, v_py = None, None, None, None
    try:
        import densif_core
        v_cpp, m_cpp = densif_core.version(), densif_core.version_modele()
    except ImportError as e:                       # moteur non compilé
        erreur = f"moteur C++ introuvable : {e}"
    try:
        chemins.activer_reference()
        import densif5
        v_py = densif5.VERSION
    except ImportError as e:
        erreur = (erreur + " ; " if erreur else "") + f"référence Python introuvable : {e}"
    return Versions(VERSION, v_cpp, m_cpp, v_py, erreur)


@dataclass
class Chrono:
    brique: str
    n: int
    repetitions: int
    t_cpp_s: float
    t_python_s: float
    ecart_max_rel: float

    @property
    def gain(self) -> float:
        return self.t_python_s / self.t_cpp_s if self.t_cpp_s > 0 else float("nan")


def comparer_tridiagonal(n: int = 41, repetitions: int = 2000) -> Chrono:
    """Même système (pas implicite de conduction) résolu par le C++ et par scipy (référence) ; temps et écart."""
    import numpy as np
    from scipy.linalg import solve_banded
    import densif_core
    rng = np.random.default_rng(0)
    G = rng.uniform(1e1, 1e3, n - 1)
    b = rng.uniform(1e3, 1e5, n)
    b[:-1] += G
    b[1:] += G
    a, c, d = np.r_[0.0, -G], np.r_[-G, 0.0], rng.uniform(1e5, 1e6, n)
    ab = np.zeros((3, n))
    ab[0, 1:], ab[1], ab[2, :-1] = -G, b, -G
    t0 = time.perf_counter()
    for _ in range(repetitions):
        x_cpp = densif_core.tridiagonal(a, b, c, d)
    t1 = time.perf_counter()
    for _ in range(repetitions):
        x_py = solve_banded((1, 1), ab, d)
    t2 = time.perf_counter()
    return Chrono("système tridiagonal (conduction)", n, repetitions, t1 - t0, t2 - t1,
                  float(np.max(np.abs(x_cpp / x_py - 1))))


# ---------------------------------------------------------------------------------------------------------------
# Données et configuration (lecture par le modèle de référence : Excel, courbes, JSON ; aucun calcul du modèle)
# ---------------------------------------------------------------------------------------------------------------
_CACHE: dict = {}


def configuration() -> dict:
    """Configuration de référence (reference_python/config, calibration E14)."""
    if "config" not in _CACHE:
        chemins.activer_reference()
        from densif5.configuration import charger_tout
        _CACHE["config"] = charger_tout()
    return _CACHE["config"]


def essais() -> list:
    """Essais utilisables (Excel et courbes de presse de la référence)."""
    if "essais" not in _CACHE:
        chemins.activer_reference()
        from densif5.donnees.chargement import charger_essais
        _CACHE["essais"] = [e for e in charger_essais(configuration(), journal=lambda *a: None) if e.utilisable]
    return _CACHE["essais"]


def libelle_essai(e) -> str:
    """Pièce désignée par ses conditions, code entre parenthèses (comme indicateurs.csv)."""
    return f"{e.etiquette(avec_code=False)} ({e.code})"


def simulation(essai, avec_maintien: bool = True):
    """Simulation C++ reprenable d'une pièce (charge + maintien) avec la configuration de référence."""
    import densif_core
    return densif_core.Simulation(essai, configuration(), avec_maintien=avec_maintien)


def duree_reference(essai, avec_maintien: bool = True) -> float:
    """Durée (s) du même calcul par le moteur Python de référence (comparaison seulement)."""
    chemins.activer_reference()
    from densif5.resolution import integrateur
    t0 = time.perf_counter()
    integrateur.simuler_charge(essai, configuration(), avec_maintien=avec_maintien)
    return time.perf_counter() - t0


# Conditions d'un essai modifiables dans le simulateur (attributs lus par le moteur C++), avec leur unité
CONDITIONS = [("M0_pct", "humidité initiale M0", "%"), ("rho0", "masse volumique anhydre ρ0", "kg/m³"),
              ("e0_mm", "épaisseur e0", "mm"), ("W0_mm", "largeur W0", "mm"), ("L0_mm", "longueur L0", "mm"),
              ("T_initiale_C", "température initiale de la pièce", "°C"),
              ("T_plateaux_C", "température des plateaux", "°C"), ("v_mm_min", "vitesse de la traverse", "mm/min"),
              ("taux_compression", "taux de compression (course / e0)", "—"),
              ("t_maintien_min", "durée du maintien", "min")]


def essai_libre(base, **conditions):
    """Essai à conditions libres : copie d'une pièce réelle (base) dont on change des conditions (CONDITIONS).
    Sans courbe ni mesure d'épaisseur : c'est une prévision."""
    import dataclasses
    inconnues = set(conditions) - {k for k, _, _ in CONDITIONS}
    if inconnues:
        raise ValueError(f"conditions inconnues : {sorted(inconnues)}")
    c = {k: float(v) for k, v in conditions.items()}
    if c.get("taux_compression", 0.6) <= 0 or c.get("e0_mm", 1.0) <= 0 or c.get("v_mm_min", 1.0) <= 0:
        raise ValueError("taux de compression, épaisseur et vitesse doivent être positifs")
    return dataclasses.replace(base, code="libre", courbe=None, e_apres_mm=None, W_apres_mm=None, L_apres_mm=None,
                               m_apres_g=None, **c)


def conditions_de(essai) -> dict:
    """Valeurs des CONDITIONS d'un essai (taux : 0.60 par défaut, comme le protocole)."""
    d = {k: getattr(essai, k) for k, _, _ in CONDITIONS}
    d["taux_compression"] = d["taux_compression"] or 0.60
    return d


def mesures(essai) -> dict | None:
    """Mesures d'une pièce (lecture des courbes de presse par la référence) : charge σ(ε), relaxation pendant le
    maintien r(t) = σ(t)/σ(fin de charge), épaisseur après sortie. None sans courbe."""
    if essai.courbe is None:
        return None
    chemins.activer_reference()
    import numpy as np
    from densif5.analyse import indicateurs
    from densif5.calibration import maintien
    cfg = configuration()
    eps, sig = indicateurs.courbe_charge(essai, cfg["projet"]["mesure"])
    d = {"eps": eps, "sigma_MPa": sig, "e_apres_mm": essai.e_apres_mm, "t_maintien_s": None, "r_maintien": None}
    if maintien.avec_maintien([{"essai": essai}]):
        g = np.linspace(0.0, essai.courbe.duree_maintien_s - 1.0, 200)
        d["t_maintien_s"], d["r_maintien"] = g, maintien.relaxation_mesuree(essai, g)
    return d


def prediction(essai, config: dict | None = None) -> dict:
    """Prévision C++ depuis les seules conditions initiales (calibration de référence, ou config donnée) : charge,
    maintien, épaisseur après sortie (état à l'ouverture + courbes d'ouverture en forme fermée)."""
    import densif_core
    cfg = config if config is not None else configuration()
    r = densif_core.simuler_charge(essai, cfg, avec_maintien=essai.t_maintien_min > 0)
    d = {"eps": r["course_bois_mm"] / r["e0_mm"], "sigma_MPa": r["sigma_MPa"], "t_maintien_s": None,
         "r_maintien": None}
    if r["sigma_maintien_MPa"] is not None and len(r["sigma_maintien_MPa"]):
        d["t_maintien_s"], d["r_maintien"] = r["t_maintien_s"], r["sigma_maintien_MPa"] / r["sigma_MPa"][-1]
    et = densif_core.etat_ouverture(essai, cfg)
    d["e_apres_mm"] = densif_core.ouverture_complete(essai, et, cfg)["epaisseur_apres_mm"]
    return d


# Protocoles libres : types de segments du moteur C++ (cycles) et leurs réglages (clé, libellé, unité)
SEGMENTS = {"charge": [("taux", "taux visé (course / e0)", "—"), ("vitesse_mm_min", "vitesse", "mm/min")],
            "maintien": [("duree_s", "durée", "s")], "decharge": [("force_N", "jusqu'à la force", "N")],
            "maintien_force": [("duree_s", "durée", "s")], "sortie": [("delai_s", "délai à l'air", "s")]}


def protocole_standard(essai) -> list[dict]:
    """Protocole des essais (charge, maintien, décharge à 200 N, suivi 60 s, sortie 10 s), par le moteur C++."""
    import densif_core
    return densif_core.protocole_standard(essai, configuration()["projet"]["protocole"].get("maintien_minimal_s", 1.0))


def simuler_protocole(essai, segments: list[dict]) -> dict:
    """Protocole libre par le moteur C++ (densif_core.simuler_cycles) ; erreurs du moteur en ValueError."""
    import densif_core
    return densif_core.simuler_cycles(essai, configuration(), segments)


# Grandeurs par couche relevées pour la page « Intérieur » : (clé, libellé, unité)
GRANDEURS_COUCHES = [("T_C", "température T", "°C"), ("M", "humidité M", "%"), ("T_moins_Tg", "T − Tg (paroi)", "°C"),
                     ("E_MPa", "module de paroi E", "MPa"), ("E_r_MPa", "module des parois effondrées E_r", "MPa"),
                     ("eps", "déformation ε", "—"), ("eps_p", "déformation visqueuse ε_p", "—"),
                     ("rho_kg_m3", "masse volumique anhydre de la couche ρ0 h0/h", "kg/m³"),
                     ("h_mm", "épaisseur de la couche h", "mm")]


def releve_interieur(essai, avec_maintien: bool = True, avancement=None, arret=None) -> dict:
    """Calcul C++ pas à pas (Simulation.pas) avec relevé de Simulation.etat() après chaque pas.
    Renvoie {"t_s": (n,), "sigma_MPa": (n,), "phase": [n], "z0_mm": (N,), clé: (n, N) pour GRANDEURS_COUCHES}.
    avancement(t_s, phase) est appelé de temps en temps ; arret() → True interrompt le calcul (None renvoyé)."""
    import numpy as np
    sim = simulation(essai, avec_maintien)
    lignes, t, s, ph = {k: [] for k, _, _ in GRANDEURS_COUCHES}, [], [], []
    n = 0
    while sim.prochain_bloc:                     # (termine ne passe à vrai qu'au pas() suivant la fin)
        sim.pas()
        et = sim.etat()
        N = len(et["T_C"])
        for k in ("T_C", "M", "eps", "eps_p", "h_mm"):
            lignes[k].append(np.asarray(et[k], float))
        lignes["T_moins_Tg"].append(np.asarray(et["T_C"]) - np.asarray(et["Tg_C"]))
        for k in ("E_MPa", "E_r_MPa"):
            lignes[k].append(np.full(N, np.nan) if et[k] is None else np.asarray(et[k], float))
        lignes["rho_kg_m3"].append(essai.rho0 / (1.0 - np.asarray(et["eps"])))     # masse anhydre conservée
        t.append(et["t_s"]); s.append(et["sigma_MPa"]); ph.append(et["phase"])
        n += 1
        if avancement is not None and n % 50 == 0:
            avancement(et["t_s"], et["phase"])
        if arret is not None and arret():
            return None
    d = {k: np.vstack(v) for k, v in lignes.items()}
    d.update(t_s=np.asarray(t), sigma_MPa=np.asarray(s), phase=ph, z0_mm=np.asarray(sim.resultat()["z0_mm"]),
             e0_mm=essai.e0_mm)
    return d


# ---------------------------------------------------------------------------------------------------------------
# Constantes du matériau (config/materiau_peuplier.json de la référence) : lecture, jeux modifiés
# ---------------------------------------------------------------------------------------------------------------
STATUTS = {"LIT": "littérature", "DER": "dérivée", "CAL": "calibrée", "PROP": "proposée (hors littérature)",
           "HYP": "hypothèse", "MES": "mesurée"}


def constantes() -> list[dict]:
    """Toutes les constantes (entrées avec « valeur ») : chemin, valeur, unité, statut, source, note, plage."""
    out = []

    def parcourir(d, chemin):
        if isinstance(d, dict) and "valeur" in d and not isinstance(d["valeur"], (dict, list)):
            out.append({"chemin": chemin, "valeur": d["valeur"], "unite": d.get("unite", ""),
                        "statut": d.get("etiquette", ""), "source": d.get("source") or "source à compléter",
                        "verifie": d.get("verifie", ""), "note": d.get("note", ""),
                        "plage": d.get("plage_litterature"), "calibration": d.get("calibration", "")})
            return
        if isinstance(d, dict):
            for k, v in d.items():
                if not k.startswith("_"):
                    parcourir(v, f"{chemin}.{k}" if chemin else k)

    parcourir(configuration()["materiau"], "")
    return out


def config_modifiee(valeurs: dict) -> dict:
    """Copie de la configuration de référence avec {chemin: valeur} (la référence n'est jamais modifiée)."""
    import copy
    cfg = copy.deepcopy(configuration())
    for chemin, v in valeurs.items():
        d = cfg["materiau"]
        for k in chemin.split("."):
            d = d[k]
        d["valeur"] = float(v)
    return cfg


def dossier_jeux():
    d = chemins.dossier_utilisateur() / "jeux_constantes"
    d.mkdir(parents=True, exist_ok=True)
    return d


def sauver_jeu(nom: str, valeurs: dict) -> "Path":
    """Jeu de constantes modifiées, dans le dossier de l'utilisateur (JSON)."""
    import json
    import re
    propre = re.sub(r"[^\w .-]", "", nom, flags=re.UNICODE).strip() or "jeu"
    f = dossier_jeux() / f"{propre}.json"
    f.write_text(json.dumps({"nom": nom, "valeurs": valeurs}, indent=2, ensure_ascii=False), encoding="utf-8")
    return f


def jeux() -> dict:
    import json
    out = {}
    for f in sorted(dossier_jeux().glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            out[d.get("nom", f.stem)] = d["valeurs"]
        except (ValueError, KeyError):
            continue
    return out


def valider(journal=None, plis=None, max_evaluations=None, arret=None) -> dict:
    """Validation croisée par réplicat, toutes les simulations en C++ (densif_core.validation.valider).
    journal(texte) : avancement ; arret() → True : interruption entre deux plis (résultats partiels)."""
    chemins.activer_reference()
    from densif_core import validation
    cfg = configuration()
    lignes = validation.lignes_essais(cfg)
    if arret is None:
        return validation.valider(cfg, lignes, journal=journal, plis=plis, max_evaluations=max_evaluations,
                                  essais_complets=False)
    from densif5.calibration import decoupage
    noms = [n for n, _, _ in decoupage.plis_replicats(lignes, cfg["projet"]) if plis is None or n in plis]
    res = {"plis": [], "duree_s": 0.0}
    for n in noms:
        if arret():
            break
        r = validation.valider(cfg, lignes, journal=journal, plis=[n], max_evaluations=max_evaluations,
                               essais_complets=False)
        res["plis"] += r["plis"]
        res["duree_s"] += r["duree_s"]
    res["incertitudes"] = validation.incertitudes(res["plis"])
    return res
