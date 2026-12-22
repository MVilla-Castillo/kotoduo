#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."

carpeta=medicion

compose() {
  docker compose --env-file app/.env --env-file deploy/db.env -p kotoduo "$@"
}

if [ "${1:-}" = "iniciar" ]; then
  DEMO_PASSWORD=$(head -n 1 | tr -d '\r')
  export DEMO_PASSWORD
  mkdir -p "$carpeta"
  compose exec -T -e DEMO_PASSWORD web python manage.py seed_demo --carga 195
  setsid bash app/pruebas_carga/recursos.sh "$carpeta/recursos.csv" > /dev/null 2>&1 < /dev/null &
  echo $! > "$carpeta/recursos.pid"
elif [ "${1:-}" = "terminar" ]; then
  kill -- -"$(cat "$carpeta/recursos.pid")"
  rm "$carpeta/recursos.pid"
  compose exec -T web python manage.py shell < app/pruebas_carga/integridad.py
else
  echo "Uso: sudo bash app/pruebas_carga/medir.sh iniciar|terminar"
  exit 1
fi
