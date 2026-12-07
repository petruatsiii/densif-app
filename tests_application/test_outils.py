"""J10 : outils. Sensibilité (série = parallèle, = effet de variation direct), deux scénarios (= moteur C++ direct),
export CSV (« ; », point décimal, valeurs relues exactes) et PDF."""
import csv

import numpy as np
import pytest

from densif_app import moteurs


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(scope="module")
def essai():
    return next(e for e in moteurs.essais() if e.phase == "A")


def test_sensibilite_serie_egale_parallele(essai):
    ch = ["solide_cellulaire.kappa", "viscosite.C", "paroi_en_place.Es_v_MPa"]
    a = moteurs.sensibilite(essai, ch, travailleurs=1)
    b = moteurs.sensibilite(essai, ch, travailleurs=3)
    assert [r["chemin"] for r in b] == ch
    for x, y in zip(a, b):
        assert x["sigma_fin_MPa"] == y["sigma_fin_MPa"] and x["e_apres_mm"] == y["e_apres_mm"]
    d = moteurs.effet_variation(essai, "solide_cellulaire.kappa", 0.10)
    assert a[0]["sigma_fin_MPa"] == d["sigma_fin_MPa"]
    s = d["sigma_fin_MPa"]
    assert a[0]["s_sigma"] == (s[2] - s[0]) / (2 * 0.10 * s[1]) and a[0]["s_sigma"] > 0
    assert set(moteurs.constantes_calibrees()) <= {c["chemin"] for c in moteurs.constantes()}


def test_deux_scenarios(app):
    from densif_app.outils import PageOutils
    import densif_app.piece_active as pa_mod
    pa_mod._PIECE = None
    p = PageOutils()
    sc = p.scenarios
    sc._pret = True
    c = moteurs.conditions_de(pa_mod.piece_active().essai())
    for n in ("A", "B"):
        for k, w in sc.reglages[n].items():
            w.regler(c[k])
    sc.reglages["B"]["M0_pct"].regler(9.0)
    sc.calculer_bloquant()
    e = pa_mod.piece_active().essai()
    ra = moteurs.simuler_protocole(e, moteurs.protocole_standard(e))
    eb = moteurs.essai_libre(e, M0_pct=9.0)
    rb = moteurs.simuler_protocole(eb, moteurs.protocole_standard(eb))
    np.testing.assert_array_equal(sc.res["A"]["sigma_MPa"], ra["sigma_MPa"])
    np.testing.assert_array_equal(sc.res["B"]["sigma_MPa"], rb["sigma_MPa"])
    assert sc.table.item(2, 2).text() == f"{rb['epaisseur_finale_mm']:.2f}"
    p.fermer()
    pa_mod._PIECE = None


def test_export_csv(essai, tmp_path):
    fs = moteurs.exporter_csv(essai, tmp_path)
    assert [f.name for f in fs] == [f"{essai.code}_courbe_prevue.csv", f"{essai.code}_courbe_mesuree.csv",
                                    f"{essai.code}_couches_fin_de_charge.csv"]
    with fs[0].open(encoding="utf-8-sig") as f:
        lignes = list(csv.reader(f, delimiter=";"))
    assert lignes[0] == ["t_s", "segment", "ecrasement_mm", "epaisseur_mm", "eps", "sigma_MPa"]
    r = moteurs.simuler_protocole(essai, moteurs.protocole_standard(essai))
    sig = np.array([float(l[5]) for l in lignes[1:]])
    np.testing.assert_array_equal(sig, r["sigma_MPa"])               # relu exactement (repr, point décimal)
    assert all("," not in x for l in lignes[1:] for x in l)
    with fs[2].open(encoding="utf-8-sig") as f:
        couches = list(csv.reader(f, delimiter=";"))
    assert couches[0][:3] == ["z0_mm", "T_C", "M"] and len(couches) == 61


def test_export_pdf(essai, tmp_path):
    f = moteurs.exporter_pdf(essai, tmp_path / "rapport.pdf")
    b = f.read_bytes()
    assert b.startswith(b"%PDF") and b.count(b"/Type /Page\n") + b.count(b"/Type /Page ") + b.count(b"/Type/Page") >= 1


def test_sensibilite_page(app):
    from densif_app.outils.page import Sensibilite
    s = Sensibilite()
    res = moteurs.sensibilite(moteurs.essais()[0], ["solide_cellulaire.kappa", "viscosite.C"])
    s._fini(res)
    assert s.table.rowCount() == 2 and s.res[-1]["chemin"] == max(res, key=lambda r: abs(r["s_sigma"]))["chemin"]
