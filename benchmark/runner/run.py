#!/usr/bin/env python3
"""Runs the benchmark matrix: every framework x scenario x concurrency x run.

For each framework the server is started (pinned to --server-cpus with
taskset, in its own session), validated against servers/SPEC.md, then every
scenario/concurrency cell gets a discarded warm-up followed by --runs measured
oha runs (pinned to --loader-cpus). Only one server runs at a time.

Raw oha output and per-run resource samples are written to
results/raw/<label>/<framework>/<scenario>/c<conc>_run<n>.{oha,run}.json.
Nothing here estimates or fills in numbers: a cell that cannot be measured is
recorded as an error.

Usage: python3 runner/run.py [--quick] [--only quadrant,axum] [--label NAME]
"""
import argparse
import json
import os
import platform
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from frameworks import FRAMEWORKS, SCENARIOS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SERVERS = ROOT / "servers"
RAW = ROOT / "results" / "raw"
OHA = ROOT / ".tools" / "bin" / "oha"
CLK_TCK = os.sysconf("SC_CLK_TCK")
PAGE = os.sysconf("SC_PAGE_SIZE")


def log(msg):
    print(f"[{datetime.now():%H:%M:%S}] {msg}", flush=True)


def parse_cpus(spec):
    cpus = set()
    for part in spec.split(","):
        a, _, b = part.partition("-")
        cpus.update(range(int(a), int(b or a) + 1))
    return sorted(cpus)


# ─── /proc accounting ────────────────────────────────────────────────

def _stat(pid):
    with open(f"/proc/{pid}/stat") as f:
        return f.read().rsplit(")", 1)[1].split()


def session_pids(sid):
    """All live processes in session `sid` (the server and every child)."""
    pids = []
    for entry in os.listdir("/proc"):
        if entry.isdigit():
            try:
                f = _stat(entry)
                if int(f[3]) == sid and f[0] != "Z":  # zombies hold no resources
                    pids.append(int(entry))
            except (FileNotFoundError, ProcessLookupError, IndexError):
                pass
    return pids


def _pss_kb(pid):
    try:
        with open(f"/proc/{pid}/smaps_rollup") as f:
            for line in f:
                if line.startswith("Pss:"):
                    return int(line.split()[1])
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        pass
    return 0


def memory_snapshot(sid):
    pss = rss = 0
    pids = session_pids(sid)
    for pid in pids:
        try:
            rss += int(_stat(pid)[21]) * PAGE
        except (FileNotFoundError, ProcessLookupError):
            continue
        pss += _pss_kb(pid) * 1024
    return {"pss_mb": pss / 2**20, "rss_mb": rss / 2**20, "processes": len(pids)}


class Sampler(threading.Thread):
    """Samples CPU ticks, memory and CPU frequency of a server session."""

    def __init__(self, sid, cpus, interval=0.5):
        super().__init__(daemon=True)
        self.sid, self.cpus, self.interval = sid, cpus, interval
        self.first, self.last = {}, {}
        self.samples = []
        self.stop_event = threading.Event()
        self.t0 = time.monotonic()

    def _ticks(self):
        for pid in session_pids(self.sid):
            try:
                f = _stat(pid)
            except (FileNotFoundError, ProcessLookupError):
                continue
            t = int(f[11]) + int(f[12])
            self.first.setdefault(pid, t)
            self.last[pid] = t

    def _mhz(self):
        vals = []
        for c in self.cpus:
            try:
                with open(f"/sys/devices/system/cpu/cpu{c}/cpufreq/scaling_cur_freq") as f:
                    vals.append(int(f.read()) / 1000)
            except OSError:
                pass
        return sum(vals) / len(vals) if vals else None

    def run(self):
        self._ticks()
        while not self.stop_event.wait(self.interval):
            self._ticks()
            snap = memory_snapshot(self.sid)
            snap["t"] = round(time.monotonic() - self.t0, 3)
            snap["mhz"] = self._mhz()
            self.samples.append(snap)

    def finish(self):
        self._ticks()
        self.stop_event.set()
        self.join()
        elapsed = time.monotonic() - self.t0
        ticks = sum(self.last[p] - self.first[p] for p in self.last)
        cpu_pct = ticks / CLK_TCK / elapsed * 100
        pss = [s["pss_mb"] for s in self.samples] or [0]
        rss = [s["rss_mb"] for s in self.samples] or [0]
        mhz = [s["mhz"] for s in self.samples if s["mhz"]]
        return {
            "cpu_pct": cpu_pct,
            "cpu_pct_of_budget": cpu_pct / len(self.cpus),
            "mem_pss_peak_mb": max(pss),
            "mem_pss_avg_mb": sum(pss) / len(pss),
            "mem_rss_peak_mb": max(rss),
            "processes_max": max((s["processes"] for s in self.samples), default=0),
            "server_cpu_mhz_avg": sum(mhz) / len(mhz) if mhz else None,
            "samples": self.samples,
        }


# ─── Server lifecycle ────────────────────────────────────────────────

def port_open(port):
    with socket.socket() as s:
        s.settimeout(0.2)
        return s.connect_ex(("127.0.0.1", port)) == 0


def http(port, sc, timeout=5):
    url = f"http://127.0.0.1:{port}{sc['path']}"
    data = (SERVERS / sc["body"]).read_bytes() if sc.get("body") else None
    req = urllib.request.Request(url, data=data, method=sc["method"])
    for k, v in sc.get("headers", {}).items():
        req.add_header(k, v)
    if data:
        req.add_header("content-type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict((k.lower(), v) for k, v in r.headers.items()), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict((k.lower(), v) for k, v in e.headers.items()), e.read()


def expected(sc):
    payload = json.loads((SERVERS / "payload.json").read_text())
    return {
        "plaintext": "Hello, World!",
        "json": {"message": "Hello, World!"},
        "params": {"id": "12345"},
        "query": {"q": "benchmark", "page": 3, "limit": 25},
        "body": payload,
        "middleware": {"ok": True, "user": "bench"},
    }[sc["id"]]


def validate(port, sc):
    """Checks one endpoint against SPEC.md; returns an error string or None."""
    try:
        status, headers, body = http(port, sc)
    except Exception as e:  # noqa: BLE001
        return f"request failed: {e}"
    if status != 200:
        return f"status {status}"
    want = expected(sc)
    ctype = headers.get("content-type", "")
    if isinstance(want, str):
        if body.decode() != want or not ctype.startswith("text/plain"):
            return f"unexpected body/content-type: {body[:80]!r} {ctype}"
    else:
        if "json" not in ctype:
            return f"content-type {ctype}"
        if json.loads(body) != want:
            return f"unexpected body: {body[:120]!r}"
    if sc["id"] == "middleware" and headers.get("x-request-id") != "bench-42":
        return "missing x-request-id response header"
    return None


class Server:
    def __init__(self, fw, port, cpus, workers, logdir):
        self.fw, self.port, self.cpus, self.workers = fw, port, cpus, workers
        self.logfile = open(logdir / "server.log", "wb")

    def _fmt(self, s):
        return s.replace("{workers}", str(self.workers)).replace("{port}", str(self.port))

    def start(self, timeout=120):
        if port_open(self.port):
            raise RuntimeError(f"port {self.port} already in use before starting {self.fw['id']}")
        env = dict(os.environ)
        env.update({k: self._fmt(v) for k, v in self.fw["env"].items()})
        env["PORT"] = str(self.port)
        cmd = ["taskset", "-c", ",".join(map(str, self.cpus))] + [self._fmt(c) for c in self.fw["cmd"]]
        self.proc = subprocess.Popen(cmd, cwd=SERVERS / self.fw["cwd"], env=env,
                                     stdout=self.logfile, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, start_new_session=True)
        self.sid = self.proc.pid
        deadline = time.monotonic() + timeout
        probe = SCENARIOS[0]
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"{self.fw['id']} exited with {self.proc.returncode}; see server.log")
            try:
                if http(self.port, probe, timeout=1)[0] == 200:
                    time.sleep(3)  # let multi-process servers bring up every worker
                    return
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.25)
        raise RuntimeError(f"{self.fw['id']} not ready after {timeout}s")

    def stop(self):
        for sig, wait in ((signal.SIGTERM, 10), (signal.SIGKILL, 5)):
            pids = session_pids(self.sid)
            if not pids:
                break
            for pid in pids:
                try:
                    os.kill(pid, sig)
                except ProcessLookupError:
                    pass
            end = time.monotonic() + wait
            while time.monotonic() < end and (self.proc.poll() is None or session_pids(self.sid)):
                time.sleep(0.2)
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        end = time.monotonic() + 30
        while port_open(self.port) and time.monotonic() < end:
            time.sleep(0.2)
        self.logfile.close()


# ─── Load generation ─────────────────────────────────────────────────

def oha(port, sc, conc, seconds, loader_cpus, out_path):
    cmd = ["taskset", "-c", ",".join(map(str, loader_cpus)), str(OHA),
           "-z", f"{seconds}s", "-c", str(conc), "-w", "--disable-compression", "--no-tui", "--output-format", "json",
           "-m", sc["method"]]
    for k, v in sc.get("headers", {}).items():
        cmd += ["-H", f"{k}: {v}"]
    if sc.get("body"):
        cmd += ["-D", str(SERVERS / sc["body"]), "-T", "application/json"]
    cmd.append(f"http://127.0.0.1:{port}{sc['path']}")
    with open(out_path, "wb") as out:
        p = subprocess.Popen(cmd, stdout=out, stderr=subprocess.PIPE)
        _, status, ru = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        err = p.stderr.read().decode(errors="replace")
    return p.returncode, err, (ru.ru_utime + ru.ru_stime), cmd


def summarize_oha(d, wall):
    codes = {k: int(v) for k, v in d.get("statusCodeDistribution", {}).items()}
    errors = {k: int(v) for k, v in d.get("errorDistribution", {}).items()}
    ok = sum(v for k, v in codes.items() if k.startswith("2"))
    responses = sum(codes.values())
    conn_errors = sum(errors.values())
    attempts = responses + conn_errors
    s, lp = d["summary"], d.get("latencyPercentiles", {})
    ms = lambda v: None if v is None else v * 1000  # noqa: E731
    return {
        "duration_s": s["total"],
        "wall_s": wall,
        "requests_attempted": attempts,
        "responses": responses,
        "success_2xx": ok,
        "non_2xx": responses - ok,
        "transport_errors": conn_errors,
        "error_pct": (attempts - ok) / attempts * 100 if attempts else 100.0,
        "rps": ok / s["total"] if s["total"] else 0.0,
        "status_codes": codes,
        "error_kinds": errors,
        "latency_ms": {
            "min": ms(s.get("fastest")), "avg": ms(s.get("average")),
            "p50": ms(lp.get("p50")), "p90": ms(lp.get("p90")), "p95": ms(lp.get("p95")),
            "p99": ms(lp.get("p99")), "p999": ms(lp.get("p99.9")), "max": ms(s.get("slowest")),
        },
        "bytes_per_response": s.get("sizePerRequest"),
    }


# ─── Environment record ──────────────────────────────────────────────

def sh(cmd, cwd=None):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd,
                              timeout=60).stdout.strip() or None
    except Exception:  # noqa: BLE001
        return None


def lock_version(path, pattern):
    try:
        m = re.search(pattern, Path(path).read_text(), re.S)
        return m.group(1) if m else None
    except OSError:
        return None


def environment(args):
    S = SERVERS
    go = ROOT / ".tools" / "go" / "bin" / "go"
    composer_lock = (S / "laravel" / "composer.lock")
    pkgs = {}
    if composer_lock.exists():
        for p in json.loads(composer_lock.read_text())["packages"]:
            pkgs[p["name"]] = p["version"]
    py = S / "fastapi" / ".venv" / "bin" / "python"
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "machine": {
            "host": ("GitHub Actions hosted runner (shared VM)" if os.environ.get("GITHUB_ACTIONS")
                     else "local machine"),
            "runner_image": (f"{os.environ.get('ImageOS', '')} {os.environ.get('ImageVersion', '')}".strip()
                             or None),
            "cpu": sh("lscpu | sed -n 's/^Model name: *//p'"),
            "logical_cpus": os.cpu_count(),
            "topology": sh("lscpu -e=CPU,CORE,MAXMHZ"),
            "memory_gb": round(os.sysconf("SC_PHYS_PAGES") * PAGE / 2**30, 1),
            "kernel": platform.release(),
            "os": sh(". /etc/os-release && echo $PRETTY_NAME"),
            "cpu_governor": sh("cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor"),
            "platform_profile": sh("cat /sys/firmware/acpi/platform_profile"),
            "power_source": sh("cat /sys/class/power_supply/A*/online 2>/dev/null | head -1"),
            "somaxconn": sh("cat /proc/sys/net/core/somaxconn"),
            "nofile_limit": sh("ulimit -n"),
        },
        "runtimes": {
            "dart": sh("dart --version 2>&1"),
            "rustc": sh("rustc --version"),
            "go": sh(f"{go} version") if go.exists() else sh("go version"),
            "node": sh("node --version"),
            "python": sh(f"{py} --version"),
            "php_cli": sh("php -r 'echo PHP_VERSION;'"),
            "frankenphp": sh("./frankenphp version", cwd=S / "laravel"),
            "oha": sh(f"{OHA} --version"),
        },
        "packages": {
            "quadrant_server": lock_version(S / "quadrant/pubspec.lock",
                                            r"quadrant_server:.*?version: \"([^\"]+)\""),
            "axum": lock_version(S / "axum/Cargo.lock", r'name = "axum"\nversion = "([^"]+)"'),
            "tokio": lock_version(S / "axum/Cargo.lock", r'name = "tokio"\nversion = "([^"]+)"'),
            "rocket": lock_version(S / "rocket/Cargo.lock", r'name = "rocket"\nversion = "([^"]+)"'),
            "gin": lock_version(S / "gin/go.mod", r"github.com/gin-gonic/gin v(\S+)"),
            "fastify": lock_version(S / "fastify/node_modules/fastify/package.json",
                                    r'"version": "([^"]+)"'),
            "fastapi": sh(f"{py} -c 'import fastapi;print(fastapi.__version__)'"),
            "uvicorn": sh(f"{py} -c 'import uvicorn;print(uvicorn.__version__)'"),
            "starlette": sh(f"{py} -c 'import starlette;print(starlette.__version__)'"),
            "laravel/framework": pkgs.get("laravel/framework"),
            "laravel/octane": pkgs.get("laravel/octane"),
        },
        "config": {
            "server_cpus": args.server_cpus,
            "loader_cpus": args.loader_cpus,
            "workers_per_server": len(parse_cpus(args.server_cpus)),
            "concurrency": args.concurrency,
            "runs": args.runs,
            "duration_s": args.duration,
            "warmup_s": args.warmup,
            "cooldown_s": args.cooldown,
            "load_generator": "oha closed-loop, HTTP/1.1 keep-alive, -w (in-flight requests at the "
                              "deadline are awaited, not counted as errors)",
            "frameworks": {f["id"]: f["mode"].replace("{workers}", str(len(parse_cpus(args.server_cpus))))
                           for f in FRAMEWORKS},
        },
    }


# ─── Main ────────────────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--label", default=datetime.now().strftime("%Y%m%d-%H%M%S"))
    ap.add_argument("--only", help="comma-separated framework ids")
    ap.add_argument("--scenarios", help="comma-separated scenario ids")
    ap.add_argument("--concurrency", default="10,50,100,250,500")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--duration", type=int, default=6, help="seconds per measured run")
    ap.add_argument("--warmup", type=int, default=3, help="seconds of discarded warm-up per cell")
    ap.add_argument("--cooldown", type=float, default=1.0, help="seconds idle between runs")
    ap.add_argument("--server-cpus", default="0-3")
    ap.add_argument("--loader-cpus", default="4-15")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--quick", action="store_true", help="1 run x 2 s, 1 s warm-up (pipeline check only)")
    args = ap.parse_args()
    if args.quick:
        args.runs, args.duration, args.warmup = 1, 2, 1
    args.concurrency = [int(c) for c in args.concurrency.split(",")]

    if not OHA.exists():
        sys.exit("oha missing: run scripts/install_tools.sh")
    server_cpus, loader_cpus = parse_cpus(args.server_cpus), parse_cpus(args.loader_cpus)
    if set(server_cpus) & set(loader_cpus):
        sys.exit("server and loader CPU sets overlap")
    os.sched_setaffinity(0, loader_cpus)  # keep the runner itself off the server's CPUs

    fws = [f for f in FRAMEWORKS if not args.only or f["id"] in args.only.split(",")]
    scs = [s for s in SCENARIOS if not args.scenarios or s["id"] in args.scenarios.split(",")]
    out = RAW / args.label
    out.mkdir(parents=True, exist_ok=True)
    meta = environment(args)
    meta["frameworks"] = [f["id"] for f in fws]
    meta["scenarios"] = [s["id"] for s in scs]
    (out / "environment.json").write_text(json.dumps(meta, indent=2))
    cells = len(fws) * len(scs) * len(args.concurrency)
    est = cells * (args.warmup + args.runs * (args.duration + args.cooldown + 0.5)) / 60
    log(f"label={args.label}: {len(fws)} frameworks x {len(scs)} scenarios x {len(args.concurrency)} "
        f"concurrency levels x {args.runs} runs (~{est:.0f} min)")

    status = {}
    for fw in fws:
        fdir = out / fw["id"]
        fdir.mkdir(exist_ok=True)
        server = Server(fw, args.port, server_cpus, len(server_cpus), fdir)
        fstatus = {"started": False, "validation": {}, "errors": []}
        status[fw["id"]] = fstatus
        try:
            log(f"{fw['id']}: starting")
            server.start()
            fstatus["started"] = True
            time.sleep(1)
            fstatus["idle_memory"] = memory_snapshot(server.sid)
            for sc in scs:
                fstatus["validation"][sc["id"]] = validate(args.port, sc)
            log(f"{fw['id']}: idle PSS {fstatus['idle_memory']['pss_mb']:.1f} MB, "
                f"validation {fstatus['validation']}")
            for sc in scs:
                if fstatus["validation"][sc["id"]]:
                    log(f"{fw['id']}/{sc['id']}: SKIPPED, response does not match spec")
                    continue
                sdir = fdir / sc["id"]
                sdir.mkdir(exist_ok=True)
                for conc in args.concurrency:
                    rc, err, _, _ = oha(args.port, sc, conc, args.warmup, loader_cpus, sdir / f"c{conc}_warmup.oha.json")
                    if rc != 0:
                        fstatus["errors"].append(f"{sc['id']} c{conc} warm-up: oha exit {rc}: {err[-300:]}")
                    for run in range(1, args.runs + 1):
                        time.sleep(args.cooldown)
                        raw_path = sdir / f"c{conc}_run{run}.oha.json"
                        sampler = Sampler(server.sid, server_cpus)
                        sampler.start()
                        t0 = time.monotonic()
                        rc, err, loader_cpu_s, cmd = oha(args.port, sc, conc, args.duration, loader_cpus, raw_path)
                        wall = time.monotonic() - t0
                        res = sampler.finish()
                        rec = {"framework": fw["id"], "scenario": sc["id"], "concurrency": conc, "run": run,
                               "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                               "oha_cmd": cmd, "oha_exit": rc}
                        if rc != 0:
                            rec["error"] = err[-1000:]
                        else:
                            rec.update(summarize_oha(json.loads(raw_path.read_text()), wall))
                        alive = server.proc.poll() is None
                        rec["server_alive_after"] = alive
                        rec["loader_cpu_pct"] = loader_cpu_s / wall * 100
                        rec["resources"] = res
                        (sdir / f"c{conc}_run{run}.run.json").write_text(json.dumps(rec, indent=1))
                        lat = rec.get("latency_ms", {})
                        log(f"{fw['id']:16} {sc['id']:10} c={conc:<4} run {run}: "
                            f"{rec.get('rps', 0):>10,.0f} req/s  p99 {lat.get('p99') or 0:8.2f} ms  "
                            f"err {rec.get('error_pct', 100):.2f}%  cpu {res['cpu_pct']:.0f}%  "
                            f"pss {res['mem_pss_peak_mb']:.0f} MB  loader {rec['loader_cpu_pct']:.0f}%")
                        if not alive:
                            raise RuntimeError("server died during the run")
        except Exception as e:  # noqa: BLE001
            fstatus["errors"].append(str(e))
            log(f"{fw['id']}: ERROR {e}")
        finally:
            server.stop()
            (out / "status.json").write_text(json.dumps(status, indent=2))
            time.sleep(3)
    (out / "status.json").write_text(json.dumps(status, indent=2))
    latest = RAW.parent / "LATEST"
    latest.write_text(args.label + "\n")
    log(f"done: {out}")


if __name__ == "__main__":
    main()
