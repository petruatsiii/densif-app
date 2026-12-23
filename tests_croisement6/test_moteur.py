"""Croisement du moteur C++ avec reference_python_v6 : paramètres, lois élémentaires, simulations entières.

Critère (PLAN_V6.md) : blocs isolés à 1e-9 relatif ; essais entiers max|Δσ| ≤ 0.1 % de σmax et épaisseurs à
1e-3 mm. En pratique le moteur reproduit le Python bit pour bit (même ordre des opérations) : on le vérifie aussi."""
from __future__ import annotations

import json

import numpy as np
import pytest

from commun import config, cpp, ecart_relatif, essai_py, essai_texte, essais_json, textes

from densif6.physique import parametres as prm
from densif6.physique import cellules, eau, mobilite, paroi, thermique, transition_vitreuse as tv
from densif6.physique.conditionnement import profil_demi
from densif6.resolution.simulation import simuler, maillage

TOL = 1e-9


def p_py():
    return prm.construire(config())


def test_parametres_identiques():
    p = cpp.parametres(*textes())
    assert list(cpp.noms_parametres()) == list(prm.NOMS)
    assert ecart_relatif(p, p_py()) == 0.0


@pytest.mark.parametrize("options", [{}, {"vaisseaux_par_couche": True, "contact_memoire": True},
                                     {"densification": "gibson_ashby", "dispersion_densification": True,
                                      "transition_large": True, "deux_populations": True,
                                      "dispersion_seuils": True, "relaxation_reseau": True,
                                      "isotherme_prolongee": True, "densite_porteuse": True},
                                     # modèle v6.3.4 : les options d'avant l'audit restent reproductibles
                                     {"seuil_eyring": False, "plastification_commune": False, "diffusion_transverse": False,
                                      "diffusion_longitudinale": False, "retrait": False, "geometrie_exacte": False,
                                      "elasticite_epaisseur_actuelle": False, "effondrement": "nid_abeilles",
                                      "diffusion_radiale": False, "diffusion_temps_courts": False},
                                     {"hemicelluloses_ancrees": True, "module_caoutchouc_unique": True,
                                      "seuil_athermique_libre": True, "viscoelasticite_memoire": True}])
def test_parametres_options(options):
    cfg = json.loads(json.dumps(config()))
    cfg["modele"].update(options)
    assert ecart_relatif(cpp.parametres(*textes(cfg)), prm.construire(cfg)) == 0.0
    el_py = prm.elements(cfg, 370.0)
    el_c = cpp.elements(*textes(cfg), 370.0)
    for k in ("poids", "rr", "tl"):
        assert ecart_relatif(el_c[k], el_py[k]) == 0.0
    assert list(el_c["pop"]) == list(el_py["pop"])


def test_maillage():
    for t in ("tchebychev", "uniforme"):
        assert ecart_relatif(cpp.maillage(0.0204, 40, t), maillage(0.0204, 40, t)) == 0.0


def test_table_activite():
    for prol in (False, True):
        assert ecart_relatif(cpp.table_activite(prol), eau.table_selon(prol)) <= TOL


def test_lois_elementaires():
    p = p_py()
    rng = np.random.default_rng(1)
    tab = eau.table_selon(False)
    for _ in range(200):
        T = rng.uniform(15, 175)
        M = rng.uniform(0.0, 0.3)
        TsL = T - tv.tg_lignine_C(M, p)
        TsH = T - tv.tg_hemicelluloses_C(M, p)
        paires = [
            ("tg_lignine_C", [M], tv.tg_lignine_C(M, p)),
            ("tg_hemicelluloses_C", [M], tv.tg_hemicelluloses_C(M, p)),
            ("tau_mobilite_s", [T, TsL], mobilite.tau_mobilite_s(T, TsL, p)),
            ("tau_fixation_s", [T, 0.7], mobilite.tau_fixation_s(T, 0.7, p)),
            ("module_paroi", [TsL, TsH, T, 60.0], paroi.module_paroi(TsL, TsH, T, 60.0, p)),
            ("seuil_paroi", [TsL, TsH], paroi.seuil_paroi(TsL, TsH, p)),
            ("activite", [M, T, 0, p[prm.P_T_iso_max]], eau.activite(M, T, tab, p[prm.P_T_iso_max])),
            ("rho_vapeur", [M, T, 0, p[prm.P_T_iso_max]], eau.rho_vapeur(M, T, tab, p[prm.P_T_iso_max])),
            ("chaleur_desorption_J_kg", [T, M], eau.chaleur_desorption_J_kg(T, M, p)),
            ("conductivite", [400.0, M], thermique.conductivite(400.0, M, p)),
            ("chaleur_massique", [T, M], thermique.chaleur_massique(T, M, p)),
            ("p_sat_Pa", [T], eau.p_sat_Pa(T)),
        ]
        for nom, args, attendu in paires:
            assert ecart_relatif(cpp.fonction(nom, p, args), [attendu]) <= TOL, nom
        Ew = paroi.module_paroi(TsL, TsH, T, 60.0, p)
        Ewe = paroi.module_paroi(TsL, TsH, T, 0.6, p)
        EN = min(paroi.module_paroi_caoutchouc(p), Ew)
        sy = paroi.seuil_paroi(TsL, TsH, p)
        pr = cellules.proprietes(0.08, 0.25, Ew, EN, sy, M, T, Ewe, p)
        assert ecart_relatif(cpp.fonction("proprietes", p, [0.08, 0.25, Ew, EN, sy, M, T, Ewe]), pr) <= TOL
        x0 = rng.uniform(0, 0.6)
        args = [rng.uniform(0.5, 30), x0, 0.3 * x0, 0.5 * x0, 0.5, pr[0], pr[1], pr[2], pr[4], pr[0] / pr[3], 50.0]
        attendu = cellules.ecrasement(*args, p)
        assert ecart_relatif(cpp.fonction("ecrasement", p, args), attendu) <= TOL


def test_lois_v65_v66():
    """Seuil d'Eyring, diffusion transverse, plaque de Crank, mémoire viscoélastique (v6.5 et v6.6)."""
    p = p_py()
    rng = np.random.default_rng(3)
    tiso = p[prm.P_T_iso_max]
    tab = eau.table_selon(True)
    EN, Ev = paroi.module_paroi_caoutchouc(p), paroi.module_paroi_vitreux_ref(p)
    for _ in range(300):
        T, M, va = rng.uniform(15, 175), rng.uniform(0.0, 0.3), rng.uniform(-0.1, 0.9)
        Ew = rng.uniform(0.5 * EN, 1.2 * Ev)
        Fo, dFo, u = 10 ** rng.uniform(-6, 0.3), 10 ** rng.uniform(-16, -1), 10 ** rng.uniform(-8, 4)
        zL, zH = rng.uniform(0, 1, 2)
        paires = [
            ("seuil_eyring", [Ew, EN, Ev, T], paroi.seuil_eyring(Ew, EN, Ev, T, p)),
            ("retention", [u], paroi.retention(u)),
            ("module_paroi_memoire", [T - 100, T - 60, zL, zH], paroi.module_paroi_memoire(T - 100, T - 60, zL, zH, p)),
            ("diffusivite_eau_liee", [T, M], eau.diffusivite_eau_liee(T, M)),
            ("diffusivite_transverse", [M, T, va, 1500.0, 1, tiso],
             eau.diffusivite_transverse(M, T, va, 1500.0, p, tab, tiso)),
            ("reste_plaque", [Fo], eau.reste_plaque(Fo)), ("coeur_plaque", [Fo], eau.coeur_plaque(Fo)),
            ("taux_coeur", [Fo, dFo], eau.taux_coeur(Fo, dFo)), ("part_bord", [Fo], eau.part_bord(Fo)),
        ]
        for nom, args, attendu in paires:
            assert ecart_relatif(cpp.fonction(nom, p, args), [attendu]) <= TOL, (nom, args)


def test_conduction():
    p = p_py()
    rng = np.random.default_rng(2)
    n = 40
    T = rng.uniform(20, 150, n)
    C = rng.uniform(1e3, 1e4, n)
    h = rng.uniform(1e-4, 1e-3, n)
    k = rng.uniform(0.1, 0.3, n)
    for cas in [(0, 150.0, 0.0, 1, 150.0, 20.0), (1, 20.0, 10.0, 1, 20.0, 10.0), (0, 130.0, 0.0, 0, 130.0, 0.0),
                (2, 0.0, 0.0, 2, 0.0, 0.0)]:
        attendu = thermique.conduction_implicite(T, C, h, k, 0.3, *cas)
        assert ecart_relatif(cpp.conduction_implicite(T, C, h, k, 0.3, *cas), attendu) <= TOL


def test_profils_humidite():
    for code, j in essais_json().items():
        if not j.get("historique_M") or j.get("M0_pct") is None:
            continue
        e = essai_py(code)
        attendu = profil_demi(e.historique_M, e.M0_pct, e.e0_mm, e.T_initiale_C)  # FACTEUR_D courant
        from densif6.physique import conditionnement as cond
        obtenu = cpp.profil_demi([tuple(h) for h in j["historique_M"]], e.M0_pct, e.e0_mm, e.T_initiale_C,
                                 cond.FACTEUR_D)
        assert ecart_relatif(obtenu, attendu) <= TOL, code


def _comparer(code, cfg=None, segments=None):
    cfg = cfg or config()
    e = essai_py(code)
    r = simuler(e, cfg, segments=segments)
    c = cpp.simuler(*textes(cfg), essai_texte(code), json.dumps(segments) if segments else "")
    assert len(c["t"]) == len(r.t), code
    smax = max(float(np.max(r.sigma_MPa)), 1e-9)
    assert float(np.max(np.abs(c["s"] - r.sigma_MPa))) <= 1e-3 * smax, code
    assert abs((e.e0_mm - c["fin_scal"][-1, 2]) - r.epaisseur_apres_mm) <= 1e-3, code
    return max(ecart_relatif(c["s"], r.sigma_MPa), ecart_relatif(c["T"], r.T), ecart_relatif(c["M"], r.M),
               ecart_relatif(c["fin_scal"], r.fin["scal"][:, :4]),
               ecart_relatif([c["u_contact_mm"]], [r.fin["scal"][0, 4]]),
               ecart_relatif(c["fin_M_moyenne"], r.fin["M_moyenne"]), ecart_relatif(c["M_debut"], r.M_debut), ecart_relatif(c["fin_memoire"], r.fin["memoire"]))


def _codes(phase=None):
    out = []
    for code, j in essais_json().items():
        if j.get("rho0") is None or j.get("M0_pct") is None:
            continue
        if phase and j["phase"] != phase:
            continue
        out.append(code)
    return out


def test_D8a2_bit_pour_bit():
    assert _comparer("D8a.2") == 0.0


@pytest.mark.lent
@pytest.mark.parametrize("code", _codes())
def test_tous_les_essais(code):
    assert _comparer(code) <= 1e-12


def test_options_et_protocole_libre():
    cfg = json.loads(json.dumps(config()))
    cfg["modele"].update({"vaisseaux_par_couche": True, "contact_memoire": True, "temps_selon_vitesse": True,
                          "recouvrance_mobilite": True, "relaxation_reseau": True})
    segs = [{"type": "pose", "duree_s": 20.0}, {"type": "charge", "taux": 0.5, "vitesse_mm_min": 50.0},
            {"type": "force", "force_N": 5000.0, "duree_s": 30.0}, {"type": "maintien", "duree_s": 40.0},
            {"type": "remontee", "vitesse_mm_min": 20.0, "force_N": 200.0},
            {"type": "force", "force_N": 200.0, "duree_s": 20.0}, {"type": "sortie", "duree_s": 10.0}]
    assert _comparer("C1a.2", cfg, segs) <= 1e-12


ANCIENNES = {"seuil_eyring": False, "plastification_commune": False, "diffusion_transverse": False,
             "diffusion_longitudinale": False, "retrait": False, "geometrie_exacte": False,
             "elasticite_epaisseur_actuelle": False, "effondrement": "nid_abeilles", "diffusion_radiale": False,
             "diffusion_temps_courts": False, "mecanosorption": True, "fixation_sechage": True,
             "hemicelluloses_ancrees": True, "vaisseaux_par_couche": False, "isotherme_prolongee": False}


@pytest.mark.parametrize("options", [{k: v} for k, v in ANCIENNES.items()] + [
    ANCIENNES, {"viscoelasticite_memoire": True}, {"hemicelluloses_ancrees": True, "module_caoutchouc_unique": True}],
    ids=lambda o: "+".join(o) if len(o) < 3 else "v634")
def test_chaque_option(options):
    """Chaque option de modele.json, basculée seule, donne le même essai que le Python."""
    cfg = json.loads(json.dumps(config()))
    cfg["modele"].update(options)
    assert _comparer("C1a.2", cfg) <= 1e-12


@pytest.mark.parametrize("option", ["chaleur_evaporation", "sechage", "fermeture_vaisseaux", "migration_eau", "flambement",
                                    "charnieres", "seuil_thermique", "sensibilite_vitesse"])
@pytest.mark.parametrize("code", ["C1a.2", "D8a.2"])
def test_interrupteurs_v67(option, code):
    """Chaque interrupteur de l'étude d'ablation (v6.7) donne le même essai que le Python."""
    cfg = json.loads(json.dumps(config()))
    cfg["modele"][option] = False
    assert _comparer(code, cfg) <= 1e-12
