#!/usr/bin/env sh
# Package each skill folder as dist/<name>.skill (a zip) for upload to Claude.ai or the API.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/dist"
for d in "$ROOT"/skills/*/; do
  name="$(basename "$d")"
  (cd "$ROOT/skills" && rm -f "$ROOT/dist/$name.skill" && zip -qr "$ROOT/dist/$name.skill" "$name" -x '*/__pycache__/*')
  echo "built dist/$name.skill"
done
