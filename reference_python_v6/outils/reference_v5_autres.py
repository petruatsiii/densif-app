"""Complète la référence v5 avec les pièces hors phase A (autres planches, autres vitesses).

Ces pièces sont prévues par le v5 calibré sur TOUTE la phase A (constantes de config/materiau_peuplier.json du v5,
calibration E14 sur 54 pièces), exactement comme le pli « autres phases » du `valider` du v5 ; les constantes
d'ouverture sont recalculées sur la phase A comme dans `valider`. Rien n'est recalibré.
Usage : python reference_v5_autres.py DOSSIER_V5 REFERENCE.json   (le fichier est complété en place)
"""
import json
import sys
from pathlib import Path

import numpy as np

v5 = Path(sys.argv[1]).resolve()
sortie = Path(sys.argv[2]).resolve()
sys.path.insert(0, str(v5))
import os  # noqa: E402

os.chdir(v5)
from densif5.configuration import charger_tout, entree  # noqa: E402
from densif5.analyse import exploration  # noqa: E402
from densif5.calibration import courbes, maintien, ouverture  # noqa: E402

config = charger_tout()
R = exploration.explorer(config, lambda *a: None)
L = [l for l in R["lignes"] if l["essai"].courbe is not None]
A = [l for l in L if l["essai"].phase == "A" and l["v_mm_min"] == 20.0]
test = [l for l in L if not (l["essai"].phase == "A" and l["v_mm_min"] == 20.0)]
print(f"calibration (constantes du v5) : {len(A)} pièces de la phase A ; prévues : {len(test)}", flush=True)
ref = json.loads(sortie.read_text(encoding="utf-8"))


def ech(x, n=120):
    x = np.asarray(x, float)
    if len(x) <= n:
        return x.tolist()
    return x[np.linspace(0, len(x) - 1, n).astype(int)].tolist()


ev = courbes.evaluer(test, config, {})
cfg = courbes._cfg_params(config, {})
mt = maintien.evaluer(test, cfg)
k_o = ouverture.calibrer_complete(A)
for nm, ch in ouverture.CHEMINS_E9.items():
    entree(cfg["materiau"], ch)["valeur"] = k_o[nm]
o_c = ouverture.calibrer(A, cfg)
if ouverture.reglage_humidite(cfg)["forme"] == "M_plus_Mc":
    entree(cfg["materiau"], ouverture.CHEMIN_MC)["valeur"] = o_c["M_c_pct"]
ov = ouverture.evaluer(test, cfg, o_c["lambda"])
mt_par = {o["code"]: o for o in mt["lignes"]}
ov_par = {o["code"]: o for o in ov["lignes"]}
for o in ev["lignes"]:
    r = o["resultat"]
    e = [l["essai"] for l in test if l["essai"].code == o["code"]][0]
    d = {"pli": "autres vitesses" if e.v_mm_min != 20.0 else "autres phases", "rms_log": o["rms_log"],
         "biais_log": o["biais_log"], "forme": o["forme"], "eps": ech(r.eps_bois), "sigma": ech(r.sigma_MPa)}
    if o["code"] in mt_par:
        m = mt_par[o["code"]]
        d.update(maintien_rms=m["rms"], t_maintien=m["t"].tolist(), r_prevu=m["r_prevu"].tolist())
    if o["code"] in ov_par:
        q = ov_par[o["code"]]
        d.update({k: q[k] for k in ("e_apres_prevu_mm", "ecart_mm", "instantane_prevu_mm", "differe_prevu_mm",
                                     "suivi_rms_mm", "remontee_rms_log") if k in q})
    ref["pieces"][o["code"]] = d
    print(f"  {o['code']:8s} {o['conditions'][:55]:55s} RMS {o['rms_log']:.3f} biais {o['biais_log']:+.3f}", flush=True)
ref["source_autres"] = "v5 5.0-E14, constantes calibrées sur toute la phase A (outils/reference_v5_autres.py)"
sortie.write_text(json.dumps(ref, indent=1, default=float), encoding="utf-8")
print(f"courbes {ev['rms_log_moyen']:.4f} ; écrit {sortie}")
