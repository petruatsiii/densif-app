"""J6 : briques activables. Liste lue dans config/modele.json et materiau_peuplier.json (rien d'inventé) ; chaque
option, dans une copie de la configuration, donne le même calcul en C++ qu'en Python (tolérance « courbe complète »
de PLAN.md : |Δσ| ≤ 0.1 % de σ max, épaisseur après ≤ 1e-3 mm) ; la référence n'est jamais modifiée ; la page
pilote les briques et sauve / recharge les choix avec les jeux de constantes."""
import copy
import time

import numpy as np
import pytest

from densif_app import chemins, moteurs
from densif_app.constantes import PageConstantes

TOL_SIGMA = 1e-3
TOL_EP_MM = 1e-3


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def dossier(tmp_path, monkeypatch):
    monkeypatch.setattr(chemins, "dossier_utilisateur", lambda: tmp_path)


def _piece():
    return next(x for x in moteurs.essais() if x.phase == "A")


def _variantes():
    out = []
    for b in moteurs.briques():
        if b["sorte"] == "choix":
            out += [(b["chemin"], v, None) for v, _ in b["options"] if v != b["reference"]]
        elif b["reference"] != 0:
            out.append((b["chemin"], None, 0.0))
    return out


def test_liste_depuis_la_configuration():
    cfg = moteurs.configuration()
    b = {x["chemin"]: x for x in moteurs.briques()}
    # chaque clé de choix de modele.json est présente, avec la valeur de référence et les options du fichier
    for k, v in cfg["modele"].items():
        if not k.startswith("_") and (cfg["modele"].get(f"_choix_{k}") or isinstance(v, bool)):
            assert b[f"modele.{k}"]["reference"] == v
    assert [o for o, _ in b["modele.tg.lignine"]["options"]] == cfg["modele"]["tg"]["_choix_possibles"]
    assert b["modele.thermique"]["effet"] is False                    # diagnostic E0 seulement
    # briques actives dans la référence coupées par une constante nulle (ETAT.md : mécanosorption, seuil non local)
    for c in ("viscosite.mecanosorption", "solide_cellulaire.longueur_bande_mm"):
        assert b[c]["sorte"] == "coupure" and b[c]["reference"] > 0
    assert "tg_lignine.facteur_eau" not in b                          # « 1.0 = … » n'est pas une coupure
    for x in b.values():
        assert x["note"] or x["sorte"] == "choix"                       # une coupure a toujours sa note


def test_reference_intacte():
    avant = copy.deepcopy(moteurs.configuration())
    cfg = moteurs.config_modifiee({}, {"modele.viscosite": "aucune", "materiau.paroi_en_place.transition":
                                       "hemicelluloses"})
    assert cfg["modele"]["viscosite"] == "aucune"
    assert cfg["materiau"]["paroi_en_place"]["transition"] == "hemicelluloses"
    assert moteurs.configuration() == avant
    with pytest.raises(KeyError):
        moteurs.config_modifiee({}, {"modele.inexistante": 1})


@pytest.mark.parametrize("chemin,choix,valeur", _variantes(), ids=lambda x: str(x))
def test_brique_cpp_egale_python(chemin, choix, valeur):
    chemins.activer_reference()
    from densif5.calibration import ouverture as ov
    from densif5.resolution import integrateur
    import densif_core
    cfg = moteurs.config_modifiee({chemin: valeur} if valeur is not None else {},
                                  {chemin: choix} if valeur is None else None)
    e = _piece()
    c = densif_core.simuler_charge(e, cfg, avec_maintien=True)
    p = integrateur.simuler_charge(e, cfg, avec_maintien=True)
    sp = np.asarray(p.sigma_MPa)
    assert len(c["sigma_MPa"]) == len(sp)
    assert np.max(np.abs(c["sigma_MPa"] - sp)) <= TOL_SIGMA * np.max(np.abs(sp))
    ep = ov.ouverture_complete(e, ov.etat_ouverture_complet(e, cfg), cfg,
                               ov.valeur(cfg["materiau"], ov.CHEMIN_LAMBDA))["epaisseur_apres_mm"]
    assert abs(moteurs.prediction(e, cfg)["e_apres_mm"] - ep) <= TOL_EP_MM


def test_jeu_avec_briques():
    moteurs.sauver_jeu("sans visc", {"viscosite.mecanosorption": 0.0}, {"modele.viscosite": "aucune"})
    assert moteurs.jeux() == {"sans visc": {"viscosite.mecanosorption": 0.0}}
    assert moteurs.jeux(complet=True)["sans visc"]["choix"] == {"modele.viscosite": "aucune"}


def attendre(app, p, delai=60):
    t0 = time.perf_counter()
    app.processEvents()
    while (p.minuteur.isActive() or p._effet is not None) and time.perf_counter() - t0 < delai:
        app.processEvents()
        time.sleep(0.005)
    app.processEvents()


def test_page_briques(app):
    e = _piece()
    p = PageConstantes([e])
    p.remplir()
    assert set(p.widgets_briques) == {b["chemin"] for b in moteurs.briques()}
    # choix d'une loi : même calcul que la configuration modifiée directement
    p.choisir_brique("modele.densification", "gibson_ashby")
    attendre(app, p)
    ref, mod, (val, ch) = p.dernier
    assert ch == {"modele.densification": "gibson_ashby"} and not val
    direct = moteurs.prediction(e, moteurs.config_modifiee({}, ch))
    np.testing.assert_array_equal(mod["sigma_MPa"], direct["sigma_MPa"])
    assert mod["sigma_MPa"][-1] != ref["sigma_MPa"][-1]
    # coupure : la constante passe à 0 (dans les constantes modifiées)
    p.couper_brique("solide_cellulaire.longueur_bande_mm", True)
    assert p.modifs["solide_cellulaire.longueur_bande_mm"] == 0.0
    attendre(app, p)
    assert p.dernier[2][0] == {"solide_cellulaire.longueur_bande_mm": 0.0}
    # jeu : constantes et briques ensemble
    p.nom_jeu.setText("essai briques")
    p.sauver()
    p.tout_revenir()
    attendre(app, p)
    assert not p.modifs and not p.choix and p.dernier[2] == ({}, {})
    assert p.widgets_briques["modele.densification"].currentData() == "additive"
    p.choix_jeu.setCurrentText("essai briques")
    p.charger()
    assert p.choix == {"modele.densification": "gibson_ashby"}
    assert p.widgets_briques["modele.densification"].currentData() == "gibson_ashby"
    assert p.widgets_briques["solide_cellulaire.longueur_bande_mm"].isChecked()
    attendre(app, p)
    # retour à la référence pour une brique
    p.choisir_brique("modele.densification", "additive")
    assert "modele.densification" not in p.choix
    p.fermer()
