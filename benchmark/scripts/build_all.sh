#!/usr/bin/env bash
# Builds every benchmark server in its production configuration.
set -euo pipefail
cd "$(dirname "$0")/.."
B=$PWD; S=$B/servers
export PATH="$B/.tools/bin:$B/.tools/go/bin:$PATH"
export CARGO_TARGET_DIR=$S/.cargo-target
composer() { if command -v composer >/dev/null; then command composer "$@"; else php "$B/.tools/bin/composer" "$@"; fi; }

echo "== quadrant_server (dart compile exe)"
(cd $S/quadrant && dart pub get && dart compile exe bin/server.dart -o server)

echo "== axum / rocket (cargo --release)"
(cd $S/axum && cargo build --release --locked)
(cd $S/rocket && cargo build --release --locked)

echo "== gin (go build)"
(cd $S/gin && go build -trimpath -o server .)

echo "== fastify (npm ci)"
(cd $S/fastify && npm ci --omit=dev --no-audit --no-fund)

echo "== fastapi (venv)"
(cd $S/fastapi && if command -v uv >/dev/null; then
   uv venv -q --allow-existing .venv && uv pip install -q -p .venv -r requirements.txt
 else
   python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt
 fi)

echo "== laravel (composer --no-dev, Octane + FrankenPHP)"
(cd $S/laravel
 composer install --no-dev --optimize-autoloader --classmap-authoritative --no-interaction
 if [ ! -f .env ]; then cp .env.example .env; php artisan key:generate --force; fi
 python3 - <<'PY'
import re
p = '.env'; s = open(p).read()
for k, v in {'APP_ENV': 'production', 'APP_DEBUG': 'false', 'LOG_LEVEL': 'error', 'SESSION_DRIVER': 'array',
             'CACHE_STORE': 'array', 'QUEUE_CONNECTION': 'sync', 'OCTANE_SERVER': 'frankenphp'}.items():
    s, n = re.subn(rf'^#?\s*{k}=.*$', f'{k}={v}', s, flags=re.M)
    if not n: s += f'\n{k}={v}\n'
open(p, 'w').write(s)
PY
 [ -x frankenphp ] || php artisan octane:install --server=frankenphp --no-interaction
 php artisan optimize)

echo "== animation (npm ci)"
(cd $B/animation && npm ci --no-audit --no-fund)
echo "build complete"
