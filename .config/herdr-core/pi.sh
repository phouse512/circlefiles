#!/usr/bin/env bash
# Herdr's login shell can select a different Node than the one hosting Pi.
set -e
if command -v pi >/dev/null && pi --version >/dev/null 2>&1; then
  exec pi "$@"
fi

for bin in "${NVM_DIR:-$HOME/.nvm}"/versions/node/v*/bin; do
  if [[ -x "$bin/pi" && -x "$bin/node" ]] && PATH="$bin:$PATH" pi --version >/dev/null 2>&1; then
    export PATH="$bin:$PATH"
    exec pi "$@"
  fi
done

echo 'Herdr: no working Pi installation found on PATH or under nvm.' >&2
exit 1
