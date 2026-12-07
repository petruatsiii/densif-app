"""J7 : grand schéma. Description (contenu/schema/graphe.json) cohérente avec la configuration, la documentation et
le moteur C++ ; fiches = textes repris de la documentation ; recherche, niveaux de détail, export, calcul C++ bloc
par bloc (bloc allumé = bloc calculé par Simulation.sous_calcul, au même rythme qu'un calcul direct)."""
import numpy as np
import pytest

from densif_app import moteurs
from densif_app.schema import PageSchema

BLOCS_CPP = {"modules", "mecanique", "thermique", "sechage"}


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def page(app):
    e = next(x for x in moteurs.essais() if x.phase == "A")
    p = PageSchema([e])
    p.remplir()
    yield p
    p.fermer()


def test_graphe_coherent():
    g = moteurs.schema()
    ids = [b["id"] for b in g["blocs"]]
    assert len(ids) == len(set(ids))
    noms = {c["chemin"] for c in moteurs.constantes()}
    e = next(x for x in moteurs.essais() if x.phase == "A")
    sim = moteurs.simulation(e)
    while sim.prochain_bloc == "thermique" or sim.prochain_bloc == "sechage":   # jusqu'au premier pas de charge
        sim.sous_calcul()
    cles_etat = set(sim.etat())
    for b in g["blocs"]:
        assert b["niveau"] in (0, 1) and b["calcule"]
        if b.get("parent"):
            assert b["parent"] in ids
        if b["niveau"] == 1:
            p = next(x for x in g["blocs"] if x["id"] == b["parent"])
            assert p["x"] <= b["x"] and b["x"] + b["l"] <= p["x"] + p["l"]          # sous-bloc dans son bloc
            assert p["y"] <= b["y"] and b["y"] + b["h"] <= p["y"] + p["h"]
        assert set(b["constantes"]) <= noms, b["id"]
        if "bloc_calcul" in b:
            assert b["bloc_calcul"] in BLOCS_CPP
        assert set(b.get("valeurs", [])) <= cles_etat, b["id"]
        for ex in b["extraits"]:
            assert moteurs.extrait(ex).strip()                                  # introuvable → ValueError
    assert {b["bloc_calcul"] for b in g["blocs"] if "bloc_calcul" in b} == BLOCS_CPP
    for f in g["fleches"]:
        assert f["de"] in ids and f["vers"] in ids and f["type"] in ("ordre", "retroaction") and f["grandeur"]
    # les quatre rétroactions du cahier des charges sont présentes
    retro = " ".join(f["grandeur"] for f in g["fleches"] if f["type"] == "retroaction")
    for mot in ("conduction", "pores", "Tg", "mécanosorption"):
        assert mot in retro


def test_extrait_mot_pour_mot():
    from densif_app import chemins
    doc = (chemins.dossier_reference() / "documentation" / "MODELE_PHYSIQUE.md").read_text(encoding="utf-8")
    t = moteurs.extrait({"fichier": "MODELE_PHYSIQUE.md", "section": "## 2. Transitions vitreuses", "debut": "Tg(M) = "})
    assert t in doc and t.startswith("Tg(M) = ")
    with pytest.raises(ValueError):
        moteurs.extrait({"fichier": "MODELE_PHYSIQUE.md", "section": "## 2. Transitions vitreuses", "debut": "absent!"})


def test_fiche_et_recherche(page):
    page.choisir("tg")
    t = page.fiche.toPlainText()
    assert "Transition vitreuse" in t and "Tg(M) = (w1 Tg1 + k w2 Tg2)" in t
    assert page.t_const.rowCount() == 3 and page.constante_choisie() == "paroi_en_place.Tg_sec_C"
    recu = []
    page.ouvrir_constante.connect(recu.append)
    page._modifier()
    assert recu == ["paroi_en_place.Tg_sec_C"]
    assert set(page.rechercher("mécanosorption")) >= {"mecanique", "mecanosorption", "sechage"}
    assert page.sous_blocs_visibles()                       # un sous-bloc trouvé → sous-blocs montrés
    assert page.blocs["mecanosorption"].surligne and not page.blocs["tg"].surligne
    assert page.rechercher("") == [] and not any(it.surligne for it in page.blocs.values())
    page.detail.setCurrentIndex(1)
    assert not page.blocs["tg"].isVisible()
    page.detail.setCurrentIndex(2)
    assert page.blocs["tg"].isVisible()


def test_export(page, tmp_path):
    img = page.exporter(tmp_path / "schema.png", 2.0)
    r = page.scene.sceneRect()
    assert (tmp_path / "schema.png").stat().st_size > 10000
    assert img.width() == int(2 * r.width()) and img.height() == int(2 * r.height())


def test_calcul_bloc_par_bloc(page):
    e = page._essais[0]
    ref = moteurs.simulation(e)
    for _ in range(400):
        attendu = ref.prochain_bloc
        b = page.bloc_suivant()
        assert b == attendu == ref.sous_calcul()
        allumes = {i for i, it in page.blocs.items() if it.actif}
        assert allumes == {i for i, it in page.blocs.items() if it.b.get("bloc_calcul") == b}
    et, er = page.instant, ref.etat()
    assert et["t_s"] == er["t_s"]
    np.testing.assert_array_equal(et["T_C"], er["T_C"])
    page.choisir("thermique")
    assert "Valeurs à t =" in page.fiche.toPlainText()
    page.piece.setCurrentIndex(0)
    page._nouvelle_piece()
    assert page.sim is None and not any(it.actif for it in page.blocs.values())
