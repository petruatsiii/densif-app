"""Simulation d'une pièce depuis ses seules conditions initiales : protocole, appel du noyau, résultats lisibles."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field

import numpy as np

from ..physique import parametres as prm
from ..physique.eau import TABLE_AW
from .integrateur import (CHARGE, FORCE, MAINTIEN, POSE, REMONTEE, SORTIE, simuler_noyau)

NOMS_SEG = {POSE: "pose", CHARGE: "charge", MAINTIEN: "maintien", REMONTEE: "remontée", FORCE: "force",
            SORTIE: "sortie"}


def protocole_standard(e, projet: dict, taux: float | None = None) -> list[dict]:
    """Le protocole des essais (comme le v5) : pose 35 s, charge au taux visé (0.60 e0 de course de traverse),
    maintien (« 0 min » = 1 s), remontée à 20 mm/min jusqu'à 200 N, suivi à 200 N pendant 60 s, sortie 10 s."""
    pr = projet["protocole"]
    taux = taux if taux is not None else (getattr(e, "taux_compression", None) or 0.60)
    tm = max(e.t_maintien_min * 60.0, pr.get("maintien_minimal_s", 1.0))
    return [{"type": "pose", "duree_s": pr["mise_en_place_s"]},
            {"type": "charge", "taux": taux, "vitesse_mm_min": e.v_mm_min},
            {"type": "maintien", "duree_s": tm},
            {"type": "remontee", "vitesse_mm_min": pr.get("vitesse_ouverture_mm_min", 20.0),
             "force_N": pr.get("force_suivi_N", 200.0)},
            {"type": "force", "force_N": pr.get("force_suivi_N", 200.0), "duree_s": pr.get("duree_suivi_s", 60.0)},
            {"type": "sortie", "duree_s": pr.get("delai_pied_a_coulisse_s", 10.0)}]


def _tableau_segments(segs: list[dict], e0_mm: float) -> np.ndarray:
    out = np.zeros((len(segs), 3))
    code = {"pose": POSE, "charge": CHARGE, "maintien": MAINTIEN, "remontee": REMONTEE, "force": FORCE,
            "sortie": SORTIE}
    for j, s in enumerate(segs):
        ty = code[s["type"]]
        out[j, 0] = ty
        if ty in (POSE, MAINTIEN, SORTIE):
            out[j, 1] = s["duree_s"]
        elif ty == CHARGE:
            out[j, 1] = s["taux"] * e0_mm
            out[j, 2] = s["vitesse_mm_min"] / 60.0
        elif ty == REMONTEE:
            out[j, 1] = s["vitesse_mm_min"] / 60.0
            out[j, 2] = s["force_N"]
        elif ty == FORCE:
            out[j, 1] = s["force_N"]
            out[j, 2] = s["duree_s"]
    return out


@dataclass
class Resultat:
    segments: list
    t: np.ndarray
    course_mm: np.ndarray        # traverse, depuis le contact
    course_bois_mm: np.ndarray   # écrasement du bois (Σ h0 ε)
    sigma_MPa: np.ndarray
    iseg: np.ndarray
    T: np.ndarray                # (n, N) °C
    M: np.ndarray                # (n, N) kg/kg
    fin: dict                    # instantanés de fin de segment : T, M, eps, memoire, ecrasement, mecanosorption, scal
    z0_mm: np.ndarray
    e0_mm: float
    elements: dict = field(default_factory=dict)
    M_debut: np.ndarray | None = None      # profil d'humidité au moment de la pesée « avant »
    poids_couches: np.ndarray | None = None

    def _idx(self, nom):
        return [j for j, s in enumerate(self.segments) if s["type"] == nom]

    def masque(self, nom):
        js = self._idx(nom)
        return np.isin(self.iseg, js)

    @property
    def charge(self):
        """(ε du bois, σ) pendant la charge, ε comptée depuis le contact de la traverse (comme la mesure)."""
        m = self.masque("charge")
        return (self.course_bois_mm[m] - self.fin["scal"][0, 4]) / self.e0_mm, self.sigma_MPa[m]

    @property
    def maintien(self):
        """(temps depuis la fin de charge, σ) pendant le maintien, fin de charge comprise."""
        m = self.masque("maintien")
        jc = self._idx("charge")[-1]
        t0 = self.fin["scal"][jc, 0]
        return (np.concatenate([[0.0], self.t[m] - t0]),
                np.concatenate([[self.fin["scal"][jc, 3]], self.sigma_MPa[m]]))

    @property
    def epaisseur_apres_mm(self) -> float:
        js = self._idx("sortie")[-1]
        return float(self.e0_mm - self.fin["scal"][js, 2])

    def ouverture(self, aire_mm2: float) -> dict:
        """Recouvrances prévues, définies comme les mesures de la presse (mêmes instants)."""
        jm = self._idx("maintien")[-1]
        jr = self._idx("remontee")[-1]
        jf = [j for j in self._idx("force") if j > jr][0]
        ub_ouv = self.fin["scal"][jm, 2]
        ub_suivi = self.fin["scal"][jr, 2]
        mr = self.masque("remontee")
        mf = np.isin(self.iseg, [jf])
        t_s = self.t[mf] - self.fin["scal"][jr, 0]
        return {"instantane_mm": float(ub_ouv - ub_suivi), "differe_mm": float(ub_suivi - self.fin["scal"][jf, 2]),
                "rem_d": np.concatenate([[0.0], ub_ouv - self.course_bois_mm[mr]]),
                "rem_F": np.concatenate([[self.fin["scal"][jm, 3] * aire_mm2], self.sigma_MPa[mr] * aire_mm2]),
                "suivi_t": np.concatenate([[0.0], t_s]),
                "suivi_delta": np.concatenate([[0.0], ub_suivi - self.course_bois_mm[mf]]),
                "e_apres_mm": self.epaisseur_apres_mm, "e_min_mm": float(self.e0_mm - ub_ouv),
                "r_ouv": float(self.fin["scal"][jm, 3] / max(self.fin["scal"][self._idx('charge')[-1], 3], 1e-9))}


def maillage(e0_m: float, n: int, type_: str = "tchebychev") -> np.ndarray:
    """Épaisseurs initiales des couches. « tchebychev » : resserrées près des plateaux (z_k = e0 (1 − cos(πk/n))/2),
    là où le gradient de température est fort et où l'effondrement commence ; « uniforme » : v6.0."""
    if type_ == "uniforme":
        return np.full(n, e0_m / n)
    z = 0.5 * e0_m * (1.0 - np.cos(np.pi * np.arange(n + 1) / n))
    return np.diff(z)


def preparer(e, config: dict, n: int | None = None):
    proj = config["projet"]
    n = n or proj["numerique"]["n_couches"]
    el = prm.elements(config, e.rho0)
    p = prm.construire(config)
    h0 = maillage(e.e0_mm * 1e-3, n, proj["numerique"].get("maillage", "tchebychev"))
    return p, el, h0


def simuler(e, config: dict, segments: list[dict] | None = None, n: int | None = None,
            dt_charge: float | None = None) -> Resultat:
    """Simule l'essai e (conditions initiales seulement : e0, L0, W0, ρ0, M0, T initiale, T plateaux, vitesse,
    maintien) avec le protocole standard ou les segments donnés."""
    proj = config["projet"]
    pr = proj["protocole"]
    segs = segments or protocole_standard(e, proj)
    p, el, h0 = preparer(e, config, n)
    if config["modele"].get("temps_selon_vitesse", False):
        # option (audit 14/12) : temps d'observation de la paroi proportionnels à la durée réelle de la charge
        # (t_eff = 1/ε̇ réelle, t_el = 1 % de déformation à ε̇ réelle) au lieu des valeurs fixes de 20 mm/min
        from ..physique.parametres import P_t_el, P_t_eff
        # (avec viscoelasticite_memoire, seul le temps de la réponse élastique, 1 % de déformation, sert encore)
        v_ch = max([s["vitesse_mm_min"] for s in segs if s["type"] == "charge"] or [20.0])
        p[P_t_el] *= 20.0 / v_ch
        p[P_t_eff] *= 20.0 / v_ch
    from ..physique import eau as _eau
    tab = _eau.table_selon(config["modele"].get("isotherme_prolongee", False))
    N = len(h0)
    num = proj["numerique"]
    # pas de charge : un incrément de course de 0.1 % de e0 (≈ 600 pas quelle que soit la vitesse)
    v = max([s["vitesse_mm_min"] for s in segs if s["type"] == "charge"] or [20.0]) / 60.0
    dtc = dt_charge or float(np.clip(num.get("increment_charge", 0.002) * e.e0_mm / v, 0.002, 1.0))
    dts = np.array([dtc, num["dt_maintien_max_s"], num.get("dt_ouverture_s", 0.1), num.get("dt_pose_s", 0.5)])
    seg = _tableau_segments(segs, e.e0_mm)
    duree = sum(s.get("duree_s", 0.0) for s in segs) + sum(s["taux"] * e.e0_mm / (s["vitesse_mm_min"] / 60.0)
                                                            for s in segs if s["type"] == "charge")
    n_max = int(duree / min(dtc, dts[2]) + 20000)
    k = proj["machine"]["raideur_kN_mm"]
    M_init = np.full(N, e.M0_pct / 100.0)
    if config["modele"].get("profil_humidite_initial", False):
        from ..physique.conditionnement import profil_couches
        zc = (np.cumsum(h0) - 0.5 * h0) / np.sum(h0)
        _fd = config["materiau"].get("eau", {}).get("facteur_diffusion_transverse", {}).get("valeur", 1.0)
        D_transv, cle_D = None, None
        if config["modele"].get("diffusion_transverse", False):
            from ..physique.parametres import P_T_iso_max, P_rho_s
            rs, tiso = float(p[P_rho_s]), float(p[P_T_iso_max])
            frad = float(p[prm.I["f_rad"]])

            def D_transv(T_C, M):
                va = 1.0 - e.rho0 / rs * (1.0 + M * rs / 1000.0)
                return frad * float(_eau.diffusivite_transverse(M, T_C, va, rs, p, tab, tiso))
            cle_D = ("DT", round(e.rho0, 4), tiso, frad)
        pc = profil_couches(e, zc, float(_fd), D_transv, cle_D)
        if pc is not None:
            M_init = pc
    r = simuler_noyau(seg, h0, float(e.rho0), np.full(N, float(e.T_initiale_C)), M_init,
                      float(e.aire0_mm2), float(k * 1000.0 if k else 0.0), e.L0_mm * 1e-3, e.W0_mm * 1e-3,
                      float(e.T_plateaux_C), float(e.T_plateaux_C), float(pr["h_air_W_m2K"]),
                      float(pr.get("T_ambiante_C", 20.0)), float(pr.get("h_air_ambiant_W_m2K", 10.0)),
                      el["poids"], el["rr"], el["tl"], el["pop"], float(el["fraction_vaisseaux"]),
                      float(el["rr_vaisseaux"]), float(el["rr_bois"]), tab, p, dts, n_max)
    t, u, ub, s, iseg, T, M, sT, sM, seps, sem, sx, sems, sfin, sMm = r
    fin = {"T": sT, "M": sM, "eps": seps, "memoire": sem, "ecrasement": sx, "mecanosorption": sems, "scal": sfin, "M_moyenne": sMm}
    zf = np.concatenate([[0.0], np.cumsum(h0)]) * 1e3
    z0 = 0.5 * (zf[1:] + zf[:-1])
    return Resultat(segs, t, u, ub, s, iseg, T, M, fin, z0, e.e0_mm, el, M_init.copy(), h0 / h0.sum())


def config_avec(config: dict, valeurs: dict) -> dict:
    """Copie de la configuration avec des constantes remplacées ({chemin: valeur})."""
    from ..configuration import entree
    cfg = copy.deepcopy(config)
    for ch, v in valeurs.items():
        entree(cfg["materiau"], ch)["valeur"] = float(v)
    return cfg
