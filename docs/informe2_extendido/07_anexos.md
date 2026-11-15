# 7. Anexos

## Anexo A. Historias de usuario y criterios de aceptación (resumen del Informe 1)

| HU | Historia | Criterios de aceptación | Sprint |
|---|---|---|---|
| HU01 | Como vendedor, quiero registrar cada trabajo con su ficha para que producción reciba siempre la misma información completa | CA1 campos obligatorios → código único y "Pendiente de liberación" · CA2 campo vacío → se impide e indica qué falta · CA3 no solicita precios ni contactos | 1 (edición en 2) |
| HU02 | Como encargada de producción, quiero liberar, asignar y priorizar órdenes para que el taller sepa qué hacer sin que yo lo indique en persona | CA1 orden completa liberada → aparece en la cola del área inicial · CA2 prioritaria queda primera · CA3 sin perfil de coordinación → bloqueado; todo cambio registrado | 1 (CA1, CA3) · 2 (CA2) |
| HU03 | Como operario, quiero ver en un dispositivo del taller mi tarea actual y la siguiente, con su ficha, y marcarlas al terminar, para seguir sin buscar a la encargada | CA1 identificado con PIN, ve tarea en curso y siguiente con diseño, medidas y técnica · CA2 al terminar avanza y registra quién y cuándo · CA3 sin tareas → toma la siguiente disponible de su área | 1 (PIN diferido, C2; diseño con HU05 en 2) |
| HU04 | Como trabajador, quiero detener un trabajo indicando el motivo para evitar errores | CA1 motivo obligatorio · CA2 destacado en tablero y aviso a coordinación · CA3 solo coordinación o administración reanudan | 2 |
| HU05 | Como encargada, quiero validar cada diseño y registrar la versión aceptada para no producir una versión equivocada | CA1 encargo con responsable y estado · CA2 rechazo vuelve a diseño con comentario · CA3 sin versión aceptada no se libera | 2 |
| HU06 | Como administrador, quiero crear usuarios con un rol y revisar el historial de cada orden | CA1 todo usuario tiene rol · CA2 acción no permitida → bloqueada · CA3 historial con usuario, fecha, valor anterior y nuevo | 1 |

## Anexo B. Planificación operativa

Archivo `Planificacion_Kotoduo.xlsx` (hojas Backlog, Sprint 1, Kanban y Cronograma), entregado junto a este informe.

## Anexo C. Prototipo funcional

Código fuente en la carpeta `app/` (instrucciones de ejecución en `README.md`); capturas en las Figuras 9 y 10. Evidencias de ejecución en `docs/evidencias/`: reporte de Locust (`cp23_*.csv`, `cp23_resumen.txt`) y salida de pip-audit (`cp31_pip_audit.txt`).

## Anexo D. Especificación de los casos de prueba

Datos de prueba ficticios definidos en `app/tests/conftest.py` (3 áreas: Diseño, Bordado, Terminación; tipo "Prenda bordada" con 3 etapas; un usuario por rol y dos operarios de Bordado). Evidencia automatizada: nombre de la prueba en `app/tests/`.

| ID | Precondición y datos | Pasos | Evidencia |
|---|---|---|---|
| CP-01 | Usuarios activos de los 6 roles | Enviar inicio de sesión con usuario y contraseña válidos | `test_cp01_login_redirige_segun_rol` (6 casos) |
| CP-02 | Operario activo; contraseña errónea | Enviar inicio de sesión | `test_cp02_…`: mensaje genérico; log sin la contraseña |
| CP-03 | Sin sesión | Abrir `/tablero/`, `/mi-area/`, `/ordenes/nueva/` | `test_cp03_…`: redirección al inicio de sesión |
| CP-04 | Usuario creado | Leer la columna `password` | `test_cp04_…`: prefijo `argon2$argon2id$` |
| CP-05 | Sesión de Ventas; tipo con 3 etapas; producto "Polera", 10 u., entrega hoy + 3, ficha "Tallas: M 10" | Enviar el formulario de nueva orden | `test_cp05_…` (servicio y HTTP) |
| CP-06 | Sesión de Ventas; datos: producto vacío / cantidad 0 / fecha 01-01-2000 | Enviar el formulario | `test_cp06_…` (3 casos): error visible y ninguna orden creada |
| CP-07 | — | Revisar los campos del formulario | `test_cp07_…`: sin precio, monto, contacto, teléfono, correo ni RUT |
| CP-08 | Sesión de Ventas; ficha sin ":" / 21 líneas / dato repetido | Enviar el formulario | `test_cp08_…` (3 casos) |
| CP-09 | Sesión de Ventas; producto y ficha = `<script>alert(1)</script>' OR 1=1 --` | Crear y abrir el detalle | `test_cp09_…`: texto guardado tal cual y mostrado escapado |
| CP-10 | Sesión de Operario | GET y POST a `/ordenes/nueva/` | `test_cp10_…`: 403 y ninguna orden creada |
| CP-11 | Orden pendiente; sesión de Coordinación | Liberar | `test_cp11_…`: etapa 1, evento LIBERADA |
| CP-12 | Orden pendiente; sesión de Ventas | POST a `/liberar/` | `test_cp12_…` (servicio y HTTP): 403, sigue pendiente |
| CP-13 | Orden en Bordado; operario de Bordado | Mi área → Tomar → Terminar etapa → Confirmar | `test_cp13_…` (servicio y HTTP): pasa a Terminación; evento con autor y fecha |
| CP-14 | Orden en la última etapa; operario de Terminación | Terminar etapa | `test_cp14_…`: estado Terminada |
| CP-15 | Orden en Bordado; operario de Terminación (ver 4.6.3) | POST a `/avanzar/` con la etapa esperada correcta | `test_cp15_…` (servicio y HTTP): 403, sin cambios ni eventos |
| CP-16 | Orden en Bordado | Dos envíos de avance con la misma etapa esperada | `test_cp16_…`: un solo avance; aviso al segundo |
| CP-17 | Sesión de Pantalla; orden existente | GET al tablero; POST a liberar, tomar, avanzar y nueva orden | `test_cp17_…`: 200 en lectura, 403 en escritura |
| CP-18 | Orden con evento CREADA | `save()`/`delete()` del evento; UPDATE y DELETE por ORM | `test_cp18_…`: rechazado por el modelo y por el trigger |
| CP-19 | Área "Grabado" y tipo "Souvenir" con 1 etapa creados como en administración | Crear, liberar y avanzar | `test_cp19_…`: sigue la ruta configurada |
| CP-20 | Dos navegadores (operario y coordinación) | El operario termina una etapa; observar el tablero | Registro de red: `GET /tablero/parcial/` cada 5 s |
| CP-21 | Navegador a 375 × 812 px | Recorrer UI-01 a UI-05 | Ancho del documento = 375 px; botones ≥ 48 px |
| CP-22 [S3] | 5 operarios, celular de la empresa, 3 órdenes demo | Tarea guiada sin ayuda | Planilla: éxito, toques, tiempo, satisfacción 1–5 |
| CP-23 | 200 órdenes ficticias (doble de un volumen habitual supuesto de 100, por validar); línea base en servidor de desarrollo, formal en S3 con `DEBUG=False` | `locust -f pruebas_carga/locustfile.py -u 20 -t 10m`: 80 % tablero (refresco 5 s) / 20 % operarios que toman y terminan etapas | `docs/evidencias/cp23_*.csv`: p95 y % de errores |
| CP-24 [S3] | `DEBUG=False`; sesión autenticada | Escaneo base de OWASP ZAP | Reporte HTML de ZAP |
| CP-25 [S2] | django-axes configurado | 5 contraseñas erróneas y luego la correcta | pytest: acceso bloqueado 15 min |
| CP-26 [S2] | Orden sin versión de diseño aceptada | Liberar | pytest: bloqueado con mensaje |
| CP-27 [S2] | Orden en producción | Detener sin motivo; operario intenta reanudar | pytest: motivo obligatorio / 403 |
| CP-28 [S2] | Sesión de Diseño; archivo `.exe` y PDF de 11 MB | Subir versión | pytest: rechazados |
| CP-29 [S2] | 3 órdenes en la misma área | Coordinación marca la tercera como prioritaria | pytest: queda primera en la cola |
| CP-30 [S3] | Respaldo del día anterior | Restaurar en un servidor limpio y medir | Acta con tiempos (≤ 4 h; pérdida ≤ 24 h) |
| CP-31 | `requirements.txt` | Ejecutar `pip-audit -r requirements.txt` | `docs/evidencias/cp31_pip_audit.txt` |
| CP-32 | Sesión de Coordinación con verificación CSRF activa; orden pendiente | POST a `/liberar/` sin token; iniciar sesión y revisar la cookie; revisar cabeceras del tablero | `test_cp32_…` (3 pruebas): 403 y orden sin cambios; cookie HttpOnly, SameSite=Lax, 8 h; cabeceras presentes |
