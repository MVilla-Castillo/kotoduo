# Kotoduo · Seguimiento de producción

Sistema web para que cada trabajo de Kotoduo avance por sus etapas sin depender de que la líder de producción esté presente.

**Flujo:** Ventas registra la orden → Diseño sube el diseño → Ventas registra el OK del cliente y la orden pasa a producción → la líder asigna la etapa a un operario desde el tablero; si el área tiene un solo operario activo, la etapa le queda asignada sola → el operario la termina desde el celular en 2 toques y, si la siguiente es de su misma área, sigue con ella sin esperar a la líder. Si debe seguir otra persona, el operario pide el cambio y la líder reasigna o lo mantiene. Cualquiera puede detener un trabajo con un motivo; lo reanudan la líder, Administración o Ventas, y mientras tanto el operario sigue con el resto de su cola. Si una etapa se registró por error, la líder o Administración devuelven la orden a la etapa anterior. Si el cliente cancela, Ventas, la líder o Administración anulan la orden con un motivo. Cada mensaje dice qué pasó y qué sigue. Todo queda en un historial que no se puede modificar.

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

Carga y estrés, desde el PC contra el sistema en EC2, antes de cargar datos reales:

1. En la instancia, crear 200 órdenes de prueba y dejar anotando CPU y RAM cada 2 segundos:
   ```bash
   cd ~/kotoduo
   sudo docker compose -p kotoduo exec web python manage.py seed_demo --carga 195
   bash app/pruebas_carga/recursos.sh ~/recursos.csv
   ```
2. En el PC, carga normal de 20 usuarios y después estrés subiendo de a 1 usuario por segundo hasta 80:
   ```powershell
   cd app
   $env:DEMO_PASSWORD = "<valor de app/.env>"
   $env:REGISTRO = "carga.csv"
   uv run --no-project --with locust locust -f pruebas_carga/locustfile.py --host https://kotoduo.duckdns.org --headless -u 20 -r 5 -t 5m
   $env:REGISTRO = "estres.csv"
   uv run --no-project --with locust locust -f pruebas_carga/locustfile.py --host https://kotoduo.duckdns.org --headless -u 80 -r 1 -t 3m
   ```
3. En la instancia, detener `recursos.sh` con Ctrl+C y revisar que ningún avance quedó registrado dos veces:
   ```bash
   sudo docker compose -p kotoduo exec -T web python manage.py shell < app/pruebas_carga/integridad.py
   ```

`carga.csv` trae, además de cada petición, cuánto tarda un avance del operario en verse en el tablero de la líder (`avance_en_tablero`). Al terminar, borrar los datos de prueba como dice la nota del paso 6.

## 4. Despliegue en AWS EC2 (Docker)

El sistema corre en una instancia EC2 de AWS con Docker: Nginx, Django con Gunicorn y PostgreSQL 17, cada uno en su contenedor. Se entra con HTTPS por un subdominio gratuito de DuckDNS que apunta a la IP elástica de la instancia; el certificado es de Let's Encrypt. La instancia no necesita Python ni PostgreSQL: Docker los trae. En los ejemplos, `203.0.113.10` es la IP elástica y `kotoduo.duckdns.org` el subdominio.

1. En la consola de EC2, crear la instancia:
   - Imagen Ubuntu Server 24.04 LTS (x86_64), tipo `t3.small`, disco de 20 GB `gp3`.
   - Par de llaves: guardar el `.pem` en el PC del responsable, nunca en el repositorio.
   - Asociarle una IP elástica, para que la dirección no cambie al detener la instancia.
   - En [duckdns.org](https://www.duckdns.org), iniciar sesión, crear el subdominio y poner la IP elástica en `current ip`. Como la IP elástica no cambia, no hay que actualizarlo después. El token de DuckDNS se guarda como una clave: permite cambiar a qué IP apunta el subdominio.
   - Reglas de entrada del Security Group:

     | Puerto | Origen | Para qué |
     |---|---|---|
     | 443 | `0.0.0.0/0` | El sistema, también desde los celulares con datos móviles |
     | 80 | `0.0.0.0/0` | Emitir y renovar el certificado; Nginx solo redirige al 443 |
     | 22 | IP del equipo, `/32` | SSH y FileZilla |

     Docker publica los puertos por su cuenta y no respeta `ufw`: el firewall es el Security Group.
2. Entrar por SSH desde el PC (`ssh -i kotoduo.pem ubuntu@203.0.113.10`), dejar la hora de Chile y 2 GB de memoria virtual:

   ```bash
   sudo timedatectl set-timezone America/Santiago
   sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
   echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab
   ```

   Instalar Docker Engine y el plugin Compose siguiendo la [guía oficial](https://docs.docker.com/engine/install/ubuntu/) y dejarlo como servicio: `sudo systemctl enable --now docker`. Así los contenedores vuelven a partir solos cada vez que la instancia enciende.
3. Descargar el código y crear la configuración:

   ```bash
   git clone https://github.com/MVilla-Castillo/kotoduo.git
   cd kotoduo
   git tag
   git checkout v1.0
   cp app/.env.example app/.env
   cp deploy/db.env.example deploy/db.env
   ```

   `git tag` lista las versiones; usar la más nueva en vez de `v1.0`. Si se sube con FileZilla, subir el ZIP de la versión descargado desde GitHub, no la carpeta del PC: trae `.venv` y scripts con fin de línea de Windows que impiden crear el usuario de la base.
4. Abrir `app/.env` con `nano app/.env` y completar:
   - `SECRET_KEY`: pegar lo que muestra `python3 -c "import secrets; print(secrets.token_urlsafe(50))"`.
   - `DB_USER=kotoduo_app` y `DB_PASSWORD` con una clave nueva: es el usuario con que la aplicación entra a la base.
   - `ALLOWED_HOSTS=kotoduo.duckdns.org,203.0.113.10`, con el subdominio y la IP elástica. La IP sirve para entrar si DuckDNS no responde; el navegador mostrará una advertencia porque el certificado es del subdominio.
   - Opcional, `WEB_CONCURRENCY`: procesos de Gunicorn, por defecto 3. En una instancia de 1 GB, usar 2.

   Abrir `deploy/db.env` con `nano deploy/db.env` y poner en `DB_ADMIN_PASSWORD` otra clave distinta: es el usuario dueño de la base, que solo usan las migraciones. La base toma las dos claves la primera vez que parte; cambiarlas después no cambia las de la base.
5. Obtener el certificado HTTPS del subdominio, antes del primer `up`. `getent hosts kotoduo.duckdns.org` debe mostrar la IP elástica:

   ```bash
   sudo snap install --classic certbot
   sudo certbot certonly --standalone -d kotoduo.duckdns.org --cert-name kotoduo --register-unsafely-without-email --agree-tos -n
   ```

   El certificado dura 90 días y certbot lo renueva solo cuando faltan 30.
6. Levantar el sistema y crear la cuenta del desarrollador:

   ```bash
   sudo docker compose --env-file app/.env --env-file deploy/db.env -p kotoduo up --build -d
   sudo docker compose -p kotoduo ps
   sudo docker compose -p kotoduo exec web python manage.py createsuperuser
   ```

   `ps` debe mostrar `db`, `web` y `nginx` en estado `Up`; `migrar` aplica las migraciones y termina.
7. Dejar la renovación sin detener Nginx y recargarlo con cada certificado nuevo:

   ```bash
   sudo mkdir -p /var/www/certbot
   sudo certbot reconfigure --cert-name kotoduo --webroot -w /var/www/certbot
   printf '#!/bin/sh\ndocker exec kotoduo-nginx-1 nginx -s reload\n' | sudo tee /etc/letsencrypt/renewal-hooks/deploy/recargar-nginx.sh
   sudo chmod +x /etc/letsencrypt/renewal-hooks/deploy/recargar-nginx.sh
   sudo certbot renew --dry-run
   ```
8. Iniciar sesión en `https://kotoduo.duckdns.org` con la cuenta del paso 6 y, en **Administración**, crear las áreas, los tipos de trabajo con sus etapas y un usuario por trabajador, con su rol y, si es operario, su área. Crear también la cuenta de Administración de la empresa: la del paso 6 es solo del desarrollador.
9. En cada celular, conectado al internet del local, abrir `https://kotoduo.duckdns.org` y elegir «Agregar a pantalla de inicio».

No usar `seed_demo` con datos reales: crea usuarios de ejemplo que comparten una contraseña. Si se usó para pruebas, antes del uso real borrar todo con `sudo docker compose -p kotoduo down -v` y repetir desde el paso 6.

En AWS Academy Learner Lab la instancia se detiene al cerrar la sesión y vuelve a encender al abrirla: Docker levanta los contenedores, y el certificado de 90 días sigue vigente aunque la instancia pase días detenida. Antes de cerrar la sesión, respaldar y bajar el respaldo al PC (sección 5).

| Para | Comando, desde la carpeta `kotoduo` |
|---|---|
| Ver los registros | `sudo docker compose -p kotoduo logs -f web` |
| Detener | `sudo docker compose -p kotoduo down`. Nunca agregar `-v`: borra la base y los diseños |

Nginx atiende HTTPS, sirve los archivos estáticos y pasa el resto a Gunicorn, con 3 procesos salvo que `WEB_CONCURRENCY` diga otro número, que usa PostgreSQL 17. La base no publica su puerto: solo la ven los otros contenedores. Los datos, los diseños y los registros quedan en volúmenes de Docker, en el disco de la instancia. La aplicación entra a PostgreSQL con un usuario que solo lee y escribe filas: no puede crear ni borrar tablas, vaciar tablas ni desactivar triggers. Docker guarda hasta 30 MB de registros por contenedor y `seguridad.log` rota a los 5 MB, con 5 copias. Al terminar (no detener) la instancia, AWS borra su disco: activar la protección contra terminación.

### Versiones

`main` es la versión de producción: solo cambia por un pull request con las pruebas automáticas aprobadas (ver [CONTRIBUTING.md](CONTRIBUTING.md)). Cada versión que se instala en el servidor lleva una etiqueta, por ejemplo `v1.1`. GitHub no se conecta al servidor: el servidor descarga la versión.

| Para | Comandos, desde la carpeta `kotoduo` |
|---|---|
| Instalar una versión nueva | `sudo bash deploy/respaldo.sh`, `git fetch --tags`, `git checkout v1.1` y repetir el `up` del paso 6 |
| Volver a la versión anterior | `git checkout v1.0` y repetir el `up` del paso 6. Si la versión nueva traía cambios en la base (migraciones nuevas), usar además el respaldo tomado antes de instalarla, como dice la sección 5 |

### Acceso desde otra red

El 443 está abierto a cualquier IP para que los operarios entren también con datos móviles. Protegen el inicio de sesión el bloqueo tras 5 intentos fallidos, HTTPS y el registro `seguridad.log`, que se revisa cada semana. Para cerrarlo, dejar el 443 solo para la IP del local en el Security Group, o una VPN con WireGuard si alguien debe entrar siempre desde fuera.

## 5. Respaldo y restauración

### En el servidor (Docker)

```bash
sudo bash deploy/respaldo.sh
```

Guarda en `/var/backups/kotoduo/<fecha>` la base (`pg_dump`), los diseños (`media.tar.gz`) y la huella SHA-256 de cada archivo, y borra los respaldos de más de 30 días. Para otra carpeta: `sudo bash deploy/respaldo.sh /ruta`.

Respaldo automático cada día a las 23:00 y cada vez que la instancia enciende: abrir `sudo crontab -e` y agregar estas líneas, con la ruta donde quedó la carpeta `kotoduo`:

```
0 23 * * * bash /home/ubuntu/kotoduo/deploy/respaldo.sh >> /var/log/kotoduo-respaldo.log 2>&1
@reboot sleep 120 && bash /home/ubuntu/kotoduo/deploy/respaldo.sh >> /var/log/kotoduo-respaldo.log 2>&1
```

En Learner Lab la instancia suele estar detenida a las 23:00: el respaldo al encender guarda lo que se hizo en la sesión anterior.

Regla 3-2-1: los respaldos quedan en el mismo disco de la instancia. Una vez a la semana, Administración entra a **Administración → Respaldos**, descarga el más reciente (un archivo `.tar` con la base, los diseños y las huellas) y lo copia a un disco externo cifrado. La descarga queda en `seguridad.log`. La página lee `/var/backups/kotoduo`, la carpeta por defecto de `respaldo.sh`. Quien tenga la llave también puede bajarlos con `scp -i kotoduo.pem -r ubuntu@203.0.113.10:/var/backups/kotoduo .`.

Para restaurar un respaldo descargado, subirlo a la instancia y extraerlo con `tar -xf kotoduo_<fecha>.tar -C /var/backups/kotoduo`; queda la carpeta `<fecha>` que usa `restaurar.sh`.

Prueba de restauración, una vez al mes:

```bash
sudo bash deploy/restaurar.sh /var/backups/kotoduo/<fecha> kotoduo_prueba_dic
```

Comprueba las huellas y rechaza un respaldo alterado, restaura en la base nueva del segundo argumento (por defecto `kotoduo_restaurada`) sin tocar la que está en uso y muestra cuántas órdenes y eventos tiene.

Usar un respaldo después de una falla:

1. Restaurarlo en una base nueva: `sudo bash deploy/restaurar.sh /var/backups/kotoduo/<fecha> kotoduo_15dic`.
2. En `app/.env`, cambiar `DB_NAME=kotoduo_15dic` y repetir el `up` del paso 6 de la sección 4.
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
