#!/usr/bin/env bash
# Verifies a running server matches SPEC.md. Usage: smoke.sh [port]
P=${1:-8080}; B=http://127.0.0.1:$P; D=$(dirname "$0")
show() { printf '%-11s ' "$1"; shift; curl -s -o /tmp/smoke_body -D /tmp/smoke_hdr -w '%{http_code} ' "$@"; tr -d '\n' </tmp/smoke_body; echo " | $(grep -i '^content-type' /tmp/smoke_hdr | tr -d '\r')$(grep -i '^x-request-id' /tmp/smoke_hdr | tr -d '\r' | sed 's/^/ | /')"; }
show plaintext $B/plaintext
show json $B/json
show params $B/users/12345
show query "$B/search?q=benchmark&page=3&limit=25"
show body -X POST -H 'content-type: application/json' --data-binary @"$D/payload.json" $B/echo
show middleware -H 'x-request-id: bench-42' -H 'authorization: Bearer bench-token' $B/middleware
show mw-noauth $B/middleware
