#!/usr/bin/env bash
# AppImage Linux à partir de l'installation CMake dans dist/densif.AppDir/usr (cmake --install --prefix …,
# qui copie les bibliothèques Qt, les greffons et les modules QML). Usage : construire_appimage.sh VERSION
set -euo pipefail
VERSION="${1:-0.0.0}"
cd "$(dirname "$0")/../.."
APPDIR=dist/densif.AppDir
test -x "$APPDIR/usr/bin/densif" || { echo "$APPDIR/usr/bin/densif introuvable : lancer d'abord cmake --install"; exit 1; }
cat > "$APPDIR/AppRun" <<'EOS'
#!/bin/sh
ICI="$(dirname "$(readlink -f "$0")")"
export LD_LIBRARY_PATH="$ICI/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec "$ICI/usr/bin/densif" "$@"
EOS
chmod +x "$APPDIR/AppRun"
cp application6/ressources/densif.desktop "$APPDIR/densif.desktop"
cp application6/ressources/densif.png "$APPDIR/densif.png"
if [ ! -x outils_build/appimagetool ]; then
  mkdir -p outils_build
  curl -L -o outils_build/appimagetool \
    https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
  chmod +x outils_build/appimagetool
fi
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 outils_build/appimagetool "$APPDIR" "dist/densif-${VERSION}-linux-x86_64.AppImage"
