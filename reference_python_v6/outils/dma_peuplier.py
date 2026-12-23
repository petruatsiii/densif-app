"""Facteur f de plastification par l'eau DÉDUIT de la Tg mesurée du peuplier saturé (Placet, Passard & Perré 2007,
tab. 1, p. 33 : pic de tan δ à 0.1 Hz en radial, 78 °C (bois opposé) et 74 °C (bois de tension)), sans nos essais.
Le module dynamique de la paroi du modèle est calculé à 0.1 Hz (élément de Debye de chaque constituant, τ(T*) par WLF),
on cherche f tel que le pic de tan δ du bois saturé tombe à la température mesurée."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np  # noqa: E402
from densif6.configuration import charger_tout  # noqa: E402
from densif6.physique import parametres as prm  # noqa: E402
from densif6.physique.mobilite import tau_mobilite_s  # noqa: E402
from densif6.physique.parametres import I  # noqa: E402
from densif6.physique.transition_vitreuse import tg_hemicelluloses_C, tg_lignine_C  # noqa: E402
from densif6.resolution.simulation import config_avec  # noqa: E402


def E_paroi(T, M, f, p, beta=1.0):
    w = 2 * np.pi * f
    Em = 0
    for tg, Eg, x in ((tg_lignine_C, p[I["EL_g"]], p[I["xL"]]), (tg_hemicelluloses_C, p[I["EH_g"]], p[I["xH"]])):
        Ts = T - tg(M, p)
        u = (1j * w * tau_mobilite_s(T, Ts, p)) ** beta
        g = np.exp(-p[I["s_g"]] * (min(Ts, 0) - p[I["Tref_star"]]))
        r = p[I["Em_r_ratio"]]
        Em += x * Eg * (r + (g - r) * u / (1 + u))
    eta = (p[I["E_c"]] / Em - 1) / (p[I["E_c"]] / Em + p[I["xi"]])
    return Em * (1 + p[I["xi"]] * eta * p[I["Vc"]]) / (1 - eta * p[I["Vc"]])


def pic(c, f_eau, M, freq, beta=1.0):
    p = prm.construire(config_avec(c, {"transition_vitreuse.facteur_eau_en_place": f_eau}))
    T = np.arange(20, 140, 0.25)
    E = np.array([E_paroi(t, M, freq, p, beta) for t in T])
    td = E.imag / E.real
    return T[np.argmax(td)], tg_lignine_C(M, p), np.interp([5, 90], T, E.real) if T[0] <= 5 else E.real[np.argmin(abs(T - 90))]


if __name__ == "__main__":
    c = charger_tout()
    for beta in (1.0, 0.4):
        for M in (0.28, 0.30, 0.33):
            fs = np.arange(0.5, 1.21, 0.01)
            P = np.array([pic(c, f, M, 0.1, beta)[0] for f in fs])
            print(f"β = {beta} M = {M:.2f} : f pour 78 °C {np.interp(-78, -P, fs):.2f}, 76 °C {np.interp(-76, -P, fs):.2f}, 74 °C {np.interp(-74, -P, fs):.2f} "
                  f"| f = 1 → pic {pic(c, 1.0, M, .1, beta)[0]:.0f} °C ; f = 0.70 → {pic(c, .70, M, .1, beta)[0]:.0f} °C")
