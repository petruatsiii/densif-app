"""Lecture de l'Excel et des courbes, corrections du protocole."""
import numpy as np


def test_nombre_essais(essais):
    assert len(essais) == 72


def test_courbes_associees(essais):
    assert sum(e.courbe is not None for e in essais) == 70


def test_temperature_T1_corrigee(essais):
    assert {e.T_plateaux_C for e in essais if e.T_niv == "T1"} == {130.0}
    assert {e.T_plateaux_C for e in essais if e.T_niv == "T2"} == {170.0}


def test_essai_rate_exclu(essais):
    e = next(x for x in essais if x.code == "D11b.1")
    assert e.exclu


def test_plages_plausibles(essais):
    for e in (x for x in essais if x.utilisable):
        assert 250 < e.rho0 < 550, e.etiquette()
        assert 0 < e.M0_pct < 30, e.etiquette()
        assert 15 < e.e0_mm < 25, e.etiquette()
        assert 0.45 < e.courbe.d_bois.max() / e.e0_mm < 0.7, e.etiquette()


def test_temps_croissant_et_force_positive(essais):
    for e in (x for x in essais if x.utilisable):
        c = e.courbe
        assert np.all(np.diff(c.t) > 0), e.etiquette()
        assert c.F[c.i_fin_charge] > 1000.0, e.etiquette()


def test_maintien_conforme_au_plan(essais):
    for e in (x for x in essais if x.utilisable and x.t_maintien_min > 0):
        assert abs(e.courbe.duree_maintien_s - 60 * e.t_maintien_min) < 15.0, e.etiquette()


def test_etiquette_commence_par_les_conditions(essais):
    e = next(x for x in essais if x.code == "D8a.2")
    assert e.etiquette().startswith("H2") and e.etiquette().endswith("(D8a.2)")
    assert "130 °C" in e.etiquette()


def test_excel_jamais_modifie(config):
    """Lecture seule : la date de modification du classeur ne change pas."""
    from densif5.configuration import chemin_projet
    from densif5.donnees import excel
    p = chemin_projet(config["projet"], "excel")
    avant = p.stat().st_mtime_ns
    excel.charger(p)
    assert p.stat().st_mtime_ns == avant
