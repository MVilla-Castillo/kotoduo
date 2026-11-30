## 4.5 Criterio 2.1.5 – Estándares de programación segura

### 4.5.1 Fuentes adoptadas

| Referencia | Uso en el proyecto |
|---|---|
| OWASP ASVS 5.0.0 (nivel 1, controles seleccionados; OWASP Foundation, 2025a) | Referencia principal para formular controles verificables |
| OWASP Top 10:2025 (OWASP Foundation, 2025b) | Priorizar amenazas |
| OWASP Cheat Sheet Series (OWASP Foundation, s.f.-a) | Implementación concreta (contraseñas, sesiones, CSRF, XSS, archivos, registros) |
| OWASP WSTG (OWASP Foundation, s.f.-b) | Diseño de casos de prueba de seguridad |
| NIST SP 800-218 SSDF (National Institute of Standards and Technology, 2022) | Prácticas de proceso: revisión de código, dependencias, pruebas |
| Leyes 19.628 y 21.719; Código del Trabajo art. 154 bis | Minimización y reserva de datos de los trabajadores |

### 4.5.2 Roles y matriz de permisos

Fuente única en `cuentas/permisos.py` (matriz del Informe 1, sección 10.1.1, con los cambios C3–C5 pendientes de validación P1). **Responsabilidades:** Administración gestiona cuentas, configuración y auditoría; Coordinación mantiene el flujo del taller; Ventas registra la información completa; Diseño entrega diseños y archivos de producción; Operario ejecuta y registra su avance; Pantalla es una cuenta de dispositivo sin escritura; un usuario no registrado solo ve el inicio de sesión.

| Acción | Admin. | Coord. | Ventas | Diseño | Operario | Pantalla |
|---|---|---|---|---|---|---|
| Ver tablero y órdenes | Sí | Sí | Sí | Sí | Sí | Lectura |
| Crear orden | Sí | Sí | Sí | No | No | No |
| Editar orden [S2] | Sí | Sí | Propias | No | No | No |
| Liberar; priorizar y reasignar [S2] | Sí | Sí | No | No | No | No |
| Subir versión de diseño [S2] | Sí | Sí | No | Sí | No | No |
| Validar diseño (supuesto S1) [S2] | Sí | Sí | No | No | No | No |
| Registrar aceptación del cliente [S2] | Sí | Sí | Sí | No | No | No |
| Detener trabajo (supuesto S2) [S2] | Sí | Sí | Sí | Sí | Sí | No |
| Reanudar y cerrar (supuesto S3) [S2] | Sí | Sí | No | No | No | No |
| Tomar y registrar avance | Sí | Sí | No | Su área | Su área | No |
| Usuarios, configuración y auditoría | Sí | No | No | No | No | No |
| Eliminar órdenes o historial | No | No | No | No | No | No |
| Exportar datos | No aplica en esta versión | — | — | — | — | — |

Nadie elimina órdenes ni eventos: la configuración sin uso se desactiva y el historial es de solo inserción (SEG-09). No existe exportación en esta versión, lo que reduce la exposición de datos.

### 4.5.3 Activos y amenazas

| Activo | Amenaza (OWASP Top 10:2025) | Impacto |
|---|---|---|
| Flujo de órdenes | A01 Control de acceso roto: un rol avanza o libera sin permiso | Producción de trabajos no aprobados |
| Credenciales | A07 Fallas de autenticación: fuerza bruta, contraseñas débiles | Suplantación; pérdida de autoría |
| Confidencialidad de la información (RNF07) | A01, A04: acceso por rol indebido, tráfico sin cifrar | Exposición de diseños de clientes y registros de trabajadores |
| Datos de órdenes y ficha | A05 Inyección (SQL, XSS) | Alteración o robo de datos; ejecución de código en navegadores |
| Sesiones | A01/A07: CSRF, robo de cookie | Acciones en nombre de otro |
| Historial | A09 Fallas de registro: borrado o alteración | Pérdida de trazabilidad |
| Configuración y secretos | A02 Configuración insegura; A04 Fallas criptográficas | Exposición de clave secreta o de trazas |
| Archivos de diseño [S2] | A01/A08: acceso indebido, archivo malicioso | Fuga de diseños de clientes |
| Dependencias | A03 Fallas de la cadena de suministro | Vulnerabilidad heredada |
| Disponibilidad | A10 Manejo indebido de condiciones excepcionales; pérdida de datos | Vuelve la dependencia de las personas |

### 4.5.4 Controles de seguridad

| ID / riesgo — estado | Regla exigida | Rol / módulo | Fuente | Evidencia → prueba |
|---|---|---|---|---|
| SEG-01 / A01 — Implementado (Sprint 1) | Toda operación verifica `puede(usuario, acción, orden)` en el servidor, aunque el botón esté oculto o se llame directo por URL; cambios de estado solo por POST | Todos · vistas y servicios | ASVS V8; Authorization CS | `permisos.py` + decorador `requiere_permiso` → CP-03, CP-10, CP-12, CP-15, CP-17 |
| SEG-02 / A07 — Implementado (Sprint 1) | Contraseñas con Argon2id; mínimo 8 caracteres, no comunes ni numéricas ni parecidas al usuario | Usuario | ASVS V6, V11; Password Storage CS | `PASSWORD_HASHERS`, validadores (Django Software Foundation, 2025a) → CP-04 |
| SEG-03 / A05 — Implementado (Sprint 1) | Consultas solo vía ORM; prohibido concatenar SQL; `raw()` solo con parámetros | Todo el código | ASVS V1; Query Parameterization CS | Convención + revisión de código → CP-09 |
| SEG-04 / A01 — Implementado (Sprint 1) | Token CSRF en todo formulario POST | Todas las vistas | ASVS V3; CSRF CS | `CsrfViewMiddleware` → CP-32, CP-24 |
| SEG-05 / A05 — Sprint 1; CSP en Sprint 3 | Escape automático de plantillas; prohibido el filtro safe con datos de usuario; CSP en S3 | Plantillas | ASVS V1, V3; XSS CS | Autoescape + revisión → CP-09, CP-24 |
| SEG-06 / A06 — Implementado (Sprint 1) | Validación de entradas en el servidor: tipos, obligatorios, rangos, largo y formato de la ficha | Formularios | ASVS V2; Input Validation CS | `forms.py` → CP-06, CP-08 y pruebas unitarias de la ficha |
| SEG-07 / A07 — Implementado (Sprint 1) | Sesión con cookie HttpOnly, SameSite=Lax, expiración 8 h, `Secure` en producción; cierre de sesión por POST | Sesiones | ASVS V7; Session Management CS | `settings.py` → CP-32 |
| SEG-08 / A07 — Implementado (Sprint 2) | Bloqueo de 15 minutos tras 5 intentos fallidos, por usuario + IP | Inicio de sesión | ASVS V6 | `settings.py` (`AXES_*`) → `tests/test_acceso.py` → CP-25 |
| SEG-09 / A09 — Implementado (Sprint 1) | Eventos de solo inserción (no editables ni eliminables); inicio de sesión exitoso y fallido en `logs/seguridad.log`, sin contraseñas | Auditoría | ASVS V16; Logging CS | `Evento.save/delete`, trigger PostgreSQL, señales de inicio de sesión → CP-02, CP-18 |
| SEG-10 / A10, A02 — Parcial (Sprint 1) | `DEBUG=False` en producción; páginas 403/404/500 genéricas sin trazas | Configuración | ASVS V16; Error Handling CS | Plantilla 403; 404/500 en S2 → CP-10 |
| SEG-11 / A02, A04 — Implementado (Sprint 1) | Secretos en `.env` fuera del repositorio; clave secreta por entorno | Configuración | ASVS V13; Secrets Management CS | `.gitignore`, `.env.example` → Revisión |
| SEG-12 / A01, A08 — Implementado (Sprint 2) | Archivos: PNG/JPG/PDF ≤ 10 MB, nombre aleatorio, SHA-256, sin URL pública y descarga autorizada por objeto (operario solo su área en producción; Pantalla sin acceso) | Diseños | ASVS V5; File Upload CS | `diseno_archivo`, `permisos.VER_DISENO` → `tests/test_archivos.py` → CP-28 |
| SEG-13 / A03 — Implementado (Sprint 1) | Dependencias con versión fijada y auditadas con pip-audit antes de cada entrega | Proyecto | ASVS V15; SSDF | `requirements.txt`; pip-audit sin vulnerabilidades (12-nov) → CP-31 |
| SEG-14 / A02, A04 — Cabeceras (Sprint 1); TLS en despliegue | TLS 1.2+, HSTS, `nosniff`, `X-Frame-Options: DENY`, cookies `Secure` | Despliegue | ASVS V12, V3 | `settings.py` (cabeceras), Nginx → CP-32, CP-24 |
| SEG-15 / disponibilidad — Planificado (Sprint 3) | Respaldo diario cifrado 3-2-1 y prueba de restauración | Infraestructura | ASVS V14; RNF05 | Procedimiento de respaldo → CP-30 |
| SEG-16 / privacidad — Implementado (Sprint 1) | Minimización: sin precios, contactos ni datos financieros; historial solo para Administración | Modelo de datos | Leyes 19.628/21.719; ASVS V14 | Formulario y modelo sin esos campos → CP-07 |
| SEG-17 / A07 — Planificado (despliegue) | Segundo factor (aplicación autenticadora en dispositivo de la empresa) para Administración si existe acceso remoto; acceso remoto solo por VPN | Administración | ASVS V6; Informe 1 §10.1.1 | Configuración de despliegue → Revisión |

### 4.5.5 Estándares de codificación segura del equipo

Reglas obligatorias para todo el código; forman parte de la definición de terminado y se revisan en cada integración. La columna central muestra dónde ya se cumplen en el prototipo.

| Estándar | Regla | Implementación verificable | Fuente |
|---|---|---|---|
| E1 Validación de entradas | Todo dato externo pasa por un formulario de Django (tipo, obligatorio, límites) o una conversión validada en el servicio; nunca se confía en el navegador | `produccion/forms.py` (`OrdenForm`, `interpretar_ficha`); `services.avanzar` valida `etapa_esperada` → CP-06, CP-08 | Input Validation CS; ASVS V2 |
| E2 Autenticación y autorización en el servidor | Toda vista exige sesión; toda acción pasa por `exigir()`; las reglas viven solo en `permisos.py` | `login_required` (y `login_parcial` en parciales HTMX); `requiere_permiso` y `exigir()` en `services.py` → 72 combinaciones rol × acción probadas | Authorization CS; ASVS V8 |
| E3 Acceso a datos | Solo ORM (consultas parametrizadas); cambios de estado solo en `services.py`, dentro de `transaction.atomic()` | Ningún SQL concatenado; `select_for_update` en `_bloquear` → CP-09, CP-16 | Query Parameterization CS; ASVS V1 |
| E4 Gestión de errores | Mensajes genéricos en español; el detalle técnico solo en el registro del servidor; `DEBUG=False` fuera de desarrollo | `templates/403.html`; mensaje genérico de login; `check --deploy` → CP-02, CP-10 | Error Handling CS; ASVS V16 |
| E5 Criptografía | Argon2id para contraseñas; TLS en tránsito; respaldos cifrados; sin algoritmos propios | `PASSWORD_HASHERS` → CP-04; TLS y respaldo en el despliegue (SEG-14, SEG-15) | Password Storage CS; ASVS V11 |
| E6 Secretos | Solo en variables de entorno; `.env` nunca se versiona | `django-environ`; `.gitignore`; `.env.example` sin valores reales | Secrets Management CS; ASVS V13 |
| E7 Registros | Quién, qué y cuándo; nunca contraseñas, tokens ni datos excluidos por ley | `cuentas/signals.py` → `logs/seguridad.log`; `Evento` de solo inserción → CP-02, CP-18 | Logging CS; ASVS V16 |
| E8 Dependencias | Versiones fijadas y auditadas antes de cada entrega | `requirements.txt` con `==`; pip-audit sin hallazgos → CP-31 | SSDF PW.4; ASVS V15 |
| E9 Revisión de código | Cada cambio lo revisa el otro integrante con esta lista antes de integrarlo | Proceso del equipo desde el Sprint 1 (Git) | SSDF PW.7 |

### 4.5.6 Soporte de la infraestructura y del modelo de datos

Nginx concentra TLS y cabeceras; PostgreSQL solo escucha en localhost; la red de invitados está separada; la administración remota usa VPN y, si se comparte servidor con Softland o el ERP, se aísla con contenedores y firewall (Informe 1, §10.1.5). El modelo de datos aporta rol y área a la autorización (SEG-01), eventos de solo inserción (SEG-09) y la ausencia de columnas para datos excluidos (SEG-16).
