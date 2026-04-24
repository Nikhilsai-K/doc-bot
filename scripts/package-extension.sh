#!/usr/bin/env bash
# Build the extension and produce a Chrome Web Store-ready zip.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT/apps/extension"

pnpm install --frozen-lockfile=false
pnpm build

DIST_ZIP="$ROOT/linguadoc-extension.zip"
rm -f "$DIST_ZIP"
(cd dist && zip -r "$DIST_ZIP" .)

echo "✓ Wrote $DIST_ZIP"
du -sh "$DIST_ZIP"
