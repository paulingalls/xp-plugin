#!/usr/bin/env bash
# Installs what this repo's proof tasks need on an x64 Ubuntu 24.04 machine.
# Run from the root of a clone as a user with passwordless sudo. Safe to run again.
# The worker's PATH must start with ~/tools/xp-plugin/bin.
set -euo pipefail

UV_VERSION=0.14.0
UV_SHA256=5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9
GITLEAKS_VERSION=8.30.1
GITLEAKS_SHA256=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
TOOLS="$HOME/tools/xp-plugin"

if [ "$(uname -sm)" != 'Linux x86_64' ]; then
  echo "This script supports x64 Linux only, not $(uname -sm)." >&2
  exit 1
fi

mkdir -p "$TOOLS/bin"
STAGING="$(mktemp -d "$TOOLS/.staging.XXXXXX")"
trap 'rm -rf "$STAGING"' EXIT

# The timeout-kill test reads process states with ps, and any Python from 3.11 up runs the tests.
# Other projects share the machine: leave apt alone when there is nothing to install, else wait
# for its lock and restart no services.
packages=()
command -v ps >/dev/null || packages+=(procps)
command -v python3 >/dev/null || packages+=(python3)
if [ "${#packages[@]}" -gt 0 ]; then
  apt=(sudo -n env DEBIAN_FRONTEND=noninteractive NEEDRESTART_SUSPEND=1
    apt-get -o DPkg::Lock::Timeout=300)
  "${apt[@]}" update
  "${apt[@]}" install -y --no-install-recommends "${packages[@]}"
fi

# install_tool <name> <version> <sha256> <url> [tar option]
install_tool() {
  local name=$1 dir="$TOOLS/$1-$2" sha256=$3 url=$4
  shift 4
  if [ ! -x "$dir/$name" ]; then
    curl -fsSL --retry 3 -o "$STAGING/$name.tar.gz" "$url"
    echo "$sha256  $STAGING/$name.tar.gz" | sha256sum --check
    mkdir "$STAGING/$name"
    tar -xzf "$STAGING/$name.tar.gz" -C "$STAGING/$name" "$@"
    # Moved whole, so an interrupted run leaves nothing the check above would accept.
    rm -rf "$dir"
    mv "$STAGING/$name" "$dir"
  fi
  ln -sfn "$dir/$name" "$TOOLS/bin/$name"
}

install_tool uv "$UV_VERSION" "$UV_SHA256" \
  "https://github.com/astral-sh/uv/releases/download/$UV_VERSION/uv-x86_64-unknown-linux-gnu.tar.gz" \
  --strip-components=1
install_tool gitleaks "$GITLEAKS_VERSION" "$GITLEAKS_SHA256" \
  "https://github.com/gitleaks/gitleaks/releases/download/v$GITLEAKS_VERSION/gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz"

"$TOOLS/bin/uv" --version
echo "gitleaks $("$TOOLS/bin/gitleaks" version)"
echo "Ready. Put $TOOLS/bin first in the worker's PATH."
