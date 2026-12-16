#!/usr/bin/env bash
# Image disque macOS (.dmg) à partir de dist/densif/densif.app (cmake --install, qui lance macdeployqt).
# Usage : construire_dmg.sh VERSION
set -euo pipefail
VERSION="${1:-0.0.0}"
cd "$(dirname "$0")/../.."
APP=dist/densif/densif.app
test -d "$APP" || { echo "$APP introuvable : lancer d'abord cmake --install"; exit 1; }
# signature ad hoc (sans compte développeur) : l'application s'ouvre après « clic droit → Ouvrir »
codesign --force --deep --sign - "$APP" || true
rm -rf dist/dmg && mkdir -p dist/dmg
cp -R "$APP" dist/dmg/
ln -s /Applications dist/dmg/Applications
hdiutil create -volname "densif" -srcfolder dist/dmg -ov -format UDZO "dist/densif-${VERSION}-macos.dmg"
