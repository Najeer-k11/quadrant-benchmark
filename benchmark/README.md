# quadrant_server HTTP benchmark

Benchmarks [`quadrant_server`](https://pub.dev/packages/quadrant_server) (Dart) against Axum and Rocket
(Rust), Gin (Go), Fastify (Node.js), FastAPI (Python) and Laravel (PHP) using identical endpoints, the
same CPU budget and the same load generator. Then it renders an animated summary video from the measured
data.

`quadrant_server` is measured twice: on the opt-in `ServerEngine.quadrant` engine and on the default
dart:io engine. It is used unmodified from pub.dev (version pinned in `servers/quadrant/pubspec.lock`).

```
benchmark/
  servers/     one production-mode app per framework + SPEC.md (endpoint contract) + payload.json
  runner/      frameworks.py (how each server runs), run.py, aggregate.py, report.py
  scripts/     install_tools.sh, build_all.sh, run_all.sh, render_video.sh
  results/     raw/<label>/ (every oha output + resource samples), aggregated/<label>.json|csv
  reports/     REPORT.md (latest) and <label>.md
  animation/   Remotion + React + TypeScript video, out/benchmark.mp4
```

## Scenarios

The scenarios are plain text, JSON, path parameter, query parameters, JSON request body (parse and
echo), and a route with two middleware layers (request id + bearer auth with request context).
`servers/SPEC.md` has the exact contract. Each scenario runs at **10, 50, 100, 250 and 500
concurrent keep-alive connections**. Every cell gets a discarded warm-up, then 3 measured runs.
The runner validates each server against the contract before measuring it.

Collected per run: successful req/s, average/P50/P90/P95/P99/P99.9/max latency, non-2xx responses,
transport errors, server CPU (whole process tree), server memory (PSS of the process tree),
load-generator CPU, and server CPU clock.

## Run it on GitHub Actions

Run the **Benchmark** workflow (Actions tab → Benchmark → Run workflow, or
`gh workflow run benchmark.yml`). It installs every toolchain and builds and benchmarks all
servers. Then it aggregates the results, writes the report and renders the video. Finally it commits
`benchmark/results`, `benchmark/reports` and `benchmark/animation/out/benchmark.mp4` back to the
repository and uploads them as an artifact. The report also appears on the run's summary page.

On the standard 4-vCPU runner, servers get vCPUs 0-1 (2 workers each) and oha gets vCPUs 2-3.

## Run it locally

Prerequisites: Linux with `taskset`, Dart ≥ 3, Rust (cargo), Node.js ≥ 20, Python 3 with `uv`
(or `venv`+`pip`), and PHP ≥ 8.2 with the `mbstring`, `xml`, `ctype`, `tokenizer` and `fileinfo`
extensions. `install_tools.sh` downloads oha, Go and Composer into `.tools/` if they are missing.
The Laravel build downloads the FrankenPHP binary.

```bash
cd benchmark
./scripts/run_all.sh                        # everything (about 100 min for the full matrix)
./scripts/run_all.sh --quick                # 1 x 2 s per cell: checks the pipeline, not for publishing
./scripts/run_all.sh --runs 2 --duration 5  # shorter full matrix
./scripts/run_all.sh --only quadrant,axum --scenarios json,body --concurrency 100,500
SERVER_CPUS=0-3 LOADER_CPUS=4-15 ./scripts/run_all.sh
```

Individual stages:

```bash
./scripts/install_tools.sh && ./scripts/build_all.sh
python3 runner/run.py --label mylabel [options]   # writes results/raw/mylabel/
python3 runner/aggregate.py mylabel               # results/aggregated/mylabel{.json,_cells.csv,_runs.csv}
python3 runner/report.py mylabel                  # reports/mylabel.md + reports/REPORT.md
./scripts/render_video.sh                         # animation/out/benchmark.mp4
(cd animation && npx remotion studio)             # preview the video interactively
```

To check one server by hand, start it (for example `cd servers/quadrant && ENGINE=quadrant ./server`)
and run `servers/smoke.sh`.

## Fairness rules

- One server runs at a time. Every server is pinned to the same CPUs with the same number of
  workers, and the load generator is pinned to disjoint CPUs.
- Every framework runs in its documented production mode with logging off (see
  `runner/frameworks.py`). No framework gets special tuning, and `quadrant_server` is not modified.
- Failed requests (non-2xx and transport errors) are counted and reported, never dropped. RPS
  counts only 2xx responses.
- The video reads only `animation/public/benchmark.json`, which `aggregate.py` copies from the
  measured results.

The generated report lists the limitations of this benchmark, for example loopback networking,
hello-world workloads and shared-VM noise.
