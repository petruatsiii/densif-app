"""L'application démarre, trouve ses deux moteurs et affiche toutes les pages."""
import pytest

from densif_app import moteurs


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_versions_coherentes():
    v = moteurs.versions()
    assert v.erreur is None, v.erreur
    assert v.modele_cpp == v.reference_python


def test_fenetre(app):
    from densif_app.fenetre import FenetrePrincipale
    from densif_app.pages import PAGES
    f = FenetrePrincipale()
    assert f.pile.count() == len(PAGES) + 1
    for i in range(f.pile.count()):
        f.navigation.setCurrentRow(i)
        assert f.pile.currentIndex() == i
    # grand schéma → page Constantes sur la constante demandée
    f.pages["schema"].choisir("eyring")
    f.pages["schema"]._modifier()
    assert f.pile.currentWidget() is f.pages["constantes"]
    assert f.pages["constantes"].courante["chemin"] == "viscosite.C"
    f.pages["suivi"].bloc_actif.emit("thermique")              # suivi du calcul → schéma allumé
    assert {i for i, it in f.pages["schema"].blocs.items() if it.actif} == {"thermique"}
    f.close()


def test_mesure_gain(app):
    c = moteurs.comparer_tridiagonal(repetitions=50)
    assert c.ecart_max_rel < 1e-12 and c.t_cpp_s > 0
