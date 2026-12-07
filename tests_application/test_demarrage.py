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
    """Refonte R1 : trois niveaux dans la navigation, l'application s'ouvre sur l'Accueil, chaque page s'affiche."""
    from densif_app.fenetre import FenetrePrincipale
    from densif_app.pages import NIVEAUX, PAGES
    f = FenetrePrincipale()
    assert f.pile.currentWidget() is f.pages["accueil"]
    textes = [f.navigation.item(i).text() for i in range(f.navigation.count())]
    for n in NIVEAUX:
        assert n.upper() in textes
    assert f.pile.count() == len(PAGES) + 1                     # + À propos (menu Aide)
    for ident, titre, *_ in PAGES:
        f.afficher(ident)
        assert f.pile.currentWidget() is f.pages[ident]
        assert f.navigation.currentItem().text() == titre
    f.afficher("a_propos")
    assert f.pile.currentWidget() is f.pages["a_propos"]
    # portes de l'accueil
    f.pages["accueil"].aller.emit("parcours")
    assert f.pile.currentWidget() is f.pages["parcours"]
    # parcours → page Constantes sur la constante demandée
    f.pages["parcours"].ouvrir_constante.emit("viscosite.C")
    assert f.pile.currentWidget() is f.pages["constantes"]
    assert f.pages["constantes"].courante["chemin"] == "viscosite.C"
    f.close()


def test_mesure_gain(app):
    c = moteurs.comparer_tridiagonal(repetitions=50)
    assert c.ecart_max_rel < 1e-12 and c.t_cpp_s > 0
