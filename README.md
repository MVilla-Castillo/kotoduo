# Kotoduo · Seguimiento de producción

Prototipo funcional del Proyecto Integrado, construido en el Sprint 1 (12 al 16 de noviembre de 2026). Cada orden avanza por las etapas de su tipo de trabajo; cada área ve su tarea actual y la siguiente; cada cambio queda en el historial.

Control y diseños: ninguna orden se libera sin un diseño aceptado (Diseño sube la versión → Coordinación la valida → Ventas registra la respuesta del cliente); cualquier trabajador detiene un trabajo con un comentario y solo Coordinación o Administración lo reanudan; Coordinación marca una orden como prioritaria y la asigna a una persona del área. Los archivos de diseño se guardan en `app/media/disenos/` (no versionado) y solo se descargan con sesión iniciada.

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

Para la disertación existe una base aparte, `kotoduo_demo`, cargada con `seed_demo` (órdenes con diseño aceptado, una por validar y otra por subir), sin tocar la base de desarrollo. Se levanta con `DEBUG=False` para que un enlace equivocado muestre la página 404 en español y no la página técnica de Django (`--insecure` sirve los archivos estáticos sin Nginx):

```powershell
cd app; $env:DB_NAME = "kotoduo_demo"; $env:DEBUG = "False"; $env:SECURE_SSL_REDIRECT = "False"
.venv\Scripts\python manage.py runserver 127.0.0.1:8001 --insecure
```

Abrir http://127.0.0.1:8000 (o :8001 para la demo). Usuarios demo (contraseña = `DEMO_PASSWORD` de `app/.env`): `admin`, `coordinacion`, `ventas`, `diseno`, `op_bordado`, `op_confeccion`, `op_sublimacion`, `op_impresion`, `op_grabado`, `op_terminacion`, `op_instalacion`, `pantalla`.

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
