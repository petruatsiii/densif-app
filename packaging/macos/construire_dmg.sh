#!/usr/bin/env bash
# Image disque macOS (.dmg) à partir de dist/DensifApp.app (PyInstaller). Usage : construire_dmg.sh VERSION
set -euo pipefail
VERSION="${1:-0.0.0}"
cd "$(dirname "$0")/../.."
rm -rf dist/dmg && mkdir -p dist/dmg
cp -R dist/DensifApp.app dist/dmg/
ln -s /Applications dist/dmg/Applications
hdiutil create -volname "Densification du peuplier" -srcfolder dist/dmg -ov -format UDZO \
  "dist/DensifApp-${VERSION}-macos.dmg"
