"""Exporte les essais (Excel + courbes de presse) vers contenu6/donnees/, lus par l'application C++.

La lecture est celle du modèle Python de référence lui-même (densif6.donnees.chargement.charger_essais) : corrections
du protocole (config/projet.json), masses anhydres de l'étuve, humidité par échantillon, pesées datées, correction de
la raideur machine. Rien n'est relu ni recalculé à part : le C++ reçoit exactement les objets Essai du Python.

Sorties (rien n'est écrit ailleurs ; l'Excel et les courbes ne sont qu'ouverts en lecture) :
  contenu6/donnees/essais.json   conditions, mesures, exclusions, pesées datées, indices des courbes, grandeurs
                                 mesurées dérivées (courbe de charge compensée, relaxation, ouverture), empreintes
  contenu6/donnees/courbes.bin   tous les tableaux numériques, en float64 petit-boutiste (aller-retour exact) ;
                                 essais.json donne pour chacun [décalage en nombres, longueur]
  contenu6/config/*.json         copie conforme de reference_python_v6/config/

    python outils/exporter_donnees.py            exporte
    python outils/exporter_donnees.py --verifier vérifie seulement que l'export est à jour (code de sortie 1 sinon)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import struct
import sys
from pathlib import Path

import numpy as np

RACINE = Path(__file__).resolve().parent.parent
REF = RACINE / "reference_python_v6"
SORTIE = RACINE / "contenu6"
FICHIERS_CONFIG = ("projet.json", "materiau_v6.json", "modele.json", "intervalles.json", "exemple_simulation.json")


def _ref():
    if str(REF) not in sys.path:
        sys.path.insert(0, str(REF))
    from densif6.configuration import charger_tout, chemin_projet  # noqa: E402
    from densif6.donnees.chargement import charger_essais  # noqa: E402
    from densif6.analyse import evaluation as ev  # noqa: E402
    from densif6.mesure import indicateurs as ind  # noqa: E402
    return charger_tout, chemin_projet, charger_essais, ev, ind


def sha256(chemin: Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def empreintes_sources(config, chemin_projet) -> dict:
    proj = config["projet"]
    xl = chemin_projet(proj, "excel")
    out = {xl.name: sha256(xl)}
    for f in sorted(chemin_projet(proj, "courbes").glob("*")):
        if f.is_file():
            out["courbes_txt/" + f.name] = sha256(f)
    etuve = xl.parent / proj["entrees"].get("masses_anhydres_etuve", "masses_anhydres_etuve.csv")
    if etuve.exists():
        out[etuve.name] = sha256(etuve)
    return out


def _num(x):
    """Nombre JSON (None pour l'absence ou NaN)."""
    if x is None:
        return None
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    v = float(x)
    return None if not math.isfinite(v) else v


class Tampon:
    def __init__(self):
        self.morceaux: list[np.ndarray] = []
        self.n = 0

    def ajouter(self, a) -> list[int]:
        a = np.ascontiguousarray(np.asarray(a, dtype="<f8")).ravel()
        r = [self.n, int(a.size)]
        self.morceaux.append(a)
        self.n += a.size
        return r

    def octets(self) -> bytes:
        return b"".join(m.tobytes() for m in self.morceaux) if self.morceaux else b""


def _version_reference() -> str:
    for ligne in (REF / "densif6" / "__init__.py").read_text(encoding="utf-8").splitlines():
        if ligne.startswith("VERSION"):
            return ligne.split('"')[1]
    return ""


def construire():
    charger_tout, chemin_projet, charger_essais, ev, ind = _ref()
    config = charger_tout()
    E = charger_essais(config, lambda *a: None)
    tampon = Tampon()
    proj = config["projet"]
    L = []
    for e in E:
        d = {"code": e.code, "echantillon": e.echantillon, "phase": e.phase, "replicat": _num(e.replicat), "H": e.H,
             "T_niv": e.T_niv, "v_niv": e.v_niv, "t_niv": e.t_niv,
             "T_plateaux_C": _num(e.T_plateaux_C), "T_initiale_C": _num(e.T_initiale_C), "v_mm_min": _num(e.v_mm_min),
             "t_maintien_min": _num(e.t_maintien_min), "e0_mm": _num(e.e0_mm), "L0_mm": _num(e.L0_mm),
             "W0_mm": _num(e.W0_mm), "m_avant_g": _num(e.m_avant_g), "m0_g": _num(e.m0_g), "M0_pct": _num(e.M0_pct),
             "rho0": _num(e.rho0), "T_excel_C": _num(e.T_excel_C), "M0_source": e.M0_source,
             "M0_incertitude_pct": _num(e.M0_incertitude_pct), "F_max_excel_kN": _num(e.F_max_excel_kN),
             "e_apres_mm": _num(e.e_apres_mm), "W_apres_mm": _num(e.W_apres_mm), "L_apres_mm": _num(e.L_apres_mm),
             "m_apres_g": _num(e.m_apres_g), "exclu": list(e.exclu), "notes": list(e.notes),
             "taux_compression": _num(e.taux_compression), "m0_etuve": bool(e.m0_etuve),
             "historique_M": [[a, _num(b)] for a, b in e.historique_M] if e.historique_M else None,
             "utilisable": bool(e.utilisable),
             "etiquette": e.etiquette() if e.M0_pct is not None else e.code,
             "etiquette_courte": e.etiquette(avec_code=False, courte=True) if e.M0_pct is not None else e.code}
        c = e.courbe
        if c is not None:
            d["courbe"] = {"fichier": c.fichier, "t": tampon.ajouter(c.t), "d": tampon.ajouter(c.d),
                           "F": tampon.ajouter(c.F),
                           "d_bois": tampon.ajouter(c.d_bois) if c.d_bois is not None else None,
                           "i_fin_charge": int(c.i_fin_charge), "i_ouverture": int(c.i_ouverture),
                           "i_suivi": int(c.i_suivi), "suivi_valide": bool(c.suivi_valide),
                           "raideur_machine_kN_mm": _num(c.raideur_machine_kN_mm)}
            if e.utilisable:
                # grandeurs mesurées dérivées, avec les définitions figées du Python (mesure/indicateurs.py)
                em, sm = ind.courbe_charge(e, proj["mesure"])
                mes = {"charge_eps": tampon.ajouter(em), "charge_sigma": tampon.ajouter(sm),
                       "a_maintien": bool(ev.a_maintien(e))}
                i0, i1 = c.i_fin_charge, c.i_ouverture
                mes["maintien_t"] = tampon.ajouter(c.t[i0:i1 + 1] - c.t[i0])
                mes["maintien_r"] = tampon.ajouter(c.F[i0:i1 + 1] / c.F[i0])
                o = ev.mesures_ouverture(e)
                if o:
                    mes["ouverture"] = {"instantane_mm": _num(o["instantane_mm"]), "differe_mm": _num(o["differe_mm"]),
                                        "t": tampon.ajouter(o["t"]), "delta": tampon.ajouter(o["delta"]),
                                        "rem_d": tampon.ajouter(o["rem_d"]), "rem_F": tampon.ajouter(o["rem_F"])}
                d["mesure"] = mes
        L.append(d)
    doc = {"_aide": "Export de la lecture Python (densif6) ; tableaux dans courbes.bin (float64 LE) : [décalage, n].",
           "version_reference": _version_reference(),
           "sources": empreintes_sources(config, chemin_projet), "n_nombres": tampon.n, "essais": L}
    return doc, tampon.octets()


def ecrire(doc: dict, binaire: bytes, dossier: Path = SORTIE):
    (dossier / "donnees").mkdir(parents=True, exist_ok=True)
    (dossier / "config").mkdir(parents=True, exist_ok=True)
    (dossier / "donnees" / "courbes.bin").write_bytes(binaire)
    doc = dict(doc, courbes_sha256=hashlib.sha256(binaire).hexdigest())
    (dossier / "donnees" / "essais.json").write_text(json.dumps(doc, ensure_ascii=False, indent=0), encoding="utf-8")
    for f in FICHIERS_CONFIG:
        shutil.copyfile(REF / "config" / f, dossier / "config" / f)


def lire(dossier: Path = SORTIE):
    """Relecture de l'export (tests) : (doc, tableau float64 de tous les nombres)."""
    doc = json.loads((dossier / "donnees" / "essais.json").read_text(encoding="utf-8"))
    b = (dossier / "donnees" / "courbes.bin").read_bytes()
    return doc, np.frombuffer(b, dtype="<f8")


def tableau(nombres: np.ndarray, ref) -> np.ndarray | None:
    if ref is None:
        return None
    a, n = ref
    return nombres[a:a + n]


def a_jour(dossier: Path = SORTIE) -> tuple[bool, str]:
    doc, binaire = construire()
    try:
        ancien = json.loads((dossier / "donnees" / "essais.json").read_text(encoding="utf-8"))
        b = (dossier / "donnees" / "courbes.bin").read_bytes()
    except FileNotFoundError:
        return False, "export absent"
    if b != binaire:
        return False, "courbes.bin différent"
    ancien.pop("courbes_sha256", None)
    if json.loads(json.dumps(doc, ensure_ascii=False)) != ancien:
        return False, "essais.json différent"
    for f in FICHIERS_CONFIG:
        if (REF / "config" / f).read_bytes() != (dossier / "config" / f).read_bytes():
            return False, f"config/{f} différent"
    return True, "à jour"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--verifier", action="store_true")
    a = ap.parse_args(argv)
    if a.verifier:
        ok, msg = a_jour()
        print(f"export : {msg}")
        return 0 if ok else 1
    doc, binaire = construire()
    ecrire(doc, binaire)
    n = len(doc["essais"])
    u = sum(1 for e in doc["essais"] if e["utilisable"])
    print(f"{n} essais exportés ({u} utilisables), {doc['n_nombres']} nombres ({len(binaire) / 1e6:.1f} Mo) → {SORTIE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
