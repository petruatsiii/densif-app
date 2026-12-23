"""Essai rapide d'une variante : calibration sur toute la phase A puis erreurs EN ÉCHANTILLON (tri avant la validation
croisée, qui seule décide). Usage : python outils/essai_variante.py NOM '{"modele":{},"valeurs":{},"protocole":{},"calibrer":{}}'"""
import json, sys, time
from pathlib import Path
RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))
from densif6.analyse import evaluation as ev  # noqa: E402
from densif6.calibration import identification as idf  # noqa: E402
from densif6.configuration import charger_tout, entree  # noqa: E402
from densif6.donnees.chargement import charger_essais  # noqa: E402
from densif6.resolution.simulation import config_avec  # noqa: E402


def configurer(o):
    c = charger_tout()
    c["modele"].update(o.get("modele", {}))
    c["projet"]["protocole"].update(o.get("protocole", {}))
    c["projet"]["entrees"].update(o.get("entrees", {}))
    c = config_avec(c, o.get("valeurs", {}))
    for et in c["projet"]["calibration"]["etapes"]:
        et["parametres"] = [q for q in et["parametres"] if q not in o.get("figer", [])] + o.get("calibrer", {}).get(et["nom"], [])
        for q in o.get("calibrer", {}).get(et["nom"], []):
            entree(c["materiau"], q)["etiquette"] = "CAL"
            entree(c["materiau"], q).pop("fige", None)
    cal = c["projet"]["calibration"]
    if o.get("ensemble"):
        cal["etapes"] = [{"nom": "ensemble", "parametres": [q for et in cal["etapes"] for q in et["parametres"]]}]
        cal["tours"] = 1
        cal["echelles"] = o.get("echelles", cal.get("echelles"))
    if o.get("etapes"):
        cal["etapes"] = [et for et in cal["etapes"] if et["nom"] in o["etapes"]]
    cal["tours"] = o.get("tours", cal["tours"])
    return c


def ligne(L):
    s = ev.synthese(L)
    f = s["forme"]
    return (f"courbe {s['courbe_rms_log']:.4f} ({s['courbe_biais_log']:+.3f}) maint {s['maintien_rms']:.4f} e {s['e_apres_rms_mm']:.3f} ({s['e_apres_biais_mm']:+.2f}) "
            f"inst {s['instantane_rms_mm']:.2f} suivi {s['suivi_rms_mm']:.2f} dif {s['differe_rms_mm']:.2f} eau {s['eau_biais_pts']:+.2f}/{s['eau_rms_pts']:.2f} | "
            + " ".join(f"{k} {f[k]['rms']:.3f}" for k in ("E_el", "sigma_coude", "sigma_pl", "pente_rel", "eps_D", "remontee")))


if __name__ == "__main__":
    nom, o = sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    c = configurer(o)
    E = [e for e in charger_essais(c, lambda *a: None) if e.utilisable]
    A = [e for e in E if e.phase == "A" and e.v_mm_min == 20.0]
    t = time.time()
    if not o.get("sans_calibration"):
        R = idf.calibrer(A, c, lambda *a: None)
        c = config_avec(c, R["params"])
        but = [h["en_butee"] for h in R["etapes"][-3:]]
        P = " ".join(f"{k.split('.')[-1][:14]}={v:.4g}" for k, v in R["params"].items())
    else:
        P, but = "", ""
    L = ev.evaluer(A, c)
    LO = ev.evaluer([e for e in E if e.phase != "A" and e.v_mm_min == 20.0], c)
    LV = ev.evaluer([e for e in E if e.v_mm_min != 20.0], c)
    so, sv = ev.synthese(LO), ev.synthese(LV)
    print(f"== {nom} ({time.time() - t:.0f} s)\n   {ligne(L)}\n   autres planches {so['courbe_rms_log']:.3f} e {so['e_apres_rms_mm']:.2f} | vitesses {sv['courbe_rms_log']:.3f} e {sv['e_apres_rms_mm']:.2f}\n   {P} butee {but}", flush=True)
    d = RACINE / "resultats" / "essais_v65"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{nom}.json").write_text(json.dumps({"options": o, "params": R["params"] if not o.get("sans_calibration") else {}}, indent=1, default=float))
