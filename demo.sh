#!/usr/bin/env bash
# Builds the learning library from three made-up videos. No network, no account, no model call.
# It works in a temporary folder, so it never touches your own sources/ or exports/.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
T="$(mktemp -d)"
cp -R "$HERE/scripts" "$T/scripts"
cp -R "$HERE/demo/." "$T/"
mkdir -p "$T/exports"
( cd "$T" && python3 scripts/learn_view.py )
OUT="$T/exports/learning-library.html"
echo "Demo library: $OUT"
[ -n "${NO_OPEN:-}" ] && exit 0
if command -v open >/dev/null 2>&1; then open "$OUT"; elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$OUT"; fi
