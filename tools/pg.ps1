param([ValidateSet("start", "stop", "status")][string]$Accion = "status")
$base = Join-Path $env:USERPROFILE ".kotoduo"
$pgctl = Join-Path $base "pgsql\bin\pg_ctl.exe"
$datos = Join-Path $base "pgdata"
switch ($Accion) {
  "start"  { & $pgctl -D $datos -l (Join-Path $base "pg.log") -o "-p 5432 -c listen_addresses=localhost" start -w }
  "stop"   { & $pgctl -D $datos stop -m fast }
  "status" { & $pgctl -D $datos status }
}
