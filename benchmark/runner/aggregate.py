#!/usr/bin/env python3
"""Normalises raw run records into aggregated JSON and CSV.

  python3 runner/aggregate.py [label]      (default: results/LATEST)

Reads   results/raw/<label>/**/c*_run*.run.json (+ environment.json, status.json)
Writes  results/aggregated/<label>.json        everything, nested
        results/aggregated/<label>_cells.csv   one row per framework/scenario/concurrency
        results/aggregated/<label>_runs.csv    one row per measured run
        results/benchmark.json                 copy of the aggregated JSON (latest)
        animation/public/benchmark.json        data source for the video

Every number is computed from measured runs. Cells with no successful
measurement are kept with `rps: null` and their errors, never filled in.
"""
import csv
import json
import math
import shutil
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frameworks import FRAMEWORKS, SCENARIOS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
HEADLINE_CONCURRENCY = 100  # used for the per-scenario and latency summaries
LAT_KEYS = ["min", "avg", "p50", "p90", "p95", "p99", "p999", "max"]


def median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def geomean(xs):
    xs = [x for x in xs if x]
    return math.exp(sum(math.log(x) for x in xs) / len(xs)) if xs else None


def load_runs(raw):
    runs = []
    for p in sorted(raw.glob("*/*/c*_run*.run.json")):
        runs.append(json.loads(p.read_text()))
    return runs


def aggregate_cell(runs):
    ok = [r for r in runs if r.get("oha_exit") == 0 and "rps" in r]
    attempted = sum(r.get("requests_attempted", 0) for r in ok)
    success = sum(r.get("success_2xx", 0) for r in ok)
    rps = [r["rps"] for r in ok]
    cell = {
        "runs": len(runs),
        "runs_ok": len(ok),
        "rps": median(rps),
        "rps_min": min(rps) if rps else None,
        "rps_max": max(rps) if rps else None,
        "rps_stdev": statistics.stdev(rps) if len(rps) > 1 else 0.0 if rps else None,
        "requests_attempted": attempted,
        "success_2xx": success,
        "non_2xx": sum(r.get("non_2xx", 0) for r in ok),
        "transport_errors": sum(r.get("transport_errors", 0) for r in ok),
        "failed_runs": len(runs) - len(ok),
        "error_pct": (attempted - success) / attempted * 100 if attempted else None,
        "latency_ms": {k: median(r["latency_ms"][k] for r in ok) for k in LAT_KEYS},
        "cpu_pct": median(r["resources"]["cpu_pct"] for r in runs),
        "mem_pss_peak_mb": max((r["resources"]["mem_pss_peak_mb"] for r in runs), default=None),
        "mem_pss_avg_mb": median(r["resources"]["mem_pss_avg_mb"] for r in runs),
        "mem_rss_peak_mb": max((r["resources"]["mem_rss_peak_mb"] for r in runs), default=None),
        "loader_cpu_pct": median(r.get("loader_cpu_pct") for r in runs),
        "server_cpu_mhz_avg": median(r["resources"].get("server_cpu_mhz_avg") for r in runs),
        "status_codes": {},
        "error_kinds": {},
    }
    # Worst-case latency is the max over runs, not the median of maxima.
    if ok:
        cell["latency_ms"]["max"] = max(r["latency_ms"]["max"] for r in ok)
    if cell["rps"]:
        cell["rps_cv_pct"] = (cell["rps_stdev"] or 0) / cell["rps"] * 100
    for r in ok:
        for k, v in r.get("status_codes", {}).items():
            cell["status_codes"][k] = cell["status_codes"].get(k, 0) + v
        for k, v in r.get("error_kinds", {}).items():
            cell["error_kinds"][k] = cell["error_kinds"].get(k, 0) + v
    return cell


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else (RESULTS / "LATEST").read_text().strip()
    raw = RESULTS / "raw" / label
    env = json.loads((raw / "environment.json").read_text())
    status = json.loads((raw / "status.json").read_text()) if (raw / "status.json").exists() else {}
    runs = load_runs(raw)
    concs = env["config"]["concurrency"]
    fw_ids = env["frameworks"]
    sc_ids = env["scenarios"]
    head_c = HEADLINE_CONCURRENCY if HEADLINE_CONCURRENCY in concs else concs[len(concs) // 2]

    by_cell = {}
    for r in runs:
        by_cell.setdefault((r["framework"], r["scenario"], r["concurrency"]), []).append(r)

    fw_meta = {f["id"]: f for f in FRAMEWORKS}
    sc_meta = {s["id"]: s for s in SCENARIOS}
    frameworks = []
    for fid in fw_ids:
        f = fw_meta[fid]
        st = status.get(fid, {})
        cells = {}
        for sid in sc_ids:
            cells[sid] = {}
            for c in concs:
                rs = by_cell.get((fid, sid, c))
                if rs:
                    cells[sid][str(c)] = aggregate_cell(rs)
        all_cells = [cell for s in cells.values() for cell in s.values()]
        measured = [c for c in all_cells if c["rps"]]
        expected_cells = len(sc_ids) * len(concs)
        head = [cells[s].get(str(head_c)) for s in sc_ids if cells[s].get(str(head_c))]
        attempted = sum(c["requests_attempted"] for c in all_cells)
        success = sum(c["success_2xx"] for c in all_cells)
        summary = {
            "cells_measured": len(measured),
            "cells_expected": expected_cells,
            "complete": len(measured) == expected_cells,
            # Overall throughput score: geometric mean of the median RPS of every cell.
            "rps_geomean": geomean(c["rps"] for c in measured) if len(measured) == expected_cells else None,
            "rps_peak": max((c["rps"] for c in measured), default=None),
            "rps_by_scenario": {s: cells[s].get(str(head_c), {}).get("rps") for s in sc_ids},
            "rps_peak_by_scenario": {s: max((c["rps"] for c in cells[s].values() if c["rps"]), default=None)
                                     for s in sc_ids},
            "latency_ms_headline": {k: geomean(c["latency_ms"][k] for c in head) for k in LAT_KEYS},
            "latency_ms_by_scenario": {s: cells[s].get(str(head_c), {}).get("latency_ms") for s in sc_ids},
            "p99_ms_by_concurrency": {str(c): geomean(cells[s][str(c)]["latency_ms"]["p99"]
                                                      for s in sc_ids if str(c) in cells[s])
                                      for c in concs},
            "rps_by_concurrency": {str(c): geomean(cells[s][str(c)]["rps"] for s in sc_ids if str(c) in cells[s])
                                   for c in concs},
            "requests_attempted": attempted,
            "success_2xx": success,
            "failed_requests": attempted - success,
            "error_pct": (attempted - success) / attempted * 100 if attempted else None,
            "failed_runs": sum(c["failed_runs"] for c in all_cells),
            "cpu_pct_median": median(c["cpu_pct"] for c in all_cells),
            "mem_idle_pss_mb": st.get("idle_memory", {}).get("pss_mb"),
            "mem_peak_pss_mb": max((c["mem_pss_peak_mb"] for c in all_cells if c["mem_pss_peak_mb"]), default=None),
            "max_rps_cv_pct": max((c.get("rps_cv_pct", 0) for c in measured), default=None),
        }
        frameworks.append({
            "id": fid, "name": f["name"], "label": f["label"], "language": f["language"],
            "color": f["color"], "mode": env["config"]["frameworks"].get(fid),
            "started": st.get("started"), "validation": st.get("validation"),
            "runner_errors": st.get("errors", []),
            "summary": summary, "cells": cells,
        })

    ranked = sorted([f for f in frameworks if f["summary"]["rps_geomean"]],
                    key=lambda f: -f["summary"]["rps_geomean"])
    for i, f in enumerate(ranked, 1):
        f["summary"]["rank"] = i
    out = {
        "label": label,
        "environment": env,
        "headline_concurrency": head_c,
        "concurrency": concs,
        "scenarios": [{"id": s, "name": sc_meta[s]["name"], "method": sc_meta[s]["method"],
                       "path": sc_meta[s]["path"]} for s in sc_ids],
        "ranking": [f["id"] for f in ranked],
        "unranked": [f["id"] for f in frameworks if not f["summary"]["rps_geomean"]],
        "frameworks": frameworks,
        "notes": {
            "rps": "successful (2xx) responses per second; median of the measured runs of a cell",
            "rps_geomean": "geometric mean of the per-cell median RPS over every scenario x concurrency cell",
            "latency": "oha closed-loop latency, median over runs (max = worst over runs); "
                       f"headline values are the geometric mean over scenarios at c={head_c}",
            "memory": "PSS summed over the server's whole process tree (shared pages counted once)",
            "cpu_pct": "CPU time of the server process tree / wall time; 100% = one logical CPU",
        },
    }
    agg = RESULTS / "aggregated"
    agg.mkdir(exist_ok=True)
    (agg / f"{label}.json").write_text(json.dumps(out, indent=1))

    with open(agg / f"{label}_cells.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["framework", "language", "scenario", "concurrency", "runs_ok", "rps_median", "rps_min",
                    "rps_max", "rps_cv_pct", "requests_attempted", "success_2xx", "non_2xx",
                    "transport_errors", "error_pct"] + [f"lat_{k}_ms" for k in LAT_KEYS] +
                   ["server_cpu_pct", "mem_pss_peak_mb", "mem_rss_peak_mb", "loader_cpu_pct", "server_cpu_mhz"])
        for f in frameworks:
            for sid, by_c in f["cells"].items():
                for c, cell in by_c.items():
                    w.writerow([f["id"], f["language"], sid, c, cell["runs_ok"], cell["rps"], cell["rps_min"],
                                cell["rps_max"], cell.get("rps_cv_pct"), cell["requests_attempted"],
                                cell["success_2xx"], cell["non_2xx"], cell["transport_errors"], cell["error_pct"]] +
                               [cell["latency_ms"][k] for k in LAT_KEYS] +
                               [cell["cpu_pct"], cell["mem_pss_peak_mb"], cell["mem_rss_peak_mb"],
                                cell["loader_cpu_pct"], cell["server_cpu_mhz_avg"]])

    with open(agg / f"{label}_runs.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["framework", "scenario", "concurrency", "run", "started_at", "oha_exit", "duration_s",
                    "requests_attempted", "success_2xx", "non_2xx", "transport_errors", "error_pct", "rps"] +
                   [f"lat_{k}_ms" for k in LAT_KEYS] +
                   ["server_cpu_pct", "mem_pss_peak_mb", "loader_cpu_pct", "server_cpu_mhz", "server_alive_after"])
        for r in sorted(runs, key=lambda r: (fw_ids.index(r["framework"]), sc_ids.index(r["scenario"]),
                                             r["concurrency"], r["run"])):
            lat = r.get("latency_ms", {})
            w.writerow([r["framework"], r["scenario"], r["concurrency"], r["run"], r["started_at"], r["oha_exit"],
                        r.get("duration_s"), r.get("requests_attempted"), r.get("success_2xx"), r.get("non_2xx"),
                        r.get("transport_errors"), r.get("error_pct"), r.get("rps")] +
                       [lat.get(k) for k in LAT_KEYS] +
                       [r["resources"]["cpu_pct"], r["resources"]["mem_pss_peak_mb"], r.get("loader_cpu_pct"),
                        r["resources"].get("server_cpu_mhz_avg"), r.get("server_alive_after")])

    shutil.copy(agg / f"{label}.json", RESULTS / "benchmark.json")
    anim = ROOT / "animation" / "public"
    anim.mkdir(parents=True, exist_ok=True)
    shutil.copy(agg / f"{label}.json", anim / "benchmark.json")
    print(f"aggregated {len(runs)} runs -> {agg / label}.json, _cells.csv, _runs.csv")
    for f in ranked:
        s = f["summary"]
        print(f"  #{s['rank']} {f['name']:28} geomean {s['rps_geomean']:>10,.0f} req/s  "
              f"p99@c{head_c} {s['latency_ms_headline']['p99']:.2f} ms  errors {s['error_pct']:.3f}%")
    for fid in out["unranked"]:
        print(f"  unranked: {fid} (incomplete: see status.json)")


if __name__ == "__main__":
    main()
