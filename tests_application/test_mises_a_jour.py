"""J11 : mises à jour. Paquet de contenu reconnu (versions, changements), refus (données, chemin, empreinte, version),
application sur une copie testée puis activée (contenu installé intact), retour arrière, paquet du modèle qui casse
le croisement C++ / Python refusé, dossier mises_a_jour/ examiné, fenêtres, recherche d'une nouvelle version."""
import io
import json
import shutil
import subprocess
import sys
import urllib.error
import zipfile
from pathlib import Path

import pytest

from densif_app import chemins, mises_a_jour as mj

RACINE = chemins.racine_installee()
OUTILS = RACINE / "outils" / "maj"


@pytest.fixture
def utilisateur(tmp_path, monkeypatch):
    d = tmp_path / "utilisateur"
    monkeypatch.setenv("DENSIF_UTILISATEUR", str(d))
    monkeypatch.delenv("DENSIF_RACINE", raising=False)
    return d


@pytest.fixture(scope="module")
def app():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _racine_modifiable(dest: Path) -> Path:
    """Copie de contenu/ et reference_python/config/ (ce que compare construire_maj_contenu)."""
    shutil.copytree(RACINE / "contenu", dest / "contenu")
    shutil.copytree(RACINE / "reference_python" / "config", dest / "reference_python" / "config")
    return dest


def _paquet_contenu(tmp_path: Path, version="1.0.1") -> Path:
    """Paquet de contenu : le glossaire gagne un terme ; version du contenu → 1.0.1."""
    sys.path.insert(0, str(OUTILS))
    import construire_maj_contenu as cmc
    sys.path.remove(str(OUTILS))
    n = _racine_modifiable(tmp_path / "nouveau")
    g = n / "contenu" / "explications" / "glossaire.json"
    d = json.loads(g.read_text(encoding="utf-8"))
    termes = d if isinstance(d, list) else d.get("termes", d)
    assert isinstance(termes, list)
    termes.append(dict(termes[0], terme="terme de test J11"))
    g.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    v = json.loads((n / "contenu" / "version.json").read_text(encoding="utf-8"))
    v["contenu"] = version
    (n / "contenu" / "version.json").write_text(json.dumps(v), encoding="utf-8")
    cmc.construire(RACINE, n, tmp_path / "paquet", "Glossaire : un terme de plus (test).")
    return tmp_path / "paquet.zip"


def test_examiner_paquet_contenu(utilisateur, tmp_path):
    p = mj.examiner(_paquet_contenu(tmp_path))
    assert p.type == "contenu" and p.depart == mj.version_contenu() and p.arrivee == "1.0.1"
    assert p.applicable and not p.problemes
    assert {c["chemin"] for c in p.changements} == {"contenu/explications/glossaire.json", "contenu/version.json"}
    assert all(c["action"] == "remplacer" for c in p.changements)
    assert "contenu de l'application" in p.resume()


def _paquet_manuel(dossier: Path, fichiers: dict, **m) -> Path:
    import hashlib
    (dossier / "fichiers").mkdir(parents=True)
    liste = []
    for rel, contenu in fichiers.items():
        f = dossier / "fichiers" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(contenu)
        liste.append({"chemin": rel, "action": "ajouter", "sha256": hashlib.sha256(contenu).hexdigest()})
    man = {"type": "contenu", "version_depart": mj.version_contenu(), "version_arrivee": "9.9.9", "fichiers": liste}
    man.update(m)
    (dossier / "MANIFESTE.json").write_text(json.dumps(man), encoding="utf-8")
    return dossier


def test_refus(utilisateur, tmp_path):
    p = mj.examiner(_paquet_manuel(tmp_path / "a", {"reference_python/donnees/x.csv": b"1"}))
    assert not p.applicable and any("donnée" in x for x in p.problemes)
    p = mj.examiner(_paquet_manuel(tmp_path / "b", {"contenu/x.json": b"{}"}, type="modele"))
    assert not p.applicable                                      # version de départ du modèle ≠ contenu
    p = mj.examiner(_paquet_manuel(tmp_path / "c", {"contenu/x.json": b"{}"}, version_depart="0.0.1"))
    assert any("appliquer d'abord" in x for x in p.problemes)
    d = _paquet_manuel(tmp_path / "d", {"contenu/x.json": b"{}"})
    (d / "fichiers" / "contenu" / "x.json").write_bytes(b"{ }")
    assert any("empreinte" in x for x in mj.examiner(d).problemes)
    m = json.loads((d / "MANIFESTE.json").read_text(encoding="utf-8"))
    m["fichiers"][0]["chemin"] = "contenu/../../x.json"
    (d / "MANIFESTE.json").write_text(json.dumps(m), encoding="utf-8")
    assert any("chemin refusé" in x for x in mj.examiner(d).problemes)
    with pytest.raises(ValueError):
        mj.examiner(tmp_path / "a" / "fichiers")                  # pas de MANIFESTE.json


def test_appliquer_puis_retour_arriere(utilisateur, tmp_path):
    avant = (RACINE / "contenu" / "explications" / "glossaire.json").read_bytes()
    p = mj.examiner(_paquet_contenu(tmp_path))
    r = mj.appliquer(p)
    assert r["ok"], r
    assert [t["nom"] for t in r["tests"] if t["ok"]] == [t["nom"] for t in r["tests"]] and len(r["tests"]) == 4
    assert chemins.racine_active() == r["dossier"] and chemins.racine_ressources() == r["dossier"]
    assert mj.version_contenu() == "1.0.1" and mj.version_modele() == "5.0-E14c"
    assert "terme de test J11" in (chemins.dossier_contenu() / "explications" / "glossaire.json").read_text(encoding="utf-8")
    assert (RACINE / "contenu" / "explications" / "glossaire.json").read_bytes() == avant      # installé intact
    assert not (r["dossier"] / "reference_python" / "resultats").exists()
    assert mj.historique()[-1]["vers"] == "1.0.1" and mj.examiner(p.source).deja_applique
    d = mj.retour_arriere()
    assert d["vers"] == "1.0.1" and chemins.racine_active() is None
    assert chemins.racine_ressources() == RACINE and not r["dossier"].exists()
    assert mj.retour_arriere() is None


def test_paquet_modele_qui_casse_le_croisement_refuse(utilisateur, tmp_path):
    """Un paquet du modèle Python qui change la physique : le C++ ne le reproduit plus → non activé, rien ne change."""
    ancien, nouveau = tmp_path / "ancien", tmp_path / "nouveau"
    ign = shutil.ignore_patterns("resultats", "__pycache__", "donnees")
    shutil.copytree(RACINE / "reference_python", ancien, ignore=ign)
    shutil.copytree(RACINE / "reference_python", nouveau, ignore=ign)
    i = nouveau / "densif5" / "__init__.py"
    i.write_text(i.read_text(encoding="utf-8").replace('VERSION = "5.0-E14c"', 'VERSION = "5.0-E14d"'), encoding="utf-8")
    f = nouveau / "densif5" / "resolution" / "integrateur.py"
    f.write_text(f.read_text(encoding="utf-8") + "\n\n_sc_test = simuler_charge\n\n\ndef simuler_charge(*a, **k):\n"
                 "    r = _sc_test(*a, **k)\n    r.sigma_MPa = r.sigma_MPa * 1.01\n    return r\n", encoding="utf-8")
    subprocess.run([sys.executable, str(OUTILS / "construire_maj.py"), str(ancien), str(nouveau),
                    str(tmp_path / "maj_modele"), "--description", "test"], check=True, capture_output=True)
    p = mj.examiner(tmp_path / "maj_modele.zip")
    assert p.type == "modele" and p.depart == "5.0-E14c" and p.arrivee == "5.0-E14d" and p.applicable
    assert {c["chemin"] for c in p.changements} == {"reference_python/densif5/__init__.py",
                                                     "reference_python/densif5/resolution/integrateur.py"}
    r = mj.appliquer(p)
    assert not r["ok"] and "PAS activée" in r["message"]
    t = {x["nom"]: x for x in r["tests"]}
    assert not t["moteur C++ = modèle de référence (2 pièces)"]["ok"]
    assert "ne reproduit plus" in t["moteur C++ = modèle de référence (2 pièces)"]["detail"]
    assert chemins.racine_active() is None and mj.historique() == []
    assert not any((utilisateur / "maj" / "versions").iterdir())


def test_depot_et_fenetres(utilisateur, tmp_path, app):
    from densif_app.maj_interface import DialogueHistorique, DialogueInstallation
    z = _paquet_contenu(tmp_path)
    shutil.copy(z, mj.dossier_depot() / z.name)
    ps = mj.paquets_deposes()
    assert len(ps) == 1 and ps[0].arrivee == "1.0.1"
    d = DialogueInstallation(ps[0])
    assert d.table.rowCount() == 2 and d.b_appliquer.isEnabled()
    d.appliquer(bloquant=True)
    assert d.resultat["ok"] and not d.b_redemarrer.isHidden() and "redémarrage" in d.etat.text()
    assert (mj.dossier_depot() / "appliquees" / z.name).exists() and mj.paquets_deposes() == []
    h = DialogueHistorique()
    assert h.table.rowCount() == 1 and h.b_arriere.isEnabled() and "1.0.1" in h.etat.text()
    h.retour_arriere()
    assert h.table.rowCount() == 0 and chemins.racine_active() is None
    # paquet refusé : bouton « Appliquer » désactivé, problème affiché
    p = mj.examiner(_paquet_manuel(tmp_path / "refus", {"reference_python/donnees/x.csv": b"1"}))
    assert not DialogueInstallation(p).b_appliquer.isEnabled()


def test_menu_de_la_fenetre(utilisateur, tmp_path, app):
    from densif_app.fenetre import FenetrePrincipale
    f = FenetrePrincipale()
    textes = [a.text() for m in f.menuBar().actions() if m.text() == "&Mises à jour" for a in m.menu().actions()]
    assert textes[0] == "Installer une mise à jour…" and len(textes) == 3
    assert f.acceptDrops() and f.examiner_depot() is None
    shutil.copy(_paquet_contenu(tmp_path), mj.dossier_depot() / "paquet.zip")
    d = f.examiner_depot()
    assert d is not None and d.paquet.arrivee == "1.0.1"
    d.reject()
    d2 = f.installer_mise_a_jour(mj.dossier_depot() / "paquet.zip")
    assert d2.paquet.applicable
    d2.reject()
    f.close()


class _Reponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_nouvelle_version(utilisateur, monkeypatch, tmp_path):
    from densif_app import VERSION
    assert mj.plus_recente("v99.0.0", VERSION) and not mj.plus_recente(f"v{VERSION}", VERSION)
    assert mj.plus_recente("v0.10.0", "0.9.0")
    assets = [{"name": "DensifApp-1.0.0-linux-x86_64.AppImage"}, {"name": "DensifApp-1.0.0-windows-installateur.exe"},
              {"name": "DensifApp-1.0.0-macos.dmg"}]
    assert mj.installateur_du_systeme(assets, "win32")["name"].endswith(".exe")
    assert mj.installateur_du_systeme(assets, "darwin")["name"].endswith(".dmg")
    assert mj.installateur_du_systeme(assets, "linux")["name"].endswith(".AppImage")
    monkeypatch.delenv("DENSIF_JETON_GITHUB", raising=False)
    assert mj.jeton_github() is None
    (utilisateur / "jeton_github.txt").write_text(" abc \n", encoding="utf-8")
    assert mj.jeton_github() == "abc"

    def prive(*a, **k):
        raise urllib.error.HTTPError("u", 404, "Not Found", {}, None)
    monkeypatch.setattr(mj, "_requete", prive)
    r = mj.derniere_version(jeton="")
    assert not r["ok"] and "privé" in r["message"] and r["page"] == mj.PAGE_RELEASES
    vu = {}

    def publie(url, jeton, accept="application/vnd.github+json"):
        vu["jeton"] = jeton
        if "releases/latest" in url:
            return _Reponse(json.dumps({"tag_name": "v99.0.0", "html_url": "https://x", "assets": [
                dict(a, url=f"https://api/{a['name']}", browser_download_url="https://b", size=3) for a in assets]})
                            .encode("utf-8"))
        return _Reponse(b"abc")
    monkeypatch.setattr(mj, "_requete", publie)
    r = mj.derniere_version()
    assert r["ok"] and r["plus_recente"] and r["etiquette"] == "v99.0.0" and vu["jeton"] == "abc"
    assert r["installateur"] is not None and "nouvelle version" in r["message"]
    f = mj.telecharger(r["installateur"], tmp_path / "dl")
    assert f.read_bytes() == b"abc"


def test_non_regression_ressources_installees():
    """Le contrôle de l'installateur (publication.yml) : --non-regression installe."""
    out = Path(chemins.dossier_utilisateur()) / "nr.json"
    import os
    env = dict(os.environ, PYTHONPATH=str(RACINE / "application"))
    env.pop("DENSIF_RACINE", None)
    r = subprocess.run([sys.executable, "-m", "densif_app", "--non-regression", "installe", str(out)], env=env,
                       capture_output=True, text=True, timeout=600)
    d = json.loads(out.read_text(encoding="utf-8"))
    assert r.returncode == 0 and d["ok"] and d["contenu"] == mj.version_contenu(RACINE), (r.stderr, d)
