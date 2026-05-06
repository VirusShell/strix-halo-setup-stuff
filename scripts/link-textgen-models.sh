#!/bin/bash
# Link an existing TextGen install's models dir to shared storage.
# Usage: ./link-textgen-models.sh /path/to/shared/models

set -euo pipefail

TEXTGEN_ROOT="${HOME}/ai-stack/textgen"
MODELS_TARGET="${TEXTGEN_ROOT}/user_data/models"
MODELS_DIR="${1:-}"

if [ -z "$MODELS_DIR" ]; then
    echo "Usage: $0 /path/to/shared/models"
    exit 1
fi

if [ ! -d "$TEXTGEN_ROOT" ]; then
    echo "Error: TextGen not found at $TEXTGEN_ROOT"
    exit 1
fi

if [ ! -d "$MODELS_DIR" ]; then
    echo "Error: Models directory does not exist: $MODELS_DIR"
    exit 1
fi

if [ -L "$MODELS_TARGET" ]; then
    echo "Already a symlink: $MODELS_TARGET -> $(readlink "$MODELS_TARGET")"
    exit 0
fi

# Move any existing models into shared storage before linking
if [ -d "$MODELS_TARGET" ] && [ "$(ls -A "$MODELS_TARGET" 2>/dev/null)" ]; then
    echo "Moving existing models to $MODELS_DIR ..."
    cp -rn "$MODELS_TARGET"/* "$MODELS_DIR"/ 2>/dev/null || true
fi

rm -rf "$MODELS_TARGET"
ln -s "$MODELS_DIR" "$MODELS_TARGET"
echo "Linked: $MODELS_TARGET -> $MODELS_DIR"
