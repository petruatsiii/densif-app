"""Validation externe : le modèle, avec les constantes calibrées sur NOS essais, prédit des mesures PUBLIÉES sur d'autres
peupliers, d'autres machines et d'autres conditions. Rien n'est ajusté ici.

  Huang, Chui, Gong & Chana 2020 (J. Bioresour. Bioprod. 5(4), 266–275, doi 10.1016/j.jobab.2020.10.005) : peuplier
      baumier, compression radiale, 390–400 kg/m³, 1.5 mm/min, n = 5 par condition. Seuil à 12 % d'eau (20 à 125 °C) et
      à 20 °C (2 à 17 % d'eau), valeurs données dans le texte.
  Kamke & Kutnar 2010 (Wood Fiber Sci. 42(3), 377–387) : peuplier hybride, compression radiale, 377–387 kg/m³ anhydre,
      1.3 MPa/min sous vapeur saturée à 150, 160 et 170 °C, n = 10 (tab. 1, p. 380).
  Tabarsa & Chui 2001 (Wood Fiber Sci. 33(2), 223–232, tab. 2, p. 225) : tremble, radial, 12 %, 2.6 MPa (COV 14 %) ;
      densité non donnée.
  Placet, Passard & Perré 2007 (Holzforschung 61, 548–557, tab. 1–2) : peuplier saturé, radial, module dynamique.

Éprouvette isotherme et étanche. Hypothèses propres à ce calcul : épaisseur de l'éprouvette de Huang 4 mm (« un cerne
et un bois final », non chiffrée) ; son humidité pendant la chauffe n'est pas décrite, donc deux cas l'encadrent :
eau conservée (12 %) ou équilibre avec l'air du laboratoire chauffé (20 °C, 50 % HR au départ) ; humidité de 16 % sous
vapeur saturée (l'article ne donne que l'humidité APRÈS l'essai : 4.8, 13 et 11 %)."""
from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np

from ..physique import eau
from ..physique import parametres as prm
from ..physique.mobilite import tau_mobilite_s
from ..physique.parametres import I
from ..physique.transition_vitreuse import tg_hemicelluloses_C, tg_lignine_C
from ..resolution.simulation import config_avec, simuler

HUANG_T = {20: 5.281, 55: 4.801, 90: 4.181, 125: 3.717}      # MPa, à 12 % d'eau
HUANG_M = {2: 5.929, 7: 5.568, 12: 5.281, 17: 4.459}          # MPa, à 20 °C
KAMKE = {150: (377, 1.10, 0.255, 2.3, 0.506, 0.56), 160: (387, 0.57, 0.096, 1.6, 0.163, 0.57),
         170: (387, 0.66, 0.004, 1.3, 0.224, 0.56)}            # ρ0, σ_y (ET), σ_D (ET), ε_D
TREMBLE = (2.6, 0.36)
PLACET = {"bois opposé": (705, 240, 78), "bois de tension": (530, 145, 74)}   # E' 5 °C, 90 °C (1 Hz), pic tan δ (0.1 Hz)


def eprouvette(cfg, T, M, rho, v_rel_min, taux=0.6):
    """(ε, σ) d'une éprouvette isotherme et étanche, à la vitesse de déformation v_rel_min (1/min)."""
    c = json.loads(json.dumps(cfg))
    c["modele"].update(profil_humidite_initial=False, retrait=False)
    c["projet"]["machine"]["raideur_kN_mm"] = None
    e = SimpleNamespace(e0_mm=4.0, L0_mm=1e6, W0_mm=1e6, aire0_mm2=1e4, rho0=rho, M0_pct=100 * M, T_initiale_C=T,
                        T_plateaux_C=T, v_mm_min=4.0 * v_rel_min, t_maintien_min=0.0, taux_compression=taux)
    seg = [{"type": "charge", "taux": taux, "vitesse_mm_min": 4.0 * v_rel_min}, {"type": "maintien", "duree_s": 1.0},
           {"type": "remontee", "vitesse_mm_min": 20.0, "force_N": 200.0},
           {"type": "force", "force_N": 200.0, "duree_s": 1.0}, {"type": "sortie", "duree_s": 1.0}]
    r = simuler(e, c, seg, n=2)
    m = r.masque("charge")
    return r.course_mm[m] / 4.0, r.sigma_MPa[m]


def seuil(eps, sig):
    """Intersection de la droite élastique et de la droite du plateau (0.10–0.25)."""
    k = sig < 0.5 * np.interp(0.10, eps, sig)
    E = np.polyfit(eps[k], sig[k], 1)[0] if k.sum() > 3 else sig[1] / eps[1]
    q = (eps > 0.10) & (eps < 0.25)
    b, a = np.polyfit(eps[q], sig[q], 1)
    return a / (1 - b / E)


def humidite_equilibre_air_chaud(T, T_labo=20.0, hr=0.5):
    """Humidité du bois en équilibre avec l'air du laboratoire chauffé à T sans ajout d'eau (kg/kg)."""
    h = hr * eau.p_sat_Pa(T_labo) / eau.p_sat_Pa(T) * (T + 273.15) / (T_labo + 273.15)
    return float(eau.M_isotherme(min(h, 0.99), min(T, 100.0)))


def module_dynamique(T, M, f, p):
    """Module complexe de la paroi à la fréquence f (Hz), saturée ou non, d'après les stations 3 et 4 du modèle."""
    w = 2 * np.pi * f
    Em = 0
    for tg, Eg, x in ((tg_lignine_C, p[I["EL_g"]], p[I["xL"]]), (tg_hemicelluloses_C, p[I["EH_g"]], p[I["xH"]])):
        Ts = T - tg(M, p)
        u = 1j * w * tau_mobilite_s(T, Ts, p)
        g = np.exp(-p[I["s_g"]] * (min(Ts, 0) - p[I["Tref_star"]]))
        r = p[I["Em_r_ratio"]]
        Em += x * Eg * (r + (g - r) * u / (1 + u))
    eta = (p[I["E_c"]] / Em - 1) / (p[I["E_c"]] / Em + p[I["xi"]])
    return Em * (1 + p[I["xi"]] * eta * p[I["Vc"]]) / (1 - eta * p[I["Vc"]])


def comparer(cfg, v_huang=1.5 / 4.0) -> dict:
    s = lambda T, M, rho, v, t=0.35: float(seuil(*eprouvette(cfg, T, M, rho, v, t)))
    o = {"huang_T": {T: (m, s(T, .12, 395., v_huang), s(T, humidite_equilibre_air_chaud(T), 395., v_huang),
                         100 * humidite_equilibre_air_chaud(T)) for T, m in HUANG_T.items()},
         "huang_M": {M: (m, s(20, M / 100, 395., v_huang)) for M, m in HUANG_M.items()}, "kamke": {}}
    for T, (rho, sy, ey, sD, eD, epsD) in KAMKE.items():
        ep, sg = eprouvette(cfg, T, .16, rho, 0.3, 0.6)
        o["kamke"][T] = (sy, float(seuil(ep, sg)), sD, float(np.interp(epsD, ep, sg)))
    p = prm.construire(cfg)
    g = np.arange(30, 130, 0.5)
    z = np.array([module_dynamique(t, .30, 0.1, p) for t in g])
    o["dma"] = {"pic_C": float(g[np.argmax(z.imag / z.real)]),
                "rapport_5_90": float(module_dynamique(5., .30, 1.0, p).real / module_dynamique(90., .30, 1.0, p).real)}
    r = [np.log10(b / a) for a, b in o["huang_M"].values()]
    o["rms_log"] = {"huang_20C": float(np.sqrt(np.mean(np.square(r)))),
                    "kamke": float(np.sqrt(np.mean([np.log10(v[1] / v[0]) ** 2 for v in o["kamke"].values()])))}
    return o


def rapport(o) -> str:
    T = ["## Huang et al. 2020 : peuplier baumier, radial, seuil (MPa)", "",
         "| 20 °C, eau (%) | mesuré | prédit |", "|---|---|---|"]
    T += [f"| {M} | {a:.2f} | {b:.2f} |" for M, (a, b) in o["huang_M"].items()]
    T += ["", "| 12 % d'eau, température (°C) | mesuré | prédit, eau conservée | prédit, séché à l'air chaud (humidité) |", "|---|---|---|---|"]
    T += [f"| {t} | {a:.2f} | {b:.2f} | {c:.2f} ({m:.1f} %) |" for t, (a, b, c, m) in o["huang_T"].items()]
    T += ["", "## Kamke & Kutnar 2010 : peuplier hybride, radial, vapeur saturée (MPa)", "",
          "| °C | seuil mesuré | seuil prédit | densification mesurée | prédite |", "|---|---|---|---|---|"]
    T += [f"| {t} | {a:.2f} | {b:.2f} | {c:.1f} | {d:.1f} |" for t, (a, b, c, d) in o["kamke"].items()]
    T += ["", f"## Tabarsa & Chui 2001 : tremble, radial, 12 %, 20 °C : {TREMBLE[0]} ± {TREMBLE[1]:.2f} MPa mesurés (densité non donnée) ; "
          f"prédit à 395 kg/m³ : {o['huang_M'][12][1]:.2f} MPa", "",
          "## Placet et al. 2007 : peuplier saturé, radial", "",
          f"- pic de tan δ à 0.1 Hz : mesuré 74 et 78 °C, modèle {o['dma']['pic_C']:.0f} °C",
          f"- module à 5 °C / module à 90 °C (1 Hz) : mesuré 2.9 et 3.7, modèle {o['dma']['rapport_5_90']:.1f}"]
    return "\n".join(T)
