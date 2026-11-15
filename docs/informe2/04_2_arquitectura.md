## 4.2 Criterio 2.1.2 – Arquitectura 4+1 e infraestructura tecnológica

Aplicación web cliente-servidor en capas, implementada como monolito modular en Django y documentada con el modelo 4+1 de Kruchten (1995). Sus elementos son la interfaz, con plantillas Django, CSS propio y HTMX que refresca cada 5 s; la lógica de negocio, en `produccion/services.py`; la autenticación, con `django.contrib.auth`, Argon2id y sesión de 8 h; la autorización, con la matriz única `cuentas/permisos.py`, verificada en el servidor; la persistencia, en PostgreSQL 17 con tablas y JSONB; y la configuración, en el panel de administración, solo para Administración. No hay servicios externos en esta versión. Se eligió porque dos personas mantienen un solo código y un solo despliegue, un mismo sitio sirve a celular, PC y pantalla, como pide RNF02, y Django ya incluye autenticación, CSRF, escape de plantillas y ORM parametrizado (Django Software Foundation, 2025b).

### 4.2.1 Vistas lógica y de desarrollo

`cuentas` agrupa usuario, roles y permisos; `produccion`, el flujo: área, tipo de trabajo, etapa, orden, versión de diseño y evento. La orden solo cambia de estado mediante `ServicioOrdenes`, el módulo `services.py`, que verifica permisos y registra un `Evento` en la misma transacción, como muestra la Figura 2. Cada componente de la Figura 3 es una carpeta de `app/`: `config`, `cuentas`, `produccion`, `templates`, `static`, `tests` y `pruebas_carga`. Las vistas llaman a los servicios y estos a modelos y permisos.

![Figura 2. Vista lógica: diagrama de clases de diseño.](../diagramas/img/clases.png)

![Figura 3. Vista de desarrollo: componentes y carpetas.](../diagramas/img/componentes.png)

### 4.2.2 Vista de procesos

La Figura 4 muestra el flujo crítico "Terminar etapa" con tres resultados: éxito, acceso denegado con 403, verificado en CP-15, y doble avance concurrente. Este último se resuelve bloqueando la fila con `SELECT … FOR UPDATE` y comparando la etapa esperada, de modo que dos toques simultáneos no saltan una etapa, como comprueba CP-16.

![Figura 4. Vista de procesos: secuencia "Terminar etapa" con éxito, acceso denegado y concurrencia.](../diagramas/img/secuencia_avanzar.png)

### 4.2.3 Vista física

Hoy el sistema funciona en un PC de desarrollo con Django y PostgreSQL 17 locales. La configuración propuesta, pendiente de validar en P2, se muestra en la Figura 5.

![Figura 5. Vista física: despliegue actual y propuesto.](../diagramas/img/despliegue.png)

Consiste en una VM Linux de 2 vCPU, 4 GB y 40 GB, en la nube o en un servidor propio, con Nginx para TLS en el puerto 443 y las cabeceras, Gunicorn con Django, PostgreSQL accesible solo desde localhost y un volumen para los diseños. El respaldo es diario y cifrado, con regla 3-2-1 y prueba de restauración mensual, lo que cubre RNF04, RNF05 y RNF07. Los clientes usan un navegador actual en Android 10+, iOS 15+ o PC, por HTTPS sobre el Wi-Fi WPA2/WPA3 de la empresa, con la red de invitados separada. Como la instalación en terreno requiere datos móviles, se favorece la nube o una VPN.

### 4.2.4 Vista de escenarios (+1)

| Escenario | Recorrido por las vistas | Requisitos |
|---|---|---|
| E1. Ventas registra 50 poleras bordadas, Diseño sube el diseño, el cliente lo acepta y la encargada libera la orden | Lógica: `Orden`, `VersionDiseno`, `Evento` · Desarrollo: `views` → `services.crear_orden`, `subir_diseno`, `validar_diseno`, `respuesta_cliente` y `liberar` · Procesos: Ventas → Diseño → Coordinación → Ventas → Coordinación · Física: PC → servidor → `media/disenos/` | HU01, HU02, HU05, RF01, RF02, RF04, RF09, RF10 |
| E2. Un operario termina Bordado y la orden aparece sola en Terminación | Lógica: `EtapaPlantilla.siguiente()` · Desarrollo: `services.avanzar` + parcial HTMX · Procesos: Figura 4 · Física: celular del operario y pantalla del taller | HU03, RF05–RF07, RNF01, RNF03 |

### 4.2.5 Decisiones y tecnologías

| Decisión / tecnología | Justificación ligada al proyecto | Alternativa descartada | Riesgo o pendiente |
|---|---|---|---|
| Web adaptable instalable (PWA; manifiesto en S3) | Un código para celular, PC y pantalla | App nativa, Flutter | Dispositivos y red del taller (P2) |
| Python 3.13 + Django 5.2 LTS, monolito modular | Equipo de 2; seguridad y administración incluidas; soporte extendido | SPA React + API; microservicios | Si crece, se expone una API sin rehacer la lógica |
| PostgreSQL 17 + JSONB (psycopg 3) | Transacciones, integridad referencial, bloqueo de fila y ficha variable sin tablas por tipo | MongoDB; una tabla por tipo | Servidor por validar |
| HTMX 2.0.4 servido localmente, sondeo cada 5 s | Cumple RNF03 sin SPA ni CDN; funciona sin internet (htmx, 2024) | WebSockets (Channels + Redis) | Carga: medida en CP-23 |
| Roles fijos y matriz única en código | Pequeña y probada (72 combinaciones rol × acción) | Permisos editables por interfaz | Un rol nuevo requiere código |
| Etapas y cola por área desde la administración | RNF09 y RF07 sin pantallas propias | Editor de flujos; asignación obligatoria | Interfaz menos amigable (solo Administración) |
| Diseños en un repositorio documental local (`media/disenos/`) con metadatos y SHA-256 en PostgreSQL | El operario ve la versión aceptada, sin servicios externos ni costo | Solo enlace a la nube; base documental aparte (MongoDB GridFS) | Disco (≤ 10 MB por archivo); enlace a la fuente en la nube en el backlog |
| argon2-cffi, django-environ, django-axes [S2] | Hash recomendado por OWASP; secretos fuera del código; bloqueo por intentos | bcrypt; secretos en código | Costo del hash en ingresos simultáneos (INC-04) |
| Nginx + Gunicorn en VM Linux | Estándar y económico; TLS y cabeceras centralizados | PaaS administrado | Nube o servidor propio (P2) |

Como herramientas de prueba se usan pytest y pytest-django para las pruebas unitarias, de integración y de sistema; Locust para rendimiento (Locust, 2025); OWASP ZAP para el escaneo base (ZAP Dev Team, 2025); y pip-audit para las dependencias. El desarrollo se apoya en Git, uv y PlantUML (PlantUML, 2026).

Entre las necesidades futuras se prevén notificaciones push o WhatsApp Business, códigos QR, almacenamiento de objetos S3, una API REST para Softland o el ERP y WebSockets si el sondeo no escala.
