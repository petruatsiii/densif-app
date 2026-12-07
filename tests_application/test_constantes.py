"""J6 : constantes. Liste lue dans la configuration de référence (jamais modifiée) ; une constante changée change
le calcul C++ comme une configuration modifiée à la main ; jeux sauvés et rechargés ; la page pilote tout cela."""
import copy
import time

import numpy as np
import pytest

from densif_app import chemins, moteurs
from densif_app.constantes import PageConstantes
from densif_app.constantes.page import bornes

ES = "paroi_en_place.Es_v_MPa"


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def dossier(tmp_path, monkeypatch):
    monkeypatch.setattr(chemins, "dossier_utilisateur", lambda: tmp_path)


def test_liste():
    c = moteurs.constantes()
    assert len(c) >= 80
    assert {x["statut"] for x in c} <= set(moteurs.STATUTS) | {""}
    es = next(x for x in c if x["chemin"] == ES)
    assert es["statut"] == "CAL" and es["plage"]
    for x in c:
        lo, hi, _ = bornes(x)
        if isinstance(x["valeur"], (int, float)):
            assert lo <= x["valeur"] <= hi


def test_config_modifiee_sans_toucher_la_reference():
    avant = copy.deepcopy(moteurs.configuration())
    v0 = next(x["valeur"] for x in moteurs.constantes() if x["chemin"] == ES)
    cfg = moteurs.config_modifiee({ES: 1.2 * v0})
    assert cfg["materiau"]["paroi_en_place"]["Es_v_MPa"]["valeur"] == 1.2 * v0
    assert moteurs.configuration() == avant
    e = next(x for x in moteurs.essais() if x.phase == "A")
    ref, mod = moteurs.prediction(e), moteurs.prediction(e, cfg)
    assert mod["sigma_MPa"][-1] > ref["sigma_MPa"][-1]          # parois plus raides → contrainte plus élevée


def test_jeux():
    f = moteurs.sauver_jeu("essai Es +20 %", {ES: 11000.0})
    assert f.exists() and moteurs.jeux() == {"essai Es +20 %": {ES: 11000.0}}


def attendre(app, p, delai=60):
    t0 = time.perf_counter()
    app.processEvents()
    while (p.minuteur.isActive() or p._effet is not None) and time.perf_counter() - t0 < delai:
        app.processEvents()
        time.sleep(0.005)
    app.processEvents()


def test_page(app):
    e = next(x for x in moteurs.essais() if x.phase == "A")
    p = PageConstantes([e])
    p.remplir()
    p.recherche.setText("Es_v_MPa")
    assert [c["chemin"] for c in p.visibles] == [ES]
    p.table.setCurrentCell(0, 0)
    v0 = p.ref[ES]
    p.valeur.setValue(1.2 * v0)
    attendre(app, p)
    ref, mod, (val, _) = p.dernier
    assert val == {ES: pytest.approx(1.2 * v0)}
    direct = moteurs.prediction(e, moteurs.config_modifiee(val))
    np.testing.assert_array_equal(mod["sigma_MPa"], direct["sigma_MPa"])
    p.nom_jeu.setText("raide")
    p.sauver()
    p.tout_revenir()
    attendre(app, p)
    assert not p.modifs and p.dernier[2] == ({}, {})
    p.choix_jeu.setCurrentText("raide")
    p.charger()
    assert p.modifs == {ES: pytest.approx(1.2 * v0)}
    p.revenir()
    assert not p.modifs
    p.statut.setCurrentIndex(1)
    assert all(c["statut"] == p.statut.currentData() for c in p.visibles)
    attendre(app, p)
    p.fermer()


def test_effet_variation():
    """Effet de ±10 % mesuré par le C++ = trois prévisions sur des configurations modifiées à la main."""
    e = next(x for x in moteurs.essais() if x.phase == "A")
    r = moteurs.effet_variation(e, ES, 0.10)
    v0 = next(x["valeur"] for x in moteurs.constantes() if x["chemin"] == ES)
    assert r["x"] == [pytest.approx(0.9 * v0), v0, pytest.approx(1.1 * v0)]
    for i, x in enumerate(r["x"]):
        d = moteurs.prediction(e, moteurs.config_modifiee({ES: x}))
        assert r["sigma_fin_MPa"][i] == d["sigma_MPa"][-1] and r["e_apres_mm"][i] == d["e_apres_mm"]
    assert r["sigma_fin_MPa"][0] < r["sigma_fin_MPa"][1] < r["sigma_fin_MPa"][2]
    with pytest.raises(ValueError):
        moteurs.effet_variation(e, "hydrique.coefficient_biot")       # valeur nulle


def test_fiche_constante(tmp_path, monkeypatch):
    """Une fiche n'est affichée que si elle existe dans contenu/constantes ; sinon « source à compléter »."""
    monkeypatch.setattr(chemins, "dossier_contenu", lambda: tmp_path)
    assert moteurs.fiche_constante(ES) is None
    (tmp_path / "constantes").mkdir()
    (tmp_path / "constantes" / f"{ES}.md").write_text("# Es_v\nsource : MODELE_PHYSIQUE.md", encoding="utf-8")
    assert "MODELE_PHYSIQUE" in moteurs.fiche_constante(ES)


def test_page_variation(app):
    e = next(x for x in moteurs.essais() if x.phase == "A")
    p = PageConstantes([e])
    p.remplir()
    p.recherche.setText("Es_v_MPa")
    assert "source à compléter" in p.fiche.toPlainText() or p.fiche_md.isVisibleTo(p)
    p.mesurer_variation()
    t0 = time.perf_counter()
    while p._variation is not None and time.perf_counter() - t0 < 60:
        app.processEvents()
        time.sleep(0.005)
    assert p.derniere_variation == moteurs.effet_variation(e, ES, 0.10)
    assert "σ fin de charge" in p.variation.text()
    attendre(app, p)
    p.fermer()


def test_fiches_citent_la_documentation():
    """Chaque fiche de contenu/constantes porte sur une constante existante, cite sa source, et chaque ligne citée
    (« > ») est un extrait textuel de reference_python/documentation/ (rien d'inventé)."""
    import re
    docs = " ".join(f.read_text(encoding="utf-8") for f in (chemins.dossier_reference() / "documentation").glob("*.md"))
    docs = re.sub(r"\s+", " ", docs)
    noms = {c["chemin"] for c in moteurs.constantes()}
    fiches = [f for f in (chemins.dossier_contenu() / "constantes").glob("*.md") if f.name != "LISEZMOI.md"]
    assert fiches
    for f in fiches:
        assert f.stem in noms, f.name
        t = f.read_text(encoding="utf-8")
        assert "**Source**" in t, f.name
        for ligne in t.splitlines():
            if ligne.startswith("> ") and ligne[2:].strip():
                assert re.sub(r"\s+", " ", ligne[2:].strip()) in docs, (f.name, ligne[:60])
