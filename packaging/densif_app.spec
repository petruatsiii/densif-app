# -*- mode: python ; coding: utf-8 -*-
# PyInstaller : python -m PyInstaller packaging/densif_app.spec --noconfirm (depuis la racine du dépôt).
# Le moteur C++ (densif_core) doit être installé dans l'environnement (pip install ./moteur).
# La référence Python (reference_python/) et le contenu (contenu/) sont copiés tels quels : densif5 est importé
# depuis ces sources (chemins.activer_reference), ce qui permet de les mettre à jour sans recompiler.
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

RACINE = Path(SPECPATH).parent
VERSION = next(l.split('"')[1] for l in (RACINE / "application" / "densif_app" / "__init__.py").read_text(
    encoding="utf-8").splitlines() if l.startswith("VERSION"))
IGNORES = {"resultats", "__pycache__", ".pytest_cache"}


def arbre(dossier):
    out = []
    for f in (RACINE / dossier).rglob("*"):
        rel = f.relative_to(RACINE)
        if f.is_file() and not IGNORES & set(rel.parts) and f.suffix != ".pyc":
            out.append((str(f), str(rel.parent)))
    return out


cachees = ["densif_core", "densif_core._noyau", "densif_core.validation", "densif_core.aveugle", "hashlib", "csv",
           "concurrent.futures", "scipy.linalg", "scipy.optimize", "scipy.special", "scipy.interpolate", "scipy.integrate",
           "scipy.stats", "openpyxl", "matplotlib.backends.backend_agg"] + collect_submodules(
    "pyqtgraph", filter=lambda n: not any(x in n for x in (".examples", ".opengl", ".jupyter", ".canvas")))

a = Analysis(
    [str(RACINE / "packaging" / "lancer.py")],
    pathex=[str(RACINE / "application")],
    datas=arbre("reference_python") + arbre("contenu"),
    hiddenimports=cachees,
    excludes=["tkinter", "OpenGL", "pandas", "lxml", "gi", "matplotlib.backends.backend_gtk3agg",
              "matplotlib.backends.backend_gtk4agg", "matplotlib.backends.backend_tkagg", "matplotlib.backends.backend_wxagg", "pytest", "IPython", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
              "PySide6.Qt3DCore", "PySide6.QtQuick3D"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="DensifApp", console=False,
          icon=None)
coll = COLLECT(exe, a.binaries, a.datas, name="DensifApp")
if sys.platform == "darwin":
    app = BUNDLE(coll, name="DensifApp.app", bundle_identifier="be.uclouvain.densif-app",
                 info_plist={"CFBundleShortVersionString": VERSION, "NSHighResolutionCapable": True})
