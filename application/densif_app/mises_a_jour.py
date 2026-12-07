"""Mises à jour (J11), sans chemin à taper.

1. Contenu (textes, constantes, calibration, configuration du modèle de référence) : un paquet (dossier ou .zip
   contenant MANIFESTE.json et fichiers/) est reconnu, comparé à la version en service (version de départ → version
   d'arrivée), puis appliqué sur une COPIE complète des ressources dans le dossier utilisateur (maj/versions/…) : le
   contenu installé n'est jamais écrasé. Les tests de non-régression tournent sur cette copie (dans un processus à
   part : C++ contre la référence Python) ; si tout passe, elle devient la version active (maj/ACTIF.json) au
   prochain démarrage. Retour arrière : réactiver la version précédente (les copies sont gardées).
   Deux sortes de paquets :
   - « modele » : paquet de mise à jour du modèle Python (outils/maj/construire_maj.py) : chemins relatifs à
     reference_python/, versions = densif5.VERSION ;
   - « contenu » : chemins relatifs à la racine des ressources (contenu/…, reference_python/config/…), versions =
     contenu/version.json (« contenu »).
   Rien n'est jamais modifié dans reference_python/donnees/ (l'Excel et les courbes).
2. Code compilé (moteur C++, interface) : nouvelle version publiée dans les « Releases » GitHub ; téléchargement de
   l'installateur du système et lancement (une application ne peut pas remplacer ses propres fichiers compilés).
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import chemins

INTERDITS = ("reference_python/donnees/",)
IGNORES = {"resultats", "__pycache__", ".pytest_cache"}
DEPOT = "petruatsiii/densif-app"
PAGE_RELEASES = f"https://github.com/{DEPOT}/releases"


# ------------------------------------------------------------------------------------------------- versions en service
def version_modele(racine: Path | None = None) -> str | None:
    """densif5.VERSION lue dans le fichier (sans importer)."""
    f = (racine or chemins.racine_ressources()) / "reference_python" / "densif5" / "__init__.py"
    m = re.search(r'VERSION\s*=\s*"([^"]+)"', f.read_text(encoding="utf-8")) if f.exists() else None
    return m.group(1) if m else None


def version_contenu(racine: Path | None = None) -> str | None:
    f = (racine or chemins.racine_ressources()) / "contenu" / "version.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")).get("contenu")
    except (OSError, ValueError):
        return None


def dossier_maj() -> Path:
    d = chemins.dossier_utilisateur() / "maj"
    d.mkdir(parents=True, exist_ok=True)
    return d


def dossier_depot() -> Path:
    """Dossier `mises_a_jour/` examiné au démarrage : y déposer un paquet suffit."""
    d = chemins.dossier_utilisateur() / "mises_a_jour"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _lire_actif() -> dict:
    f = dossier_maj() / "ACTIF.json"
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d.setdefault("actif", None)
    d.setdefault("historique", [])
    return d


def _ecrire_actif(d: dict) -> None:
    (dossier_maj() / "ACTIF.json").write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def historique() -> list[dict]:
    """Mises à jour appliquées, de la plus ancienne à la plus récente (la dernière est active)."""
    return _lire_actif()["historique"]


def etat() -> dict:
    """Ce qui est en service : version du contenu et du modèle, mise à jour active (None = contenu installé)."""
    return {"actif": _lire_actif()["actif"], "racine": chemins.racine_ressources(),
            "installe": chemins.racine_installee(), "contenu": version_contenu(), "modele": version_modele()}


# ------------------------------------------------------------------------------------------------- reconnaître un paquet
@dataclass
class Paquet:
    source: Path
    racine: Path                     # dossier qui contient MANIFESTE.json
    manifeste: dict
    type: str                        # "modele" ou "contenu"
    changements: list[dict]          # {"chemin" (relatif à la racine des ressources), "action", "sha256"}
    version_en_service: str | None
    problemes: list[str] = field(default_factory=list)
    _temp: object = None             # dossier temporaire d'un .zip

    @property
    def depart(self) -> str:
        return str(self.manifeste.get("version_depart"))

    @property
    def arrivee(self) -> str:
        return str(self.manifeste.get("version_arrivee"))

    @property
    def description(self) -> str:
        return str(self.manifeste.get("description", ""))

    @property
    def deja_applique(self) -> bool:
        return self.version_en_service == self.arrivee

    @property
    def applicable(self) -> bool:
        return not self.problemes and not self.deja_applique

    def resume(self) -> str:
        sorte = "modèle Python de référence" if self.type == "modele" else "contenu de l'application"
        return f"Mise à jour du {sorte} : {self.depart} → {self.arrivee} (en service : {self.version_en_service})"


def _trouver_manifeste(d: Path) -> Path | None:
    if (d / "MANIFESTE.json").is_file():
        return d
    for s in sorted(d.iterdir()) if d.is_dir() else []:
        if s.is_dir() and (s / "MANIFESTE.json").is_file():
            return s
    return None


def examiner(source) -> Paquet:
    """Reconnaît un paquet (dossier ou .zip) et vérifie, sans rien modifier, qu'il peut être appliqué : version de
    départ = version en service, fichiers présents avec la bonne empreinte, aucun fichier de données, aucun chemin
    qui sort des ressources. Les problèmes sont listés dans Paquet.problemes."""
    source = Path(source)
    temp = None
    if source.is_file() and source.suffix.lower() == ".zip":
        temp = tempfile.TemporaryDirectory(prefix="densif_maj_")
        with zipfile.ZipFile(source) as z:
            for n in z.namelist():
                cible = (Path(temp.name) / n).resolve()
                if not str(cible).startswith(str(Path(temp.name).resolve())):
                    raise ValueError(f"archive refusée : chemin dangereux {n}")
            z.extractall(temp.name)
        base = Path(temp.name)
    elif source.is_dir():
        base = source
    else:
        raise ValueError(f"{source} : ni un dossier ni un .zip")
    racine = _trouver_manifeste(base)
    if racine is None:
        raise ValueError(f"{source.name} : pas de MANIFESTE.json, ce n'est pas un paquet de mise à jour")
    m = json.loads((racine / "MANIFESTE.json").read_text(encoding="utf-8"))
    sorte = m.get("type", "modele")
    if sorte not in ("modele", "contenu"):
        raise ValueError(f"type de paquet inconnu : {sorte}")
    prefixe = "reference_python/" if sorte == "modele" else ""
    en_service = version_modele() if sorte == "modele" else version_contenu()
    pb, ch = [], []
    for o in m.get("fichiers", []):
        rel = str(o.get("chemin", "")).replace("\\", "/")
        cible = prefixe + rel
        action = o.get("action")
        c = {"chemin": cible, "action": action, "sha256": o.get("sha256", ""), "source": racine / "fichiers" / rel}
        ch.append(c)
        if not rel or rel.startswith("/") or ".." in rel.split("/") or ":" in rel:
            pb.append(f"chemin refusé : {rel}")
        elif any(cible.startswith(x) for x in INTERDITS) or (sorte == "modele" and rel.startswith("donnees/")):
            pb.append(f"{cible} est une donnée : jamais modifiée par une mise à jour")
        elif not (cible.startswith("contenu/") or cible.startswith("reference_python/")):
            pb.append(f"{cible} : hors des ressources (contenu/ ou reference_python/)")
        elif action not in ("ajouter", "remplacer", "supprimer"):
            pb.append(f"{rel} : action inconnue {action}")
        elif action != "supprimer":
            if not c["source"].is_file():
                pb.append(f"fichier manquant dans le paquet : {rel}")
            elif hashlib.sha256(c["source"].read_bytes()).hexdigest() != c["sha256"]:
                pb.append(f"empreinte incorrecte dans le paquet : {rel}")
    if en_service != m.get("version_depart") and en_service != m.get("version_arrivee"):
        pb.append(f"ce paquet part de la version {m.get('version_depart')}, la version en service est {en_service} : "
                  "appliquer d'abord les mises à jour intermédiaires")
    return Paquet(source, racine, m, sorte, ch, en_service, pb, temp)


def paquets_deposes() -> list[Paquet]:
    """Paquets applicables déposés dans le dossier mises_a_jour/ (examiné au démarrage)."""
    out = []
    for s in sorted(dossier_depot().iterdir()):
        if s.name == "appliquees" or not (s.is_dir() or s.suffix.lower() == ".zip"):
            continue
        try:
            p = examiner(s)
        except (ValueError, OSError, zipfile.BadZipFile):
            continue
        if p.applicable:
            out.append(p)
    return out


# ------------------------------------------------------------------------------------------------- appliquer
def _copier_ressources(de: Path, vers: Path) -> None:
    for nom in ("contenu", "reference_python"):
        shutil.copytree(de / nom, vers / nom, ignore=lambda d, fs: [f for f in fs if f in IGNORES or f.endswith(".pyc")])


def _commande_non_regression(racine: Path) -> list[str]:
    if getattr(sys, "frozen", False):                      # application installée : l'exécutable lui-même
        return [sys.executable, "--non-regression", str(racine)]
    return [sys.executable, "-m", "densif_app", "--non-regression", str(racine)]


def lancer_non_regression(racine: Path, delai_s: float = 900.0) -> dict:
    """Tests de non-régression sur les ressources `racine`, dans un processus à part (le modèle de référence déjà
    importé ici ne peut pas être rechargé). Renvoie {"ok", "tests": [...], "sortie"}."""
    import os
    env = dict(os.environ, DENSIF_RACINE=str(racine))
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    if not getattr(sys, "frozen", False):
        app = str(Path(__file__).resolve().parents[1])
        env["PYTHONPATH"] = app + os.pathsep + env.get("PYTHONPATH", "")
    with tempfile.TemporaryDirectory() as t:
        sortie = Path(t) / "non_regression.json"
        r = subprocess.run(_commande_non_regression(racine) + [str(sortie)], env=env, capture_output=True, text=True,
                           timeout=delai_s)
        if sortie.exists():
            d = json.loads(sortie.read_text(encoding="utf-8"))
        else:
            d = {"ok": False, "tests": [{"nom": "lancement", "ok": False, "detail": (r.stderr or r.stdout)[-2000:]}]}
    d["ok"] = bool(d.get("ok")) and r.returncode == 0
    return d


def appliquer(p: Paquet, journal=None, tests: bool = True) -> dict:
    """Applique le paquet sur une copie des ressources en service, lance les tests de non-régression et, s'ils
    passent, active la copie (au prochain démarrage). Le dossier installé et la version en service ne sont pas
    touchés si quoi que ce soit échoue. Renvoie {"ok", "dossier", "tests", "message"}."""
    journal = journal or (lambda *a: None)
    if not p.applicable:
        raise ValueError("paquet non applicable : " + ("; ".join(p.problemes) or "déjà appliqué"))
    nom = f"{p.type}_{p.arrivee}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    nom = "".join(c if c.isalnum() or c in "-_." else "_" for c in nom)
    d = dossier_maj() / "versions" / nom
    journal(f"copie des ressources en service ({chemins.racine_ressources()})…")
    _copier_ressources(chemins.racine_ressources(), d)
    try:
        journal(f"application de {len(p.changements)} changement(s)…")
        for c in p.changements:
            cible = d / c["chemin"]
            if c["action"] == "supprimer":
                cible.unlink(missing_ok=True)
                continue
            cible.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(c["source"], cible)
            if hashlib.sha256(cible.read_bytes()).hexdigest() != c["sha256"]:
                raise RuntimeError(f"empreinte incorrecte après copie de {c['chemin']}")
        if not chemins.est_racine(d):
            raise RuntimeError("la mise à jour laisserait des ressources incomplètes")
        res = {"ok": True, "tests": []}
        if tests:
            journal("tests de non-régression (moteur C++ contre la référence Python, contenu)…")
            res = lancer_non_regression(d)
    except Exception as exc:
        shutil.rmtree(d, ignore_errors=True)
        return {"ok": False, "dossier": None, "tests": [], "message": f"échec : {exc} ; rien n'a changé"}
    if not res["ok"]:
        shutil.rmtree(d, ignore_errors=True)
        return {"ok": False, "dossier": None, "tests": res["tests"],
                "message": "des tests de non-régression échouent : la mise à jour n'est PAS activée, rien n'a changé"}
    a = _lire_actif()
    a["historique"].append({"dossier": nom, "type": p.type, "de": p.depart, "vers": p.arrivee,
                            "description": p.description, "date": datetime.now().isoformat(timespec="seconds"),
                            "precedent": a["actif"], "fichiers": [{k: c[k] for k in ("chemin", "action", "sha256")}
                                                                  for c in p.changements]})
    a["actif"] = nom
    _ecrire_actif(a)
    _ranger(p)
    return {"ok": True, "dossier": d, "tests": res["tests"],
            "message": f"mise à jour {p.depart} → {p.arrivee} appliquée ; elle sera en service au redémarrage"}


def _ranger(p: Paquet) -> None:
    """Un paquet appliqué depuis le dossier mises_a_jour/ est rangé dans mises_a_jour/appliquees/."""
    try:
        if p.source.resolve().parent == dossier_depot().resolve():
            dest = dossier_depot() / "appliquees"
            dest.mkdir(exist_ok=True)
            shutil.move(str(p.source), str(dest / p.source.name))
    except OSError:
        pass


def retour_arriere() -> dict | None:
    """Remet en service la version précédente (la dernière mise à jour est retirée de l'historique ; sa copie est
    supprimée). Prend effet au redémarrage. None s'il n'y a rien à annuler."""
    a = _lire_actif()
    if not a["historique"]:
        return None
    dernier = a["historique"].pop()
    a["actif"] = dernier.get("precedent")
    _ecrire_actif(a)
    shutil.rmtree(dossier_maj() / "versions" / dernier["dossier"], ignore_errors=True)
    return dernier


def revenir_a_l_installe() -> None:
    """Remet en service le contenu installé (les copies et l'historique sont gardés)."""
    a = _lire_actif()
    a["actif"] = None
    a["historique"] = []
    _ecrire_actif(a)


# ------------------------------------------------------------------------------------------------- non-régression
def non_regression() -> dict:
    """Tests de non-régression des ressources en service (chemins.racine_ressources(), DENSIF_RACINE dans le
    processus lancé par lancer_non_regression) : contenu lisible, configuration et essais lus, et le moteur C++
    reproduit encore le modèle de référence (densif5 de ces ressources) à la tolérance « courbe complète » de
    PLAN.md sur deux pièces de la phase A (σ(t) et épaisseur après sortie)."""
    import numpy as np
    from . import moteurs
    tests = []

    def test(nom, f):
        try:
            d = f()
            tests.append({"nom": nom, "ok": True, "detail": d or ""})
        except Exception as exc:
            tests.append({"nom": nom, "ok": False, "detail": f"{type(exc).__name__} : {exc}"})

    def json_contenu():
        fs = list((chemins.dossier_contenu()).rglob("*.json"))
        for f in fs:
            json.loads(f.read_text(encoding="utf-8"))
        moteurs.parcours(), moteurs.glossaire(), moteurs.noms_constantes()
        return f"{len(fs)} fichiers JSON lus"
    test("contenu lisible", json_contenu)
    test("configuration du modèle", lambda: f"{len(moteurs.constantes())} constantes")
    test("essais lus", lambda: f"{len(moteurs.essais())} pièces")

    def croisement():
        import densif_core
        chemins.activer_reference()
        from densif5.resolution import integrateur
        from densif5.calibration import ouverture as ov
        from densif5.configuration import valeur
        cfg = moteurs.configuration()
        lignes = []
        A = [e for e in moteurs.essais() if e.phase == "A"]
        for e in (A[0], A[len(A) // 2]):
            r = densif_core.simuler_charge(e, cfg, avec_maintien=True)
            p = integrateur.simuler_charge(e, cfg, avec_maintien=True)
            s_c = np.r_[r["sigma_MPa"], r["sigma_maintien_MPa"] if r["sigma_maintien_MPa"] is not None else []]
            s_p = np.r_[p.sigma_MPa, p.sigma_maintien_MPa if p.sigma_maintien_MPa is not None else []]
            if s_c.shape != s_p.shape:
                raise AssertionError(f"{e.code} : {len(s_c)} pas en C++, {len(s_p)} en Python")
            ecart = float(np.max(np.abs(s_c - s_p)) / np.max(np.abs(s_p)))
            ea_c = densif_core.ouverture_complete(e, densif_core.etat_ouverture(e, cfg), cfg)["epaisseur_apres_mm"]
            lam = valeur(cfg["materiau"], ov.CHEMIN_LAMBDA)
            ea_p = ov.ouverture_complete(e, ov.etat_ouverture_complet(e, cfg), cfg, lam)["epaisseur_apres_mm"]
            if ecart > 1e-3 or abs(ea_c - ea_p) > 1e-3:
                raise AssertionError(f"{e.code} : |Δσ|/σ max = {ecart:.2e}, Δe_après = {abs(ea_c - ea_p):.2e} mm "
                                     "(tolérance 1e-3) : le moteur C++ ne reproduit plus ce modèle, il faut une "
                                     "nouvelle version de l'application")
            lignes.append(f"{e.code} : |Δσ|/σ max {ecart:.1e}, Δe_après {abs(ea_c - ea_p):.1e} mm")
        return " ; ".join(lignes)
    test("moteur C++ = modèle de référence (2 pièces)", croisement)
    return {"ok": all(t["ok"] for t in tests), "racine": str(chemins.racine_ressources()),
            "contenu": version_contenu(), "modele": version_modele(), "tests": tests}


# ------------------------------------------------------------------------------------------------- nouvelle version
def _tuple_version(v: str) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3]) or (0,)


def plus_recente(etiquette: str, version: str) -> bool:
    return _tuple_version(etiquette) > _tuple_version(version)


def installateur_du_systeme(assets: list[dict], plateforme: str | None = None) -> dict | None:
    """Installateur de la version pour ce système parmi les fichiers joints à la version (Releases)."""
    plateforme = plateforme or sys.platform
    fins = {"win32": (".exe",), "darwin": (".dmg",)}.get(plateforme, (".appimage", ".tar.gz"))
    for f in fins:
        for a in assets:
            if a.get("name", "").lower().endswith(f):
                return a
    return None


def jeton_github() -> str | None:
    """Jeton d'accès GitHub (le dépôt est privé) : variable DENSIF_JETON_GITHUB ou fichier jeton_github.txt du dossier
    utilisateur. Sans jeton, l'application ouvre la page des Releases."""
    import os
    j = os.environ.get("DENSIF_JETON_GITHUB")
    if j:
        return j.strip()
    f = chemins.dossier_utilisateur() / "jeton_github.txt"
    return f.read_text(encoding="utf-8").strip() if f.is_file() else None


def _requete(url: str, jeton: str | None, accept: str = "application/vnd.github+json"):
    import urllib.request
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "densif-app"})
    if jeton:
        req.add_header("Authorization", f"Bearer {jeton}")
    return urllib.request.urlopen(req, timeout=30)


def derniere_version(jeton: str | None = None) -> dict:
    """Dernière version publiée (API GitHub). {"ok", "etiquette", "plus_recente", "installateur", "page", "message"}."""
    import urllib.error
    from . import VERSION
    jeton = jeton if jeton is not None else jeton_github()
    try:
        with _requete(f"https://api.github.com/repos/{DEPOT}/releases/latest", jeton) as r:
            d = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        prive = exc.code in (401, 403, 404)
        return {"ok": False, "page": PAGE_RELEASES,
                "message": ("le dépôt est privé : sans jeton d'accès GitHub, l'application ne peut pas lire les "
                            "versions publiées ; ouvrir la page des Releases") if prive and not jeton
                else f"GitHub répond {exc.code} ({exc.reason})"}
    except (OSError, ValueError) as exc:
        return {"ok": False, "page": PAGE_RELEASES, "message": f"pas de connexion à GitHub : {exc}"}
    et = d.get("tag_name", "")
    return {"ok": True, "etiquette": et, "plus_recente": plus_recente(et, VERSION), "version_installee": VERSION,
            "installateur": installateur_du_systeme(d.get("assets", [])), "page": d.get("html_url", PAGE_RELEASES),
            "message": (f"nouvelle version {et} disponible (installée : {VERSION})" if plus_recente(et, VERSION)
                        else f"l'application est à jour ({VERSION})")}


def telecharger(asset: dict, dossier: Path, jeton: str | None = None, avancement=None) -> Path:
    """Télécharge l'installateur (fichier joint à la version) dans `dossier`."""
    jeton = jeton if jeton is not None else jeton_github()
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    cible = dossier / asset["name"]
    url = asset.get("url") if jeton else asset.get("browser_download_url")
    with _requete(url, jeton, "application/octet-stream") as r, cible.open("wb") as f:
        total, lu = int(asset.get("size") or 0), 0
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
            lu += len(b)
            if avancement:
                avancement(lu, total)
    return cible


def lancer_installateur(chemin: Path) -> None:
    """Ouvre l'installateur avec le système (Windows : l'installateur ; macOS : l'image disque ; Linux : AppImage
    rendue exécutable, dossier ouvert)."""
    import os
    chemin = Path(chemin)
    if sys.platform == "win32":
        os.startfile(str(chemin))                         # noqa: S606 (fichier choisi par l'utilisateur)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(chemin)])
    else:
        if chemin.suffix.lower() == ".appimage":
            chemin.chmod(chemin.stat().st_mode | 0o111)
        subprocess.Popen(["xdg-open", str(chemin.parent)])
