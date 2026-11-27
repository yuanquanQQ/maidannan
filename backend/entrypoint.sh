#!/bin/sh
set -e

: "${SQLITE_PATH:?SQLITE_PATH is required}"
DATA_DIR="$(dirname "$SQLITE_PATH")"
mkdir -p "$DATA_DIR"

# Named volumes are often owned by root on first mount. Fix it, then drop.
chown -R app:app "$DATA_DIR"

exec gosu app sh -c '
  alembic upgrade head

  if [ "${SEED_ON_START:-false}" = "true" ]; then
    python -m app.seed
  fi

  exec uvicorn app.main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 1
'