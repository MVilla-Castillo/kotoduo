# Lanza el prototipo con un solo comando: enciende PostgreSQL (si es el portable local) y el servidor.
# Uso, desde la carpeta del proyecto:
#   powershell -ExecutionPolicy Bypass -File .\tools\iniciar.ps1            # base de app/.env, http://127.0.0.1:8000
#   powershell -ExecutionPolicy Bypass -File .\tools\iniciar.ps1 -Demo      # base kotoduo_demo, http://127.0.0.1:8001
#   powershell -ExecutionPolicy Bypass -File .\tools\iniciar.ps1 -Base kotoduo_prueba
# Se detiene con Ctrl + C.
param(
  [string]$Base = "",
  [int]$Puerto = 8000,
  [switch]$Demo
)
$ErrorActionPreference = "Stop"
$raiz = Split-Path $PSScriptRoot -Parent
$app = Join-Path $raiz "app"
$python = Join-Path $app ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) { throw "Falta el entorno de Python. Siga la sección 'Primera vez' del README." }
if (-not (Test-Path (Join-Path $app ".env"))) { throw "Falta app\.env. Siga la sección 'Primera vez' del README." }

if ($Demo) { $Base = "kotoduo_demo"; if (-not $PSBoundParameters.ContainsKey("Puerto")) { $Puerto = 8001 } }

# PostgreSQL portable de desarrollo: se enciende solo si existe y está apagado.
# En otro computador, PostgreSQL instalado normalmente ya corre como servicio.
$pgctl = Join-Path $env:USERPROFILE ".kotoduo\pgsql\bin\pg_ctl.exe"
$pgdata = Join-Path $env:USERPROFILE ".kotoduo\pgdata"
if (Test-Path $pgctl) {
  & $pgctl -D $pgdata status *> $null
  if ($LASTEXITCODE -ne 0) {
    & (Join-Path $PSScriptRoot "pg.ps1") start | Out-Null
    Write-Host "PostgreSQL encendido."
  }
}

if ($Base) { $env:DB_NAME = $Base }
# Igual que en producción: página de error propia; --insecure sirve el CSS y el JavaScript sin Nginx.
$env:DEBUG = "False"
$env:SECURE_SSL_REDIRECT = "False"
$nombre = if ($Base) { $Base } else { "la de app\.env" }
Write-Host "Base: $nombre - Abrir http://127.0.0.1:$Puerto - Detener con Ctrl + C"
Set-Location $app
& $python manage.py runserver "127.0.0.1:$Puerto" --insecure
