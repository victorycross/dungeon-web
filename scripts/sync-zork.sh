#!/usr/bin/env bash
# Copy the canonical zork.py from ~/Projects/zork-term/ into api/.
# Run this before committing any zork-term game logic change.
set -euo pipefail

SRC="${ZORK_SRC:-$HOME/Projects/zork-term/zork.py}"
DEST="$(cd "$(dirname "$0")/.." && pwd)/api/zork.py"

if [[ ! -f "$SRC" ]]; then
  echo "source not found: $SRC" >&2
  exit 1
fi

cp "$SRC" "$DEST"
echo "synced $SRC -> $DEST"
