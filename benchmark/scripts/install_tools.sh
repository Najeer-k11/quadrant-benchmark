#!/usr/bin/env bash
# Installs the tools that may be missing into benchmark/.tools (no root needed):
# oha (load generator), Go, Composer. Dart, Rust, Node, Python+uv and PHP must
# already be installed (see README.md).
set -euo pipefail
cd "$(dirname "$0")/.."
T=.tools; mkdir -p $T/bin
OHA_VERSION=${OHA_VERSION:-v1.17.0}
GO_VERSION=${GO_VERSION:-1.27.4}

if [ ! -x $T/bin/oha ]; then
  echo "installing oha $OHA_VERSION"
  curl -fsSL -o $T/bin/oha "https://github.com/hatoo/oha/releases/download/$OHA_VERSION/oha-linux-amd64"
  chmod +x $T/bin/oha
fi
if ! command -v go >/dev/null && [ ! -x $T/go/bin/go ]; then
  echo "installing go $GO_VERSION"
  curl -fsSL "https://go.dev/dl/go$GO_VERSION.linux-amd64.tar.gz" | tar xz -C $T
fi
if ! command -v composer >/dev/null && [ ! -x $T/bin/composer ]; then
  echo "installing composer"
  curl -fsSL -o $T/bin/composer https://getcomposer.org/download/latest-stable/composer.phar
  chmod +x $T/bin/composer
fi
for t in dart cargo node php python3; do command -v $t >/dev/null || { echo "missing prerequisite: $t" >&2; exit 1; }; done
$T/bin/oha --version
