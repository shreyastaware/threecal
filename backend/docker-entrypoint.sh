#!/bin/sh
set -e

# Railway mounts volumes as root. Hand the data directory to the app user, then drop privileges.
if [ "$(id -u)" = "0" ]; then
  if [ -n "$DATA_DIR" ]; then
    mkdir -p "$DATA_DIR"
    chown -R app:app "$DATA_DIR"
  fi
  # setpriv keeps the environment: point HOME at the app user's home so libraries (e.g. libpq looking for
  # ~/.postgresql client certificates) don't try to read /root.
  export HOME=/app
  exec setpriv --reuid=app --regid=app --init-groups -- "$@"
fi

exec "$@"
