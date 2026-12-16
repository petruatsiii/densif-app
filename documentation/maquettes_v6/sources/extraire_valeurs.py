"""Valeurs réelles des maquettes : simule D8a.2 avec le moteur Python 6.3.4 (lecture seule des données).
Sortie : d8a2.json ; valeurs_D8a2.js (V, TG, MX) en a été tiré pour les pages HTML. Outil de maquette, pas de l'application."""
import sys, json, numpy as np
from pathlib import Path
R = Path(__file__).resolve().parents[3] / "reference_python_v6"; sys.path.insert(0, str(R))
import os; os.chdir(R)
from densif6.configuration import charger_tout
from densif6.donnees.chargement import charger_essais
from densif6.resolution import simulation as sim
from densif6.analyse import intervalles as iv
cfg = charger_tout()
E = charger_essais(cfg, lambda *a: None)
e = next(x for x in E if x.code == "D8a.2")
r = sim.simuler(e, cfg)
eps, s = r.charge
o = r.ouverture(e.aire0_mm2)
I = iv.lire(R / "config" / "intervalles.json")
lo, hi = iv.plage_epaisseur(I, o["e_apres_mm"], float(e.M0_pct)) if I else (None, None)
# mesure
meas = {}
for att in ("epsilon_mesure", "eps", "courbe"):
    pass
# print([a for a in dir(e) if not a.startswith("_")])
im = r.masque("charge"); ic = np.where(im)[0]
k_mid = ic[len(ic)//2]; k_end = ic[-1]
out = {"etiquette": e.etiquette(), "code": e.code, "e0": e.e0_mm, "M0": float(e.M0_pct), "Tp": float(e.T_plateaux_C),
  "T0": float(e.T_initiale_C), "rho0": float(e.rho0),
  "eps": eps[::5].tolist(), "sigma": s[::5].tolist(), "e_apres": o["e_apres_mm"], "plage": [lo, hi], "ouv": o,
  "z": r.z0_mm.tolist(), "t_mid": float(r.t[k_mid]), "t_end": float(r.t[k_end]), "t0c": float(r.t[ic[0]]),
  "T_mid": r.T[k_mid].tolist(), "M_mid": r.M[k_mid].tolist(), "T_end": r.T[k_end].tolist(), "M_end": r.M[k_end].tolist(),
  "T_start": r.T[ic[0]].tolist()}
mm, rr = r.maintien; out["maintien_t"] = mm[::max(1,len(mm)//200)].tolist(); out["maintien_r"] = rr[::max(1,len(rr)//200)].tolist()
c=e.courbe; out["courbe_type"]=str(type(c)); out["courbe_attr"]=[a for a in dir(c) if not a.startswith("_")]
json.dump(out, default=lambda x: x.tolist() if hasattr(x,"tolist") else str(x), fp=open(str(Path(__file__).parent / "d8a2.json"), "w"))
print(out["etiquette"], out["e0"], out["M0"], out["Tp"], out["e_apres"], out["plage"], out["t_mid"], out["t_end"], len(out["eps"]))
# --- compléments : mesure, Tg, T*
from densif6.physique import parametres as pa
from densif6.physique.transition_vitreuse import tg_lignine_C, tg_hemicelluloses_C
c = e.courbe; i1 = c.i_fin_charge
em = (c.d_bois[:i1+1] / e.e0_mm); sm = c.F[:i1+1] / e.aire0_mm2
step = max(1, len(em)//150)
out["eps_mes"] = em[::step].tolist(); out["sig_mes"] = sm[::step].tolist(); out["e_apres_mes"] = e.e_apres_mm
p, el, h0 = sim.preparer(e, cfg)
for key in ("mid", "end", "start"):
    Mk = np.array(out["M_"+key] if key != "start" else r.M[ic[0]])
    Tk = np.array(out["T_"+key])
    out["TgL_"+key] = [float(tg_lignine_C(m, p)) for m in Mk]
    out["TgH_"+key] = [float(tg_hemicelluloses_C(m, p)) for m in Mk]
    out["TsL_"+key] = (Tk - np.array(out["TgL_"+key])).tolist()
json.dump(out, default=lambda x: x.tolist() if hasattr(x,"tolist") else str(x), fp=open(str(Path(__file__).parent / "d8a2.json"), "w"))
print("Ts mid", [round(x) for x in out["TsL_mid"]][::4], "TgL", [round(x) for x in out["TgL_mid"]][::4], "e_apres_mes", e.e_apres_mm, "smax mes", max(out["sig_mes"]))
# --- maintien mesuré (σ pendant le maintien) et maxima exacts
i2 = c.i_ouverture
tm = c.t[i1:i2+1] - c.t[i1]; smh = c.F[i1:i2+1] / e.aire0_mm2
st2 = max(1, len(tm)//200)
extra = {"maintien_t_mes": tm[::st2].tolist(), "maintien_s_mes": smh[::st2].tolist(),
         "sig_max_mes": float(c.F[i1] / e.aire0_mm2), "sig_max_prev": float(rr[0]), "eps_fin_mes": float(c.d_bois[i1] / e.e0_mm),
         "eps_fin_prev": float(eps[-1])}
open(Path(__file__).parent / "valeurs_D8a2.js", "a").write("const MX = " + json.dumps(extra) + ";\n")
print({k: v for k, v in extra.items() if not isinstance(v, list)})
