"""Recalcule les prédictions du v5 (E14c) pièce par pièce, en validation croisée, avec les constantes de chaque pli
enregistrées dans references_app/validation_E14 (aucune recalibration des 11 constantes de charge ; les constantes
d'ouverture, en forme fermée, sont recalculées sur les pièces de calibration du pli exactement comme `valider`).

Usage : python reference_v5.py DOSSIER_V5 SORTIE.json
"""
import json
import sys
from pathlib import Path

import numpy as np

v5 = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(v5))
from densif5.configuration import charger_tout  # noqa: E402
from densif5.analyse import exploration  # noqa: E402
from densif5.calibration import courbes, decoupage, maintien, ouverture  # noqa: E402

config = charger_tout()
ref = json.loads((v5 / "references_app/validation_E14/validation_croisee_courbes_E14.json").read_text(encoding="utf-8"))
R = exploration.explorer(config, lambda *a: None)
plis = [p for p in decoupage.plis_replicats(R["lignes"], config["projet"]) if p[0].startswith("réplicat")]
sortie = {"source": "v5 5.0-E14c, constantes des plis de validation_croisee_courbes_E14.json", "pieces": {}}


def ech(x, n=120):
    x = np.asarray(x, float)
    if len(x) <= n:
        return x.tolist()
    return x[np.linspace(0, len(x) - 1, n).astype(int)].tolist()


for (nom, cal_l, test_l), pli in zip(plis, ref["plis"]):
    assert pli["pli"] == nom, (pli["pli"], nom)
    params = pli["params"]
    print(nom, len(cal_l), len(test_l), flush=True)
    ev = courbes.evaluer(test_l, config, params)
    cfg = courbes._cfg_params(config, params)
    mt = maintien.evaluer(test_l, cfg)
    k_o = ouverture.calibrer_complete(cal_l)
    for nm, ch in ouverture.CHEMINS_E9.items():
        from densif5.configuration import entree
        entree(cfg["materiau"], ch)["valeur"] = k_o[nm]
    o_c = ouverture.calibrer(cal_l, cfg)
    if ouverture.reglage_humidite(cfg)["forme"] == "M_plus_Mc":
        entree(cfg["materiau"], ouverture.CHEMIN_MC)["valeur"] = o_c["M_c_pct"]
    ov = ouverture.evaluer(test_l, cfg, o_c["lambda"])
    mt_par = {o["code"]: o for o in mt["lignes"]}
    ov_par = {o["code"]: o for o in ov["lignes"]}
    for o in ev["lignes"]:
        r = o["resultat"]
        d = {"pli": nom, "rms_log": o["rms_log"], "biais_log": o["biais_log"], "forme": o["forme"],
             "eps": ech(r.eps_bois), "sigma": ech(r.sigma_MPa)}
        if o["code"] in mt_par:
            m = mt_par[o["code"]]
            d.update(maintien_rms=m["rms"], t_maintien=m["t"].tolist(), r_prevu=m["r_prevu"].tolist())
        if o["code"] in ov_par:
            q = ov_par[o["code"]]
            d.update({k: q[k] for k in ("e_apres_prevu_mm", "ecart_mm", "instantane_prevu_mm", "differe_prevu_mm",
                                         "suivi_rms_mm", "remontee_rms_log") if k in q})
        sortie["pieces"][o["code"]] = d
    print(f"  courbes {ev['rms_log_moyen']:.4f} maintiens {mt['rms_moyen']:.4f} e_apres {ov.get('rms_mm', float('nan')):.3f}",
          flush=True)
Path(sys.argv[2]).write_text(json.dumps(sortie, indent=1, default=float), encoding="utf-8")
print("écrit", sys.argv[2])
