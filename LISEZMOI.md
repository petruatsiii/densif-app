# Densification du peuplier — application de modélisation

Application de bureau (Windows, macOS, Linux) pour **tester** le modèle 1D thermo-hydro-mécanique de la
densification du peuplier (TFE UCLouvain) et **comprendre** tout le travail : données, constantes, lois, validation,
limites. Calculs en C++ ; interface Qt (PySide6) ; le modèle Python 5.0-E14c sert de référence.

## Installer (utilisateurs)
Télécharger l'installateur de son système sur la page **Releases** du dépôt :
- Windows : `DensifApp-<version>-windows-installateur.exe`
- macOS (Apple Silicon) : `DensifApp-<version>-macos.dmg` → glisser l'application dans « Applications »
- Linux : `DensifApp-<version>-linux-x86_64.AppImage` → `chmod +x` puis double-clic

Aucun Python à installer.

**Avertissement au premier lancement** (installateurs non signés : un certificat de signature est payant) :
- Windows : « Windows a protégé votre ordinateur » → « Informations complémentaires » → « Exécuter quand même ».
- macOS : « impossible de vérifier le développeur » → clic droit sur l'application → « Ouvrir » → « Ouvrir »
  (ou Réglages Système → Confidentialité et sécurité → « Ouvrir quand même »).

## Développer
```
pip install -r requirements-dev.txt
pip install ./moteur                 # compile le moteur C++ (à refaire après chaque modification du C++)
python -m densif_app                 # depuis application/  (ou : PYTHONPATH=application python -m densif_app)
python outils/tests.py --rapide      # tous les tests (C++, croisement, application, référence) en ~2 min
python outils/tests.py               # idem avec les tests lents
```
Construire l'exécutable : `python -m PyInstaller packaging/densif_app.spec --noconfirm`, puis
`dist/DensifApp/DensifApp --verifier verif.json` (contrôle sans fenêtre).

Plan et avancement : `PLAN.md`, `ETAT.md`. Règles de travail : `CLAUDE.md`.
