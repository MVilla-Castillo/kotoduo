# Kotoduo · Seguimiento de producción

Prototipo funcional del Proyecto Integrado, construido en el Sprint 1 (12 al 16 de noviembre de 2026). Cada orden sigue la ruta de etapas de su tipo de trabajo, en un flujo único y ordenado; cada área ve su tarea actual y la siguiente; cada cambio queda en el historial.

Flujo (como lo indicó Kotoduo): Ventas registra la orden → Diseño sube la versión → Ventas registra el OK del cliente y el sistema ingresa la orden a producción → la líder de producción asigna cada etapa a un operario de Producción o de Sublimación (y puede marcarla prioritaria) → el operario ve en Mi área lo asignado y lo termina en 2 toques. Cualquier trabajador detiene un trabajo con un comentario y solo la líder de producción lo reanuda.

Es renderizado en el servidor: Django genera el HTML, así que no hay un frontend que compilar.

| Carpeta | Contenido |
|---|---|
| `app/` | Aplicación Django 5.2 + PostgreSQL 17, pruebas (`app/tests/`) y carga con Locust (`app/pruebas_carga/`) |
| `tools/iniciar.ps1` | Lanza el prototipo con un solo comando |
| `tools/pg.ps1` | Enciende y apaga el PostgreSQL portable de desarrollo |

## Uso diario: probar el prototipo en local

**Un solo comando.** Abrir una terminal PowerShell (por ejemplo, la de VS Code) en la carpeta `kotoduo` y ejecutar:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\iniciar.ps1 -Base kotoduo_prueba
```

Luego abrir **http://127.0.0.1:8000** en el navegador. Para apagarlo: `Ctrl + C` en la terminal.

No hace falta activar el entorno virtual ni encender la base a mano: el comando enciende PostgreSQL si está apagado, usa el Python de `app\.venv` y lanza el servidor.

| Para qué | Comando (desde la carpeta `kotoduo`) | Dirección |
|---|---|---|
| Probar el prototipo | `powershell -ExecutionPolicy Bypass -File .\tools\iniciar.ps1 -Base kotoduo_prueba` | http://127.0.0.1:8000 |
| Demo de la disertación | `powershell -ExecutionPolicy Bypass -File .\tools\iniciar.ps1 -Demo` | http://127.0.0.1:8001 |
| Base de desarrollo | `powershell -ExecutionPolicy Bypass -File .\tools\iniciar.ps1` | http://127.0.0.1:8000 |

### Activar el entorno virtual (solo para comandos de Django o pytest)

El comando diario no lo necesita. Si se quiere ejecutar `python manage.py …` o `pytest` directamente:

```powershell
cd app
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass   # solo si PowerShell bloquea el script
.\.venv\Scripts\Activate.ps1
```

La terminal muestra `(.venv)` al inicio de la línea. Desde ahí, por ejemplo: `python manage.py seed_demo` o `python -m pytest`. Para salir: `deactivate`.

Usuarios de prueba (contraseña = `DEMO_PASSWORD` de `app/.env`): `admin` (Administración), `lider` (Líder de producción), `ventas`, `diseno`, `op_produccion` (operario de Producción) y `op_sublimacion` (operario de Sublimación).

## Primera vez (en otro computador)

1. Instalar Python 3.13, [uv](https://docs.astral.sh/uv/) y PostgreSQL 17.
2. Crear el usuario y la base, en `psql` como administrador de PostgreSQL:

   ```sql
   CREATE USER kotoduo WITH PASSWORD 'una-clave' CREATEDB;  -- CREATEDB: las pruebas crean su propia base temporal
   CREATE DATABASE kotoduo OWNER kotoduo;
   ```

3. Instalar las dependencias, configurar y crear las tablas:

   ```powershell
   cd app
   uv venv .venv; uv pip install -r requirements.txt
   copy .env.example .env                    # completar SECRET_KEY, DB_PASSWORD y DEMO_PASSWORD
   .venv\Scripts\python manage.py migrate    # crea las tablas
   .venv\Scripts\python manage.py seed_demo  # áreas, tipos de trabajo, usuarios y órdenes de prueba
   ```

Después, el uso diario es solo el comando de arriba.

## Extras: pruebas y evidencias del informe

Pruebas automatizadas (pytest):

```powershell
cd app; .venv\Scripts\python -m pytest
```

Rendimiento (CP-23) y dependencias (CP-31), con el servidor encendido:

```powershell
cd app; $env:DEMO_PASSWORD = "<valor de app/.env>"
uv run --no-project --with locust locust -f pruebas_carga/locustfile.py --host http://127.0.0.1:8000 --headless -u 20 -r 5 -t 10m --csv cp23
uv run --no-project --with pip-audit pip-audit -r requirements.txt
```

Seguridad (CP-24): escaneo base de OWASP ZAP 2.17 (necesita Java 17) sobre el servidor con `DEBUG=False`, solo con peticiones GET y análisis pasivo, con una sesión de la líder de producción.

Base de la disertación: `kotoduo_demo` se crea igual que `kotoduo` y se carga con `seed_demo` usando `$env:DB_NAME = "kotoduo_demo"` antes de `migrate` y `seed_demo`.
