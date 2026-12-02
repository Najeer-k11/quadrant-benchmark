#!/usr/bin/env bash
# Renders animation/out/benchmark.mp4 (1920x1080, 60 fps, H.264) from
# animation/public/benchmark.json, which runner/aggregate.py writes.
set -euo pipefail
cd "$(dirname "$0")/../animation"
[ -f public/benchmark.json ] || { echo "public/benchmark.json missing: run runner/aggregate.py" >&2; exit 1; }
[ -d node_modules ] || npm ci --no-audit --no-fund
mkdir -p out
npx remotion render Benchmark out/benchmark.mp4 --codec=h264 --crf=18 --log=warn
ls -la out/benchmark.mp4
