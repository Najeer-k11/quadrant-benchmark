#!/usr/bin/env bash
# One command for the whole pipeline:
#   install tools -> build servers -> benchmark -> aggregate -> report -> render video
#
#   ./scripts/run_all.sh                 full run (3 x 6 s per cell, ~100 min)
#   ./scripts/run_all.sh --quick         pipeline check only (1 x 2 s per cell)
#   ./scripts/run_all.sh --runs 2 --duration 5 --only quadrant,axum
#   SKIP_BUILD=1 SKIP_VIDEO=1 ./scripts/run_all.sh ...
#
# CPU split: SERVER_CPUS / LOADER_CPUS, default derived from nproc
# (16+ CPUs: server 0-3, loader 4-N; otherwise half and half).
set -euo pipefail
cd "$(dirname "$0")/.."
N=$(nproc)
if [ "$N" -ge 16 ]; then DS="0-3"; DL="4-$((N-1))"; else H=$((N/2)); DS="0-$((H-1))"; DL="$H-$((N-1))"; fi
SERVER_CPUS=${SERVER_CPUS:-$DS}; LOADER_CPUS=${LOADER_CPUS:-$DL}
LABEL=${LABEL:-$(date -u +%Y%m%d-%H%M%S)}
ulimit -n 65535 2>/dev/null || true

./scripts/install_tools.sh
[ -n "${SKIP_BUILD:-}" ] || ./scripts/build_all.sh
python3 runner/run.py --label "$LABEL" --server-cpus "$SERVER_CPUS" --loader-cpus "$LOADER_CPUS" "$@"
python3 runner/aggregate.py "$LABEL"
python3 runner/report.py "$LABEL"
[ -n "${SKIP_VIDEO:-}" ] || ./scripts/render_video.sh
echo "done: results/aggregated/$LABEL.json, reports/REPORT.md, animation/out/benchmark.mp4"
