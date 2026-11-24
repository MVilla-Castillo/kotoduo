param([string]$Base = "kotoduo_impl", [string]$Destino = (Join-Path $env:USERPROFILE ".kotoduo\respaldos"))
$ErrorActionPreference = "Stop"
$app = Join-Path (Split-Path $PSScriptRoot -Parent) "app"
$bin = Join-Path $env:USERPROFILE ".kotoduo\pgsql\bin"
$config = Get-Content (Join-Path $app ".env") | ConvertFrom-StringData
$env:PGPASSWORD = $config.DB_PASSWORD

$carpeta = Join-Path $Destino ("{0}_{1:yyyyMMdd_HHmmss}" -f $Base, (Get-Date))
New-Item -ItemType Directory -Force $carpeta | Out-Null
& (Join-Path $bin "pg_dump.exe") -h localhost -U $config.DB_USER -F c -f (Join-Path $carpeta "base.dump") $Base
if ($LASTEXITCODE -ne 0) { throw "pg_dump fallo" }
Compress-Archive -Path (Join-Path $app "media\*") -DestinationPath (Join-Path $carpeta "media.zip")
Get-ChildItem $carpeta -File | Get-FileHash -Algorithm SHA256 |
  ForEach-Object { "{0}  {1}" -f $_.Hash, (Split-Path $_.Path -Leaf) } |
  Set-Content (Join-Path $carpeta "sha256.txt")
Write-Host "Respaldo listo: $carpeta"
