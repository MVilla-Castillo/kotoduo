param([string]$Base = "", [int]$Puerto = 8000)
$ErrorActionPreference = "Stop"
$app = Join-Path (Split-Path $PSScriptRoot -Parent) "app"
$python = Join-Path $app ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Falta el entorno virtual. Vea el README, seccion Primera vez." }

$pgctl = Join-Path $env:USERPROFILE ".kotoduo\pgsql\bin\pg_ctl.exe"
if (Test-Path $pgctl) {
  & $pgctl -D (Join-Path $env:USERPROFILE ".kotoduo\pgdata") status *> $null
  if ($LASTEXITCODE -ne 0) { & (Join-Path $PSScriptRoot "pg.ps1") start | Out-Null }
}

if ($Base) { $env:DB_NAME = $Base }
$env:DEBUG = "False"
$env:SECURE_SSL_REDIRECT = "False"
$env:COOKIES_SEGURAS = "False"
Write-Host "Abrir http://127.0.0.1:$Puerto  (detener con Ctrl + C)"
Set-Location $app
& $python manage.py runserver "127.0.0.1:$Puerto" --insecure
