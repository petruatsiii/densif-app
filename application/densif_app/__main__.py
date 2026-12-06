"""Point d'entrée : python -m densif_app (ou l'exécutable installé).

  --verifier FICHIER.json   contrôle sans fenêtre (intégration continue, installateurs) : versions des deux
                            moteurs et comparaison C++ / Python ; code de sortie 0 si tout est cohérent.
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
    r["ok"] = ok
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(r, f, indent=2, ensure_ascii=False)
    return 0 if ok else 1


def main() -> int:
    if "--verifier" in sys.argv:
        return verifier(sys.argv[sys.argv.index("--verifier") + 1])
    from PySide6.QtWidgets import QApplication
    from .fenetre import FenetrePrincipale
    app = QApplication(sys.argv)
    app.setApplicationName("Densification du peuplier")
    app.setOrganizationName("densif-app")
    f = FenetrePrincipale()
    f.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
