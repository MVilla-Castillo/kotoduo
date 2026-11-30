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

1. Instalar [Git](https://git-scm.com/), Python 3.13, [uv](https://docs.astral.sh/uv/) y [PostgreSQL 17](https://www.postgresql.org/download/windows/). El instalador de PostgreSQL pide una clave para el usuario `postgres`: anotarla.
2. Pedir acceso al repositorio y descargarlo:

   ```powershell
   git clone https://github.com/MVilla-Castillo/kotoduo.git
   cd kotoduo
   ```

3. Abrir **SQL Shell (psql)** desde el menú Inicio, apretar Enter en cada pregunta, escribir la clave del paso 1 y ejecutar:

   ```sql
   CREATE USER kotoduo WITH PASSWORD 'una-clave' CREATEDB;
   CREATE DATABASE kotoduo_impl OWNER kotoduo;
   ```

4. En PowerShell, desde la carpeta `kotoduo`:

   ```powershell
   cd app
   uv venv .venv
   uv pip install -r requirements.txt
   copy .env.example .env
   ```

5. Abrir `app/.env` con un editor y completar:
   - `SECRET_KEY`: pegar lo que muestra `.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(50))"`.
   - `DB_PASSWORD`: la clave `una-clave` del paso 3.
   - `DEMO_PASSWORD`: la contraseña que tendrán los usuarios de ejemplo.
6. Crear las tablas y los datos de ejemplo:

   ```powershell
   .venv\Scripts\python manage.py migrate
   .venv\Scripts\python manage.py seed_demo
   ```

7. Comprobar: seguir la sección 2 y entrar como `admin`.

## 2. Uso diario

Desde la carpeta `kotoduo`:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\iniciar.ps1
```

Abrir http://127.0.0.1:8000. Detener con `Ctrl + C`.

Usuarios de ejemplo (contraseña = `DEMO_PASSWORD`): `admin`, `lider`, `ventas`, `diseno`, `op_produccion`, `op_sublimacion`.

El rol Administración configura todo en **Administración** (`/administracion/`). El admin de Django (`/admin/`) es solo para desarrolladores: cualquier otra cuenta recibe 403. Un desarrollador se crea con `.venv\Scripts\python manage.py createsuperuser`, inicia sesión en la app y luego abre `/admin/`.

## 3. Pruebas

```powershell
cd app
.venv\Scripts\python -m pytest --cov=cuentas --cov=produccion --cov=administracion
```

Todo está bien si el resumen final no dice `failed`. pytest crea una base temporal y la borra al terminar: no toca los datos de ejemplo.

Carga y estrés, con el sistema encendido (por ejemplo, el de Docker en el puerto 8080):

```powershell
cd app
$env:DEMO_PASSWORD = "<valor de app/.env>"
uv run --no-project --with locust locust -f pruebas_carga/locustfile.py --host http://localhost:8080 --headless -u 20 -r 5 -t 3m
```

Para tener 200 órdenes de prueba: `.venv\Scripts\python manage.py seed_demo --carga 195`.

## 4. Despliegue en el servidor del local (Docker)

El sistema corre en un PC del local con Docker. Los celulares y PC del taller entran por la red Wi-Fi del local; no se publica en internet. El servidor no necesita Python ni PostgreSQL: Docker los trae.

1. Instalar Git y [Docker Desktop](https://www.docker.com/products/docker-desktop/). En Docker Desktop, Settings → General, activar «Start Docker Desktop when you sign in to your computer»: así el sistema vuelve solo después de un corte de luz.
2. En la configuración del router del local, sección DHCP o reserva de direcciones, reservar una IP fija para el servidor, por ejemplo `192.168.1.50`.
3. Descargar el código y crear la configuración:

   ```powershell
   git clone https://github.com/MVilla-Castillo/kotoduo.git
   cd kotoduo
   copy app\.env.example app\.env
   ```

4. Abrir `app/.env` y completar:
   - `SECRET_KEY`: pegar lo que muestra `docker run --rm python:3.13-slim python -c "import secrets; print(secrets.token_urlsafe(50))"`.
   - `DB_PASSWORD`: una clave nueva. La base la toma la primera vez que parte; cambiarla después no cambia la de la base.
   - `ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.50`, con la IP del paso 2.
   - Opcional, `WEB_CONCURRENCY`: cuántos procesos de Gunicorn atienden a la vez. Por defecto 3; como punto de partida, el doble de los núcleos del servidor más uno. Para cambiarlo después basta editarlo y repetir el `up` del paso 5, sin tocar código.
5. Levantar el sistema y crear la cuenta del desarrollador:

   ```powershell
   docker compose --env-file app/.env -p kotoduo up --build -d
   docker compose -p kotoduo ps
   docker compose -p kotoduo exec web python manage.py createsuperuser
   ```

   `ps` debe mostrar `db`, `web` y `nginx` en estado `Up`.
6. Abrir el puerto 8080 del firewall, en PowerShell como administrador:

   ```powershell
   New-NetFirewallRule -DisplayName "Kotoduo" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow
   ```

7. Iniciar sesión en `http://192.168.1.50:8080` con la cuenta del paso 5 y, en **Administración**, crear las áreas, los tipos de trabajo con sus etapas y un usuario por trabajador, con su rol y, si es operario, su área. Crear también la cuenta de Administración de la empresa: la del paso 5 es solo del desarrollador.
8. En cada celular, conectarse al Wi-Fi del local, abrir `http://192.168.1.50:8080` y elegir «Agregar a pantalla de inicio».

No usar `seed_demo` en el servidor real: crea usuarios de ejemplo que comparten una contraseña conocida.

| Para | Comando, desde la carpeta `kotoduo` |
|---|---|
| Instalar una versión nueva | `git pull` y repetir el `up` del paso 5 |
| Ver los registros | `docker compose -p kotoduo logs -f web` |
| Detener | `docker compose -p kotoduo down`. Nunca agregar `-v`: borra la base y los diseños |

Nginx sirve los archivos estáticos y pasa el resto a Gunicorn, con 3 procesos salvo que `WEB_CONCURRENCY` diga otro número, que usa PostgreSQL 17. Los datos, los diseños y los registros quedan en volúmenes de Docker, y los contenedores se reinician solos si el servidor se apaga.

Pendiente antes del uso real: un certificado HTTPS propio del servidor en Nginx, instalado en los celulares de la empresa; después, quitar `SECURE_SSL_REDIRECT=False` y `COOKIES_SEGURAS=False` de `docker-compose.yml`.

## 5. Respaldo y restauración

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\respaldo.ps1
powershell -ExecutionPolicy Bypass -File .\tools\restaurar.ps1 -Carpeta <carpeta del respaldo>
```

Los scripts respaldan la base `kotoduo_impl` del PC de desarrollo con los programas de PostgreSQL de `%USERPROFILE%\.kotoduo\pgsql\bin`; todavía no respaldan la base de Docker. El respaldo queda en `%USERPROFILE%\.kotoduo\respaldos` y guarda la base (`pg_dump`), los diseños (`media.zip`) y la huella SHA-256 de cada archivo. La restauración rechaza un respaldo alterado y crea una base nueva, sin tocar la actual. Regla 3-2-1: copiar la carpeta a un disco externo y a la nube.

## 6. Trabajo en equipo

Ver [CONTRIBUTING.md](CONTRIBUTING.md).
