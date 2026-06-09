#!/usr/bin/env bash
# Package the Strix Halo Setup Tool into release artifacts.
#
# Produces dist/strix-halo-setup-<version>.zip and .tar.gz containing only the
# tool (no research, docs, tests, or runtime state). Used locally and by the
# release CI workflow (.github/workflows/release.yml).
#
# Usage:
#   scripts/package.sh [version]
#
# version defaults to TOOL_VERSION in strix-halo-setup/lib/config.py. When
# given, it must match TOOL_VERSION — this guards against tagging a release
# whose version was never bumped.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

TOOL_VERSION="$(grep -E '^TOOL_VERSION' strix-halo-setup/lib/config.py \
    | sed -E 's/.*"([^"]+)".*/\1/')"
VERSION="${1:-$TOOL_VERSION}"

if [ "$VERSION" != "$TOOL_VERSION" ]; then
    echo "error: requested version '$VERSION' does not match TOOL_VERSION" \
         "'$TOOL_VERSION' in strix-halo-setup/lib/config.py" >&2
    exit 1
fi

NAME="strix-halo-setup-${VERSION}"

rm -rf dist
mkdir -p dist/staging
cp -r strix-halo-setup "dist/staging/strix-halo-setup"

# Drop caches and runtime state so the archive is a clean, first-run tool.
find dist/staging -type d -name '__pycache__' -prune -exec rm -rf {} +
find dist/staging -type f \
    \( -name '*.pyc' -o -name 'config.toml' -o -name 'state.toml' \) -delete
rm -rf "dist/staging/strix-halo-setup/logs" \
       "dist/staging/strix-halo-setup/backups"

( cd dist/staging && zip -qr "../${NAME}.zip" strix-halo-setup )
( cd dist/staging && tar -czf "../${NAME}.tar.gz" strix-halo-setup )
rm -rf dist/staging

echo "Built:"
echo "  dist/${NAME}.zip"
echo "  dist/${NAME}.tar.gz"
