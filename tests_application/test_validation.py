"""J6 : page Validation (validation croisée par réplicat en C++, réduite ici à un pli et 2 évaluations)."""
import time

import pytest

from densif_app.validation import PageValidation


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_page(app):
    p = PageValidation(plis=["réplicat 1"], max_evaluations=2)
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
    assert len(p.g.listDataItems()) == 2
    assert "± " in p.synthese.text()
    p.fermer()
