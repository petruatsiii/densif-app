"""Assemble les essais : Excel + courbes + corrections du protocole + exclusions."""
from __future__ import annotations

from . import corrections, courbes_presse, excel
from .essai import Essai
from ..configuration import chemin_projet


def _essai_depuis_ligne(r: dict, P: dict, proto: dict) -> Essai:
    notes, exclu = [], []
    T_niv = r.get("T_niv") or ""
    T_corr = proto["temperature_plateaux_C"].get(T_niv)
    T_excel = r.get("T_C")
    if T_corr is None:
        T_corr = T_excel
    elif T_excel is not None and abs(T_corr - T_excel) > 0.5:
        notes.append(f"température corrigée {T_excel:.0f} -> {T_corr:.0f} °C (config/projet.json)")
    H = r.get("H") or ""
    T_init = proto["temperature_initiale_piece_C"].get(H, 20.0)
    e0 = r.get("e0_mm") or r.get("R_mm")
    L0, W0 = r.get("L_mm"), r.get("W_mm")
    m0 = r.get("m0_g")
    rho0 = 1e6 * m0 / (L0 * W0 * e0) if (m0 and L0 and W0 and e0) else None
    if rho0 is None or not 200.0 < rho0 < 700.0:
        exclu.append("masse volumique anhydre absente ou hors plage 200-700 kg/m3")
    if L0 is not None and L0 < 50.0:
        exclu.append(f"longueur initiale incohérente ({L0:.1f} mm)")
    if not e0:
        exclu.append("épaisseur initiale manquante")
    if isinstance(r.get("ordre"), str) and r["ordre"].strip():
        exclu.append(f"essai raté (ordre = {r['ordre'].strip()})")
    elif not r.get("e_apres_mm"):
        exclu.append("aucune mesure après essai (essai raté ?)")
    if r.get("MC_pct") is None:
        exclu.append("humidité initiale manquante")
    W_ap = r.get("W_apres_mm")
    if W_ap and W0 and abs(W_ap / W0 - 1.0) > 0.3:
        notes.append(f"largeur après ({W_ap:.2f} mm) incohérente : ignorée")
        W_ap = None
    return Essai(
        code=r["code"], echantillon=r.get("echantillon") or r["code"].split(".")[0],
        phase=r.get("phase") or "", replicat=r.get("replicat"), H=H, T_niv=T_niv,
        v_niv=r.get("v_niv") or "", t_niv=r.get("t_niv") or "",
        T_plateaux_C=float(T_corr), T_initiale_C=float(T_init),
        v_mm_min=float(r["v_mm_min"]), t_maintien_min=float(r.get("t_min") or 0.0),
        e0_mm=float(e0 or 0.0), L0_mm=float(L0 or 0.0), W0_mm=float(W0 or 0.0),
        m_avant_g=r.get("m_avant_g"), m0_g=m0, M0_pct=r.get("MC_pct"), rho0=rho0,
        T_excel_C=T_excel, F_max_excel_kN=r.get("F_max_kN"), e_apres_mm=r.get("e_apres_mm"),
        W_apres_mm=W_ap, L_apres_mm=r.get("L_apres_mm"), m_apres_g=r.get("m_apres_g"),
        exclu=exclu, notes=notes)


def charger_essais(config: dict, journal=print, raideur_kN_mm: float | None = "config") -> list[Essai]:
    """Liste de tous les essais, courbes attachées et corrigées de la machine.
    raideur_kN_mm : 'config' (valeur de projet.json), None (pas de correction) ou un nombre."""
    proj = config["projet"]
    P, lignes = excel.charger(chemin_projet(proj, "excel"))
    proto = proj["protocole"]
    essais = [_essai_depuis_ligne(r, P, proto) for r in lignes]
    journal(f"{len(essais)} essais lus dans l'Excel (lecture seule)")
    if proj["entrees"].get("bilan_masse_H0", True):
        corrections.bilan_masse_H0(essais, P["H_ambiante_pct"], proj["entrees"]["humidite_residuelle_pct"], journal)
    if proj["entrees"].get("bilan_masse_H1H2", False):
        corrections.bilan_masse_H1H2(essais, proj["entrees"]["humidite_residuelle_pct"], journal)
    from . import mesures_complementaires
    mesures_complementaires.appliquer_masses_etuve(
        essais, chemin_projet(proj, "excel").parent / proj["entrees"].get("masses_anhydres_etuve", "masses_anhydres_etuve.csv"), journal)
    if proj["entrees"].get("humidite_par_echantillon", False):
        corrections.humidite_par_echantillon(essais, journal)
    try:
        from . import historique_pesees
        historique_pesees.attacher(essais, chemin_projet(proj, "excel"), journal)
    except Exception as ex:   # lecture des pesées : facultative
        journal(f"  historiques de pesées non lus ({ex})")
    courbes, msg = courbes_presse.lire_dossier(chemin_projet(proj, "courbes"))
    for m in msg:
        journal("  " + m)
    k = proj["machine"]["raideur_kN_mm"] if raideur_kN_mm == "config" else raideur_kN_mm
    n = 0
    for e in essais:
        c = courbes.get(e.code)
        if c is None:
            e.notes.append("pas de courbe de presse")
            continue
        taux = c.d.max() / e.e0_mm if e.e0_mm else 0.0
        if not 0.3 < taux < 0.85:
            e.exclu.append(f"courbe {c.fichier} incohérente (course max = {100 * taux:.0f} % de e0)")
            continue
        if e.F_max_excel_kN and abs(c.F.max() / 1000.0 / e.F_max_excel_kN - 1.0) > 0.15:
            e.notes.append(f"force max courbe {c.F.max() / 1000:.2f} kN / Excel {e.F_max_excel_kN:.2f} kN")
        courbes_presse.corriger_machine(c, k)
        e.courbe = c
        n += 1
    journal(f"{n} courbes de presse associées ; raideur machine = "
            f"{'non corrigée' if not k else f'{k:g} kN/mm'}")
    ex = [e for e in essais if e.exclu]
    for e in ex:
        journal(f"  exclu : {e.etiquette()} — {'; '.join(e.exclu)}")
    return essais


def selectionner(essais: list[Essai], filtre: dict) -> list[Essai]:
    """Filtre {'champ': [valeurs]} sur les attributs des essais."""
    out = []
    for e in essais:
        ok = all((not vals) or getattr(e, ch, None) in vals for ch, vals in filtre.items() if not ch.startswith("_"))
        if ok:
            out.append(e)
    return out
