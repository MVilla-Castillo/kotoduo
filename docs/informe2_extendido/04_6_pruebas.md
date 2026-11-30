## 4.6 Criterio 2.1.6 – Plan de pruebas

### 4.6.1 Estrategia y alcance

Las pruebas se derivan de los criterios de aceptación de las HU, de los RNF y de los controles SEG. Se priorizan el flujo crítico (registrar → liberar → tomar → avanzar) y los riesgos altos (control de acceso e integridad del historial). Cada sprint ejecuta sus pruebas automatizadas antes de la revisión con la contraparte (definición de terminado).

| Incluido | Excluido |
|---|---|
| Funcionales y de aceptación de HU01–HU06 | Integración con Softland o ERP (fuera de alcance) |
| Validación y límites de formularios | Pruebas en producción con datos reales |
| Permisos por rol, accesos no autorizados (casos negativos) | Pruebas de penetración manuales avanzadas |
| Integración servicio–base de datos, concurrencia | Pruebas de carga sobre la infraestructura definitiva (por validar P2) |
| Rendimiento (RNF03), seguridad automatizada (OWASP ZAP), usabilidad (RNF01), recuperación (RNF05) | — |

**Niveles de prueba:** *unitarias* (funciones sin base de datos: matriz `puede()` y `interpretar_ficha()`), *de integración* (servicios contra PostgreSQL real: transacciones, bloqueo de fila, trigger), *de sistema y aceptación* (peticiones HTTP completas con sesión y CSRF), *de rendimiento* (Locust) y *de usabilidad* (usuarios reales). Todos los niveles, salvo usabilidad, ya tienen resultados reales (4.6.7).

**Criterios de inicio:** HU con criterios de aceptación, datos de prueba cargados, migraciones aplicadas. **Criterios de término:** 100 % de casos de prioridad alta aprobados, ninguna incidencia crítica o alta abierta, resultados registrados.

### 4.6.2 Entorno y datos de prueba

- **Automatizadas:** pytest 9 + pytest-django sobre una base PostgreSQL 17 temporal creada y destruida en cada ejecución (`test_kotoduo`).
- **Manuales y de usabilidad:** servidor local con el comando `seed_demo`: 8 áreas, 4 tipos de trabajo con sus etapas (supuesto S4), 12 usuarios (al menos uno por rol) y 4 órdenes ficticias.
- **Rendimiento:** línea base ejecutada en el Sprint 1 con Locust (20 usuarios, 200 órdenes ficticias) sobre el servidor de desarrollo; la prueba formal CP-23 se repite en el Sprint 3 con `DEBUG=False` y Gunicorn. **Seguridad [S3]:** OWASP ZAP baseline sobre la misma configuración.
- **Protección de datos:** solo datos ficticios; nunca datos reales de clientes ni de trabajadores (Informe 1, ética del levantamiento).

### 4.6.3 Casos de prueba

Prioridad: A = alta, M = media. Tipo: F = funcional/aceptación, V = validación y límites, S = seguridad y permisos, I = integración y datos, R = rendimiento, U = usabilidad, Rc = recuperación. Herramienta: Auto = pytest salvo indicación; Man = manual.

| ID | Requisito / riesgo | Caso | Resultado esperado | Prio. | Tipo | Herr. | Sprint |
|---|---|---|---|---|---|---|---|
| CP-01 | HU06 | Inicio de sesión válido de cada rol | Redirige a Mi área (operario, diseño) o Tablero (resto) | A | F | Auto | 1 |
| CP-02 | RNF06, SEG-09 | Contraseña incorrecta | Mensaje genérico; intento registrado en el log de seguridad | A | S | Auto | 1 |
| CP-03 | SEG-01 | Usuario anónimo abre el tablero | Redirige al inicio de sesión | A | S | Auto | 1 |
| CP-04 | RNF06, SEG-02 | Revisar el hash almacenado | Comienza con `argon2` | A | S | Auto | 1 |
| CP-05 | HU01 CA1 | Ventas registra orden válida | Código OT único, estado Pendiente de liberación, evento CREADA | A | F/I | Auto | 1 |
| CP-06 | HU01 CA2 | Orden sin producto, con cantidad 0 o con fecha pasada | Rechazada; indica el campo | A | V | Auto | 1 |
| CP-07 | HU01 CA3, SEG-16 | Revisar campos del formulario | No existen campos de precio ni contacto | A | F | Auto | 1 |
| CP-08 | SEG-06 | Ficha con línea sin ":", con 21 líneas o con un dato repetido | Rechazada con mensaje | M | V | Auto | 1 |
| CP-09 | SEG-03, SEG-05 | Producto = `<script>alert(1)</script>` y `' OR 1=1 --` | Se guarda como texto; se muestra escapado; no hay error SQL | A | S | Auto | 1 |
| CP-10 | HU06 CA2, SEG-01 | Operario envía POST a "nueva orden" | 403; no se crea la orden | A | S | Auto | 1 |
| CP-11 | HU02 CA1 | Coordinación libera orden | Estado En producción, etapa 1, visible en la cola del área; evento LIBERADA | A | F | Auto | 1 |
| CP-12 | HU02 CA3, SEG-01 | Ventas envía POST a "liberar" | 403; la orden sigue pendiente | A | S | Auto | 1 |
| CP-13 | HU03 CA2, CA3 | Operario del área toma y termina la etapa | Pasa a la etapa siguiente; evento con usuario, fecha, origen y destino | A | F/I | Auto | 1 |
| CP-14 | HU03 | Terminar la última etapa | Estado Terminada; sin etapa actual | A | F | Auto | 1 |
| CP-15 | SEG-01, C4 | Operario de otra área envía POST a "avanzar" | 403; la orden no cambia | A | S | Auto | 1 |
| CP-16 | RNF08, integridad | Dos envíos de "avanzar" con la misma etapa esperada | El segundo se rechaza; se avanza solo una etapa | A | I | Auto | 1 |
| CP-17 | SEG-01, C3 | Pantalla de taller envía POST a acciones | 403 en todas | A | S | Auto | 1 |
| CP-18 | RNF08, SEG-09 | Modificar o eliminar un evento | Operación rechazada | A | I | Auto | 1 |
| CP-19 | RF03, RNF09 | Nuevo tipo con etapas creado en administración | Las órdenes de ese tipo siguen esa ruta | M | I | Auto | 1 |
| CP-20 | RNF03 | Avanzar en un celular y observar el tablero en otro equipo | Cambio visible en ≤ 5 s | A | F | Man | 1 |
| CP-21 | RNF02 | Abrir todas las pantallas a 375 px | Sin desplazamiento horizontal; botones ≥ 48 px | M | U | Man | 1 |
| CP-22 | RNF01 | 5 operarios registran su avance sin ayuda | ≤ 2 toques; éxito ≥ 80 %; satisfacción ≥ 4/5 | A | U | Man | 3 |
| CP-23 | RNF03, RNF10 | 20 usuarios concurrentes consultando el tablero con el doble del volumen habitual de órdenes | p95 ≤ 2 s; 0 % errores | A | R | Locust | 1 (línea base) y 3 |
| CP-24 | SEG-04, 05, 14 | Escaneo base de OWASP ZAP | Sin alertas altas ni medias sin justificar | A | S | ZAP | 3 |
| CP-25 | RNF06, SEG-08 | 5 contraseñas incorrectas seguidas | Cuenta bloqueada 15 minutos | A | S | Auto | 2 |
| CP-26 | HU05 CA3, RF02 | Liberar orden sin diseño aceptado | Bloqueado con mensaje | A | F | Auto | 2 |
| CP-27 | HU04 | Detener sin motivo / operario intenta reanudar | Motivo obligatorio / 403 | A | F/S | Auto | 2 |
| CP-28 | SEG-12 | Subir `.exe` o archivo > 10 MB | Rechazado | A | S | Auto | 2 |
| CP-29 | HU02 CA2 | Marcar orden como prioritaria | Queda primera en la cola de su área | M | F | Auto | 2 |
| CP-30 | RNF05, SEG-15 | Restaurar el respaldo del día anterior | Restauración ≤ 4 h; pérdida ≤ 24 h | M | Rc | Man | 3 |
| CP-31 | SEG-13 | Ejecutar pip-audit | Sin vulnerabilidades conocidas sin mitigar | M | S | pip-audit | 1 y cada entrega |
| CP-32 | SEG-04, SEG-07, SEG-14 | POST sin token CSRF; revisar cookie de sesión y cabeceras | 403 sin cambios; cookie HttpOnly y SameSite=Lax con expiración de 8 h; `nosniff` y `X-Frame-Options: DENY` | A | S | Auto | 1 |

Las precondiciones, datos, pasos y evidencia de cada caso están en el **Anexo D**.

**Especificación detallada de un caso negativo (CP-15).**

| Campo | Contenido |
|---|---|
| Requisito / riesgo | RF06; SEG-01 (control de acceso); cambio C4 |
| Precondición | Orden OT-0001 en la etapa "Bordado" (área Bordado); sesión iniciada como operario del área Terminación |
| Pasos | 1. Obtener el token CSRF de la página. 2. Enviar `POST /ordenes/OT-0001/avanzar/` con `etapa_esperada` = id de la etapa Bordado |
| Resultado esperado | Respuesta 403; la orden sigue en "Bordado"; no se crea ningún evento |
| Prioridad / tipo | Alta / seguridad, funcional negativa |
| Evidencia | Resultado de pytest (`test_vistas.py`) y conteo de eventos antes y después |

### 4.6.4 Herramientas automatizadas y manuales

| Herramienta | Tipo | Uso | Cuándo |
|---|---|---|---|
| pytest + pytest-django | Automatizada | Pruebas unitarias (permisos, validaciones), de integración (servicio + PostgreSQL) y de vistas (HTTP, 403) | Cada cambio y al cierre de cada sprint |
| Locust | Automatizada | Rendimiento del tablero y del avance con 20 usuarios (`app/pruebas_carga/locustfile.py`) | Línea base en el Sprint 1; prueba formal en el Sprint 3 |
| OWASP ZAP (baseline) | Automatizada | Cabeceras, cookies, XSS reflejado, configuración | Sprint 3 |
| pip-audit | Automatizada | Vulnerabilidades en dependencias | Sprint 1 y antes de cada entrega |
| Lista de verificación manual | Manual | Adaptabilidad (375 px), refresco ≤ 5 s, mensajes | Cada sprint |
| Prueba con usuarios | Manual | Usabilidad con operarios y encargada (protocolo 4.3.7) | Revisión de sprint |

### 4.6.5 Matriz de trazabilidad requisitos → casos

Las historias (HU01–HU06) y sus RF están trazadas a sus casos en la matriz única de la sección 3.5, y cada control SEG a su caso en la columna "Evidencia → prueba" de la tabla 4.5.4. Los requisitos no funcionales se trazan así:

| RNF | Casos | RNF | Casos |
|---|---|---|---|
| RNF01 Operabilidad | CP-22 | RNF06 Autenticidad | CP-02, CP-04, CP-25, CP-32 |
| RNF02 Adaptabilidad | CP-21 | RNF07 Confidencialidad | CP-07, CP-10, CP-15, CP-24, CP-32 |
| RNF03 Comportamiento temporal | CP-20, CP-23 | RNF08 No repudio | CP-16, CP-18 |
| RNF04 Disponibilidad | En la infraestructura definitiva (P2) | RNF09 Modificabilidad | CP-19 |
| RNF05 Recuperabilidad | CP-30 | RNF10 Capacidad | CP-23 |

### 4.6.6 Responsables, secuencia y gestión de incidencias

Luis diseña y ejecuta las pruebas funcionales y de usabilidad; Marcos, las de seguridad y rendimiento; cada uno revisa los casos del otro. Orden de ejecución: permisos y autenticación → flujo funcional → integración y concurrencia → no funcionales.

Cada incidencia se registra con: ID (INC-01…), caso asociado, severidad (crítica, alta, media, baja), pasos para reproducir, resultado esperado y obtenido, responsable y estado (abierta, en corrección, por volver a probar, cerrada). Una corrección se cierra solo cuando el caso original y las pruebas automatizadas completas vuelven a pasar.

### 4.6.7 Resultados de ejecución (Sprint 1)

Ejecución del 12 de noviembre de 2026 sobre el prototipo del Sprint 1 (Python 3.13, PostgreSQL 17.11, pytest 9.2, pytest-django 4.14, Locust 2.47, pip-audit 2.10). Resultados **reales**. Los casos del Sprint 2 tienen su propia ejecución en `tests/test_sprint2.py` y `tests/test_acceso.py`; los del Sprint 3 siguen planificados.

| Nivel | Archivo o herramienta | Casos del plan cubiertos | Pruebas | Resultado |
|---|---|---|---|---|
| Unitarias | `tests/test_permisos.py` | Matriz completa de 12 acciones × 6 roles (72 combinaciones), acción desconocida, usuario inactivo, regla de área (C4), edición de propias, panel solo para Administración | 77 | 77 aprobadas |
| Unitarias | `tests/test_formularios.py` | Ficha semiestructurada (SEG-06): formato, límites y datos repetidos | 10 | 10 aprobadas |
| Integración | `tests/test_flujo.py` | CP-05, CP-11 a CP-16, CP-18, CP-19; restricción de coherencia estado–etapa en la base | 12 | 12 aprobadas |
| Sistema | `tests/test_vistas.py` | CP-01 a CP-10, CP-12, CP-13, CP-15 a CP-17, CP-32; solo POST para acciones; historial solo para Administración; sesión expirada en refresco HTMX | 31 | 31 aprobadas |
| **Total pytest** | | 20 casos automatizados (CP-01 a CP-19 y CP-32) | **130** | **130 aprobadas (≈ 20 s)** |
| Rendimiento | Locust (CP-23, línea base) | Ver tabla siguiente | 2.747 peticiones | 0 % de errores; p95 ≤ 0,51 s en las operaciones de uso |
| Dependencias | pip-audit (CP-31) | 6 dependencias directas fijadas | 1 ejecución | Sin vulnerabilidades conocidas: aprobado |

La suite completa del prototipo al cerrar el Sprint 2 suma **190 pruebas aprobadas**: 84 de la matriz de permisos (13 acciones × 6 roles más casos de objeto), 12 de descarga de diseños (`tests/test_archivos.py`), 5 de bloqueo de inicio de sesión (`tests/test_acceso.py`) y el resto de flujo, vistas, formularios, revisión y UX.

**Rendimiento (CP-23, línea base).** 20 usuarios durante 10 minutos: 16 con el tablero abierto (refresco cada 5 s) y 4 operarios que toman y terminan etapas, sobre 200 órdenes ficticias (doble del volumen supuesto, RNF10). Servidor de desarrollo de Django (un proceso, `DEBUG=True`) y PostgreSQL en el mismo PC, lo que es más desfavorable que el despliegue propuesto. Evidencia: `docs/evidencias/cp23_*.csv`.

| Operación | Peticiones | Mediana | p95 | Errores |
|---|---|---|---|---|
| Refresco del tablero (`/tablero/parcial/`) | 1.820 | 0,21 s | 0,41 s | 0 |
| Abrir Mi área | 650 | 0,12 s | 0,27 s | 0 |
| Tomar tarea / Terminar etapa | 117 / 120 | 0,26 s / 0,26 s | 0,51 s / 0,49 s | 0 |
| Inicio de sesión (20 simultáneos al comenzar) | 20 | 2,60 s | 3,20 s | 0 |

Resultado: cumple RNF03 (p95 ≤ 2 s) en todas las operaciones de uso continuo. El inicio de sesión simultáneo supera 2 s por el costo deliberado de Argon2id (INC-04); la prueba formal del Sprint 3 la repite con Gunicorn y `DEBUG=False`.

| Caso manual | Evidencia | Resultado |
|---|---|---|
| CP-20 Refresco del tablero | Navegador: peticiones `GET /tablero/parcial/` cada 5 s con respuesta 200 | Aprobado |
| CP-21 Adaptabilidad 375 px | Navegador en modo móvil: ancho del documento = 375 px; botones ≥ 48 px; terminar etapa en 2 toques (Terminar + Confirmar), más 1 previo para tomar (Figura 9) | Aprobado tras INC-02 |

**Balance de herramientas:** cuatro automatizadas ejecutadas (pytest, Locust, pip-audit y `check --deploy`) y dos casos manuales (CP-20, CP-21); quedan para el Sprint 3 OWASP ZAP (CP-24) y las pruebas con usuarios (CP-22) y de restauración (CP-30).

**Incidencias registradas en la ejecución**

| ID | Caso | Severidad | Descripción | Corrección | Estado |
|---|---|---|---|---|---|
| INC-01 | CP-11 | Alta | `SELECT … FOR UPDATE` fallaba en PostgreSQL al combinarse con un JOIN externo a la etapa | Bloqueo limitado a la fila de la orden (`select_for_update(of=("self",))`); suite completa re-ejecutada | Cerrada |
| INC-02 | CP-21 | Baja | Botón "Salir" de 36 px de alto (< 48 px) | Se aplica el alto mínimo común de botones | Cerrada |
| INC-03 | CP-03 | Media | Con la sesión expirada, el refresco HTMX insertaba la página de inicio de sesión dentro del tablero | Los parciales responden 204 con cabecera `HX-Redirect` al inicio de sesión; prueba agregada | Cerrada |
| INC-04 | CP-23 | Baja | 20 inicios de sesión simultáneos: p95 3,2 s (> 2 s) por el costo de Argon2id en un solo proceso | No se reduce el costo del hash (SEG-02); se vuelve a medir con varios procesos de Gunicorn en el Sprint 3 | Abierta |

**Revisión de configuración:** `manage.py check --deploy` con `DEBUG=False` solo advierte que no se activó la precarga HSTS (decisión deliberada hasta tener dominio definitivo).
