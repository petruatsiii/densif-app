"""J6 : page Validation (validation croisée par réplicat en C++, réduite ici à un pli et 2 évaluations) : erreurs,
forme et planchers, début de courbe, maintiens, résultat gardé et relu sans recalcul ; domaine des essais."""
import time

import numpy as np
import pytest

from densif_app import chemins, moteurs
from densif_app.validation import PageValidation


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def dossier(tmp_path, monkeypatch):
    monkeypatch.setattr(chemins, "dossier_utilisateur", lambda: tmp_path)


def test_hors_domaine():
    chemins.activer_reference()
    from densif5.resolution.simulation_libre import DOMAINE
    e = next(x for x in moteurs.essais() if x.phase == "A" and not moteurs.hors_domaine(x))
    a, b = DOMAINE["humidite_pct"]
    assert moteurs.hors_domaine(moteurs.essai_libre(e, M0_pct=(a + b) / 2)) == []
    h = moteurs.hors_domaine(moteurs.essai_libre(e, M0_pct=b + 5, v_mm_min=1000.0))
    assert len(h) == 2 and "humidité" in h[0] and "vitesse" in h[1]


def test_page(app):
    assert moteurs.derniere_validation() is None
    p = PageValidation(plis=["réplicat 1"], max_evaluations=2)
    assert p.r is None
    p.lancer()
    t0 = time.perf_counter()
    while p._calcul is not None and time.perf_counter() - t0 < 300:
        app.processEvents()
        time.sleep(0.01)
    app.processEvents()
    assert p.r is not None and [n for n, _, _ in p.r["plis"]] == ["réplicat 1"]
    assert "pli « réplicat 1 »" in p.journal.toPlainText()          # avancement affiché
    assert p.t_plis.rowCount() == 1 and p.t_const.rowCount() >= 10
    assert p.pieces.count() == 18
    p.pieces.setCurrentIndex(3)
    assert len(p.g.listDataItems()) == 2 and len(p.g_debut.listDataItems()) == 2
    assert all(max(d.getData()[0]) <= 0.12 for d in p.g_debut.listDataItems())
    assert "± " in p.synthese.text()
    # forme : les 10 critères de la référence, plancher calculé sur les mesures seules
    fo = moteurs.forme_validation(p.r)
    chemins.activer_reference()
    from densif5.analyse import forme
    assert list(fo) == list(forme.CRITERES) and p.t_forme.rowCount() == len(forme.CRITERES)
    lig = [o for _, _, ev in p.r["plis"] for o in ev["lignes"]]
    pl = forme.plancher(lig, moteurs.configuration()["projet"]["indicateurs"])
    np.testing.assert_equal([fo[k]["plancher"] for k in forme.CRITERES], [pl[k] for k in forme.CRITERES])
    # maintiens r(t) mesurés / prévus
    assert p.maintiens.count() == len(p.r["plis"][0][2]["maintiens"]["lignes"]) > 0
    p.maintiens.setCurrentIndex(0)
    assert len(p.g_maintien.listDataItems()) == 2
    # résultat gardé, relu par une nouvelle page sans recalcul
    d = moteurs.derniere_validation()
    assert d is not None and d["configuration"] == moteurs.empreinte_configuration()
    q = PageValidation()
    assert q.r is not None and q.t_plis.rowCount() == 1 and q.pieces.count() == 18
    assert "dernière validation" in q.etat.text()
    p.fermer()
    q.fermer()
