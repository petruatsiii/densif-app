"""Point d'entrée : python -m densif_app (ou l'exécutable installé).

  --verifier FICHIER.json   contrôle sans fenêtre (intégration continue, installateurs) : versions des deux
                            moteurs, comparaison C++ / Python, lecture des essais, une pièce calculée par le C++,
                            ouverture de chaque page et de chaque station du parcours ; code de sortie 0 si tout est cohérent.
"""
import json
import sys


def verifier(chemin: str) -> int:
    from . import moteurs
    v = moteurs.versions()
    r = {"application": v.application, "moteur_cpp": v.moteur_cpp, "modele_cpp": v.modele_cpp,
         "reference_python": v.reference_python, "erreur": v.erreur}
    ok = v.erreur is None and v.modele_cpp == v.reference_python
    if ok:
        c = moteurs.comparer_tridiagonal(repetitions=200)
        r.update(ecart_max_rel=c.ecart_max_rel, gain_tridiagonal=c.gain)
        ok = c.ecart_max_rel < 1e-12
        from . import chemins
        chemins.activer_reference()
        from densif5.configuration import charger_tout
        r["constantes_lues"] = len(charger_tout()["materiau"])
        try:
            r.update(verifier_pages())
        except Exception as exc:                     # rapporté dans le fichier, contrôle en échec
            r["erreur_pages"] = f"{type(exc).__name__} : {exc}"
            ok = False
    r["ok"] = ok
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(r, f, indent=2, ensure_ascii=False)
    return 0 if ok else 1


def verifier_pages() -> dict:
    """Essais lus, une pièce calculée (C++), validation croisée importable, chaque page et chaque animation ouvertes
    (sans écran)."""
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication
    import densif_core.validation  # noqa: F401  (partie Python du paquet du moteur)
    from . import moteurs
    from .fenetre import FenetrePrincipale
    e = next(x for x in moteurs.essais() if x.phase == "A")
    p = moteurs.prediction(e)
    app = QApplication.instance() or QApplication([])
    from . import theme
    theme.appliquer(app)
    f = FenetrePrincipale()
    for ident in f.pages:
        f.afficher(ident)
        app.processEvents()
    f.pages["parcours"].charger_bloquant()
    for i in range(len(f.pages["parcours"].stations)):     # chaque station du parcours (valeurs C++)
        f.pages["parcours"].choisir(i)
        app.processEvents()
    from .animations import ANIMATIONS
    for i in range(len(ANIMATIONS)):                 # chaque animation (calcul C++ compris)
        f.pages["animations"].montrer(i)
        app.processEvents()
    f.close()
    return {"essais_lus": len(moteurs.essais()), "piece_calculee": e.code, "e_apres_prevu_mm": p["e_apres_mm"],
            "pages_ouvertes": f.pile.count(), "animations_ouvertes": len(ANIMATIONS),
            "stations_ouvertes": len(f.pages["parcours"].stations)}


def main() -> int:
    if "--verifier" in sys.argv:
        return verifier(sys.argv[sys.argv.index("--verifier") + 1])
    from PySide6.QtWidgets import QApplication
    from .fenetre import FenetrePrincipale
    app = QApplication(sys.argv)
    app.setApplicationName("Densification du peuplier")
    app.setOrganizationName("densif-app")
    from . import theme
    theme.appliquer(app)
    f = FenetrePrincipale()
    f.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
