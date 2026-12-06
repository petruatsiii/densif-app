"""Simulation d'une pièce à partir de données initiales LIBRES (commande « simuler »), sans essai de presse.

Fichier d'entrée (JSON) : {"cas": [ {...}, ... ]}, un cas par pièce :
    nom                              texte libre
    humidite_pct                     humidité initiale M0 (% base anhydre), uniforme dans l'épaisseur
    masse_volumique_anhydre_kg_m3    ρ0 (ou masse_anhydre_g : ρ0 = m0 / volume)
    epaisseur_mm, largeur_mm, longueur_mm
    T_piece_C                        température de la pièce au début (avant les 35 s de mise en place)
    T_plateaux_C                     température des plateaux et de l'enceinte
    vitesse_mm_min                   vitesse de la traverse
    maintien_min                     durée du maintien à course fixée (0 = pas de maintien)
    taux_compression                 course maximale / épaisseur (facultatif, défaut 0.60)
Les autres conditions (mise en place, raideur machine, paramètres du matériau) viennent de config/.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..donnees.essai import Essai

# domaine couvert par les essais de calibration et de validation (au-delà : extrapolation)
DOMAINE = {"humidite_pct": (8.5, 19.0), "T_piece_C": (20.0, 95.0), "T_plateaux_C": (130.0, 170.0),
           "vitesse_mm_min": (2.0, 200.0), "masse_volumique_anhydre_kg_m3": (330.0, 445.0),
           "taux_compression": (0.55, 0.62)}
CLES = ("humidite_pct", "epaisseur_mm", "largeur_mm", "longueur_mm", "T_piece_C", "T_plateaux_C", "vitesse_mm_min")


def lire_cas(chemin: Path) -> list[tuple[Essai, list[str]]]:
    """Essais virtuels et, pour chacun, la liste des grandeurs hors du domaine des essais."""
    d = json.loads(Path(chemin).read_text(encoding="utf-8"))
    cas = d["cas"] if isinstance(d, dict) and "cas" in d else (d if isinstance(d, list) else [d])
    out = []
    for i, c in enumerate(cas):
        manque = [k for k in CLES if k not in c]
        if manque:
            raise ValueError(f"cas {i + 1} ({c.get('nom', '?')}) : il manque {', '.join(manque)}")
        V = c["epaisseur_mm"] * c["largeur_mm"] * c["longueur_mm"]          # mm³
        if "masse_volumique_anhydre_kg_m3" in c:
            rho0 = float(c["masse_volumique_anhydre_kg_m3"])
        elif "masse_anhydre_g" in c:
            rho0 = 1e6 * c["masse_anhydre_g"] / V
        else:
            raise ValueError(f"cas {i + 1} : donner masse_volumique_anhydre_kg_m3 ou masse_anhydre_g")
        m0 = rho0 * V * 1e-6
        nom = str(c.get("nom", f"cas {i + 1}"))
        e = Essai(code=nom, echantillon=nom, phase="simulation", replicat=None, H="libre", T_niv="", v_niv="", t_niv="",
                  T_plateaux_C=float(c["T_plateaux_C"]), T_initiale_C=float(c["T_piece_C"]),
                  v_mm_min=float(c["vitesse_mm_min"]), t_maintien_min=float(c.get("maintien_min", 0.0)),
                  e0_mm=float(c["epaisseur_mm"]), L0_mm=float(c["longueur_mm"]), W0_mm=float(c["largeur_mm"]),
                  m_avant_g=m0 * (1 + c["humidite_pct"] / 100.0), m0_g=m0, M0_pct=float(c["humidite_pct"]), rho0=rho0,
                  M0_source="données libres", taux_compression=c.get("taux_compression"))
        vals = dict(c, masse_volumique_anhydre_kg_m3=rho0, taux_compression=c.get("taux_compression", 0.60))
        hors = [f"{k} = {vals[k]:g} (essais : {a:g} à {b:g})" for k, (a, b) in DOMAINE.items()
                if k in vals and not a <= float(vals[k]) <= b]
        out.append((e, hors))
    return out
