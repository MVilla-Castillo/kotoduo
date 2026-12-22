param(
  [Parameter(Mandatory = $true)][string]$Servidor,
  [Parameter(Mandatory = $true)][string]$Llave,
  [string]$Salida = (Join-Path $env:USERPROFILE "kotoduo-medicion")
)
$OutputEncoding = [Text.UTF8Encoding]::new($false)
$pruebas = Join-Path (Split-Path $PSScriptRoot -Parent) "app\pruebas_carga"
$instancia = "ubuntu@$Servidor"
New-Item -ItemType Directory -Force $Salida | Out-Null

$segura = Read-Host "Clave para los usuarios de ejemplo (12 caracteres o más)" -AsSecureString
$env:DEMO_PASSWORD = [Net.NetworkCredential]::new("", $segura).Password
if ($env:DEMO_PASSWORD.Length -lt 12) { throw "La clave debe tener al menos 12 caracteres." }

Write-Host "1/4 Datos de ejemplo y registro de CPU y RAM en la instancia"
$env:DEMO_PASSWORD | ssh -i $Llave $instancia "cd kotoduo && sudo bash app/pruebas_carga/medir.sh iniciar"
if ($LASTEXITCODE -ne 0) { throw "No se pudo preparar la instancia." }

Write-Host "2/4 Carga: 20 usuarios durante 5 minutos"
$env:REGISTRO = Join-Path $Salida "carga.csv"
uv run --no-project --with locust locust -f (Join-Path $pruebas "locustfile.py") --host "https://$Servidor" --headless -u 20 -r 5 -t 5m

Write-Host "3/4 Estrés: de 1 a 80 usuarios, uno por segundo"
$env:REGISTRO = Join-Path $Salida "estres.csv"
uv run --no-project --with locust locust -f (Join-Path $pruebas "locustfile.py") --host "https://$Servidor" --headless -u 80 -r 1 -t 3m

Write-Host "4/4 Duplicados, CPU y RAM, y gráficos"
$integridad = ssh -i $Llave $instancia "cd kotoduo && sudo bash app/pruebas_carga/medir.sh terminar"
if ($LASTEXITCODE -ne 0) { throw "No se pudo cerrar la medición en la instancia." }
$integridad | Set-Content (Join-Path $Salida "integridad.txt")
$duplicados = [regex]::Match($integridad[-1], "\d+$").Value
scp -i $Llave "${instancia}:kotoduo/medicion/recursos.csv" $Salida
if ($LASTEXITCODE -ne 0) { throw "No se pudo traer recursos.csv." }
uv run --no-project --with matplotlib python (Join-Path $pruebas "graficos.py") (Join-Path $Salida "estres.csv") (Join-Path $Salida "recursos.csv") (Join-Path $Salida "carga.csv") $Salida $duplicados

Write-Host "Listo: gráficos y archivos en $Salida. Avances registrados dos veces: $duplicados"
Write-Host "Antes de cargar datos reales, borre los datos de ejemplo (README, sección 3)."
