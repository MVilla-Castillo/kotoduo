# 7. Anexos

## Anexo A. Historias de usuario y criterios de aceptación del Informe 1

| HU | Historia | Criterios de aceptación | Sprint |
|---|---|---|---|
| HU01 | Como vendedor, quiero registrar cada trabajo con su ficha para que producción reciba siempre la misma información completa | CA1 campos obligatorios → código único y "Pendiente de liberación" · CA2 campo vacío → se impide e indica qué falta · CA3 no solicita precios ni contactos | 1 (edición en 2) |
| HU02 | Como encargada de producción, quiero liberar, asignar y priorizar órdenes para que el taller sepa qué hacer sin que yo lo indique en persona | CA1 orden liberada → aparece en la cola del área inicial · CA2 prioritaria queda primera · CA3 sin perfil de coordinación → bloqueado; todo cambio registrado | 1 (CA1, CA3) · 2 (CA2, adelantado) |
| HU03 | Como operario, quiero ver en un dispositivo del taller mi tarea actual y la siguiente, con su ficha, y marcarlas al terminar, para seguir sin buscar a la encargada | CA1 identificado con PIN, ve tarea en curso y siguiente con diseño, medidas y técnica · CA2 al terminar avanza y registra quién y cuándo · CA3 sin tareas → toma la siguiente de su área | 1 (PIN diferido, C2; muestra el diseño aceptado) |
| HU04 | Como trabajador, quiero detener un trabajo indicando el motivo para evitar errores | CA1 motivo obligatorio · CA2 destacado en el tablero y aviso a coordinación · CA3 solo coordinación o administración reanudan | 2, adelantada al prototipo |
| HU05 | Como encargada, quiero validar cada diseño y registrar la versión aceptada para no producir una versión equivocada | CA1 encargo con responsable y estado · CA2 rechazo vuelve a diseño con comentario · CA3 sin versión aceptada no se libera | 2, adelantada al prototipo |
| HU06 | Como administrador, quiero crear usuarios con un rol y revisar el historial de cada orden | CA1 todo usuario tiene rol · CA2 acción no permitida → bloqueada · CA3 historial con usuario, fecha, valor anterior y nuevo | 1 |

## Anexo B. Planificación operativa

La planificación operativa se entrega en `Planificacion_Kotoduo.xlsx`, con las hojas Backlog, Tareas, Sprint 1, Kanban y Cronograma.

## Anexo C. Prototipo funcional y evidencias

El código fuente está en la carpeta `app/`, con las instrucciones de ejecución en `README.md`. Las pruebas de pytest están en `app/tests/`, y las del adelanto del Sprint 2, en `test_sprint2.py`; las de carga con Locust, en `app/pruebas_carga/`. Los archivos de diseño están en `app/media/disenos/`, y las evidencias de ejecución, en `docs/evidencias/`: el reporte de Locust, la salida de pip-audit y los reportes de OWASP ZAP antes y después de las correcciones.

## Anexo D. Especificación de los casos de prueba

Los datos ficticios están definidos en `app/tests/conftest.py`: las áreas Diseño, Bordado y Terminación; el tipo "Prenda bordada" con 3 etapas; un usuario por rol; dos operarios de Bordado; y un PNG mínimo para los diseños. La evidencia automatizada es el nombre de la prueba en `app/tests/`.

| ID | Precondición y datos | Pasos | Evidencia |
|---|---|---|---|
| CP-01 | Usuarios activos de los 6 roles | Enviar inicio de sesión con usuario y contraseña válidos | `test_cp01_login_redirige_segun_rol`, 6 casos |
| CP-02 | Operario activo; contraseña errónea | Enviar inicio de sesión | `test_cp02_…`: mensaje genérico; log sin la contraseña |
| CP-03 | Sin sesión | Abrir `/tablero/`, `/mi-area/`, `/ordenes/nueva/` | `test_cp03_…`: redirección al inicio de sesión |
| CP-04 | Usuario creado | Leer la columna `password` | `test_cp04_…`: prefijo `argon2$argon2id$` |
| CP-05 | Ventas; "Polera", 10 u., entrega hoy + 3, ficha "Tallas: M 10" | Enviar nueva orden | `test_cp05_…`, servicio y HTTP |
| CP-06 | Ventas; producto vacío / cantidad 0 / fecha 01-01-2000 | Enviar el formulario | `test_cp06_…`, 3 casos: error visible y ninguna orden creada |
| CP-07 | — | Revisar los campos del formulario | `test_cp07_…`: sin precio, contacto, teléfono, correo ni RUT |
| CP-08 | Ventas; ficha sin ":" / 21 líneas / dato repetido | Enviar el formulario | `test_cp08_…`, 3 casos |
| CP-09 | Ventas; producto y ficha = `<script>alert(1)</script>' OR 1=1 --` | Crear y abrir el detalle | `test_cp09_…`: texto guardado tal cual y mostrado escapado |
| CP-10 | Sesión de Operario | GET y POST a `/ordenes/nueva/` | `test_cp10_…`: 403 y ninguna orden creada |
| CP-11 | Orden pendiente; sesión de Coordinación | Liberar | `test_cp11_…`: etapa 1, evento liberada |
| CP-12 | Orden pendiente; sesión de Ventas | POST a `/liberar/` | `test_cp12_…`, servicio y HTTP: 403, sigue pendiente |
| CP-13 | Orden en Bordado; operario de Bordado | Mi área → Tomar → Terminar etapa → Confirmar | `test_cp13_…`, servicio y HTTP: pasa a Terminación; evento con autor y fecha |
| CP-14 | Orden en la última etapa; operario de Terminación | Terminar etapa | `test_cp14_…`: estado terminada |
| CP-15 | Orden en Bordado; operario de Terminación (ver 4.6.2) | POST a `/avanzar/` con la etapa esperada correcta | `test_cp15_…`, servicio y HTTP: 403, sin cambios ni eventos |
| CP-16 | Orden en Bordado | Dos envíos de avance con la misma etapa esperada | `test_cp16_…`: un solo avance; aviso al segundo |
| CP-17 | Pantalla; orden existente | GET al tablero; POST a liberar, tomar, avanzar, nueva orden, priorizar, detener, reanudar y diseño | `test_cp17_…`: 200 en lectura, 403 en escritura |
| CP-18 | Orden con evento creada | `save()`/`delete()` del evento; UPDATE y DELETE por ORM | `test_cp18_…`: rechazado por el modelo y por el trigger |
| CP-19 | Área "Grabado" y tipo "Souvenir" de 1 etapa | Crear, liberar y avanzar | `test_cp19_…`: sigue la ruta configurada |
| CP-20 | Dos navegadores (operario y coordinación) | El operario termina una etapa; observar el tablero | Registro de red: `GET /tablero/parcial/` cada 5 s |
| CP-21 | Navegador a 375 × 812 px | Recorrer UI-01 a UI-05 | Ancho del documento = 375 px; botones ≥ 48 px |
| CP-22 [S3] | 5 operarios, celular de la empresa, 3 órdenes demo | Tarea guiada sin ayuda | Planilla: éxito, toques, tiempo, satisfacción 1–5 |
| CP-23 | 200 órdenes ficticias (doble del volumen supuesto); formal en S3 con `DEBUG=False` | `locustfile.py -u 20 -t 10m`: 80 % tablero, 20 % operarios | `cp23_*.csv`: p95 y % de errores |
| CP-24 | `DEBUG=False`; sesión de Coordinación | Escaneo base de OWASP ZAP 2.17: arañazo por GET y análisis pasivo | `cp24_zap.html`: sin alertas altas ni medias |
| CP-25 [S2] | django-axes configurado | 5 contraseñas erróneas y luego la correcta | pytest: acceso bloqueado 15 min |
| CP-26 | Orden sin versión y con versión solo validada; sesión de Coordinación | Liberar (servicio y POST) | `test_cp26_…`, 2 pruebas: bloqueada con "falta el diseño aceptado por el cliente" |
| CP-27 | Orden en Bordado; operario de Bordado | Detener sin comentario y con comentario; el operario intenta reanudar; Coordinación reanuda | `test_cp27_…`: comentario obligatorio, 403 al operario, eventos detenida y reanudada |
| CP-28 | Sesión de Diseño; `.exe`, PDF de más de 10 MB y `.png` con contenido HTML | Subir versión | `test_cp28_…`, 3 casos: rechazados, sin versión creada |
| CP-29 | 3 órdenes en Bordado; sesión de Coordinación | Marcar la tercera como prioritaria y asignarla a un operario de Bordado | `test_cp29_…`: primera en la cola, en curso para ese operario, evento priorizada |
| CP-30 [S3] | Respaldo del día anterior | Restaurar en un servidor limpio y medir | Acta con tiempos (≤ 4 h; pérdida ≤ 24 h) |
| CP-31 | `requirements.txt` | `pip-audit -r requirements.txt` | `cp31_pip_audit.txt` |
| CP-32 | Coordinación con CSRF activo; orden pendiente | POST a `/liberar/` sin token; revisar cookie y cabeceras | `test_cp32_…`, 3 pruebas: 403; HttpOnly, SameSite=Lax, 8 h; cabeceras |
