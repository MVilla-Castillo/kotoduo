## 4.6 Criterio 2.1.6 – Plan de pruebas

### 4.6.1 Estrategia, alcance y entorno

Las pruebas se derivan de los criterios de aceptación, de los RNF y de los controles SEG. Se priorizan el flujo crítico, que va de registrar a liberar, tomar y avanzar, y los riesgos altos: el control de acceso y la integridad del historial.

Se definen cinco niveles de prueba: unitarias, sobre funciones sin base de datos como `puede()` e `interpretar_ficha()`; de integración, sobre los servicios contra PostgreSQL real, con transacciones, bloqueo de fila y trigger; de sistema y aceptación, con peticiones HTTP con sesión y CSRF; de rendimiento, con Locust; y de usabilidad, con usuarios reales.

El alcance incluye pruebas funcionales, de validación, de permisos y accesos no autorizados, de integración, de concurrencia, de rendimiento, de seguridad automatizada, de usabilidad y de recuperación; se excluyen la integración con Softland, las pruebas con datos reales y el pentesting manual avanzado.

Las pruebas comienzan cuando las HU tienen criterios de aceptación, las migraciones están aplicadas y los datos de prueba están cargados. Terminan con el 100 % de los casos de prioridad alta aprobados, sin incidencias críticas ni altas abiertas y con los resultados registrados.

Las pruebas automatizadas usan una base PostgreSQL 17 temporal, `test_kotoduo`, que se crea y se destruye en cada ejecución; las manuales, los datos del comando `seed_demo`: 8 áreas, 4 tipos de trabajo, 12 usuarios, 5 órdenes y 4 versiones de diseño; y las de rendimiento, 200 órdenes ficticias. Nunca se usan datos reales.

Luis ejecuta las pruebas funcionales y de usabilidad, y Marcos las de seguridad y rendimiento; cada uno revisa los casos del otro. El orden de ejecución es permisos, flujo, integración y concurrencia, y finalmente las no funcionales.

Cada incidencia se registra con ID, caso, severidad, pasos para reproducir, resultado esperado y obtenido, y estado; se cierra cuando vuelven a pasar el caso original y la suite completa.

### 4.6.2 Casos de prueba

En la tabla, la prioridad A es alta y la M, media; los tipos son F funcional, V validación, S seguridad y permisos, I integración, R rendimiento, U usabilidad y Rc recuperación. La precondición, los datos, los pasos y la evidencia de cada caso están en el Anexo D.

| ID | Requisito | Caso | Resultado esperado | Prio. | Tipo | Herr. | Sprint |
|---|---|---|---|---|---|---|---|
| CP-01 | HU06 | Inicio de sesión de cada rol | Va a Mi área (operario, diseño) o al Tablero | A | F | pytest | 1 |
| CP-02 | RNF06, SEG-09 | Contraseña incorrecta | Mensaje genérico; intento en el log | A | S | pytest | 1 |
| CP-03 | SEG-01 | Anónimo abre el tablero | Redirige al inicio de sesión | A | S | pytest | 1 |
| CP-04 | SEG-02 | Revisar el hash guardado | Empieza con `argon2` | A | S | pytest | 1 |
| CP-05 | HU01 CA1 | Ventas registra una orden válida | Código OT, "Pendiente de liberación", evento creada | A | F/I | pytest | 1 |
| CP-06 | HU01 CA2 | Sin producto, cantidad 0 o fecha pasada | Rechazada; indica el campo | A | V | pytest | 1 |
| CP-07 | HU01 CA3, SEG-16 | Revisar campos del formulario | Sin precio ni contacto | A | F | pytest | 1 |
| CP-08 | SEG-06 | Ficha sin ":", con 21 líneas o dato repetido | Rechazada con mensaje | M | V | pytest | 1 |
| CP-09 | SEG-03, 05 | Producto `<script>` y `' OR 1=1 --` | Texto guardado y mostrado escapado; sin error SQL | A | S | pytest | 1 |
| CP-10 | HU06 CA2 | Operario envía POST a nueva orden | 403; sin orden | A | S | pytest | 1 |
| CP-11 | HU02 CA1 | Coordinación libera | En producción, etapa 1; evento liberada | A | F | pytest | 1 |
| CP-12 | HU02 CA3 | Ventas envía POST a liberar | 403; sigue pendiente | A | S | pytest | 1 |
| CP-13 | HU03 CA2, CA3 | Operario del área toma y termina | Pasa a la siguiente etapa; evento con autor y etapas | A | F/I | pytest | 1 |
| CP-14 | HU03 | Terminar la última etapa | Estado terminada, sin etapa | A | F | pytest | 1 |
| CP-15 | SEG-01, C4 | Operario de otra área envía POST a avanzar | 403; la orden no cambia | A | S | pytest | 1 |
| CP-16 | RNF08 | Dos avances con la misma etapa esperada | Solo uno avanza | A | I | pytest | 1 |
| CP-17 | SEG-01, C3 | Pantalla envía POST a acciones | 403 en todas | A | S | pytest | 1 |
| CP-18 | RNF08, SEG-09 | Modificar o borrar un evento | Rechazado por el modelo y por el trigger | A | I | pytest | 1 |
| CP-19 | RF03, RNF09 | Nuevo tipo y etapas en administración | Las órdenes siguen esa ruta | M | I | pytest | 1 |
| CP-20 | RNF03 | Avanzar en un equipo y mirar el tablero en otro | Cambio visible en ≤ 5 s | A | F | Manual | 1 |
| CP-21 | RNF02 | Todas las pantallas a 375 px | Sin desplazamiento horizontal; botones ≥ 48 px | M | U | Manual | 1 |
| CP-22 | RNF01 | 5 operarios registran avance sin ayuda | ≤ 2 toques; éxito ≥ 80 %; satisfacción ≥ 4/5 | A | U | Manual | 3 |
| CP-23 | RNF03, RNF10 | 20 usuarios con 200 órdenes, 10 min | p95 ≤ 2 s; 0 % de errores | A | R | Locust | 1 (base) y 3 |
| CP-24 | SEG-04, 05, 14 | Escaneo base OWASP ZAP | Sin alertas altas ni medias sin justificar | A | S | ZAP | 3, adelantado |
| CP-25 | SEG-08 | 5 contraseñas erróneas seguidas | Cuenta bloqueada 15 min | A | S | pytest | 2 |
| CP-26 | HU05 CA3 | Liberar sin diseño aceptado | Bloqueado con mensaje | A | F | pytest | 2 |
| CP-27 | HU04 | Detener sin motivo / operario reanuda | Motivo obligatorio / 403 | A | F/S | pytest | 2 |
| CP-28 | SEG-12 | Subir `.exe`, PDF > 10 MB o PNG con contenido HTML | Rechazado; sin versión creada | A | S | pytest | 2 |
| CP-29 | HU02 CA2 | Marcar una orden como prioritaria y asignarla | Primera en la cola del área y en curso para la persona elegida | M | F | pytest | 2 |
| CP-30 | RNF05, SEG-15 | Restaurar el respaldo del día anterior | ≤ 4 h; pérdida ≤ 24 h | M | Rc | Manual | 3 |
| CP-31 | SEG-13 | pip-audit de `requirements.txt` | Sin vulnerabilidades sin mitigar | M | S | pip-audit | 1 y cada entrega |
| CP-32 | SEG-04, 07, 14 | POST sin token CSRF; revisar cookie y cabeceras | 403; HttpOnly, SameSite=Lax, 8 h; `nosniff`, `DENY` | A | S | pytest | 1 |

Como ejemplo, la tabla siguiente especifica el caso negativo CP-15.

| Campo | Contenido |
|---|---|
| Requisito / riesgo | RF06; SEG-01; cambio C4 |
| Precondición | Orden OT-0001 en la etapa "Bordado"; sesión de un operario del área Terminación |
| Pasos | Obtener el token CSRF; enviar `POST /ordenes/OT-0001/avanzar/` con `etapa_esperada` = etapa Bordado |
| Resultado esperado | 403; la orden sigue en "Bordado"; no se crea ningún evento |
| Prioridad / tipo | Alta / seguridad, funcional negativa |
| Evidencia | `test_cp15_…`, servicio y HTTP, y conteo de eventos antes y después |

### 4.6.3 Herramientas automatizadas y manuales

| Herramienta | Tipo | Uso | Cuándo |
|---|---|---|---|
| pytest + pytest-django | Automatizada | Pruebas unitarias, de integración y de sistema (HTTP, 403) | Cada cambio y cierre de sprint |
| Locust | Automatizada | Carga del tablero y del avance (`app/pruebas_carga/locustfile.py`) | Línea base en S1; formal en S3 |
| pip-audit | Automatizada | Vulnerabilidades en dependencias | S1 y antes de cada entrega |
| OWASP ZAP 2.17, escaneo base | Automatizada | Cabeceras, cookies y CSP con sesión iniciada | Ejecutado el 15 nov; antes de cada entrega |
| Lista de verificación | Manual | Adaptabilidad a 375 px, refresco ≤ 5 s, mensajes | Cada sprint |
| Prueba con usuarios | Manual | Usabilidad con operarios y encargada (protocolo 4.3.4) | Revisión de sprint |

### 4.6.4 Trazabilidad requisitos → casos

Las HU se trazan en la sección 3.4 y los controles SEG en la tabla 4.5.2. Los RNF se trazan así:

| RNF | Casos | RNF | Casos |
|---|---|---|---|
| RNF01 Operabilidad | CP-22 | RNF06 Autenticidad | CP-02, CP-04, CP-25, CP-32 |
| RNF02 Adaptabilidad | CP-21 | RNF07 Confidencialidad | CP-07, CP-10, CP-15, CP-24, CP-32 |
| RNF03 Comportamiento temporal | CP-20, CP-23 | RNF08 No repudio | CP-16, CP-18 |
| RNF04 Disponibilidad | Infraestructura definitiva (P2) | RNF09 Modificabilidad | CP-19 |
| RNF05 Recuperabilidad | CP-30 | RNF10 Capacidad | CP-23 |

### 4.6.5 Resultados de ejecución del Sprint 1 y del adelanto del Sprint 2

Los resultados siguientes son reales. pytest, pip-audit y OWASP ZAP se ejecutaron el 15 de noviembre de 2026, y la línea base de Locust, el 12 de noviembre sobre la versión del Sprint 1, con Python 3.13, PostgreSQL 17.11, pytest 9.2, Locust 2.47, pip-audit 2.10 y ZAP 2.17. CP-25 se implementó y ejecutó en el Sprint 2 (`tests/test_acceso.py`, 5 pruebas). Siguen planificados CP-22, CP-30 y la medición formal de CP-23, del Sprint 3; las evidencias están en `docs/evidencias/`.

| Nivel | Archivo o herramienta | Casos cubiertos | Pruebas | Resultado |
|---|---|---|---|---|
| Unitarias | `test_permisos.py` · `test_formularios.py` | 78 combinaciones rol × acción, regla de área (C4), acceso al diseño por orden, propias, panel · ficha (SEG-06) | 84 · 10 | Todas aprobadas |
| Integración | `test_flujo.py` | CP-05, CP-11 a CP-16, CP-18, CP-19; restricción estado–etapa | 12 | 12 aprobadas |
| Sistema | `test_vistas.py` | CP-01 a CP-10, CP-12, CP-13, CP-15 a CP-17, CP-32; sesión expirada en HTMX | 31 | 31 aprobadas |
| Integración y sistema (adelanto S2) | `test_sprint2.py` | CP-26 a CP-29; versiones y rechazo con comentario, descarga autorizada por orden, aviso de detenidas, carga de `seed_demo` | 16 · 7 | 23 aprobadas |
| Sistema (descarga de diseños) | `test_archivos.py` | SEG-12: descarga por rol y por orden, operario solo su área en producción, Pantalla sin acceso, enlaces ocultos sin autorización | 12 | 12 aprobadas |
| Seguridad (inicio de sesión) | `test_acceso.py` | CP-25: bloqueo tras 5 fallos, aislamiento por usuario + IP, espera de 15 min, reinicio y revisión en Administración | 5 | 5 aprobadas |
| Integración y sistema (edición S2) | `test_edicion.py` | HU01 (T16): permisos de edición (Ventas propias vs ajenas, Coord/Admin, 403 al resto), bloqueo en terminadas y cambio de tipo en producción, ficha/fecha, auditoría y XSS | 14 | 14 aprobadas |
| Sistema (revisión de diseño) | `test_revision.py` | Refresco que conserva la posición, bandeja por rol, historial en palabras, CSP, cookie CSRF y página 404 | 5 | 5 aprobadas |
| Sistema (revisión UX/UI) | `test_ux.py` | Terminar trabajo ajeno como acción secundaria, columnas vacías juntas, aviso de entrega, Diseño primero, barra sin repetir, textos y escala de la pantalla del taller | 8 | 8 aprobadas |
| Total pytest | | 26 casos (CP-01 a CP-19, CP-25, CP-26 a CP-29 y CP-32), edición de orden (T16) y autorización de descarga de diseños (SEG-12) | 204 | 204 aprobadas |
| Rendimiento | Locust, CP-23 línea base | 20 usuarios, 10 min, 200 órdenes | 2.747 peticiones | 0 % de errores; ver tabla siguiente |
| Dependencias | pip-audit, CP-31 | 6 dependencias directas fijadas | 1 ejecución | Sin vulnerabilidades: aprobado |
| Seguridad | OWASP ZAP, CP-24 | 17 URL con sesión y `DEBUG=False`; solo GET y análisis pasivo | 2 ejecuciones | 0 altas y 0 medias tras corregir; aprobado |
| Manual | Navegador, CP-20 | Peticiones `GET /tablero/parcial/` cada 5 s con 200 | — | Aprobado |
| Manual | Navegador, CP-21 | Ancho = 375 px; botones ≥ 48 px; terminar = 2 toques; el tablero conserva su posición al refrescarse (Figura 7) | — | Aprobado tras INC-02, INC-05 e INC-08 |

La línea base de rendimiento de CP-23 se ejecutó con 16 usuarios con el tablero abierto y 4 operarios tomando y terminando etapas, en el servidor de desarrollo, que usa un solo proceso y `DEBUG=True`: condiciones más desfavorables que las del despliegue propuesto.

| Operación | Peticiones | Mediana | p95 | Errores |
|---|---|---|---|---|
| Refresco del tablero | 1.820 | 0,21 s | 0,41 s | 0 |
| Abrir Mi área | 650 | 0,12 s | 0,27 s | 0 |
| Tomar / terminar etapa | 117 / 120 | 0,26 s | 0,51 s / 0,49 s | 0 |
| 20 inicios de sesión simultáneos | 20 | 2,60 s | 3,20 s | 0 |

Los resultados cumplen RNF03, que pide un p95 de 2 s o menos, en todas las operaciones de uso continuo. El inicio de sesión simultáneo supera ese valor por el costo deliberado de Argon2id, registrado como INC-04, por lo que el Sprint 3 lo medirá de nuevo con Gunicorn y `DEBUG=False`. En total se ejecutaron cinco herramientas automatizadas, pytest, Locust, pip-audit, OWASP ZAP y `check --deploy`, y dos casos manuales; quedan para el Sprint 3 la usabilidad de CP-22 y la restauración de CP-30. La revisión `check --deploy` con `DEBUG=False` solo advierte de la precarga HSTS, que se omite a propósito hasta tener dominio.

El escaneo base de OWASP ZAP para CP-24 se hizo con `DEBUG=False` y una sesión de Coordinación, solo con peticiones GET y análisis pasivo, sobre 17 URL. La primera pasada encontró una alerta media, la falta de la cabecera Content-Security-Policy, y una baja, la cookie `csrftoken` sin HttpOnly; ambas se corrigieron y la segunda pasada no tuvo alertas altas ni medias. Quedan dos alertas bajas propias del servidor de desarrollo, la cabecera `Server` y los archivos estáticos sin `nosniff`, que en producción resuelve Nginx. Las incidencias registradas fueron las siguientes.

| ID | Caso | Severidad | Descripción | Corrección | Estado |
|---|---|---|---|---|---|
| INC-01 | CP-11 | Alta | `SELECT … FOR UPDATE` fallaba con un JOIN externo | Bloqueo solo de la fila de la orden (`of=("self",)`); suite re-ejecutada | Cerrada |
| INC-02 | CP-21 | Baja | Botón "Salir" de 36 px (< 48 px) | Alto mínimo común de botones | Cerrada |
| INC-03 | CP-03 | Media | Con la sesión expirada, HTMX insertaba el login dentro del tablero | Respuesta 204 con `HX-Redirect`; prueba agregada | Cerrada |
| INC-04 | CP-23 | Baja | 20 inicios de sesión simultáneos: p95 3,2 s | No se baja el costo del hash; se mide con Gunicorn en S3 | Abierta |
| INC-05 | CP-21 | Media | En celular, el refresco cada 5 s devolvía el tablero a la primera columna | El refresco reemplaza solo el contenido de las columnas; prueba agregada | Cerrada |
| INC-06 | CP-24 | Media | Las respuestas no enviaban la cabecera Content-Security-Policy | CSP estricta en `config/seguridad.py`; prueba agregada | Cerrada |
| INC-07 | CP-24 | Baja | La cookie `csrftoken` no tenía HttpOnly | `CSRF_COOKIE_HTTPONLY = True`; prueba agregada | Cerrada |
| INC-08 | CP-21 | Media | En la pantalla del taller, el texto secundario medía 13,6 px: los tamaños en rem no tomaban la base de 20 px | La clase de la pantalla pasa a `<html>`; prueba agregada | Cerrada |
