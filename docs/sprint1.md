# Sprint 1 · Núcleo (responsable del código base: Marcos)

Construido por adelantado (12-nov) como prototipo para la validación T08; se ajusta en el Sprint 1 según su resultado.

**Objetivo:** la encargada libera una orden registrada por ventas; cada área ve su tarea actual y la siguiente y la avanza; todo queda registrado.

## Hecho

| HU | Criterios cubiertos | Dónde |
|---|---|---|
| HU06 | CA1 usuario con rol y área (admin) · CA2 bloqueo por rol en servidor · CA3 historial con autor, fecha, etapa de origen y destino | `cuentas/permisos.py`, `cuentas/admin.py`, `orden_detalle.html` |
| HU01 | CA1 código OT y "Pendiente de liberación" · CA2 obligatorios · CA3 sin precios ni contactos | `produccion/forms.py`, `services.crear_orden` |
| HU02 | CA1 liberar → cola del área inicial · CA3 solo coordinación/admin | `services.liberar` |
| HU03 | CA1 mi área: en curso + siguiente con ficha (sin diseño hasta HU05; sin PIN, C2) · CA2 terminar → avanza y registra · CA3 tomar la siguiente | `services.tomar/avanzar`, `mi_area.html` |
| RF15 (parcial) | Tablero global con pendientes, por área, atrasadas y terminadas | `tablero.html` |

## Decisiones del sprint

- Roles fijos (6) en `Usuario.rol`; matriz única en `permisos.py`; Administración = único con acceso al admin.
- Etapa esperada en cada avance + `SELECT … FOR UPDATE`: un doble toque no salta etapas.
- Historial inmutable también en la base de datos (trigger PostgreSQL, migración `0002`).
- Confirmación de "Terminar etapa" con `<details>` (sin JavaScript propio).
- HTMX servido localmente (`static/js`), no por CDN: funciona en la red del taller sin internet.

## Pruebas

`pytest`: **130 pruebas, 130 aprobadas** (permisos 77, ficha 10, flujo 12, vistas 31). Línea base de rendimiento con Locust (`app/pruebas_carga/`): 20 usuarios, 10 min, 200 órdenes, 0 errores, p95 del tablero 0,41 s; login simultáneo p95 3,2 s (INC-04, abierta). pip-audit: sin vulnerabilidades. Evidencias en `docs/evidencias/`. Verificación manual en navegador: flujo operario a 375 px sin desplazamiento horizontal; tablero se refresca cada 5 s.

## Continuidad (Sprint 2)

Todo lo planificado para el Sprint 2 ya fue implementado y probado sobre este núcleo: edición de orden y ficha con auditoría (`T16`), prioridad/asignación (`T17`), detener/reanudar con avisos (`T18`), diseños y aceptación (`T19`), bloqueo de inicio de sesión con `django-axes` y páginas de error 403/404/500 (`T20`), y cierre de pruebas (`T21`, **204 pruebas aprobadas** en la suite completa).
