#!/bin/sh
set -e

# Aplica migrações antes de subir (desligue com RUN_MIGRATIONS=0 em múltiplas réplicas).
if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
  python manage.py migrate --noinput
fi

exec "$@"
