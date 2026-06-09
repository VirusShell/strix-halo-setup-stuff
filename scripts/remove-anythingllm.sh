#!/usr/bin/env bash
# Complete removal of AnythingLLM — containers, volumes, compose files, bind mounts.
# Run on the MS-S1 MAX host (not inside a container).
set -euo pipefail

COMPOSE_DIR="${HOME}/ai-stack/core/anythingllm"
BIND_DIR="${HOME}/ai-stack/anythingllm"
COMPOSE_FILE="${COMPOSE_DIR}/docker-compose.yml"

echo "=== AnythingLLM Complete Removal ==="
echo ""
echo "This will remove:"
echo "  - Docker container and images"
echo "  - Named volumes: anythingllm_storage, anythingllm_hotdir"
echo "  - Bind mount directory: ${BIND_DIR}/"
echo "  - Compose directory: ${COMPOSE_DIR}/"
echo ""
read -rp "Continue? [y/N] " confirm
if [[ ! "${confirm}" =~ ^[Yy]$ ]]; then
    echo "Aborted."
    exit 0
fi

# Stop and remove the compose stack (with volumes)
if [[ -f "${COMPOSE_FILE}" ]]; then
    echo ""
    echo "--- Stopping compose stack ---"
    docker compose -f "${COMPOSE_FILE}" down -v 2>/dev/null || true
else
    echo ""
    echo "No compose file at ${COMPOSE_FILE} — trying direct container removal."
    docker rm -f anythingllm 2>/dev/null || true
fi

# Remove any leftover named volumes not tied to the compose project
for vol in anythingllm_storage anythingllm_hotdir anythingllm_outputs; do
    if docker volume inspect "${vol}" >/dev/null 2>&1; then
        echo "Removing volume: ${vol}"
        docker volume rm "${vol}" 2>/dev/null || true
    fi
done

# Remove the AnythingLLM image
image_id=$(docker images -q mintplexlabs/anythingllm 2>/dev/null || true)
if [[ -n "${image_id}" ]]; then
    echo "Removing image: mintplexlabs/anythingllm"
    docker rmi "${image_id}" 2>/dev/null || true
fi

# Remove bind mount directory
if [[ -d "${BIND_DIR}" ]]; then
    echo "Removing bind mount directory: ${BIND_DIR}/"
    rm -rf "${BIND_DIR}"
fi

# Remove compose directory
if [[ -d "${COMPOSE_DIR}" ]]; then
    echo "Removing compose directory: ${COMPOSE_DIR}/"
    rm -rf "${COMPOSE_DIR}"
fi

echo ""
echo "Done. AnythingLLM has been completely removed."
echo "If it was tracked by strix-halo-setup, run the tool and select"
echo "Services → AnythingLLM → Uninstall to clean up state.toml,"
echo "or run: python3 setup.py --reset-state"
