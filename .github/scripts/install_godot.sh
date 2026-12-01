#!/usr/bin/env bash
# Installs Godot and the web export templates into /tmp/godot.
set -euo pipefail
base="https://github.com/godotengine/godot/releases/download/${GODOT_VERSION}-stable"
curl -fsSL -o /tmp/godot.zip "$base/Godot_v${GODOT_VERSION}-stable_linux.x86_64.zip"
unzip -q /tmp/godot.zip -d /tmp/godot
mv "/tmp/godot/Godot_v${GODOT_VERSION}-stable_linux.x86_64" /tmp/godot/godot
if [ "${1:-}" = "templates" ]; then
  curl -fsSL -o /tmp/templates.tpz "$base/Godot_v${GODOT_VERSION}-stable_export_templates.tpz"
  dir="$HOME/.local/share/godot/export_templates/${GODOT_VERSION}.stable"
  mkdir -p "$dir"
  unzip -q -j /tmp/templates.tpz 'templates/web_*' 'templates/version.txt' -d "$dir"
fi
