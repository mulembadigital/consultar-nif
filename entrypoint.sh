#!/bin/sh
set -e

mkdir -p /app/data

echo "A aplicar migrações..."
python manage.py migrate --noinput

echo "A recolher ficheiros estáticos..."
python manage.py collectstatic --noinput --clear

echo "A arrancar o servidor na porta ${PORT:-8000}..."
exec gunicorn config.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${WEB_CONCURRENCY:-2}" \
  --threads "${GUNICORN_THREADS:-2}" \
  --timeout "${GUNICORN_TIMEOUT:-60}" \
  --access-logfile - \
  --error-logfile -
