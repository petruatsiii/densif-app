#!/usr/bin/env bash
# AppImage Linux à partir de dist/DensifApp (PyInstaller). Usage : construire_appimage.sh VERSION
set -euo pipefail
VERSION="${1:-0.0.0}"
cd "$(dirname "$0")/../.."
APPDIR=dist/DensifApp.AppDir
rm -rf "$APPDIR" && mkdir -p "$APPDIR/usr/bin"
cp -R dist/DensifApp/. "$APPDIR/usr/bin/"
cat > "$APPDIR/AppRun" <<'EOS'
#!/bin/sh
ICI="$(dirname "$(readlink -f "$0")")"
exec "$ICI/usr/bin/DensifApp" "$@"
EOS
chmod +x "$APPDIR/AppRun"
cat > "$APPDIR/densif-app.desktop" <<'EOS'
[Desktop Entry]
Type=Application
Name=Densification du peuplier
Exec=DensifApp
Icon=densif-app
Categories=Science;Education;
EOS
cp packaging/linux/densif-app.png "$APPDIR/densif-app.png"
if [ ! -x outils_build/appimagetool ]; then
  mkdir -p outils_build
  curl -L -o outils_build/appimagetool \
    https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
  chmod +x outils_build/appimagetool
fi
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 outils_build/appimagetool "$APPDIR" "dist/DensifApp-${VERSION}-linux-x86_64.AppImage"
