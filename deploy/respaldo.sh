#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

destino="${1:-/var/backups/kotoduo}"
carpeta="$destino/$(date +%Y-%m-%d_%H%M%S)"

compose() {
  docker compose --env-file app/.env --env-file deploy/db.env -p kotoduo "$@"
}

mkdir -p "$carpeta"
compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -F c' > "$carpeta/base.dump"
compose exec -T web tar -C /app -czf - media > "$carpeta/media.tar.gz"
(cd "$carpeta" && sha256sum base.dump media.tar.gz > sha256.txt)

find "$destino" -mindepth 1 -maxdepth 1 -type d -name "20*" -mtime +30 -exec rm -rf {} +
echo "Respaldo listo: $carpeta"
