#!/usr/bin/env python3
"""Generates the Markdown report from an aggregated result file.

  python3 runner/report.py [label]   ->  reports/<label>.md and reports/REPORT.md
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"


def n(v, d=0):
    return "—" if v is None else f"{v:,.{d}f}"


def ms(v):
    if v is None:
        return "—"
    return f"{v:.3f}" if v < 1 else f"{v:.2f}" if v < 100 else f"{v:.0f}"


def cpu_count(spec):
    cpus = set()
    for part in str(spec).split(","):
        a, _, b = part.partition("-")
        cpus.update(range(int(a), int(b or a) + 1))
    return len(cpus)


def table(head, rows, align=None):
    align = align or ["l"] + ["r"] * (len(head) - 1)
    sep = ["---:" if a == "r" else "---" for a in align]
    lines = ["| " + " | ".join(head) + " |", "| " + " | ".join(sep) + " |"]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else (RESULTS / "LATEST").read_text().strip()
    d = json.loads((RESULTS / "aggregated" / f"{label}.json").read_text())
    env, cfg = d["environment"], d["environment"]["config"]
    fws = {f["id"]: f for f in d["frameworks"]}
    order = d["ranking"] + d["unranked"]
    hc = d["headline_concurrency"]
    concs = d["concurrency"]
    scs = d["scenarios"]
    q = fws.get("quadrant")
    out = []
    w = out.append

    w(f"# HTTP framework benchmark: quadrant_server vs. Axum, Rocket, Gin, Fastify, FastAPI, Laravel\n")
    w(f"Run `{label}`, started {env['timestamp_utc']} on one machine. Every number below was measured by "
      f"the automated runner in this repository; nothing is estimated. Raw oha output for every run is in "
      f"`results/raw/{label}/`.\n")

    # ── Headline ──
    w("## Overall ranking\n")
    w(f"Score = geometric mean of the median requests/s over all {len(scs)} scenarios × {len(concs)} "
      f"concurrency levels ({len(scs) * len(concs)} cells). Latency columns are the geometric mean over "
      f"scenarios at **{hc} connections**. Errors cover every measured request in every cell.\n")
    rows = []
    for fid in order:
        f = fws[fid]
        s = f["summary"]
        lat = s["latency_ms_headline"]
        rows.append([s.get("rank", "—"), f"**{f['name']}**" if fid.startswith("quadrant") else f["name"],
                     f["language"], n(s["rps_geomean"]), n(s["rps_peak"]), ms(lat["avg"]), ms(lat["p50"]),
                     ms(lat["p95"]), ms(lat["p99"]),
                     f"{n(s['failed_requests'])} ({s['error_pct']:.3f}%)" if s["error_pct"] is not None else "—",
                     n(s["cpu_pct_median"]), n(s["mem_idle_pss_mb"], 1), n(s["mem_peak_pss_mb"], 1)])
    w(table(["#", "Framework", "Lang", "Score (req/s)", "Peak req/s", "Avg ms", "P50 ms", "P95 ms", "P99 ms",
             "Failed requests", "CPU % (median)", "Idle MB", "Peak MB"], rows,
            ["r", "l", "l"] + ["r"] * 10))
    w("\nCPU %: 100 = one logical CPU; the server budget is "
      f"{cfg['workers_per_server']} logical CPUs ({cfg['workers_per_server'] * 100}%). Memory: PSS of the whole "
      "server process tree.\n")

    if q and q["summary"]["rps_geomean"]:
        qs = q["summary"]
        w("### Where quadrant_server stands\n")
        better = [fws[x]["name"] for x in d["ranking"] if fws[x]["summary"]["rps_geomean"] < qs["rps_geomean"]]
        faster = [fws[x]["name"] for x in d["ranking"] if fws[x]["summary"]["rps_geomean"] > qs["rps_geomean"]]
        w(f"- With `ServerEngine.quadrant`, quadrant_server ranks **#{qs['rank']} of {len(d['ranking'])}** "
          f"by overall throughput ({n(qs['rps_geomean'])} req/s geometric mean).")
        if faster:
            w(f"- Measured faster overall: {', '.join(faster)}.")
        if better:
            w(f"- Measured slower overall: {', '.join(better)}.")
        dio = fws.get("quadrant_dartio")
        if dio and dio["summary"]["rps_geomean"]:
            ratio = qs["rps_geomean"] / dio["summary"]["rps_geomean"]
            w(f"- The opt-in `ServerEngine.quadrant` engine delivered {ratio:.2f}× the throughput of the default "
              f"dart:io engine ({n(dio['summary']['rps_geomean'])} req/s, rank #{dio['summary'].get('rank', '—')}).")
        w("- Per scenario rank at c=%d: " % hc + ", ".join(
            f"{sc['name']} #{1 + sum(1 for x in d['ranking'] if (fws[x]['summary']['rps_by_scenario'][sc['id']] or 0) > (qs['rps_by_scenario'][sc['id']] or 0))}"
            for sc in scs) + ".")
        w(f"- Failed requests: {n(qs['failed_requests'])} of {n(qs['requests_attempted'])}. "
          f"Idle memory {n(qs['mem_idle_pss_mb'], 1)} MB, peak {n(qs['mem_peak_pss_mb'], 1)} MB.\n")

    # ── Per scenario ──
    w("## Throughput by scenario (successful req/s, median of runs)\n")
    for sc in scs:
        w(f"### {sc['name']} — `{sc['method']} {sc['path']}`\n")
        rows = []
        for fid in sorted(order, key=lambda x: -(fws[x]["summary"]["rps_by_scenario"].get(sc["id"]) or 0)):
            cells = fws[fid]["cells"].get(sc["id"], {})
            rows.append([fws[fid]["name"]] + [n(cells.get(str(c), {}).get("rps")) for c in concs] +
                        [ms(cells.get(str(hc), {}).get("latency_ms", {}).get("p99")),
                         n(max((cells[str(c)].get("rps_cv_pct") or 0 for c in concs if str(c) in cells), default=None), 1)])
        w(table(["Framework"] + [f"c={c}" for c in concs] + [f"P99 ms @c={hc}", "max CV %"], rows))
        w("")

    # ── Latency detail ──
    w(f"## Latency at {hc} connections (ms, median of runs; max = worst run)\n")
    for sc in scs:
        w(f"### {sc['name']}\n")
        rows = []
        for fid in order:
            lat = (fws[fid]["cells"].get(sc["id"], {}).get(str(hc)) or {}).get("latency_ms") or {}
            rows.append([fws[fid]["name"]] + [ms(lat.get(k)) for k in ["avg", "p50", "p90", "p95", "p99", "p999", "max"]])
        w(table(["Framework", "Avg", "P50", "P90", "P95", "P99", "P99.9", "Max"], rows))
        w("")

    w("## P99 latency by concurrency (ms, geometric mean over scenarios)\n")
    w(table(["Framework"] + [f"c={c}" for c in concs],
            [[fws[f]["name"]] + [ms(fws[f]["summary"]["p99_ms_by_concurrency"].get(str(c))) for c in concs]
             for f in order]))
    w("\n## Throughput by concurrency (req/s, geometric mean over scenarios)\n")
    w(table(["Framework"] + [f"c={c}" for c in concs],
            [[fws[f]["name"]] + [n(fws[f]["summary"]["rps_by_concurrency"].get(str(c))) for c in concs]
             for f in order]))

    # ── Errors & resources ──
    w("\n## Errors\n")
    rows = []
    for fid in order:
        f = fws[fid]
        non2xx = sum(c["non_2xx"] for s in f["cells"].values() for c in s.values())
        terr = sum(c["transport_errors"] for s in f["cells"].values() for c in s.values())
        kinds = {}
        for s in f["cells"].values():
            for c in s.values():
                for k, v in c["error_kinds"].items():
                    kinds[k] = kinds.get(k, 0) + v
                for k, v in c["status_codes"].items():
                    if not k.startswith("2"):
                        kinds[f"HTTP {k}"] = kinds.get(f"HTTP {k}", 0) + v
        detail = "; ".join(f"{k}: {v:,}" for k, v in sorted(kinds.items(), key=lambda kv: -kv[1])[:4]) or "none"
        bad_validation = {k: v for k, v in (f["validation"] or {}).items() if v}
        rows.append([f["name"], n(f["summary"]["requests_attempted"]), n(non2xx), n(terr),
                     f"{f['summary']['error_pct']:.4f}%" if f["summary"]["error_pct"] is not None else "—",
                     f["summary"]["failed_runs"], detail,
                     "; ".join(f["runner_errors"] + [f"{k}: {v}" for k, v in bad_validation.items()]) or "—"])
    w(table(["Framework", "Requests", "Non-2xx", "Transport errors", "Error %", "Failed runs", "Error kinds",
             "Runner / validation issues"], rows, ["l", "r", "r", "r", "r", "r", "l", "l"]))

    w("\n## Resource usage\n")
    rows = []
    for fid in order:
        f = fws[fid]
        cpu = [c["cpu_pct"] for s in f["cells"].values() for c in s.values() if c["cpu_pct"] is not None]
        loader = [c["loader_cpu_pct"] for s in f["cells"].values() for c in s.values() if c["loader_cpu_pct"]]
        rows.append([f["name"], n(min(cpu) if cpu else None), n(f["summary"]["cpu_pct_median"]),
                     n(max(cpu) if cpu else None), n(f["summary"]["mem_idle_pss_mb"], 1),
                     n(f["summary"]["mem_peak_pss_mb"], 1), n(max(loader) if loader else None)])
    w(table(["Framework", "CPU % min", "CPU % median", "CPU % max", "Idle PSS MB", "Peak PSS MB",
             "Max load-generator CPU %"], rows))
    server_n, loader_n = cpu_count(cfg["server_cpus"]), cpu_count(cfg["loader_cpus"])

    # ── Environment ──
    m, rt, pk = env["machine"], env["runtimes"], env["packages"]
    w("\n## Environment\n")
    w(table(["Item", "Value"], [
        ["Host", f"{m.get('host', 'local machine')}" + (f" ({m['runner_image']})" if m.get('runner_image') else "")],
        ["CPU", f"{m['cpu']} ({m['logical_cpus']} logical CPUs)"],
        ["Memory", f"{m['memory_gb']} GB"],
        ["OS / kernel", f"{m['os']} / {m['kernel']}"],
        ["CPU governor / platform profile", f"{m['cpu_governor']} / {m['platform_profile']}"],
        ["On AC power", {"1": "yes", "0": "no (battery)"}.get(m.get("power_source") or "", "unknown")],
        ["Server CPUs (taskset)", f"{cfg['server_cpus']} → {cfg['workers_per_server']} workers per framework"],
        ["Load-generator CPUs", cfg["loader_cpus"]],
        ["Load generator", f"{rt['oha']}: {cfg['load_generator']}"],
        ["Concurrency levels", ", ".join(map(str, concs))],
        ["Per cell", f"{cfg['warmup_s']} s warm-up (discarded) + {cfg['runs']} × {cfg['duration_s']} s measured runs"],
    ], ["l", "l"]))
    w("\n### Runtimes and package versions\n")
    w(table(["Component", "Version"], [[k, f"`{v}`"] for k, v in {**rt, **pk}.items()], ["l", "l"]))
    w("\n### Production configuration per framework\n")
    w(table(["Framework", "How it was run"], [[fws[f]["name"], fws[f]["mode"]] for f in order], ["l", "l"]))

    # ── Methodology & limitations ──
    if m.get("host", "").startswith("GitHub Actions"):
        host_limitation = """- **Shared cloud VM.** GitHub Actions hosted runners are virtual machines on shared hardware:
  vCPUs may be hyperthread siblings of other tenants, so expect more run-to-run noise (see the CV columns)
  and lower absolute numbers than on dedicated hardware. All frameworks were measured in the same job on
  the same VM, so they are comparable with each other, not with results from other machines.
"""
    else:
        host_limitation = """- **Local machine.** CPU frequency scaling, turbo and thermal throttling are not controlled (governor and
  platform profile are listed under Environment). The average server-CPU clock is recorded per run
  (`server_cpu_mhz` in the CSVs). Frameworks are measured sequentially, so slow drift (temperature,
  background activity) is not randomised away.
"""
    ratio = loader_n / server_n
    loader_ratio = ("the same number of CPUs as the server" if ratio == 1
                    else f"{ratio:g}× the server's CPUs")
    w(f"""
## Methodology

- All servers run on the same machine, one at a time; only one server process tree exists during its runs.
  Each server is pinned with `taskset` to the same CPU set and configured for the same number of
  workers/threads/isolates. The load generator and the runner are pinned to a disjoint CPU set.
- Every server implements the identical endpoints of `servers/SPEC.md` and is validated (status, body,
  content type, middleware header) before it is measured. A scenario that fails validation is not measured.
- For each scenario × concurrency cell: one discarded warm-up run, then the measured runs. Reported RPS is
  successful (2xx) responses ÷ run duration, median over runs. Non-2xx responses and transport errors are
  counted as failures and reported, never dropped.
- CPU = CPU time of the server's whole process tree (all workers) ÷ wall time, sampled from `/proc`.
  Memory = PSS summed over the process tree (shared pages counted once), sampled every 0.5 s.

## Limitations

{host_limitation}- **Loopback, single machine.** Client and server share one CPU package, memory bus, kernel network stack and
  thermal budget. Results show relative framework overhead, not network-bound production throughput.
- **Load-generator headroom.** oha is a closed-loop generator; for the fastest servers at low concurrency the
  client round-trip, not the server, can be the limit (see "Max load-generator CPU %"; the generator had
  {loader_n * 100}% available). Latency is closed-loop, so it is not corrected for coordinated omission.
- **Hello-world workloads.** No database, no I/O, tiny payloads: this measures framework and runtime overhead.
  Real applications are usually dominated by their own work.
- **Idiomatic, not identical, internals.** Middleware uses each framework's native mechanism (see SPEC.md):
  Rocket uses request guards and FastAPI uses dependencies because neither has per-route middleware. Default
  response headers differ (e.g. Rocket's Shield headers, `date`/`server` headers), so response sizes differ by
  a few dozen bytes.
- **Process models differ.** Fastify (node:cluster) and FastAPI (uvicorn) run separate processes; Laravel runs
  FrankenPHP worker threads under Octane, which recycles each worker after 500 requests (Octane's default).
  Laravel is served by the PHP embedded in FrankenPHP, not the system PHP CLI.
- **HTTP/1.1 only, no TLS.**
- **Small CPU budget.** {server_n} workers per server on {server_n} CPUs, with {loader_n} CPUs for the load
  generator ({loader_ratio}). Absolute numbers on more cores will be higher, and rankings between frameworks
  that scale differently could change.

## Reproduce

```bash
cd benchmark
./scripts/run_all.sh            # install tools, build, benchmark, aggregate, report, render video
./scripts/run_all.sh --quick    # 1 short run per cell: pipeline check only, not for publishing
```

See `README.md` for step-by-step commands and options.
""")
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    text = "\n".join(out)
    (reports / f"{label}.md").write_text(text)
    (reports / "REPORT.md").write_text(text)
    print(f"report -> {reports / label}.md and reports/REPORT.md")


if __name__ == "__main__":
    main()
