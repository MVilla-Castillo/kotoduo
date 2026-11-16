# Kotoduo · Seguimiento de producción

Prototipo funcional del Proyecto Integrado, construido en el Sprint 1 (12 al 16 de noviembre de 2026). Cada orden sigue la ruta de etapas de su tipo de trabajo, en un flujo único y ordenado; cada área ve su tarea actual y la siguiente; cada cambio queda en el historial.

Flujo (como lo indicó Kotoduo): Ventas registra la orden → Diseño sube la versión → Ventas registra el OK del cliente y el sistema ingresa la orden a producción → la líder de producción asigna cada etapa a un operario de Producción o de Sublimación (y puede marcarla prioritaria) → el operario ve en Mi área lo asignado y lo termina en 2 toques. Cualquier trabajador detiene un trabajo con un comentario y solo la líder o Administración lo reanudan. Los archivos de diseño se guardan en `app/media/disenos/` (no versionado) y solo se descargan con sesión iniciada.

| Carpeta | Contenido |
|---|---|
| `app/` | Aplicación Django 5.2 + PostgreSQL 17, pruebas (`app/tests/`) y carga con Locust (`app/pruebas_carga/`) |
| `tools/pg.ps1` | Inicia y detiene el PostgreSQL portable local |

## Ejecutar (Windows, local)

Requisitos: Python 3.13, [uv](https://docs.astral.sh/uv/). PostgreSQL portable ya inicializado en `%USERPROFILE%\.kotoduo` (ver `tools/pg.ps1`).

```powershell
.\tools\pg.ps1 start                      # levantar PostgreSQL
cd app
uv venv .venv; uv pip install -r requirements.txt
copy .env.example .env                    # completar valores (solo la primera vez)
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py seed_demo  # datos ficticios (solo crea órdenes si la base no tiene)
.venv\Scripts\python manage.py runserver
```

Para la disertación existe una base aparte, `kotoduo_demo`, cargada con `seed_demo` (2 áreas, 6 usuarios y 5 órdenes: tres en producción, una de ellas sin asignar; una esperando al cliente y otra sin diseño), sin tocar la base de desarrollo. Se levanta con `DEBUG=False` para que un enlace equivocado muestre la página 404 en español y no la página técnica de Django (`--insecure` sirve los archivos estáticos sin Nginx):

```powershell
cd app; $env:DB_NAME = "kotoduo_demo"; $env:DEBUG = "False"; $env:SECURE_SSL_REDIRECT = "False"
.venv\Scripts\python manage.py runserver 127.0.0.1:8001 --insecure
```

Abrir http://127.0.0.1:8000 (o :8001 para la demo). Usuarios demo (contraseña = `DEMO_PASSWORD` de `app/.env`): `admin` (Administración), `lider` (Líder de producción), `ventas`, `diseno`, `op_produccion` (operario de Producción), y `op_sublimacion` (operario de Sublimación). Solo la líder reanuda un trabajo detenido.

## Pruebas

```powershell
cd app; .venv\Scripts\python -m pytest
```

Rendimiento (CP-23) y dependencias (CP-31):

```powershell
cd app; $env:DEMO_PASSWORD = "<valor de app/.env>"
uv run --no-project --with locust locust -f pruebas_carga/locustfile.py --host http://127.0.0.1:8000 --headless -u 20 -r 5 -t 10m --csv cp23
uv run --no-project --with pip-audit pip-audit -r requirements.txt
```

Seguridad (CP-24): OWASP ZAP 2.17 está en `%USERPROFILE%\.kotoduo\zap\ZAP_2.17.0` (fuera de OneDrive) y necesita Java 17. Se escanea el servidor con `DEBUG=False` en el puerto 8002, igual que la demo pero con la base `kotoduo`, con un plan de automatización: arañazo solo por GET, sin enviar formularios, y análisis pasivo con una sesión de Coordinación.
