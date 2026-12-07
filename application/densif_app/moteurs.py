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


def simulation(essai, avec_maintien: bool = True, config: dict | None = None):
    """Simulation C++ reprenable d'une pièce (charge + maintien) avec la configuration de référence (ou config)."""
    import densif_core
    return densif_core.Simulation(essai, configuration() if config is None else config, avec_maintien=avec_maintien)


def config_protocole(**reglages) -> dict:
    """Copie de la configuration de référence dont on change des réglages du protocole (config/projet.json,
    « protocole » : par exemple mise_en_place_s). La référence n'est jamais modifiée."""
    import copy
    ref = configuration()["projet"]["protocole"]
    inconnus = set(reglages) - set(ref)
    if inconnus:
        raise ValueError(f"réglages du protocole inconnus : {sorted(inconnus)}")
    cfg = dict(configuration())
    cfg["projet"] = copy.deepcopy(cfg["projet"])
    cfg["projet"]["protocole"].update({k: float(v) for k, v in reglages.items()})
    return cfg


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
                     ("Es_MPa", "raideur de la paroi Es", "MPa"),
                     ("E_MPa", "module élastique de la couche E* (cellules intactes)", "MPa"),
                     ("E_r_MPa", "module des parois effondrées E_r (décharge)", "MPa"),
                     ("eps", "déformation ε", "—"), ("eps_p", "déformation visqueuse ε_p", "—"),
                     ("rho_kg_m3", "masse volumique anhydre de la couche ρ0 h0/h", "kg/m³"),
                     ("h_mm", "épaisseur de la couche h", "mm"),
                     ("pores_ouverts", "porosité ouverte à la vapeur (1 = lumens ouverts, 0 = fermés)", "—")]


def releve_interieur(essai, avec_maintien: bool = True, avancement=None, arret=None, config: dict | None = None) -> dict:
    """Calcul C++ pas à pas (Simulation.pas) avec relevé de Simulation.etat() après chaque pas.
    Renvoie {"t_s": (n,), "sigma_MPa": (n,), "phase": [n], "z0_mm": (N,), clé: (n, N) pour GRANDEURS_COUCHES
    (Es_MPa : densif_core.module_paroi pour T et M de l'instant),
    et aussi Tg_C, sc_MPa, eD (n, N) ; NaN avant le premier bloc « modules »}.
    avancement(t_s, phase) est appelé de temps en temps ; arret() → True interrompt le calcul (None renvoyé)."""
    import numpy as np
    sim = simulation(essai, avec_maintien, config)
    lignes, t, s, ph, tg = {k: [] for k, _, _ in GRANDEURS_COUCHES}, [], [], [], []
    extra = {"sc_MPa": [], "eD": []}             # contrainte d'effondrement et déformation de densification
    n = 0
    while sim.prochain_bloc:                     # (termine ne passe à vrai qu'au pas() suivant la fin)
        sim.pas()
        et = sim.etat()
        N = len(et["T_C"])
        for k in ("T_C", "M", "eps", "eps_p", "h_mm", "pores_ouverts"):
            lignes[k].append(np.asarray(et[k], float))
        lignes["T_moins_Tg"].append(np.asarray(et["T_C"]) - np.asarray(et["Tg_C"]))
        for k in ("sc_MPa", "eD"):
            extra[k].append(np.full(N, np.nan) if et[k] is None else np.asarray(et[k], float))
        for k in ("E_MPa", "E_r_MPa"):
            lignes[k].append(np.full(N, np.nan) if et[k] is None else np.asarray(et[k], float))
        lignes["rho_kg_m3"].append(essai.rho0 / (1.0 - np.asarray(et["eps"])))     # masse anhydre conservée
        t.append(et["t_s"]); s.append(et["sigma_MPa"]); ph.append(et["phase"]); tg.append(np.asarray(et["Tg_C"]))
        n += 1
        if avancement is not None and n % 50 == 0:
            avancement(et["t_s"], et["phase"])
        if arret is not None and arret():
            return None
    d = {k: np.vstack(v) for k, v in lignes.items() if v}
    import densif_core
    cfg = configuration() if config is None else config
    # raideur de la paroi (module d'effondrement, C++ module_paroi) pour T et M de chaque instant
    d["Es_MPa"] = np.asarray(densif_core.module_paroi(d["T_C"], d["M"], densif_core.parametres(cfg["materiau"],
                                                                                              cfg["modele"])), float)
    d.update(t_s=np.asarray(t), sigma_MPa=np.asarray(s), phase=ph, z0_mm=np.asarray(sim.resultat()["z0_mm"]),
             e0_mm=essai.e0_mm, Tg_C=np.vstack(tg), **{k: np.vstack(v) for k, v in extra.items()})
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


def config_modifiee(valeurs: dict, choix: dict | None = None) -> dict:
    """Copie de la configuration de référence avec {chemin: valeur} (constantes de materiau_peuplier.json) et
    {chemin: choix} (briques : « modele.… » ou « materiau.… », voir briques()). La référence n'est jamais modifiée."""
    import copy
    cfg = copy.deepcopy(configuration())
    for chemin, v in valeurs.items():
        d = cfg["materiau"]
        for k in chemin.split("."):
            d = d[k]
        d["valeur"] = float(v)
    for chemin, v in (choix or {}).items():
        cles = chemin.split(".")
        d = cfg
        for k in cles[:-1]:
            d = d[k]
        if cles[-1] not in d:
            raise KeyError(f"brique inconnue : {chemin}")
        d[cles[-1]] = v
    return cfg


# ---------------------------------------------------------------------------------------------------------------
# Briques activables : choix de lois (config/modele.json), options du matériau, briques coupées par une constante
# nulle. Textes repris tels quels des fichiers de la référence (aucun texte inventé).
# ---------------------------------------------------------------------------------------------------------------
# Options du matériau écrites en texte dans materiau_peuplier.json : (chemin, valeurs lues par la référence, note)
_OPTIONS_MATERIAU = [
    ("paroi_en_place.transition", ["lignine", "hemicelluloses"], "paroi_en_place._note_transition"),
    ("paroi_en_place.module_effondre", ["relaxe", "elastique"], "paroi_en_place._note_module_effondre"),
    ("viscosite.mecanosorption_module", ["vitreux", "couche"], "viscosite._mecanosorption_module_aide"),
    ("solide_cellulaire.recouvrance_humidite.forme", ["aucune", "M", "M_plus_Mc"],
     "solide_cellulaire.recouvrance_humidite.note"),
]
# Briques actives dans la référence que coupe une constante nulle, sans « 0 = … » dans leur note
_COUPURES_EN_PLUS = ["viscosite.mecanosorption", "solide_cellulaire.longueur_bande_mm"]
# Choix de modele.json qui ne servent pas à la simulation d'une pièce (diagnostic E0)
_SANS_EFFET = {"modele.thermique": "sert au diagnostic E0 (normalisation, exploration) ; la simulation d'une pièce "
                                   "utilise toujours les volumes finis"}


def _lire(d: dict, chemin: str):
    for k in chemin.split("."):
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def _option(texte) -> tuple:
    """« kwei » ou « reuss (hémicelluloses et …) » → (valeur, description)."""
    t = str(texte)
    v, _, reste = t.partition(" ")
    reste = reste.strip()
    if reste.startswith("(") and reste.endswith(")"):
        reste = reste[1:-1]
    elif reste.startswith(":"):
        reste = reste[1:]
    return v, reste.strip() or t


def briques() -> list[dict]:
    """Briques activables, lues dans la configuration de référence. Chaque brique : {chemin, groupe, reference,
    options [(valeur, description)], note, effet (sert à la simulation), sorte « choix » ou « coupure »}.
    Choix : chemin « modele.… » ou « materiau.… » (config_modifiee(…, choix)). Coupure : chemin d'une constante
    (config_modifiee(valeurs)) ; la couper = la mettre à 0."""
    import re
    cfg = configuration()
    mod, mat = cfg["modele"], cfg["materiau"]
    out = []

    def choix(chemin, ref, options, note, groupe):
        out.append({"chemin": chemin, "groupe": groupe, "reference": ref, "options": options, "note": note or "",
                    "effet": chemin not in _SANS_EFFET, "sans_effet": _SANS_EFFET.get(chemin, ""),
                    "sorte": "choix"})

    for k, v in mod.items():
        if k.startswith("_"):
            continue
        if isinstance(v, dict):
            for sk, sv in v.items():
                if sk.startswith("_"):
                    continue
                liste = v.get(f"_choix_{sk}") or v.get("_choix_possibles")
                if liste:
                    choix(f"modele.{k}.{sk}", sv, [_option(o) for o in liste], v.get(f"_note_{sk}", ""),
                          "Lois (config/modele.json)")
        elif isinstance(v, bool):
            opts = [(True, "oui"), (False, "non")]
            if k == "gonflement_paroi":     # option « initiale » de la référence (JOURNAL_V5.md, E4h, non retenue)
                opts.append(("initiale", "à l'humidité initiale de la pièce (E4h, option non retenue : "
                                         "JOURNAL_V5.md)"))
            choix(f"modele.{k}", v, opts, mod.get(f"_note_{k}", ""), "Lois (config/modele.json)")
        elif mod.get(f"_choix_{k}"):
            choix(f"modele.{k}", v, [_option(o) for o in mod[f"_choix_{k}"]], mod.get(f"_note_{k}", ""),
                  "Lois (config/modele.json)")
    for chemin, valeurs, note in _OPTIONS_MATERIAU:
        ref = _lire(mat, chemin)
        if ref is not None:
            choix(f"materiau.{chemin}", ref, [(x, x) for x in valeurs], _lire(mat, note) or "",
                  "Options du matériau (materiau_peuplier.json)")
    for c in constantes():
        if not isinstance(c["valeur"], (int, float)):
            continue
        if re.search(r"(?<![\d.])0 = ", c["note"]) or c["chemin"] in _COUPURES_EN_PLUS:
            out.append({"chemin": c["chemin"], "groupe": "Briques coupées par une constante nulle",
                        "reference": float(c["valeur"]), "options": [], "note": c["note"], "effet": True,
                        "sans_effet": "", "sorte": "coupure", "unite": c["unite"], "statut": c["statut"]})
    return out


def fiche_constante(chemin: str) -> str | None:
    """Fiche Markdown d'une constante (contenu/constantes/<chemin>.md : sens physique, effet d'une variation, avec
    la source dans la documentation de la référence) ; None si elle n'existe pas (« source à compléter »)."""
    f = chemins.dossier_contenu() / "constantes" / f"{chemin}.md"
    return f.read_text(encoding="utf-8") if f.is_file() else None


def effet_variation(essai, chemin: str, fraction: float = 0.10, valeurs: dict | None = None,
                    choix: dict | None = None) -> dict:
    """Effet MESURÉ (moteur C++) d'une variation de ±fraction de la constante `chemin` autour de sa valeur courante
    (constantes `valeurs` et briques `choix` déjà modifiées comprises) : σ en fin de charge et épaisseur après sortie
    à −fraction, 0, +fraction. {"valeur", "x": [v−, v, v+], "sigma_fin_MPa": [...], "e_apres_mm": [...]}."""
    base = dict(valeurs or {})
    v0 = float(base.get(chemin, next(c["valeur"] for c in constantes() if c["chemin"] == chemin)))
    if v0 == 0.0:
        raise ValueError("valeur nulle : une variation relative est sans objet")
    xs = [v0 * (1.0 - fraction), v0, v0 * (1.0 + fraction)]
    sig, ep = [], []
    for x in xs:
        r = prediction(essai, config_modifiee({**base, chemin: x}, choix))
        sig.append(float(r["sigma_MPa"][-1]))
        ep.append(float(r["e_apres_mm"]))
    return {"valeur": v0, "x": xs, "sigma_fin_MPa": sig, "e_apres_mm": ep, "fraction": fraction}


def dossier_jeux():
    d = chemins.dossier_utilisateur() / "jeux_constantes"
    d.mkdir(parents=True, exist_ok=True)
    return d


def sauver_jeu(nom: str, valeurs: dict, choix: dict | None = None) -> "Path":
    """Jeu de constantes modifiées (et de briques choisies), dans le dossier de l'utilisateur (JSON)."""
    import json
    import re
    propre = re.sub(r"[^\w .-]", "", nom, flags=re.UNICODE).strip() or "jeu"
    f = dossier_jeux() / f"{propre}.json"
    d = {"nom": nom, "valeurs": valeurs}
    if choix:
        d["choix"] = choix
    f.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    return f


def jeux(complet: bool = False) -> dict:
    """{nom: valeurs} ; complet=True : {nom: {"valeurs": …, "choix": …}}."""
    import json
    out = {}
    for f in sorted(dossier_jeux().glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            out[d.get("nom", f.stem)] = ({"valeurs": d["valeurs"], "choix": d.get("choix", {})} if complet
                                         else d["valeurs"])
        except (ValueError, KeyError):
            continue
    return out


# Domaine des essais (densif5.resolution.simulation_libre.DOMAINE) : clé de la référence → attribut de l'essai
_ATTRIBUTS_DOMAINE = {"humidite_pct": ("M0_pct", "humidité initiale M0", "%"),
                      "T_piece_C": ("T_initiale_C", "température initiale de la pièce", "°C"),
                      "T_plateaux_C": ("T_plateaux_C", "température des plateaux", "°C"),
                      "vitesse_mm_min": ("v_mm_min", "vitesse de la traverse", "mm/min"),
                      "masse_volumique_anhydre_kg_m3": ("rho0", "masse volumique anhydre ρ0", "kg/m³"),
                      "taux_compression": ("taux_compression", "taux de compression", "—")}


def hors_domaine(essai) -> list[str]:
    """Conditions de la pièce hors du domaine couvert par les essais (phases A, B, C), d'après le DOMAINE de la
    référence (resolution/simulation_libre.py) : au-delà, la prévision est une extrapolation."""
    chemins.activer_reference()
    from densif5.resolution.simulation_libre import DOMAINE
    out = []
    for k, (a, b) in DOMAINE.items():
        attr, nom, u = _ATTRIBUTS_DOMAINE[k]
        v = getattr(essai, attr, None)
        if attr == "taux_compression" and not v:
            v = 0.60                                         # défaut du protocole (comme simulation_libre)
        if v is not None and not a <= float(v) <= b:
            u = "" if u == "—" else f" {u}"
            out.append(f"{nom} = {float(v):g}{u} (essais : {a:g} à {b:g}{u})")
    return out


def forme_validation(res: dict) -> dict:
    """Critères de forme des plis « réplicat » (densif5.analyse.forme.synthese : RMS, biais, n) et leurs planchers
    (forme.plancher : dispersion entre planches, sur les seules mesures), comme le rapport de `valider`."""
    chemins.activer_reference()
    from densif5.analyse import forme
    lig = [o for nom, _, ev in res["plis"] if nom.startswith("réplicat") for o in ev["lignes"]]
    if not lig:
        return {}
    syn, pl = forme.synthese(lig), forme.plancher(lig, configuration()["projet"]["indicateurs"])
    return {k: {**d, "plancher": pl.get(k, float("nan"))} for k, d in syn.items()}


NOMS_FORME = {"E_app": "module apparent (log10)", "sigma_y": "limite élastique σ_y (log10)",
              "sigma_pl": "contrainte de plateau (log10)", "pente_rel": "pente relative du plateau",
              "eps_D": "début de densification ε_D", "remontee": "raideur de la densification (log10)",
              "E_el": "pente élastique, fenêtre fine (log10)", "sigma_coude": "contrainte au coude (log10)",
              "eps_coude": "déformation au coude", "larg_coude": "largeur du coude"}


def empreinte_configuration() -> str:
    """Empreinte de la configuration de référence (une mise à jour du modèle la change)."""
    import hashlib
    import json
    t = json.dumps(configuration(), sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(t.encode("utf-8")).hexdigest()[:16]


def fichier_validation():
    return chemins.dossier_utilisateur() / "validation" / "derniere_validation.pickle"


def sauver_validation(res: dict) -> "Path":
    """Garde le résultat de la dernière validation (dossier utilisateur) pour ne pas relancer le calcul."""
    import datetime
    import pickle
    f = fichier_validation()
    f.parent.mkdir(parents=True, exist_ok=True)
    d = {"resultat": res, "date": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
         "application": versions().application, "modele": versions().modele_cpp,
         "configuration": empreinte_configuration()}
    tmp = f.with_suffix(".tmp")
    tmp.write_bytes(pickle.dumps(d))
    tmp.replace(f)
    return f


def derniere_validation() -> dict | None:
    """{"resultat", "date", "application", "modele", "configuration"} de la dernière validation sauvée, ou None
    (absente, illisible, ou calculée par un autre modèle C++ ou une autre configuration de référence)."""
    import pickle
    f = fichier_validation()
    if not f.is_file():
        return None
    try:
        d = pickle.loads(f.read_bytes())
    except Exception:
        return None
    if d.get("modele") != versions().modele_cpp or d.get("configuration") != empreinte_configuration():
        return None
    return d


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


# ---------------------------------------------------------------------------------------------------------------
# Parcours du modèle (refonte R2), glossaire (R4), noms des constantes (R5) : contenu/, textes repris de la
# documentation de la référence par « extrait »
# ---------------------------------------------------------------------------------------------------------------
def _json_contenu(*parties):
    import json
    return json.loads((chemins.dossier_contenu().joinpath(*parties)).read_text(encoding="utf-8"))


def parcours() -> dict:
    """Stations du parcours du modèle (contenu/parcours/stations.json)."""
    return _json_contenu("parcours", "stations.json")


def glossaire() -> list[dict]:
    """Termes du glossaire (contenu/explications/glossaire.json)."""
    return _json_contenu("explications", "glossaire.json")["termes"]


def noms_constantes() -> dict:
    """Nom en français de chaque constante (contenu/constantes/noms.json)."""
    if "noms" not in _CACHE:
        _CACHE["noms"] = _json_contenu("constantes", "noms.json")["noms"]
    return _CACHE["noms"]


def nom_constante(chemin: str) -> str:
    return noms_constantes().get(chemin, chemin)


def section_documentation(fichier: str, debut_titre: str) -> str:
    """Section entière d'un document de reference_python/documentation/ (titre exclu), reprise telle quelle."""
    return extrait({"fichier": fichier, "section": debut_titre})


def sections_journal() -> list[tuple[str, str]]:
    """Étapes E0 → E14 du journal du modèle (JOURNAL_V5.md) : (titre de la section, titre complet de la ligne)."""
    lignes = (chemins.dossier_reference() / "documentation" / "JOURNAL_V5.md").read_text(encoding="utf-8").splitlines()
    return [(l[3:].split(" — ")[0].strip(), l) for l in lignes if l.startswith("## E")]


def extrait(ex: dict) -> str:
    """Texte repris tel quel de reference_python/documentation/<fichier> : la section dont le titre commence par
    ex["section"], de la ligne qui contient ex["debut"] à la première ligne suivante qui contient ex["fin"] (sans
    « debut » : toute la section ; sans « fin » : la seule ligne de « debut »). ValueError si introuvable."""
    lignes = (chemins.dossier_reference() / "documentation" / ex["fichier"]).read_text(encoding="utf-8").splitlines()
    i0 = next((i for i, l in enumerate(lignes) if l.startswith(ex["section"])), None)
    if i0 is None:
        raise ValueError(f"section introuvable : {ex['section']} ({ex['fichier']})")
    i1 = next((i for i in range(i0 + 1, len(lignes)) if lignes[i].startswith("## ")), len(lignes))
    sec = lignes[i0 + 1:i1]
    if "debut" not in ex:
        return "\n".join(sec).strip()
    a = next((i for i, l in enumerate(sec) if ex["debut"] in l), None)
    if a is None:
        raise ValueError(f"début introuvable dans {ex['section']} : {ex['debut']}")
    if "fin" not in ex:
        return sec[a]
    b = next((i for i in range(a, len(sec)) if ex["fin"] in sec[i]), None)
    if b is None:
        raise ValueError(f"fin introuvable dans {ex['section']} : {ex['fin']}")
    return "\n".join(sec[a:b + 1])


# ---------------------------------------------------------------------------------------------------------------
# Outils (J10) : sensibilité, export CSV et PDF. Tout calcul physique est fait par le moteur C++.
# ---------------------------------------------------------------------------------------------------------------
def constantes_calibrees() -> list[str]:
    """Constantes de statut CAL (calibrées sur les essais), non nulles : celles dont la sensibilité intéresse."""
    return [c["chemin"] for c in constantes() if c["statut"] == "CAL" and isinstance(c["valeur"], (int, float))
            and float(c["valeur"]) != 0.0]


def sensibilite(essai, chemins: list[str] | None = None, fraction: float = 0.10, travailleurs: int | None = None,
                avancement=None) -> list[dict]:
    """Effet mesuré (C++) de ±fraction sur chaque constante : σ en fin de charge et épaisseur après sortie.
    Calculs en parallèle (fils ; le moteur C++ relâche le GIL) ; résultat dans l'ordre de `chemins`, identique en
    série et en parallèle (calculs indépendants). Sensibilité s_σ = (σ+ − σ−)/(2 fraction σ0) ≈ d ln σ / d ln x."""
    import os
    from concurrent.futures import ThreadPoolExecutor
    chemins = constantes_calibrees() if chemins is None else list(chemins)
    n = travailleurs or max(1, min(len(chemins), os.cpu_count() or 1))
    fini = [0]

    def un(ch):
        r = effet_variation(essai, ch, fraction)
        s, e = r["sigma_fin_MPa"], r["e_apres_mm"]
        r.update(chemin=ch, nom=nom_constante(ch), s_sigma=(s[2] - s[0]) / (2 * fraction * s[1]),
                 de_apres_mm=(e[2] - e[0]) / 2)
        fini[0] += 1
        if avancement is not None:
            avancement(fini[0], len(chemins))
        return r
    if n == 1:
        return [un(c) for c in chemins]
    with ThreadPoolExecutor(max_workers=n) as ex:
        return list(ex.map(un, chemins))


def _ecrire_csv(chemin, entetes: list[str], colonnes: list) -> None:
    """CSV au format du projet : séparateur « ; », point décimal, UTF-8 avec BOM (lisible par Excel)."""
    import csv
    import numpy as np
    from pathlib import Path
    cols = [np.asarray(c) for c in colonnes]
    n = max(len(c) for c in cols)
    with Path(chemin).open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(entetes)
        for i in range(n):
            ligne = []
            for c in cols:
                if i >= len(c):
                    ligne.append("")
                else:
                    x = c[i]
                    ligne.append(x if isinstance(x, str) else ("" if not np.isfinite(float(x)) else repr(float(x))))
            w.writerow(ligne)


def exporter_csv(essai, dossier, releve: dict | None = None) -> list:
    """Résultats de la pièce en CSV : courbe prévue (protocole standard), courbe mesurée (s'il y en a une), état de
    chaque couche en fin de charge (relevé C++). Renvoie les fichiers écrits."""
    import numpy as np
    from pathlib import Path
    d = Path(dossier)
    d.mkdir(parents=True, exist_ok=True)
    nom = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in essai.code)
    out = []
    r = simuler_protocole(essai, protocole_standard(essai))
    ec = np.asarray(r["ecrasement_mm"])
    f = d / f"{nom}_courbe_prevue.csv"
    _ecrire_csv(f, ["t_s", "segment", "ecrasement_mm", "epaisseur_mm", "eps", "sigma_MPa"],
                [r["t_s"], [str(int(s)) for s in r["segment"]], ec, r["e0_mm"] - ec, ec / r["e0_mm"], r["sigma_MPa"]])
    out.append(f)
    m = mesures(essai)
    if m is not None:
        f = d / f"{nom}_courbe_mesuree.csv"
        _ecrire_csv(f, ["eps", "sigma_MPa"], [m["eps"], m["sigma_MPa"]])
        out.append(f)
    rl = releve if releve is not None else releve_interieur(essai, avec_maintien=True)
    idx = [i for i, p in enumerate(rl["phase"]) if p == "charge"]
    i = idx[-1] if idx else len(rl["t_s"]) - 1
    cles = [k for k, _, _ in GRANDEURS_COUCHES] + ["Tg_C", "sc_MPa", "eD"]
    f = d / f"{nom}_couches_fin_de_charge.csv"
    _ecrire_csv(f, ["z0_mm"] + cles, [rl["z0_mm"]] + [rl[k][i] for k in cles])
    out.append(f)
    return out


def exporter_pdf(essai, chemin, releve: dict | None = None) -> "Path":
    """Rapport PDF de la pièce (deux pages) : conditions, courbe prévue et mesurée, épaisseur après sortie, état des
    couches en fin de charge. Valeurs du moteur C++ ; matplotlib ne fait que tracer."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.backends.backend_pdf import PdfPages
    from pathlib import Path
    from . import theme
    p = prediction(essai)
    m = mesures(essai)
    rl = releve if releve is not None else releve_interieur(essai, avec_maintien=True)
    idx = [i for i, ph in enumerate(rl["phase"]) if ph == "charge"]
    i = idx[-1] if idx else len(rl["t_s"]) - 1
    chemin = Path(chemin)
    with PdfPages(chemin) as pdf:
        fig = plt.figure(figsize=(8.27, 11.69))
        fig.text(0.08, 0.95, "Densification du peuplier — prévision du modèle", fontsize=15, weight="bold")
        fig.text(0.08, 0.925, libelle_essai(essai), fontsize=10, color=theme.DISCRET)
        lignes = [f"{lib} : {float(v):g}{'' if u == '—' else ' ' + u}" for (k, lib, u), v in
                  zip(CONDITIONS, conditions_de(essai).values())]
        fig.text(0.08, 0.90, "\n".join(lignes), fontsize=9, va="top", linespacing=1.5)
        ax = fig.add_axes([0.1, 0.38, 0.82, 0.3])
        ax.plot(p["eps"], p["sigma_MPa"], color=theme.PREVISION, lw=2, label="prévision du modèle (C++)")
        if m is not None:
            ax.plot(m["eps"], m["sigma_MPa"], color=theme.MESURE, lw=1.6, label="mesure de la presse")
        ax.set_xlabel("écrasement du bois ε")
        ax.set_ylabel("σ (MPa)")
        ax.legend(frameon=False)
        ax.grid(alpha=0.2)
        t = (f"Épaisseur après sortie prévue : {p['e_apres_mm']:.2f} mm"
             + (f" ; mesurée : {m['e_apres_mm']:.2f} mm" if m is not None and m["e_apres_mm"] is not None else ""))
        fig.text(0.08, 0.31, t, fontsize=10)
        fig.text(0.08, 0.05, f"Application {__import__('densif_app').VERSION} · modèle {versions().modele_cpp} · "
                 "calibration de référence (E14).", fontsize=8, color=theme.DISCRET)
        pdf.savefig(fig)
        plt.close(fig)
        fig, axes = plt.subplots(2, 2, figsize=(8.27, 11.69))
        fig.suptitle(f"État des couches en fin de charge (t = {rl['t_s'][i]:.1f} s)", fontsize=13)
        z = rl["z0_mm"]
        for a, (k, lib, coul) in zip(axes.flat, (("T_C", "température T (°C)", theme.CHALEUR),
                                                 ("M", "humidité M (%)", theme.EAU),
                                                 ("T_moins_Tg", "T − Tg (°C)", theme.BOIS),
                                                 ("eps", "écrasement ε", theme.MECA))):
            a.plot(z, rl[k][i], color=coul, lw=2)
            a.set_title(lib, fontsize=10)
            a.set_xlabel("position initiale z0 (mm)")
            a.grid(alpha=0.2)
        fig.tight_layout(rect=(0, 0, 1, 0.96))
        pdf.savefig(fig)
        plt.close(fig)
    return chemin


# ---------------------------------------------------------------------------------------------------------------
# Prédiction à l'aveugle scellée (J10) : densif_core.aveugle (simulations C++), comme main.py aveugle / comparer.
# ---------------------------------------------------------------------------------------------------------------
def _aveugle():
    chemins.activer_reference()
    from densif_core import aveugle
    return aveugle


def plan_exemple() -> "Path":
    """Plan d'essais d'exemple de la référence (config/exemple_plan_aveugle.json, lu seulement)."""
    return chemins.dossier_reference() / "config" / "exemple_plan_aveugle.json"


def lire_plan(chemin) -> list[dict]:
    """Cas d'un plan : [{"essai", "nom", "hors_domaine", "donnees"}] (lecture par la référence, simulation_libre)."""
    return [{"essai": e, "nom": e.code, "hors_domaine": h, "donnees": c} for e, h, c in _aveugle().lire_plan(chemin)]


def cas_de_plan(essai, nom: str | None = None) -> dict:
    """Cas de plan (format de exemple_plan_aveugle.json) reprenant les conditions d'une pièce."""
    c = conditions_de(essai)
    return {"nom": nom or essai.etiquette(avec_code=False), "code_essai": "", "humidite_pct": c["M0_pct"],
            "masse_volumique_anhydre_kg_m3": c["rho0"], "epaisseur_mm": c["e0_mm"], "largeur_mm": c["W0_mm"],
            "longueur_mm": c["L0_mm"], "T_piece_C": c["T_initiale_C"], "T_plateaux_C": c["T_plateaux_C"],
            "vitesse_mm_min": c["v_mm_min"], "maintien_min": c["t_maintien_min"],
            "taux_compression": c["taux_compression"]}


def predire_aveugle(chemin_plan, dossier, avancement=None, n_fils: int | None = None) -> dict:
    """Prédit tous les cas du plan (moteur C++, calibration de référence, intervalles à 95 % de
    config/incertitudes.json), écrit PREDICTIONS.json, PREDICTIONS.csv et le sceau SCELLE.json dans `dossier`.
    avancement(i, n, nom) après chaque cas. Renvoie {"predictions", "sceau", "fichiers", "incertitudes"}."""
    import json
    import os
    import densif_core
    av = _aveugle()
    inc = av.incertitudes()
    P = av.predire_plan(chemin_plan, configuration(), inc, n_fils=n_fils or min(3, os.cpu_count() or 1),
                        avancement=avancement)
    fichiers = av.ecrire_predictions(dossier, P)
    sc = av.sceller(dossier, densif_core.version_modele())
    return {"predictions": P, "sceau": json.loads(sc.read_text(encoding="utf-8")), "fichiers": fichiers + [sc],
            "incertitudes": inc}


def lire_predictions(dossier) -> dict:
    import json
    from pathlib import Path
    return json.loads((Path(dossier) / "PREDICTIONS.json").read_text(encoding="utf-8"))


def verifier_sceau(dossier) -> tuple[bool, str]:
    return _aveugle().verifier_sceau(dossier)


def comparer_aveugle(dossier) -> dict:
    """Vérifie le sceau puis compare les prédictions aux essais réalisés (« code_essai » de chaque cas) ; écrit
    COMPARAISON.md dans le dossier (aucune simulation : mesures contre prédictions scellées)."""
    chemins.activer_reference()
    from densif5.donnees.chargement import charger_essais
    return _aveugle().comparer(dossier, charger_essais(configuration(), journal=lambda *a: None))
