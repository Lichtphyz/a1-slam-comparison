#!/bin/bash
# One step per bag: replay it through every config, then build the summary.
# Run inside the dev container.
#
# usage: run_bag.sh BAG_DIR [OUT_ROOT] [CONFIGS...]
#   default OUT_ROOT /data/eval, default CONFIGS: A B1 C D
# Configs run one after another (real-time replay, so timing is like the first run).
# Takes about (bag duration + 20 s) per config.
set -u
BAG=$1; OUT_ROOT=${2:-/data/eval}; shift; shift 2>/dev/null || true
CONFIGS=${*:-A B1 C D}
HERE=$(dirname "$(readlink -f "$0")")
for c in $CONFIGS; do
  "$HERE/replay_one.sh" "$c" "$BAG" "$OUT_ROOT"
done
python3 "$HERE/summarize.py" "$OUT_ROOT/$(basename "$BAG")"
