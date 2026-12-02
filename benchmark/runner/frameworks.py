"""Benchmark targets: how to start each server in production mode.

Every command is run from benchmark/servers/<cwd>, pinned to SERVER_CPUS with
taskset, in its own session so the runner can account for (and kill) the whole
process tree. `{workers}` is replaced by the worker count (= number of server
CPUs) so every framework gets the same parallelism.
"""

FRAMEWORKS = [
    {
        "id": "quadrant",
        "name": "quadrant_server",
        "label": "quadrant_server (ServerEngine.quadrant)",
        "language": "Dart",
        "color": "#22D3EE",
        "cwd": "quadrant",
        "cmd": ["./server"],
        "env": {"ENGINE": "quadrant", "WORKERS": "{workers}"},
        "mode": "dart compile exe; QuadrantCluster with {workers} isolates; ServerEngine.quadrant",
    },
    {
        "id": "quadrant_dartio",
        "name": "quadrant_server (dart:io)",
        "label": "quadrant_server (default dart:io engine)",
        "language": "Dart",
        "color": "#0E7490",
        "cwd": "quadrant",
        "cmd": ["./server"],
        "env": {"ENGINE": "dartio", "WORKERS": "{workers}"},
        "mode": "dart compile exe; QuadrantCluster with {workers} isolates; default ServerEngine.dartIo",
    },
    {
        "id": "axum",
        "name": "Axum",
        "label": "Axum",
        "language": "Rust",
        "color": "#F97316",
        "cwd": "axum",
        "cmd": ["../.cargo-target/release/bench-axum"],
        "env": {"WORKERS": "{workers}"},
        "mode": "cargo --release (lto=fat, codegen-units=1); tokio multi-thread, {workers} worker threads",
    },
    {
        "id": "rocket",
        "name": "Rocket",
        "label": "Rocket",
        "language": "Rust",
        "color": "#EF4444",
        "cwd": "rocket",
        "cmd": ["../.cargo-target/release/bench-rocket"],
        "env": {"ROCKET_PROFILE": "release", "ROCKET_WORKERS": "{workers}", "ROCKET_LOG_LEVEL": "off"},
        "mode": "cargo --release (lto=fat, codegen-units=1); release profile, {workers} workers, logging off",
    },
    {
        "id": "gin",
        "name": "Gin",
        "label": "Gin",
        "language": "Go",
        "color": "#38BDF8",
        "cwd": "gin",
        "cmd": ["./server"],
        "env": {"WORKERS": "{workers}", "GIN_MODE": "release"},
        "mode": "go build; gin.ReleaseMode, gin.New() + Recovery, GOMAXPROCS={workers}",
    },
    {
        "id": "fastify",
        "name": "Fastify",
        "label": "Fastify",
        "language": "Node.js",
        "color": "#A3E635",
        "cwd": "fastify",
        "cmd": ["node", "server.js"],
        "env": {"WORKERS": "{workers}", "NODE_ENV": "production"},
        "mode": "node:cluster with {workers} workers, logger off",
    },
    {
        "id": "fastapi",
        "name": "FastAPI",
        "label": "FastAPI",
        "language": "Python",
        "color": "#10B981",
        "cwd": "fastapi",
        "cmd": [".venv/bin/uvicorn", "app:app", "--host", "127.0.0.1", "--port", "{port}",
                "--workers", "{workers}", "--loop", "uvloop", "--http", "httptools",
                "--no-access-log", "--log-level", "warning"],
        "env": {},
        "mode": "uvicorn --workers {workers} --loop uvloop --http httptools --no-access-log",
    },
    {
        "id": "laravel",
        "name": "Laravel",
        "label": "Laravel (Octane + FrankenPHP)",
        "language": "PHP",
        "color": "#F43F5E",
        "cwd": "laravel",
        "cmd": ["php", "artisan", "octane:start", "--server=frankenphp", "--host=127.0.0.1",
                "--port={port}", "--workers={workers}", "--max-requests=500"],
        "env": {},
        "mode": "APP_ENV=production, APP_DEBUG=false, optimize (config/route/event cache), "
                "composer --no-dev --classmap-authoritative; Octane + FrankenPHP worker mode, "
                "{workers} workers, --max-requests=500 (Octane default)",
    },
]

# Scenarios from servers/SPEC.md.
SCENARIOS = [
    {"id": "plaintext", "name": "Plain text", "method": "GET", "path": "/plaintext"},
    {"id": "json", "name": "JSON", "method": "GET", "path": "/json"},
    {"id": "params", "name": "Route params", "method": "GET", "path": "/users/12345"},
    {"id": "query", "name": "Query params", "method": "GET", "path": "/search?q=benchmark&page=3&limit=25"},
    {"id": "body", "name": "JSON body", "method": "POST", "path": "/echo", "body": "payload.json"},
    {"id": "middleware", "name": "Middleware", "method": "GET", "path": "/middleware",
     "headers": {"x-request-id": "bench-42", "authorization": "Bearer bench-token"}},
]
