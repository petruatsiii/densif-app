"""Prédiction à l'aveugle scellée (J10) : densif_core.aveugle (simulations en C++) contre resolution/aveugle.py et
main.py aveugle / comparer de la référence.
- predire_cas : chaque grandeur prédite (courbe et bande à 95 %, fin de charge, ouverture et son intervalle, profils
  de densité en fin de charge et après la sortie, maintien) contre aveugle.predire_cas : 1e-9 relatif ; les deux
  cas du plan d'exemple (dont un hors domaine) et une pièce à 200 mm/min (pas de temps 0.01 s).
- série = parallèle au bit près ; sceau : mêmes empreintes que aveugle.sceller, rompu si PREDICTIONS.json change ;
  comparer_cas et comparer contre aveugle.comparer_cas sur des pièces réelles."""
import json
import shutil

import numpy as np
import pytest

from densif_core import aveugle as ca
from densif5.configuration import RACINE
from densif5.resolution import aveugle as av

from test_croisement_pieces import CONFIG, ESSAIS

PLAN = RACINE / "config" / "exemple_plan_aveugle.json"
INC = ca.incertitudes()
TOL = 1e-9


def _ecart(a, b, chemin=""):
    """Plus grand écart relatif entre deux prédictions (mêmes clés, mêmes formes)."""
    if isinstance(a, dict):
        assert set(a) == set(b), (chemin, set(a) ^ set(b))
        return max([_ecart(a[k], b[k], f"{chemin}.{k}") for k in a] or [0.0])
    if isinstance(a, str) or (isinstance(a, list) and a and isinstance(a[0], str)):
        assert a == b, chemin
        return 0.0
    a, b = np.asarray(a, float), np.asarray(b, float)
    assert a.shape == b.shape, (chemin, a.shape, b.shape)
    if not a.size:
        return 0.0
    r = float(np.max(np.abs(a - b) / np.maximum(np.abs(b), 1e-12)))
    assert r <= TOL, (chemin, r)
    return r


CAS_PLAN = ca.lire_plan(PLAN)
RAPIDE = next(e for e in ESSAIS if e.utilisable and e.v_mm_min > 100)


def test_lire_plan_comme_lire_cas():
    from densif5.resolution import simulation_libre
    ref = simulation_libre.lire_cas(PLAN)
    assert [(e.code, h) for e, h, _ in CAS_PLAN] == [(e.code, h) for e, h in ref]
    assert any(h for _, h, _ in CAS_PLAN)            # le plan d'exemple contient un cas hors domaine


@pytest.mark.parametrize("i", range(len(CAS_PLAN)))
def test_predire_cas_plan(i):
    e = CAS_PLAN[i][0]
    q = ca.predire_cas(e, CONFIG, INC)
    p = av.predire_cas(e, CONFIG, INC)
    _ecart(q, p)
    assert "densite_apres_sortie" in q and len(q["eps"]) > 10
    assert ("maintien" in q) == (e.t_maintien_min > 0)


def test_predire_cas_vitesse_rapide():
    """Pièce à 200 mm/min : pas de temps 0.01 s, comme la référence."""
    _ecart(ca.predire_cas(RAPIDE, CONFIG, INC), av.predire_cas(RAPIDE, CONFIG, INC))


def test_serie_egale_parallele():
    e = CAS_PLAN[0][0]
    a = ca.predire_cas(e, CONFIG, INC, n_fils=0)
    b = ca.predire_cas(e, CONFIG, INC, n_fils=3)
    assert json.dumps(a) == json.dumps(b)


def test_incertitudes_livrees():
    assert INC["parametres_plis"] and len(INC["parametres_plis"]) == 3
    assert INC["courbe_log10"] > 0


def test_sceau(tmp_path):
    P = ca.predire_plan(PLAN, CONFIG, INC, n_fils=2)
    d = tmp_path / "aveugle"
    ca.ecrire_predictions(d, P)
    s = json.loads(ca.sceller(d, "5.0-E14c", date="2026-12-07T12:00:00").read_text(encoding="utf-8"))
    # mêmes empreintes que la référence sur le même dossier
    d2 = tmp_path / "ref"
    shutil.copytree(d, d2)
    (d2 / "SCELLE.json").unlink()
    r = json.loads(av.sceller(d2, "5.0-E14c").read_text(encoding="utf-8"))
    assert s["empreintes_sha256"] == r["empreintes_sha256"]
    assert s["empreinte_code"] == r["empreinte_code"]
    assert av.verifier_sceau(d)[0] and ca.verifier_sceau(d)[0]
    assert "INTACT" in ca.verifier_sceau(d)[1]
    # une prédiction retouchée rompt le sceau
    q = json.loads((d / "PREDICTIONS.json").read_text(encoding="utf-8"))
    q["cas"][0]["sigma_MPa"][5] *= 1.01
    (d / "PREDICTIONS.json").write_text(json.dumps(q, indent=1, ensure_ascii=False), encoding="utf-8")
    ok, msg = ca.verifier_sceau(d)
    assert not ok and "ROMPU" in msg and not av.verifier_sceau(d)[0]
    # CSV : « ; », point décimal, une ligne par point de chaque cas
    lignes = (d / "PREDICTIONS.csv").read_text(encoding="utf-8-sig").splitlines()
    assert lignes[0].split(";")[0] == "cas" and len(lignes) == 1 + sum(len(p["eps"]) for p in P["cas"])


PIECES = [e for e in ESSAIS if e.utilisable and e.courbe is not None and e.phase == "A"][:2] + [RAPIDE]


@pytest.mark.parametrize("e", PIECES, ids=lambda e: e.code)
def test_comparer_cas(e):
    p = ca.predire_cas(e, CONFIG, INC)
    q = ca.comparer_cas(p, e)
    r = av.comparer_cas(p, e)
    assert set(q) == set(r)
    for k in r:
        assert q[k] == r[k], k
    assert 0.0 <= q["part_dans_intervalle"] <= 1.0


def test_comparer_dossier(tmp_path):
    """Plan dont les cas reprennent les conditions de pièces réelles, avec « code_essai » : rapport et ensemble."""
    cas = []
    for e in PIECES[:2]:
        cas.append({"nom": e.code + " prévu", "code_essai": e.code, "humidite_pct": e.M0_pct,
                    "masse_volumique_anhydre_kg_m3": e.rho0, "epaisseur_mm": e.e0_mm, "largeur_mm": e.W0_mm,
                    "longueur_mm": e.L0_mm, "T_piece_C": e.T_initiale_C, "T_plateaux_C": e.T_plateaux_C,
                    "vitesse_mm_min": e.v_mm_min, "maintien_min": e.t_maintien_min,
                    "taux_compression": e.taux_compression or 0.60})
    cas.append(dict(cas[0], nom="sans essai", code_essai=""))
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"cas": cas}, ensure_ascii=False), encoding="utf-8")
    d = tmp_path / "aveugle"
    ca.ecrire_predictions(d, ca.predire_plan(plan, CONFIG, INC))
    ca.sceller(d, "5.0-E14c")
    res = ca.comparer(d, ESSAIS)
    assert res["sceau_intact"] and res["sans_essai"] == ["sans essai"] and len(res["cas"]) == 2
    P = json.loads((d / "PREDICTIONS.json").read_text(encoding="utf-8"))
    E = {e.code: e for e in ESSAIS}
    for c, p in zip(res["cas"], P["cas"]):
        r = av.comparer_cas(p, E[p["donnees"]["code_essai"]])
        assert c["rms_log10"] == r["rms_log10"]
    assert np.isclose(res["ensemble"]["rms_log10"], np.sqrt(np.mean([c["rms_log10"] ** 2 for c in res["cas"]])))
    texte = res["rapport"].read_text(encoding="utf-8")
    assert "INTACT" in texte and "Ensemble (2 essais)" in texte
