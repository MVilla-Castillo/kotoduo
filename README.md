# Kotoduo · Seguimiento de producción

Sistema web para que cada trabajo de Kotoduo avance por sus etapas sin depender de que la líder de producción esté presente.

**Flujo:** Ventas registra la orden → Diseño sube el diseño → Ventas registra el OK del cliente y la orden pasa a producción → la líder asigna cada etapa a un operario → el operario la termina desde el celular en 2 toques. Cualquiera puede detener un trabajo con un motivo; solo la líder lo reanuda. Todo queda en un historial que no se puede modificar.

**Tecnología:** Django 5.2, PostgreSQL 17 y HTMX. Django genera el HTML; no hay frontend que compilar.

| Carpeta | Qué hay |
|---|---|
| `app/cuentas/` | Usuarios, roles y la matriz de permisos (`permisos.py`) |
| `app/produccion/` | Modelos, reglas del flujo (`services.py`), vistas y formularios |
| `app/administracion/` | Panel del rol Administración: usuarios, áreas, tipos de trabajo y sus etapas |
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

El rol Administración configura todo en **Administración** (`/administracion/`). El admin de Django (`/admin/`) es solo para desarrolladores: cualquier otra cuenta recibe 403. Un desarrollador se crea con `.venv\Scripts\python manage.py createsuperuser`, inicia sesión en la app y luego abre `/admin/`.

> La rama `main` usa las bases `kotoduo_prueba` y `kotoduo_demo` (Evaluación 2). Esta rama usa bases nuevas porque sus migraciones son distintas: no mezclar.

## 3. Pruebas

```powershell
cd app
$env:DB_NAME = "kotoduo_impl"
.venv\Scripts\python -m pytest --cov=cuentas --cov=produccion --cov=administracion
```

Carga y estrés, con el sistema encendido (por ejemplo, el de Docker en el puerto 8080):

```powershell
cd app
$env:DEMO_PASSWORD = "<valor de app/.env>"
uv run --no-project --with locust locust -f pruebas_carga/locustfile.py --host http://localhost:8080 --headless -u 20 -r 5 -t 3m
```

Para tener 200 órdenes de prueba: `.venv\Scripts\python manage.py seed_demo --carga 195`.

## 4. Despliegue en el servidor del local (Docker)

El sistema corre en un PC del local con Docker y Compose. Los celulares y PC del taller entran por la red Wi-Fi del local; no se publica en internet.

1. En el router del local, reservar una IP fija para el servidor, por ejemplo `192.168.1.50`.
2. En `app/.env` del servidor, agregar esa IP: `ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.50`, y poner un `SECRET_KEY` propio.
3. Desde la carpeta `kotoduo`:

   ```powershell
   docker compose --env-file app/.env -p kotoduo up --build -d
   docker compose -p kotoduo exec web python manage.py createsuperuser
   ```

4. Permitir el puerto 8080 en el firewall del servidor.
5. Iniciar sesión en `http://192.168.1.50:8080` con ese usuario y, en **Administración**, crear las áreas, los tipos de trabajo con sus etapas y un usuario por trabajador, con su rol y, si es operario, su área.
6. En cada celular, conectarse al Wi-Fi del local, abrir `http://192.168.1.50:8080` y elegir «Agregar a pantalla de inicio».

No usar `seed_demo` en el servidor real: crea usuarios de ejemplo que comparten una contraseña conocida.

Nginx sirve los archivos estáticos y pasa el resto a Gunicorn (3 procesos), que usa PostgreSQL 17. Los datos, los diseños y los registros quedan en volúmenes de Docker, y los contenedores se reinician solos si el servidor se apaga. Ver registros: `docker compose -p kotoduo logs -f web`.

Pendiente antes del uso real: un certificado HTTPS propio del servidor en Nginx, instalado en los celulares de la empresa; después, quitar `SECURE_SSL_REDIRECT=False` y `COOKIES_SEGURAS=False` de `docker-compose.yml`.

## 5. Respaldo y restauración

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\respaldo.ps1 -Base kotoduo_impl
powershell -ExecutionPolicy Bypass -File .\tools\restaurar.ps1 -Carpeta <carpeta del respaldo> -Base kotoduo_restaurada
```

El respaldo guarda la base (`pg_dump`), los diseños (`media.zip`) y la huella SHA-256 de cada archivo. La restauración rechaza un respaldo alterado y crea una base nueva, sin tocar la actual. Regla 3-2-1: copiar la carpeta a un disco externo y a la nube.

## 6. Trabajo en equipo

Ver [CONTRIBUTING.md](CONTRIBUTING.md).
