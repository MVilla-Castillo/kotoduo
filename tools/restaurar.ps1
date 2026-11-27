param([Parameter(Mandatory = $true)][string]$Carpeta, [string]$Base = "kotoduo_restaurada")
$ErrorActionPreference = "Stop"
$app = Join-Path (Split-Path $PSScriptRoot -Parent) "app"
$bin = Join-Path $env:USERPROFILE ".kotoduo\pgsql\bin"
$config = Get-Content (Join-Path $app ".env") | ConvertFrom-StringData
$env:PGPASSWORD = $config.DB_PASSWORD
$inicio = Get-Date

foreach ($linea in Get-Content (Join-Path $Carpeta "sha256.txt")) {
  $hash, $archivo = $linea -split "  "
  if ((Get-FileHash (Join-Path $Carpeta $archivo) -Algorithm SHA256).Hash -ne $hash) { throw "El archivo $archivo esta alterado" }
}
& (Join-Path $bin "psql.exe") -h localhost -U $config.DB_USER -d postgres -c "CREATE DATABASE $Base"
if ($LASTEXITCODE -ne 0) { throw "No se pudo crear la base $Base (puede que ya exista)" }
& (Join-Path $bin "pg_restore.exe") -h localhost -U $config.DB_USER -d $Base --no-owner (Join-Path $Carpeta "base.dump")
if ($LASTEXITCODE -ne 0) { throw "pg_restore fallo" }
Expand-Archive (Join-Path $Carpeta "media.zip") -DestinationPath (Join-Path $app "media") -Force
Write-Host ("Restaurado en la base {0} en {1:N1} segundos" -f $Base, ((Get-Date) - $inicio).TotalSeconds)
