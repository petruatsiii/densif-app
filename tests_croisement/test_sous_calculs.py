"""J4 : simulation reprenable bloc par bloc (Simulation.sous_calcul). Une suite de sous-calculs donne EXACTEMENT
(au bit près) le résultat du calcul d'un coup, lui-même croisé avec la référence (test_croisement_pieces.py)."""
import numpy as np
import pytest

import densif_core as dc

from test_croisement_pieces import CONFIG, PHASE_A

ESSAIS = [PHASE_A[0], PHASE_A[7], PHASE_A[40]]


def _egal(a, b):
    assert a.keys() == b.keys()
    for k in a:
        if k == "chronos":
            continue
        if isinstance(a[k], dict):
            _egal(a[k], b[k])
        elif a[k] is None:
            assert b[k] is None
        else:
            np.testing.assert_array_equal(a[k], b[k], err_msg=k)


@pytest.mark.parametrize("e", ESSAIS, ids=lambda e: e.code)
def test_sous_calculs_comme_un_coup(e):
    config = CONFIG
    ref = dc.Simulation(e, config, avec_maintien=True)
    ref.simuler()
    s = dc.Simulation(e, config, avec_maintien=True)
    vus = []
    while True:
        attendu = s.prochain_bloc
        b = s.sous_calcul()
        if not b:
            break
        assert b == attendu
        vus.append(b)
    assert s.termine and s.prochain_bloc == "" and not s.pas_en_cours
    _egal(s.resultat(), ref.resultat())
    assert s.chronos()["pas"] == ref.chronos()["pas"]
    assert s.chronos()["iterations_newton"] == ref.chronos()["iterations_newton"]
    # chaque pas : thermique (et séchage), précédés de modules et mécanique pendant la charge et le maintien
    assert set(vus) <= {"modules", "mecanique", "thermique", "sechage"}
    assert vus.count("thermique") == ref.chronos()["pas"]
    assert vus.count("modules") == vus.count("mecanique") == len(ref.resultat()["t_s"]) + len(
        ref.resultat()["sigma_maintien_MPa"] if ref.resultat()["sigma_maintien_MPa"] is not None else [])


def test_pas_termine_un_pas_commence():
    e = PHASE_A[3]
    a, b = dc.Simulation(e, CONFIG), dc.Simulation(e, CONFIG)
    for _ in range(400):
        a.pas()
    for i in range(400):
        if i % 3 == 0:
            b.sous_calcul()          # un pas commencé, terminé par pas()
        b.pas()
    assert not b.pas_en_cours
    np.testing.assert_array_equal(a.etat()["T_C"], b.etat()["T_C"])
    np.testing.assert_array_equal(a.etat()["eps"], b.etat()["eps"])
    assert a.etat()["sigma_MPa"] == b.etat()["sigma_MPa"]
    # simuler() termine aussi un pas commencé
    b.sous_calcul()
    a.simuler(), b.simuler()
    _egal(a.resultat(), b.resultat())


def test_etat_inspecteur():
    """etat() : grandeurs par couche de l'inspecteur (T − Tg, modules du dernier bloc « modules »)."""
    from densif5.materiau import tg
    e = PHASE_A[0]
    s = dc.Simulation(e, CONFIG, avec_maintien=True)
    et = s.etat()
    assert et["E_MPa"] is None and et["prochain_bloc"] == "thermique"     # mise en place : pas de mécanique
    while s.phase != "charge":
        s.pas()
    while s.prochain_bloc != "mecanique":
        s.sous_calcul()
    et = s.etat()
    n = len(et["T_C"])
    assert et["pas_en_cours"] and len(et["E_MPa"]) == n and len(et["sc_MPa"]) == n and et["dt_s"] > 0
    mat, c = CONFIG["materiau"], "paroi_en_place"
    assert CONFIG["modele"]["paroi"]["loi"] == "en_place"
    cle = tg.CLES_TG[mat[c].get("transition", "lignine")]
    ref = tg.kwei(tg.fraction_eau(np.asarray(et["M"])), mat[c]["Tg_sec_C"]["valeur"], mat["eau"]["Tg_C"]["valeur"],
                  mat[c]["k_lignine_en_place"]["valeur"], mat[cle]["q"]["valeur"])
    np.testing.assert_allclose(et["Tg_C"], ref, rtol=1e-12)


def test_etat_pores_ouverts():
    """J8 : etat()["pores_ouverts"] = facteur de porosité du bloc séchage de la référence (integrateur.py :
    facteur_porosite(ε, 1 − α ρr), ρr = ρ0 / ρ_paroi), pendant la charge et à la fin du maintien."""
    from densif5.configuration import valeur
    from densif5.hydrique.sechage import facteur_porosite
    e = PHASE_A[7]
    mat = CONFIG["materiau"]
    eD = 1.0 - valeur(mat, "solide_cellulaire.alpha_densification") * e.rho0 / valeur(mat, "rho_paroi")
    s = dc.Simulation(e, CONFIG, avec_maintien=True)
    assert np.all(s.etat()["pores_ouverts"] == 1.0)                   # rien n'est comprimé pendant la pose
    vus = 0
    while not s.termine:
        s.pas()
        et = s.etat()
        np.testing.assert_allclose(et["pores_ouverts"], facteur_porosite(et["eps"], eD), rtol=1e-12, atol=0)
        vus += 1
    assert vus > 100 and et["pores_ouverts"].min() < 0.5                # les pores se ferment en fin de charge
