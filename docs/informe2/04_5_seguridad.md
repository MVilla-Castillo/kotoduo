## 4.5 Criterio 2.1.5 – Estándares de programación segura

Como referencia principal para formular controles verificables se adopta OWASP ASVS 5.0.0, nivel 1 (OWASP Foundation, 2025a). Se complementa con OWASP Top 10:2025 para priorizar amenazas (OWASP Foundation, 2025b), la OWASP Cheat Sheet Series para la implementación (OWASP Foundation, s.f.-a), WSTG para los casos de prueba de seguridad (OWASP Foundation, s.f.-b) y NIST SSDF SP 800-218 para el proceso (National Institute of Standards and Technology, 2022). Los datos de los trabajadores se rigen por las Leyes 19.628 y 21.719 y el artículo 154 bis del Código del Trabajo.

### 4.5.1 Roles y matriz de permisos

La matriz tiene una fuente única en `cuentas/permisos.py` y corresponde a la de la sección 10.1.1 del Informe 1, con los cambios C3 a C5, pendientes de validar en P1.

| Acción | Admin. | Coord. | Ventas | Diseño | Operario | Pantalla |
|---|---|---|---|---|---|---|
| Ver tablero y órdenes | Sí | Sí | Sí | Sí | Sí | Lectura |
| Crear orden | Sí | Sí | Sí | No | No | No |
| Editar orden [S2] | Sí | Sí | Propias | No | No | No |
| Liberar; priorizar y asignar | Sí | Sí | No | No | No | No |
| Subir versión de diseño | Sí | Sí | No | Sí | No | No |
| Validar diseño (S1) | Sí | Sí | No | No | No | No |
| Registrar aceptación del cliente | Sí | Sí | Sí | No | No | No |
| Detener trabajo (S2) | Sí | Sí | Sí | Sí | Sí | No |
| Reanudar (S3); cerrar [backlog] | Sí | Sí | No | No | No | No |
| Tomar y registrar avance | Sí | Sí | No | Su área | Su área | No |
| Usuarios, configuración y auditoría | Sí | No | No | No | No | No |
| Eliminar órdenes o historial | No | No | No | No | No | No |

Nadie elimina órdenes, eventos ni versiones de diseño, esta versión no exporta datos y un usuario no registrado solo ve el inicio de sesión y no puede descargar diseños.

En cuanto a responsabilidades, Administración gestiona cuentas, configuración y auditoría; Coordinación mantiene el flujo; Ventas registra la información completa; Diseño entrega los archivos; Operario registra su avance; y Pantalla es una cuenta de dispositivo sin escritura.

### 4.5.2 Amenazas y controles

Los activos protegidos son el flujo de órdenes, las credenciales, las sesiones, los datos y fichas, el historial, los secretos, los archivos de diseño, las dependencias y la disponibilidad. Cada control indica la amenaza del Top 10:2025 que mitiga; las fuentes de cada regla están en la tabla de estándares de la sección 4.5.3.

| ID / amenaza | Regla exigida (rol o módulo) | Estado · evidencia → prueba |
|---|---|---|
| SEG-01 / A01 | Toda operación verifica `puede(usuario, acción, orden)` en el servidor, aunque el botón esté oculto; cambios de estado solo por POST (vistas y servicios) | Implementado · `permisos.py` → CP-03, 10, 12, 15, 17, 27 |
| SEG-02 / A07 | Argon2id; contraseña ≥ 8 caracteres, no común ni parecida al usuario (Usuario) | Implementado · validadores (Django Software Foundation, 2025a) → CP-04 |
| SEG-03 / A05 | Consultas solo por ORM; prohibido concatenar SQL (todo el código) | Implementado · revisión → CP-09 |
| SEG-04 / A01 | Token CSRF en todo POST (vistas) | Implementado · middleware → CP-32, CP-24 |
| SEG-05 / A05 | Escape automático; prohibido `safe` con datos de usuario; CSP estricta con solo `'self'` en toda respuesta | Implementado · `config/seguridad.py` → CP-09, CP-24 |
| SEG-06 / A06 | Validación en el servidor de tipo, obligatorio, rango y formato de la ficha (formularios) | Implementado · `forms.py` → CP-06, CP-08 |
| SEG-07 / A07 | Cookies de sesión y CSRF con HttpOnly y SameSite=Lax; sesión de 8 h; `Secure` en producción; cierre de sesión por POST | Implementado · `settings.py` → CP-32 |
| SEG-08 / A07 | Bloqueo de 15 min tras 5 intentos fallidos (inicio de sesión) | Implementado · django-axes, `settings.py` → CP-25 |
| SEG-09 / A09 | Eventos de solo inserción; log de inicios de sesión sin contraseñas (auditoría) | Implementado · trigger y señales → CP-02, CP-18 |
| SEG-10 / A10, A02 | `DEBUG=False` en producción; páginas de error genéricas | Implementado · 403, 404 y 500 propias → CP-10 |
| SEG-11 / A02, A04 | Secretos en `.env` fuera del repositorio (configuración) | Implementado · `.env.example` → revisión |
| SEG-12 / A01, A08 | Archivos PNG/JPG/PDF ≤ 10 MB con firma acorde a la extensión, nombre aleatorio, SHA-256, sin URL pública y descarga autorizada por orden: Administración, Coordinación, Ventas y Diseño ven todos; Operario solo los de una orden en producción de su área; Pantalla ninguno (diseños) | Implementado · `validar_archivo_diseno`, `diseno_archivo`, `VER_DISENO` → CP-28, `tests/test_archivos.py` |
| SEG-13 / A03 | Dependencias fijadas y auditadas antes de cada entrega (proyecto) | Implementado · pip-audit sin hallazgos → CP-31 |
| SEG-14 / A02, A04 | TLS 1.2+, HSTS, `nosniff`, `X-Frame-Options: DENY` en el despliegue | Cabeceras hechas; TLS al desplegar → CP-32, CP-24 |
| SEG-15 / disponibilidad | Respaldo diario cifrado 3-2-1 y restauración probada (infraestructura) | S3 → CP-30 |
| SEG-16 / privacidad | Sin precios, contactos ni datos financieros; historial solo para Administración (modelo de datos) | Implementado · → CP-07 |
| SEG-17 / A07 | Segundo factor y VPN para Administración si hay acceso remoto al despliegue | Planificado · revisión |

La infraestructura apoya estos controles: Nginx concentra TLS y cabeceras, PostgreSQL solo escucha en localhost y la red de invitados está separada, como define la sección 10.1.5 del Informe 1. El modelo de datos también los apoya, porque aporta el rol y el área a la autorización, registra eventos de solo inserción y no tiene columnas para datos excluidos.

### 4.5.3 Estándares de codificación segura del equipo

Las siguientes reglas son obligatorias para todo el código, forman parte de la definición de terminado y se revisan en cada integración; la tercera columna indica dónde se cumplen en el prototipo.

| Estándar | Regla | Implementación verificable | Fuente |
|---|---|---|---|
| E1 Validación de entradas | Todo dato externo pasa por un formulario de Django o por una conversión validada en el servicio; nunca se confía en el navegador | `forms.py` (`OrdenForm`, `interpretar_ficha`); `services.avanzar` valida `etapa_esperada`; `validar_archivo_diseno` revisa tipo, tamaño y firma → CP-06, CP-08, CP-28 | Input Validation CS; ASVS V2 |
| E2 Autorización en el servidor | Toda vista exige sesión; toda acción pasa por `exigir()`; las reglas viven solo en `permisos.py` | `login_required` (`login_parcial` en HTMX), `requiere_permiso` y `exigir()` en servicios → 72 combinaciones probadas | Authorization CS; ASVS V8 |
| E3 Acceso a datos | Solo ORM; cambios de estado solo en `services.py` dentro de `transaction.atomic()` | Sin SQL concatenado; `select_for_update` en `_bloquear` → CP-09, CP-16 | Query Parameterization CS; ASVS V1 |
| E4 Errores | Mensajes genéricos en español; el detalle solo en el registro del servidor; `DEBUG=False` fuera de desarrollo | `403.html`, `404.html` y `500.html`; login genérico; `check --deploy` → CP-02, CP-10 | Error Handling CS; ASVS V16 |
| E5 Criptografía | Argon2id para contraseñas; TLS en tránsito; sin algoritmos propios | `PASSWORD_HASHERS` → CP-04 | Password Storage CS; ASVS V11 |
| E6 Secretos | Solo en variables de entorno; `.env` nunca se versiona | django-environ, `.gitignore`, `.env.example` sin valores | Secrets Management CS; ASVS V13 |
| E7 Registros | Quién, qué y cuándo; nunca contraseñas, tokens ni datos excluidos | `signals.py` → `logs/seguridad.log`; `Evento` → CP-02, CP-18 | Logging CS; ASVS V16 |
| E8 Dependencias | Versiones fijadas y auditadas antes de cada entrega | `requirements.txt` con `==`; pip-audit → CP-31 | SSDF PW.4; ASVS V15 |
| E9 Revisión de código | Cada cambio lo revisa el otro integrante con esta lista | Proceso del equipo desde el Sprint 1 | SSDF PW.7 |
