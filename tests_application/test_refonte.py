"""Refonte de l'ergonomie (R1 à R5, PLAN.md) : parcours du modèle (valeurs = moteur C++ au bit près, extraits
existants), aucune page vide à l'ouverture, Découvrir = même calcul que le simulateur, histoire reprise telle
quelle, glossaire, noms des constantes."""
import re

import densif_core as dc
import numpy as np
import pytest

from densif_app import chemins, moteurs


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _pomper(app, n=20):
    import time
    for _ in range(n):
        app.processEvents()
        time.sleep(0.005)


# -- R2 : contenu du parcours ---------------------------------------------------------------------------------------
def test_parcours_contenu():
    d = moteurs.parcours()
    st = d["stations"]
    assert [s["numero"] for s in st] == list(range(10))
    cles_releve = {k for k, _, _ in moteurs.GRANDEURS_COUCHES} | {"Tg_C", "sc_MPa", "eD", "sigma_MPa"}
    noms = {c["chemin"] for c in moteurs.constantes()}
    from densif_app.animations import ANIMATIONS
    blocs = {a.bloc for a in ANIMATIONS}
    for s in st:
        assert s["question"].endswith("?") and s["simple"], s["id"]
        for r in s["recu"]:
            assert 0 <= r["de"] < 10 and r["de"] != s["numero"], s["id"]
        for r in s["transmis"]:
            assert 0 <= r["vers"] < 10 and r["vers"] != s["numero"], s["id"]
        for r in s["recu"] + s["calcule"] + s["transmis"]:
            assert r.get("cle") is None or r["cle"] in cles_releve, (s["id"], r)
        for k in s["profil"]:
            assert k in cles_releve
        for e in s["extraits"]:
            assert moteurs.extrait(e).strip(), (s["id"], e)        # repris tels quels de la documentation
        assert set(s["constantes"]) <= noms, s["id"]
        assert set(s["animations"]) <= blocs, s["id"]
    # chaque grandeur transmise est reçue par la station visée (les liens sont dans les deux sens)
    for s in st:
        for r in s["transmis"]:
            cible = st[r["vers"]]
            assert any(x["de"] == s["numero"] for x in cible["recu"]), (s["id"], cible["id"])


def test_equations_des_stations(app):
    """Chaque équation affichée est écrite dans la documentation de la référence (ligne source montrée telle quelle),
    se met en forme, et chaque terme renvoie à une grandeur du relevé C++, une constante existante ou une station."""
    from densif_app.equations import image
    cles_releve = {k for k, _, _ in moteurs.GRANDEURS_COUCHES} | {"Tg_C", "sc_MPa", "eD", "sigma_MPa"}
    noms = {c["chemin"] for c in moteurs.constantes()}
    n = 0
    for s in moteurs.parcours()["stations"]:
        for eq in s["equations"]:
            assert moteurs.extrait(eq["source"]).strip(), (s["id"], eq["source"])
            assert not image(eq["latex"]).isNull(), eq["latex"]
            assert eq["lecture"] and not re.search(r"\d", re.sub(r"\bE\d+[a-z]?\b", "", eq["lecture"])), eq["lecture"]
            for te in eq["termes"]:
                assert not image(te["symbole"], 12).isNull(), te["symbole"]
                assert te.get("cle") is None or te["cle"] in cles_releve, te
                assert te.get("constante") is None or te["constante"] in noms, te
                assert te.get("de") is None or 0 <= te["de"] < 10, te
            n += 1
    assert n >= 15
    assert all(s["equations"] for s in moteurs.parcours()["stations"] if s["id"] in
               ("chauffer", "secher", "ramollir", "paroi", "cellules", "ecraser", "ouvrir"))


def test_textes_simples_sans_chiffre():
    """Les textes écrits pour l'application ne citent aucun chiffre (CLAUDE.md : seuls les chiffres vérifiés dans la
    documentation de la référence). Admis : les symboles (M0, ρ0, h0), l'échelle de la porosité (1 = ouverte,
    0 = fermée) et deux conditions d'essai vérifiées dans MODELE_PHYSIQUE.md (100 °C, 200 N)."""
    doc = (chemins.dossier_reference() / "documentation" / "MODELE_PHYSIQUE.md").read_text(encoding="utf-8")
    verifies = ["100 °C", "200 N"]
    assert all(v in doc for v in verifies)

    def nettoyer(x: str) -> str:
        for v in verifies + ["(1 = ouverte, 0 = fermée)", "|dM|"]:
            x = x.replace(v, "")
        return re.sub(r"[Mρhe]0", "", x)

    for s in moteurs.parcours()["stations"]:
        for x in [s["simple"], s["question"]] + [r["grandeur"] for r in s["recu"] + s["calcule"] + s["transmis"]]:
            assert not re.search(r"\d", nettoyer(x)), (s["id"], x)
    for g in moteurs.glossaire():
        d = g["definition"].replace("0 pour une couche intacte, 0.6 pour une couche réduite à 40 %", "")
        assert not re.search(r"\d", nettoyer(d)), g["terme"]


def test_parcours_valeurs_cpp_au_bit_pres(app):
    """Chaque valeur montrée par une station = relevé C++ (Simulation.etat()) recalculé ici, au bit près ;
    ouverture = densif_core.ouverture_complete ; comparaison = moteurs.prediction."""
    from densif_app.parcours import PageParcours
    from densif_app.piece_active import PieceActive
    import densif_app.piece_active as pa_mod
    pa_mod._PIECE = PieceActive()                     # pièce active propre à ce test
    pc = PageParcours()
    pc.charger_bloquant()
    e = pa_mod._PIECE.essai()
    ref = moteurs.releve_interieur(e, avec_maintien=True)
    n = len(ref["t_s"])
    for i_t in (0, n // 3, pc._fin_phase("charge"), n - 1):
        pc.regler_instant(i_t)
        for i in range(len(pc.stations)):
            pc.valeurs_affichees.clear()
            pc.choisir(i)
            for (station, cle, pos), v in pc.valeurs_affichees.items():
                if cle.startswith("constante:"):
                    assert v == next(c["valeur"] for c in moteurs.constantes() if c["chemin"] == cle[10:]), cle
                if cle in ref:
                    x = ref[cle][i_t]
                    if pos:
                        x = x[{"bas": 0, "coeur": len(x) // 2, "haut": len(x) - 1}[pos]]
                    assert (np.isnan(v) and np.isnan(x)) or v == float(x), (station, cle, pos, i_t)
    cfg = moteurs.configuration()
    et = dc.etat_ouverture(e, cfg)
    oc = dc.ouverture_complete(e, et, cfg)
    pc.valeurs_affichees.clear()
    pc.choisir(8)
    assert pc.valeurs_affichees[(8, "épaisseur après sortie", "")] == oc["epaisseur_apres_mm"]
    assert pc.valeurs_affichees[(8, "sigma_ouv_MPa", "")] == et["sigma_ouv_MPa"]
    pc.choisir(9)
    p = moteurs.prediction(e)
    assert pc.valeurs_affichees[(9, "épaisseur après sortie, prévue", "")] == p["e_apres_mm"]
    assert pc.valeurs_affichees[(9, "contrainte en fin de charge, prévue", "")] == float(p["sigma_MPa"][-1])
    pa_mod._PIECE = None


def test_parcours_suit_la_piece(app):
    from densif_app.parcours import PageParcours
    from densif_app.piece_active import PieceActive
    import densif_app.piece_active as pa_mod
    pa_mod._PIECE = PieceActive()
    pc = PageParcours()
    pc.charger_bloquant()
    t1 = pc.d["t_s"][-1]
    pa_mod._PIECE.choisir(5)
    assert pc.d is None
    pc.charger_bloquant()
    assert pc.d is pa_mod._PIECE.releve_bloquant()
    assert pa_mod._PIECE.essai().code != moteurs.essais()[0].code or pc.d["t_s"][-1] != t1
    pa_mod._PIECE = None


# -- R1 : aucune page vide -------------------------------------------------------------------------------------------
def test_aucune_page_vide(app):
    from densif_app.fenetre import FenetrePrincipale
    import densif_app.piece_active as pa_mod
    pa_mod._PIECE = None
    f = FenetrePrincipale()
    f.show()
    for ident in ("accueil", "decouvrir", "parcours", "simulateur", "interieur", "constantes", "donnees"):
        f.afficher(ident)
        _pomper(app)
    f.piece.releve_bloquant()
    import time
    t0 = time.time()
    while time.time() - t0 < 120:
        _pomper(app, 5)
        p = f.pages
        if (p["simulateur"].resultat is not None and p["interieur"].d is not None and p["parcours"].d is not None
                and p["decouvrir"].resultat is not None and p["accueil"]._d is not None):
            break
    p = f.pages
    assert p["simulateur"].resultat is not None
    assert p["interieur"].d is not None
    assert p["parcours"].d is not None
    assert p["decouvrir"].resultat is not None
    assert p["accueil"]._d is not None
    assert p["donnees"].liste.currentRow() >= 0
    # la pièce choisie en haut est suivie par les pages
    f.choix_piece.setCurrentIndex(3)
    code = f.piece.essai().code
    assert f.piece.index == 3
    assert p["simulateur"]._essais[p["simulateur"].base.currentIndex()].code == code
    assert p["constantes"]._essais[p["constantes"].piece.currentIndex()].code == code
    assert p["donnees"].visibles[p["donnees"].liste.currentRow()].code == code
    f.close()
    pa_mod._PIECE = None


# -- R3 : Découvrir --------------------------------------------------------------------------------------------------
def test_decouvrir_meme_calcul_que_le_simulateur(app):
    from densif_app.decouvrir import PageDecouvrir
    import densif_app.piece_active as pa_mod
    pa_mod._PIECE = None
    d = PageDecouvrir()
    d.reprendre_piece()
    d.calculer_bloquant()
    e = pa_mod.piece_active().essai()
    r = moteurs.simuler_protocole(e, moteurs.protocole_standard(e))
    np.testing.assert_array_equal(d.resultat["sigma_MPa"], r["sigma_MPa"])
    assert d.mesure is not None                     # réglages de l'essai : la mesure est montrée
    d.reglages["M0_pct"].regler(12.0)
    d.reglages["T_plateaux_C"].regler(150.0)
    d.calculer_bloquant()
    el = moteurs.essai_libre(e, M0_pct=12.0, T_plateaux_C=150.0)
    r = moteurs.simuler_protocole(el, moteurs.protocole_standard(el))
    np.testing.assert_array_equal(d.resultat["sigma_MPa"], r["sigma_MPa"])
    assert d.resultat["epaisseur_finale_mm"] == r["epaisseur_finale_mm"]
    assert d.mesure is None                         # réglages modifiés : prévision seule
    assert "prévision" in d.lecture.text()
    # même essai que le simulateur complet avec les mêmes conditions
    from densif_app.simulateur import PageSimulateur
    s = PageSimulateur()
    s.remplir()
    s.base.setCurrentIndex(pa_mod.piece_active().index)
    s.champs["M0_pct"].setValue(12.0)
    s.champs["T_plateaux_C"].setValue(150.0)
    es = s.essai()
    assert moteurs.conditions_de(es) == moteurs.conditions_de(el)
    d.fermer()
    pa_mod._PIECE = None


# -- R4 : histoire, glossaire ---------------------------------------------------------------------------------------
def test_histoire_reprise_telle_quelle(app):
    from densif_app.explications import PageHistoire
    sec = moteurs.sections_journal()
    assert sec[0][0] == "E0" and any(c.startswith("E14") for c, _ in sec)
    doc = (chemins.dossier_reference() / "documentation" / "JOURNAL_V5.md").read_text(encoding="utf-8")
    for _, ligne in sec:
        assert moteurs.section_documentation("JOURNAL_V5.md", ligne) in doc
    h = PageHistoire()
    for i in range(len(sec)):
        h.montrer(i)
        assert h.texte_etape.toPlainText().strip()
    assert h.onglets.count() == 4


def test_glossaire_et_infobulles(app):
    from densif_app.explications import PageGlossaire, enrichir, infobulle
    g = moteurs.glossaire()
    assert len(g) >= 20 and all(t["definition"] for t in g)
    html = enrichir("La transition Tg baisse avec l'eau ; σ_c et la mécanosorption.")
    assert html.count("href='gl:") == 3
    assert "Tg" in infobulle("Tg") and infobulle("inconnu") is None
    PageGlossaire()


def test_accueil_precision_reprise():
    from densif_app.accueil import precision_du_modele
    titre, tab = precision_du_modele()
    doc = (chemins.dossier_reference() / "documentation" / "MODELE_PHYSIQUE.md").read_text(encoding="utf-8")
    assert titre in doc and len(tab) >= 6
    for ligne in tab:
        assert "| " + " | ".join(ligne) + " |" in doc


# -- R5 : constantes lisibles ---------------------------------------------------------------------------------------
def test_toutes_les_constantes_ont_un_nom(app):
    noms = moteurs.noms_constantes()
    chemins_ = [c["chemin"] for c in moteurs.constantes()]
    assert set(chemins_) <= set(noms), sorted(set(chemins_) - set(noms))
    assert all(noms[c] and noms[c] != c for c in chemins_)
    from densif_app.constantes import PageConstantes
    p = PageConstantes()
    p.remplir()
    assert p.table.item(0, 0).text() == moteurs.nom_constante(p.visibles[0]["chemin"])
    assert p.table.item(0, 4).text() == p.visibles[0]["chemin"]
    p.recherche.setText("viscosité d'eyring")
    assert [c["chemin"] for c in p.visibles] == ["viscosite.C"]
    p.fermer() if hasattr(p, "fermer") else None


def test_theme(app):
    from densif_app import theme
    assert theme.charger_polices() == "Inter"
    assert "QListWidget#navigation" in theme.feuille_de_style()
    theme.appliquer(app)
