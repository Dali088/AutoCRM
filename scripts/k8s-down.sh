#!/usr/bin/env bash
# Arrête le cluster en gardant les données. Avec --delete, le supprime avec toutes ses données.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "${1:-}" = "--delete" ]; then .tools/bin/k3d cluster delete autocrm; else .tools/bin/k3d cluster stop autocrm; fi
