#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

carpeta="$1"
base="${2:-kotoduo_restaurada}"
inicio=$(date +%s)

compose() {
  docker compose --env-file app/.env --env-file deploy/db.env -p kotoduo "$@"
}

(cd "$carpeta" && sha256sum --check --quiet sha256.txt)
tar -tzf "$carpeta/media.tar.gz" > /dev/null

compose exec -T db sh -c "createdb -U \"\$POSTGRES_USER\" $base"
compose exec -T db sh -c "pg_restore -U \"\$POSTGRES_USER\" -d $base --no-owner" < "$carpeta/base.dump"
compose exec -T db sh -c "psql -q -v ON_ERROR_STOP=1 -U \"\$POSTGRES_USER\" -d $base -v base=$base -v app=\"\$DB_APP_USER\"" <<'SQL'
GRANT CONNECT ON DATABASE :"base" TO :"app";
GRANT USAGE ON SCHEMA public TO :"app";
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO :"app";
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO :"app";
SELECT (SELECT count(*) FROM produccion_orden) AS ordenes, (SELECT count(*) FROM produccion_evento) AS eventos;
SQL

echo "Restaurado en la base $base en $(( $(date +%s) - inicio )) segundos. La base en uso no se tocó."
