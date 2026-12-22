#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="dist/Car Converter.app"
if [[ -e "$app" ]]; then
    echo "Move $app before rebuilding." >&2
    exit 1
fi
res="$app/Contents/Resources"
mkdir -p "$app/Contents/MacOS" "$res/engine" "$res/unity"
cp car_converter.py prefab.py "$res/"
cp engine/*.py engine/mask51.html "$res/engine/"
cp unity/Make.cs.txt "$res/unity/"
cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>local.carconverter.studio</string>
<key>CFBundleName</key><string>Car Converter</string>
<key>CFBundleExecutable</key><string>CarConverter</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>5.1.1</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
swiftc -O mac/CarConverter.swift -o "$app/Contents/MacOS/CarConverter"
codesign -s - --force "$app"
codesign --verify --strict "$app"
echo "$app"
