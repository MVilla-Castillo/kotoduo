# PostgreSQL 17 portable para desarrollo local (sin instalador ni servicio de Windows).
# Uso: .\tools\pg.ps1 start | stop | status
param([ValidateSet("start", "stop", "status")][string]$accion = "status")
$base = Join-Path $env:USERPROFILE ".kotoduo"
$pgctl = Join-Path $base "pgsql\bin\pg_ctl.exe"
$data = Join-Path $base "pgdata"
switch ($accion) {
  "start"  { & $pgctl -D $data -l (Join-Path $base "pg.log") -o "-p 5432 -c listen_addresses=localhost" start -w }
  "stop"   { & $pgctl -D $data stop -m fast }
  "status" { & $pgctl -D $data status }
}
