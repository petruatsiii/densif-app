"""Viscoélasticité de la paroi identifiée sur des mesures DMA PUBLIÉES (Placet, Passard & Perré 2007 et 2008), jamais sur
nos essais : bois saturé d'eau, direction radiale, 1 Hz. Inconnues communes : β (largeur du spectre) et r (rapport
caoutchouc/vitreux de la paroi) ; par essence : f (donc Tg) et une échelle (densité)."""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import numpy as np  # noqa: E402
from scipy.optimize import least_squares  # noqa: E402
from densif6.configuration import charger_tout  # noqa: E402
from densif6.physique import parametres as prm  # noqa: E402
from densif6.resolution.simulation import config_avec  # noqa: E402
from dma_peuplier import E_paroi  # noqa: E402

# (T °C, E' MPa, pic tan δ °C, valeur du pic) ; tableaux 1-2 (2007, p. 33-34 ; 2008, p. 25), figure 2 (2008, p. 16, lue)
D = {"chêne": ([10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 135], [1240, 1190, 1110, 1000, 860, 660, 460, 340, 250, 190, 145, 88], 78, 0.14),
     "hêtre": ([5, 20, 64, 78, 90, 93], [790, 674, 530, 364, 235, 246], 83, None),
     "peuplier opposé": ([5, 20, 90], [705, 680, 240], 81, None),
     "peuplier tension": ([5, 20, 90], [530, 495, 145], 79, None)}


def predire(beta, r, f, T, c, M=0.30, freq=1.0):
    p = prm.construire(config_avec(c, {"transition_vitreuse.facteur_eau_en_place": f, "paroi.rapport_caoutchouc_paroi": r}))
    return np.array([E_paroi(t, M, freq, p, beta) for t in T])


def residus(x, c, libre_beta=True):
    beta, r = (x[0], np.exp(x[1])) if libre_beta else (1.0, np.exp(x[1]))
    R = []
    for k, (T, E, pic, td) in enumerate(D.values()):
        Em = predire(beta, r, x[2 + k], T, c)
        d = np.log(np.abs(Em.real)) - np.log(E)
        R += list(d - d.mean())
        g = np.arange(pic - 25, pic + 26, 1.0)
        z = predire(beta, r, x[2 + k], g, c)
        t = z.imag / z.real
        R.append((np.sum(g * t ** 12) / np.sum(t ** 12) - pic) / 30)
        if td:
            R.append((t.max() - td) / 0.14 * 0.5)
    return np.array(R)


if __name__ == "__main__":
    c = charger_tout()
    for lib in (False, True):
        best = None
        for b0 in ((0.2, 0.4) if lib else (0.9,)):
            for r0 in (0.03, 0.12):
                o = least_squares(residus, [b0, np.log(r0), .75, .75, .75, .75], args=(c, lib), bounds=([.08, np.log(1e-3)] + [.5] * 4, [1.0, np.log(.6)] + [1.3] * 4), diff_step=3e-3)
                if best is None or o.cost < best.cost:
                    best = o
        x = best.x
        J = best.jac
        s = np.sqrt(np.maximum(np.diag(np.linalg.pinv(J.T @ J)) * 2 * best.cost / (len(best.fun) - len(x)), 0))
        print(f"β {'libre' if lib else '= 1'} : β = {x[0]:.2f} ± {s[0]:.2f}, r = {np.exp(x[1]):.3f} (±{100*s[1]:.0f} %), f = " + ", ".join(f"{k} {v:.2f}" for k, v in zip(D, x[2:])) + f" ; RMS ln {np.sqrt(np.mean(best.fun**2)):.3f}")
        for k, (n, (T, E, pic, td)) in enumerate(D.items()):
            z = predire(x[0] if lib else 1.0, np.exp(x[1]), x[2 + k], T, c)
            sc = np.exp(np.mean(np.log(E) - np.log(z.real)))
            print("   ", n, " ".join(f"{t}:{e}/{v:.0f}" for t, e, v in zip(T, E, sc * z.real)))
