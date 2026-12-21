# Kotoduo · Seguimiento de producción

Sistema web para que cada trabajo de Kotoduo avance por sus etapas sin depender de que la líder de producción esté presente.

**Flujo:** Ventas registra la orden → Diseño sube el diseño → Ventas registra el OK del cliente y la orden pasa a producción → la líder asigna la etapa a un operario desde el tablero; si el área tiene un solo operario activo, la etapa le queda asignada sola → el operario la termina desde el celular en 2 toques y, si la siguiente es de su misma área, sigue con ella sin esperar a la líder. Si debe seguir otra persona, el operario pide el cambio y la líder reasigna o lo mantiene. Cualquiera puede detener un trabajo con un motivo; solo la líder lo reanuda, y mientras tanto el operario sigue con el resto de su cola. Cada mensaje dice qué pasó y qué sigue. Todo queda en un historial que no se puede modificar.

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
| `Dockerfile`, `docker-compose.yml`, `deploy/` | Despliegue en el servidor: Nginx + Gunicorn + PostgreSQL, respaldo y restauración |
| `MANTENCION.md` | Plan de mantención: roles, frecuencias, herramientas y próximos pasos |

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
   uv pip install -r requirements-dev.txt
   copy .env.example .env
   ```

5. Abrir `app/.env` con un editor y completar:
   - `SECRET_KEY`: pegar lo que muestra `.venv\Scripts\python -c "import secrets; print(secrets.token_urlsafe(50))"`.
   - `DB_PASSWORD`: la clave `una-clave` del paso 3.
   - `DEMO_PASSWORD`: la contraseña que tendrán los usuarios de ejemplo.
   - `SESION_HORAS` (opcional, 8 por defecto): cuánto dura la sesión. Conviene igualarla al turno.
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

El rol Administración configura todo en **Administración** (`/administracion/`): usuarios, áreas, rutas, la técnica y los datos de ficha que se proponen para cada tipo de trabajo, y el desbloqueo de cuentas tras 5 intentos fallidos. El admin de Django (`/admin/`) es solo para desarrolladores: cualquier otra cuenta recibe 403. Un desarrollador se crea con `.venv\Scripts\python manage.py createsuperuser`, inicia sesión en la app y luego abre `/admin/`.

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

## 4. Despliegue en el servidor del local (Linux con Docker)

El sistema corre en el servidor Linux del local con Docker. Los celulares y PC del taller entran por la red Wi-Fi del local; no se publica en internet. El servidor no necesita Python ni PostgreSQL: Docker los trae. Requisitos: Linux de 64 bits con systemd, Docker Engine con el plugin Compose v2 y una IP fija en la red del local. Los comandos son para Ubuntu o Debian; la instalación se probó en Ubuntu 24.04.

1. Instalar Git, Docker Engine y el plugin Compose siguiendo la [guía oficial](https://docs.docker.com/engine/install/), y dejar Docker como servicio que parte con el equipo:

   ```bash
   sudo systemctl enable --now docker
   ```

   Así, después de un corte de luz, Docker parte al encender el servidor y levanta solo los contenedores.
2. En la configuración del router del local, sección DHCP o reserva de direcciones, reservar una IP fija para el servidor, por ejemplo `192.168.1.50`. `ip link` muestra la dirección MAC que pide el router.
3. Descargar el código y crear la configuración:

   ```bash
   git clone https://github.com/MVilla-Castillo/kotoduo.git
   cd kotoduo
   git tag
   git checkout v1.0
   cp app/.env.example app/.env
   cp deploy/db.env.example deploy/db.env
   ```

   `git tag` lista las versiones; usar la más nueva en vez de `v1.0`.
4. Abrir `app/.env` con `nano app/.env` y completar:
   - `SECRET_KEY`: pegar lo que muestra `python3 -c "import secrets; print(secrets.token_urlsafe(50))"`.
   - `DB_USER=kotoduo_app` y `DB_PASSWORD` con una clave nueva: es el usuario con que la aplicación entra a la base.
   - `ALLOWED_HOSTS=localhost,127.0.0.1,192.168.1.50`, con la IP del paso 2.
   - Opcional, `WEB_CONCURRENCY`: cuántos procesos de Gunicorn atienden a la vez. Por defecto 3; como punto de partida, el doble de los núcleos del servidor más uno. Para cambiarlo después basta editarlo y repetir el `up` del paso 5, sin tocar código.

   Abrir `deploy/db.env` con `nano deploy/db.env` y poner en `DB_ADMIN_PASSWORD` otra clave distinta: es el usuario dueño de la base, que solo usan las migraciones. La base toma las dos claves la primera vez que parte; cambiarlas después no cambia las de la base.
5. Levantar el sistema y crear la cuenta del desarrollador:

   ```bash
   sudo docker compose --env-file app/.env --env-file deploy/db.env -p kotoduo up --build -d
   sudo docker compose -p kotoduo ps
   sudo docker compose -p kotoduo exec web python manage.py createsuperuser
   ```

   `ps` debe mostrar `db`, `web` y `nginx` en estado `Up`; `migrar` aplica las migraciones y termina. Docker abre el puerto 8080 por su cuenta: no hace falta tocar el firewall. El router no debe redirigir ese puerto a internet.
6. Iniciar sesión en `http://192.168.1.50:8080` con la cuenta del paso 5 y, en **Administración**, crear las áreas, los tipos de trabajo con sus etapas y un usuario por trabajador, con su rol y, si es operario, su área. Crear también la cuenta de Administración de la empresa: la del paso 5 es solo del desarrollador.
7. En cada celular, conectarse al Wi-Fi del local, abrir `http://192.168.1.50:8080` y elegir «Agregar a pantalla de inicio».

No usar `seed_demo` en el servidor real: crea usuarios de ejemplo que comparten una contraseña conocida.

| Para | Comando, desde la carpeta `kotoduo` |
|---|---|
| Ver los registros | `sudo docker compose -p kotoduo logs -f web` |
| Detener | `sudo docker compose -p kotoduo down`. Nunca agregar `-v`: borra la base y los diseños |

Nginx sirve los archivos estáticos y pasa el resto a Gunicorn, con 3 procesos salvo que `WEB_CONCURRENCY` diga otro número, que usa PostgreSQL 17. Los datos, los diseños y los registros quedan en volúmenes de Docker. La aplicación entra a PostgreSQL con un usuario que solo lee y escribe filas: no puede crear ni borrar tablas, vaciar tablas ni desactivar triggers. Docker guarda hasta 30 MB de registros por contenedor y `seguridad.log` rota a los 5 MB, con 5 copias. Docker corre como servicio del sistema y `restart: unless-stopped` vuelve a levantar los contenedores cada vez que el servidor parte.

Pendiente antes del uso real: un certificado HTTPS propio del servidor en Nginx, instalado en los celulares de la empresa; después, quitar `SECURE_SSL_REDIRECT=False` y `COOKIES_SEGURAS=False` de `docker-compose.yml`.

### Versiones

`main` es la versión de producción: solo cambia por un pull request con las pruebas automáticas aprobadas (ver [CONTRIBUTING.md](CONTRIBUTING.md)). Cada versión que se instala en el servidor lleva una etiqueta, por ejemplo `v1.1`. GitHub no se conecta al servidor: el servidor descarga la versión.

| Para | Comandos, desde la carpeta `kotoduo` |
|---|---|
| Instalar una versión nueva | `sudo bash deploy/respaldo.sh`, `git fetch --tags`, `git checkout v1.1` y repetir el `up` del paso 5 |
| Volver a la versión anterior | `git checkout v1.0` y repetir el `up` del paso 5. Si la versión nueva traía cambios en la base (migraciones nuevas), usar además el respaldo tomado antes de instalarla, como dice la sección 5 |

### Acceso desde fuera del local (próximo paso, no implementado)

Hoy solo se entra desde el Wi-Fi del local. Si alguien necesita entrar desde fuera, la opción prevista es una VPN con WireGuard en el servidor o en el router: la persona conecta su celular a la VPN y abre la misma dirección `http://192.168.1.50:8080`. El sistema sigue sin publicarse en internet: el router solo abre el puerto UDP de WireGuard, que no responde a quien no tenga una llave. Cada persona tiene su propia llave, que se revoca cuando deja la empresa. No redirigir el puerto 8080 a internet: dejaría el inicio de sesión expuesto a cualquiera.

## 5. Respaldo y restauración

### En el servidor (Docker)

```bash
sudo bash deploy/respaldo.sh
```

Guarda en `/var/backups/kotoduo/<fecha>` la base (`pg_dump`), los diseños (`media.tar.gz`) y la huella SHA-256 de cada archivo, y borra los respaldos de más de 30 días. Para otra carpeta: `sudo bash deploy/respaldo.sh /ruta`.

Respaldo diario automático: abrir `sudo crontab -e` y agregar esta línea, con la ruta donde quedó la carpeta `kotoduo`:

```
0 23 * * * bash /home/usuario/kotoduo/deploy/respaldo.sh >> /var/log/kotoduo-respaldo.log 2>&1
```

Regla 3-2-1: una vez a la semana, copiar `/var/backups/kotoduo` a un disco externo y a una carpeta en la nube, por ejemplo `sudo rsync -a /var/backups/kotoduo/ /media/disco/kotoduo/`.

Prueba de restauración, una vez al mes:

```bash
sudo bash deploy/restaurar.sh /var/backups/kotoduo/<fecha> kotoduo_prueba_dic
```

Comprueba las huellas y rechaza un respaldo alterado, restaura en la base nueva del segundo argumento (por defecto `kotoduo_restaurada`) sin tocar la que está en uso y muestra cuántas órdenes y eventos tiene.

Usar un respaldo después de una falla:

1. Restaurarlo en una base nueva: `sudo bash deploy/restaurar.sh /var/backups/kotoduo/<fecha> kotoduo_15dic`.
2. En `app/.env`, cambiar `DB_NAME=kotoduo_15dic` y repetir el `up` del paso 5 de la sección 4.
3. Recuperar los diseños: `sudo docker compose -p kotoduo exec -T web tar -C /app -xzf - < /var/backups/kotoduo/<fecha>/media.tar.gz`.

La base anterior queda intacta para revisar qué pasó.

### En el PC de desarrollo (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\respaldo.ps1
powershell -ExecutionPolicy Bypass -File .\tools\restaurar.ps1 -Carpeta <carpeta del respaldo>
```

Respaldan la base `kotoduo_impl` del PC de desarrollo con los programas de PostgreSQL de `%USERPROFILE%\.kotoduo\pgsql\bin`. El respaldo queda en `%USERPROFILE%\.kotoduo\respaldos`, con la base, los diseños (`media.zip`) y las huellas SHA-256. La restauración rechaza un respaldo alterado y crea una base nueva, sin tocar la actual.

## 6. Trabajo en equipo y mantención

Ver [CONTRIBUTING.md](CONTRIBUTING.md) para el flujo de trabajo y [MANTENCION.md](MANTENCION.md) para el plan de mantención.
