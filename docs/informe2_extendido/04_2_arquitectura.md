## 4.2 Criterio 2.1.2 – Arquitectura 4+1 e infraestructura tecnológica

### 4.2.1 Estilo arquitectónico

Aplicación **web cliente-servidor en capas** implementada como **monolito modular** en Django, documentada con el modelo de vistas 4+1 (Kruchten, 1995): el servidor genera las páginas HTML, la lógica vive en servicios de dominio y la persistencia usa el ORM sobre PostgreSQL. Se eligió porque dos personas mantienen un solo código y un solo despliegue; un mismo sitio sirve a celular, PC y pantalla del taller (RNF02) sin apps nativas; y Django trae autenticación, sesiones, CSRF, escape de plantillas, ORM parametrizado y panel de administración, lo que reduce código propio (Django Software Foundation, 2025b).

| Elemento | Responsabilidad | Implementación |
|---|---|---|
| Interfaz | Mostrar mi área, tablero, fichas y formularios; refrescar el tablero | Plantillas Django + CSS propio adaptable + HTMX (refresco parcial cada 5 s) |
| Lógica de negocio | Crear, liberar, tomar y avanzar órdenes; reglas de estado y concurrencia | `produccion/services.py` |
| Autenticación | Identificar al usuario | `django.contrib.auth`, hash Argon2id, sesiones con expiración |
| Autorización | Decidir si un rol puede ejecutar una acción sobre una orden | `cuentas/permisos.py` (matriz única) verificada en el servidor: decorador en las vistas y `exigir()` en cada servicio |
| Persistencia | Guardar datos estructurados y semiestructurados | PostgreSQL 17 (tablas + JSONB) mediante ORM |
| Archivos [S2] | Guardar vistas previas de diseños | Carpeta `media/` fuera del directorio público, servida tras autorización |
| Configuración | Áreas, tipos de trabajo, etapas, usuarios y roles | Panel de administración de Django (solo rol Administración) |
| Servicios externos | Ninguno en esta versión | Integraciones (Softland, notificaciones push) quedan como necesidades futuras |

### 4.2.2 Vista lógica

`cuentas` contiene al usuario, sus roles y la matriz de permisos; `produccion`, el modelo del flujo (área, tipo de trabajo, etapa, orden, evento). La orden solo cambia de estado mediante `ServicioOrdenes` (módulo `produccion/services.py`), que verifica permisos y registra un `Evento` en la misma transacción.

![Figura 2. Vista lógica: diagrama de clases de diseño.](../diagramas/img/clases.png)

### 4.2.3 Vista de desarrollo

Cada componente es una carpeta del repositorio: `app/config/` (configuración, URLs y seguridad), `app/cuentas/` (usuario, roles, permisos, registro de inicio de sesión), `app/produccion/` (modelos, servicios, vistas, formularios, administración, datos de demostración y migraciones), `app/templates/` (páginas y parciales HTMX), `app/static/` (guía de estilo y HTMX), `app/tests/` y `app/pruebas_carga/` (pytest y Locust) y `docs/` (informe, diagramas y evidencias). Reglas de dependencia: las vistas llaman a los servicios; los servicios usan modelos y permisos; ninguna plantilla accede a datos que la vista no haya autorizado.

![Figura 3. Vista de desarrollo: diagrama de componentes.](../diagramas/img/componentes.png)

### 4.2.4 Vista de procesos

La Figura 4 modela el proceso completo de una orden con carriles por actor (BPMN simplificado). El **diseño para aprobación del cliente** ocurre antes de liberar (HU05); las **etapas de Diseño de la ruta** (ponchado, arte final) son preparación técnica definida en la plantilla de cada tipo (S4). La Figura 5 detalla "Terminar etapa" con tres resultados: **éxito**, **acceso denegado** (403, CP-15) y **doble avance concurrente**, resuelto con `SELECT … FOR UPDATE` y la comparación de la etapa esperada (CP-16).

![Figura 4. Vista de procesos: flujo de una orden de trabajo.](../diagramas/img/proceso_bpmn.png)

![Figura 5. Vista de procesos: secuencia "Terminar etapa" con éxito, acceso denegado y concurrencia.](../diagramas/img/secuencia_avanzar.png)

### 4.2.5 Vista física

**Disponible hoy:** PC de desarrollo con Django y PostgreSQL 17 locales. **Propuesto (pendiente P2; sostiene RNF04 y RNF07):** VM Linux (nube o servidor propio) con Nginx (TLS 443 y cabeceras), Gunicorn + Django, PostgreSQL solo en localhost, volumen para diseños y respaldo cifrado fuera del sitio (3-2-1, RNF05). Los clientes usan HTTPS sobre el Wi-Fi WPA2/WPA3 de la empresa, con red de invitados separada.

| Condición mínima de operación | Valor propuesto |
|---|---|
| Servidor | 2 vCPU, 4 GB RAM, 40 GB disco (suficiente para ~20 usuarios concurrentes, RNF03) |
| Clientes | Navegador actualizado (Chrome, Edge, Safari, Firefox); celular Android 10+ o iOS 15+ |
| Red | Wi-Fi con cobertura en el taller; HTTPS obligatorio en producción; la instalación de letreros en terreno requiere acceso por datos móviles, lo que favorece la nube o una VPN (P2) |
| Respaldo | Diario incremental y semanal completo (`pg_dump` + volumen de archivos), regla 3-2-1, prueba mensual de restauración; UPS si el servidor es propio (Informe 1, §10.1.4) |

![Figura 6. Vista física: despliegue actual y propuesto.](../diagramas/img/despliegue.png)

### 4.2.6 Vista de escenarios (+1)

El caso de uso cero (Figura 7) muestra los seis actores y sus funciones; dos escenarios recorren las cuatro vistas:

| Escenario | Recorrido por las vistas | Requisitos |
|---|---|---|
| E1. La vendedora registra un pedido de 50 poleras bordadas y la encargada lo libera | Lógica: `Orden`, `TipoTrabajo`, `Evento` · Procesos: carriles Ventas → Sistema → Coordinación · Desarrollo: `produccion.views` → `services.crear_orden/liberar` · Física: PC de ventas → servidor | HU01, HU02, RF01, RF02, RF04 |
| E2. Un operario de bordado termina su etapa y la orden aparece sola en Terminación | Lógica: `EtapaPlantilla.siguiente()` · Procesos: secuencia "Terminar etapa" · Desarrollo: `services.avanzar` + parcial HTMX · Física: celular del operario y pantalla del taller | HU03, RF05, RF06, RF07, RNF01, RNF03 |

![Figura 7. Vista de escenarios: caso de uso cero del sistema.](../diagramas/img/casos_uso.png)

### 4.2.7 Registro de decisiones arquitectónicas

| ID | Decisión | Justificación ligada al proyecto | Alternativas descartadas | Riesgo o pendiente |
|---|---|---|---|---|
| AD-01 | Web adaptable instalable (PWA; manifiesto en el Sprint 3) | Un solo código para celular, PC y pantalla; responde a la expectativa del cliente | App nativa Android/iOS, Flutter | Dispositivos y conectividad del taller por confirmar (P2) |
| AD-02 | Monolito modular Django con plantillas | Equipo de 2; seguridad y administración incluidas | SPA (React) + API REST; microservicios | Si crece, se puede exponer una API sin rehacer la lógica |
| AD-03 | PostgreSQL relacional + JSONB | Integridad referencial entre orden, etapa y evento; ficha variable sin crear tablas por tipo | MongoDB; una tabla por tipo de trabajo | Servidor por validar |
| AD-04 | Refresco por sondeo HTMX cada 5 s | Cumple RNF03 sin infraestructura adicional | WebSockets (Django Channels + Redis) | Carga con muchas pantallas: se mide en CP-23 |
| AD-05 | Roles fijos y matriz de permisos única en código | Matriz pequeña, validable y probada automáticamente | Permisos editables por interfaz | Un rol nuevo requiere un cambio de código |
| AD-06 | Plantillas de etapas en el panel de administración | RNF09 sin desarrollar pantallas propias | Editor de flujos propio | Interfaz menos amigable (solo la usa Administración) |
| AD-07 | Cola por área y "tomar tarea" | Autonomía (RF07) sin esperar asignación | Asignación individual obligatoria | Asignación por la encargada se agrega en S2 |
| AD-08 | Vista previa inmutable del diseño + enlace a la fuente | El operario ve la versión aceptada; el archivo no cambia después de aceptado | Solo enlace a la nube | Espacio en disco (bajo: imágenes y PDF ≤ 10 MB) |
| AD-09 | VM Linux con Nginx + Gunicorn | Estándar, económico, TLS y cabeceras centralizadas | PaaS administrado | Elección nube/propio por validar (P2) |
| AD-10 | Usuario y contraseña para todos en el Sprint 1 | Estándar de Django, sin dependencias | PIN de operario (diferido, C2) | Usabilidad para operarios: se evalúa en CP-22 |

### 4.2.8 Tecnologías y herramientas

| Tecnología / herramienta | Uso | Justificación |
|---|---|---|
| Python 3.13 | Lenguaje del servidor | Conocido por el equipo, legible, amplio soporte |
| Django 5.2 LTS | Framework web | Soporte extendido; autenticación, CSRF, ORM y administración incluidos |
| PostgreSQL 17 + psycopg 3 | Base de datos | Transacciones, integridad referencial, JSONB, bloqueo de filas |
| HTMX 2.0.4 | Refresco parcial del tablero | Actualización en ≤ 5 s sin escribir una SPA (htmx, 2024); servido desde el propio sistema (sin CDN), funciona en la red del taller sin internet |
| HTML + CSS propio | Interfaz adaptable | Sin frameworks pesados; variables CSS = guía de estilo |
| argon2-cffi | Hash de contraseñas | Argon2id recomendado por OWASP (RNF06) |
| django-environ | Configuración por entorno | Secretos fuera del código (SEG-11) |
| django-axes [S2] | Bloqueo por intentos fallidos | RNF06 |
| Nginx + Gunicorn [despliegue] | Servidor web y de aplicación | TLS, cabeceras, archivos estáticos; estándar para Django |
| pytest + pytest-django | Pruebas automatizadas | Pruebas unitarias, de integración y de permisos |
| Locust | Pruebas de rendimiento | Escenarios en Python (Locust, 2025); mide p95 con 20 usuarios (RNF03); línea base ejecutada en el Sprint 1 |
| OWASP ZAP [S3] | Escaneo de seguridad | Escaneo base automatizado (ZAP Dev Team, 2025), recomendado por WSTG |
| pip-audit | Vulnerabilidades en dependencias | OWASP Top 10 A03:2025; ejecutado en el Sprint 1 y antes de cada entrega |
| Git | Control de versiones | Historial y revisión de cambios del equipo |
| uv | Entorno virtual y dependencias | Instalación reproducible y rápida |
| PlantUML | Diagramas UML del informe | Diagramas como código, versionables (PlantUML, 2026) |

**Necesidades futuras previstas:** notificaciones push (Web Push) o WhatsApp Business para avisos fuera del taller; códigos QR por orden; almacenamiento de objetos compatible con S3 si crece el volumen de archivos; API REST para integrar con Softland o el ERP si la empresa lo decide; WebSockets si el sondeo no escala.
