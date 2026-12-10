#!/bin/sh
set -eu

: "${DATABASE_URL:?DATABASE_URL is required}"
: "${SECRET_KEY:?SECRET_KEY is required}"
: "${JWT_SECRET_KEY:?JWT_SECRET_KEY is required}"

export FLASK_APP="app:create_app('production')"
export FLASK_CONFIG=production

echo "=== APPLYING DATABASE MIGRATIONS ==="
flask db upgrade
flask db current

echo "=== STARTING PRODUCTION API ==="
exec gunicorn \
    --bind "0.0.0.0:${PORT:-8000}" \
    --workers "${WEB_CONCURRENCY:-1}" \
    --access-logfile - \
    --error-logfile - \
    "app:create_app('production')"
