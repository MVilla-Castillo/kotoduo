# Kotoduo · Seguimiento de producción

Sistema web para que cada trabajo de Kotoduo avance por sus etapas sin depender de que la líder de producción esté presente.

**Flujo:** Ventas registra la orden → Diseño sube el diseño → Ventas registra el OK del cliente y la orden pasa a producción → la líder asigna cada etapa a un operario → el operario la termina desde el celular en 2 toques. Cualquiera puede detener un trabajo con un motivo; solo la líder lo reanuda. Todo queda en un historial que no se puede modificar.

**Tecnología:** Django 5.2, PostgreSQL 17 y HTMX. Django genera el HTML; no hay frontend que compilar.

| Carpeta | Qué hay |
|---|---|
| `app/cuentas/` | Usuarios, roles y la matriz de permisos (`permisos.py`) |
| `app/produccion/` | Modelos, reglas del flujo (`services.py`), vistas y formularios |
| `app/templates/`, `app/static/` | Pantallas y estilos |
| `app/tests/` | Pruebas automáticas (pytest) |
| `app/pruebas_carga/` | Prueba de carga y estrés (Locust) |
| `tools/` | Scripts de Windows: iniciar, PostgreSQL local, respaldo y restauración |
| `Dockerfile`, `docker-compose.yml`, `deploy/` | Despliegue tipo producción: Nginx + Gunicorn + PostgreSQL |

## 1. Primera vez (Windows)

1. Instalar Python 3.13, [uv](https://docs.astral.sh/uv/) y PostgreSQL 17.
2. En `psql`, como administrador de PostgreSQL:

   ```sql
   CREATE USER kotoduo WITH PASSWORD 'una-clave' CREATEDB;
   CREATE DATABASE kotoduo_impl OWNER kotoduo;
   ```

3. En PowerShell, desde la carpeta `kotoduo`:

   ```powershell
   cd app
   uv venv .venv
   uv pip install -r requirements.txt
   copy .env.example .env
   ```

4. Completar `app/.env`:
   - `SECRET_KEY`: pegar lo que muestra `.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(50))"`.
   - `DB_PASSWORD`: la clave del paso 2.
   - `DEMO_PASSWORD`: la contraseña que tendrán los usuarios de ejemplo.
5. Crear las tablas y los datos de ejemplo:

   ```powershell
   $env:DB_NAME = "kotoduo_impl"
   .venv\Scripts\python manage.py migrate
   .venv\Scripts\python manage.py seed_demo
   ```

## 2. Uso diario

Desde la carpeta `kotoduo`:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\iniciar.ps1 -Base kotoduo_impl
```

Abrir http://127.0.0.1:8000. Detener con `Ctrl + C`. El script enciende PostgreSQL si está apagado.

Usuarios de ejemplo (contraseña = `DEMO_PASSWORD`): `admin`, `lider`, `ventas`, `diseno`, `op_produccion`, `op_sublimacion`.

> La rama `main` usa las bases `kotoduo_prueba` y `kotoduo_demo` (Evaluación 2). Esta rama usa bases nuevas porque sus migraciones son distintas: no mezclar.

## 3. Pruebas

```powershell
cd app
$env:DB_NAME = "kotoduo_impl"
.venv\Scripts\python -m pytest --cov=cuentas --cov=produccion
```

Carga y estrés, con el sistema encendido (por ejemplo, el de Docker en el puerto 8080):

```powershell
cd app
$env:DEMO_PASSWORD = "<valor de app/.env>"
uv run --no-project --with locust locust -f pruebas_carga/locustfile.py --host http://localhost:8080 --headless -u 20 -r 5 -t 3m
```

Para tener 200 órdenes de prueba: `.venv\Scripts\python manage.py seed_demo --carga 195`.

## 4. Despliegue tipo producción (Docker)

Requiere Docker con Compose. Desde la carpeta `kotoduo`:

```powershell
docker compose --env-file app/.env -p kotoduo up --build
docker compose -p kotoduo exec web python manage.py seed_demo
```

Abrir http://localhost:8080. Nginx sirve los archivos estáticos y pasa el resto a Gunicorn (3 procesos), que usa PostgreSQL 17. Los datos, los diseños y los registros quedan en volúmenes de Docker. Ver registros: `docker compose -p kotoduo logs -f web`.

En un servidor real, además: poner HTTPS en Nginx, quitar `SECURE_SSL_REDIRECT=False` y `COOKIES_SEGURAS=False` de `docker-compose.yml`, y usar un `SECRET_KEY` propio.

## 5. Respaldo y restauración

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\respaldo.ps1 -Base kotoduo_impl
powershell -ExecutionPolicy Bypass -File .\tools\restaurar.ps1 -Carpeta <carpeta del respaldo> -Base kotoduo_restaurada
```

El respaldo guarda la base (`pg_dump`), los diseños (`media.zip`) y la huella SHA-256 de cada archivo. La restauración rechaza un respaldo alterado y crea una base nueva, sin tocar la actual. Regla 3-2-1: copiar la carpeta a un disco externo y a la nube.

## 6. Trabajo en equipo

Ver [CONTRIBUTING.md](CONTRIBUTING.md).
