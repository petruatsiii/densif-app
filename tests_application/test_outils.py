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


def test_aveugle_page(app, tmp_path):
    """Prédiction à l'aveugle : prédictions affichées = densif_core.aveugle direct ; sceau intact ; plan avec la pièce
    suivie ; comparaison aux mesures (code_essai) ; sceau rompu signalé."""
    import json
    from densif_app.outils.page import Aveugle
    from densif_core import aveugle as ca
    import densif_app.piece_active as pa_mod
    pa_mod._PIECE = None
    a = Aveugle()
    a.charger_plan(moteurs.plan_exemple())
    assert a.table.rowCount() == 2 and "hors du domaine" in a.etat_plan.text()
    d = tmp_path / "scelle"
    a.predire(d, bloquant=True)
    assert {f.name for f in d.iterdir()} == {"PREDICTIONS.json", "PREDICTIONS.csv", "SCELLE.json"}
    ok, msg = moteurs.verifier_sceau(d)
    assert ok and "INTACT" in msg
    cfg = moteurs.configuration()
    for (e, _, _), p in zip(ca.lire_plan(moteurs.plan_exemple()), a.predictions["cas"]):
        assert p["sigma_MPa"] == ca.predire_cas(e, cfg, ca.incertitudes())["sigma_MPa"]
    assert a.table.item(0, 1).text() == f"{a.predictions['cas'][0]['sigma_max_MPa']:.2f}"
    # plan avec la pièce suivie, puis l'essai « réalisé » = cette pièce mesurée
    e = pa_mod.piece_active().essai()
    cas = moteurs.cas_de_plan(e)
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"cas": [dict(cas, code_essai=e.code)]}, ensure_ascii=False), encoding="utf-8")
    a.charger_plan(plan)
    assert a.cas[0]["essai"].M0_pct == e.M0_pct and a.cas[0]["essai"].T_plateaux_C == e.T_plateaux_C
    d2 = tmp_path / "piece"
    a.predire(d2, bloquant=True)
    a.comparer(d2)
    assert a.comparaison["sceau_intact"] and a.table_cmp.rowCount() == 1
    assert a.table_cmp.item(0, 1).text() == e.code and (d2 / "COMPARAISON.md").exists()
    assert "Ensemble (1 essai)" in a.ensemble.text()
    # prédictions retouchées : sceau rompu, affiché
    P = json.loads((d2 / "PREDICTIONS.json").read_text(encoding="utf-8"))
    P["cas"][0]["sigma_max_MPa"] += 1.0
    (d2 / "PREDICTIONS.json").write_text(json.dumps(P), encoding="utf-8")
    a.comparer(d2)
    assert not a.comparaison["sceau_intact"] and "ROMPU" in a.sceau.text()
    a.fermer()
    pa_mod._PIECE = None
