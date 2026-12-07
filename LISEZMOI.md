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

## Mettre à jour
- **Contenu** (textes, constantes, calibration, configuration du modèle de référence) : menu « Mises à jour » →
  « Installer une mise à jour… » et choisir le paquet `.zip` reçu, ou le glisser dans la fenêtre, ou le déposer dans
  le dossier « mises_a_jour » (ouvert par « Mises à jour du contenu, retour arrière… ») : il est proposé au
  démarrage. L'application montre ce qui change, applique sur une copie dans le dossier utilisateur (le contenu
  installé n'est jamais modifié), teste (moteur C++ contre le modèle de référence) puis propose de redémarrer.
  Retour arrière : même menu. Les données (Excel, courbes) ne sont jamais modifiées par une mise à jour.
- **Application** (moteur C++, interface) : menu « Mises à jour » → « Nouvelle version de l'application… » : la
  dernière version publiée est cherchée sur la page Releases, puis son installateur est téléchargé et ouvert. Le
  dépôt étant privé, il faut un jeton d'accès GitHub en lecture (fichier `jeton_github.txt` du dossier utilisateur,
  ou variable `DENSIF_JETON_GITHUB`) ; sans jeton, le bouton ouvre la page Releases dans le navigateur.
- Fabriquer un paquet de contenu : `python outils/maj/construire_maj_contenu.py ANCIENNE NOUVELLE SORTIE
  --description "…"` (racines contenant `contenu/` et `reference_python/` ; la version `contenu` de
  `contenu/version.json` doit changer). Paquet du modèle Python : `outils/maj/construire_maj.py` (s'installe aussi
  par ce menu ; refusé si le moteur C++ ne reproduit plus le modèle : il faut alors une nouvelle version).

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
