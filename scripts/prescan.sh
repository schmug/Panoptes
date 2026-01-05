#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
    echo "Usage: $0 <config.yaml> [output-dir]"
    exit 1
fi

CONFIG_FILE="$1"
OUTPUT_DIR="${2:-./nuclei_prescan}"

python -m supervisor.nuclei_prescan --config-file "$CONFIG_FILE" --output-dir "$OUTPUT_DIR"
