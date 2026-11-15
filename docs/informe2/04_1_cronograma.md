# 4. Desarrollo de los criterios de evaluación

## 4.1 Criterio 2.1.1 – Diseño de la solución: cronograma y metodología

### 4.1.1 Decisión inicial y metodología

| Elemento | Registro |
|---|---|
| Necesidad | Que cada trabajador sepa en qué etapa está cada trabajo y qué sigue, sin depender de la encargada de producción (N1, N2, N3) |
| Propuesta seleccionada | Sistema web adaptable de seguimiento de órdenes por etapas, con tablero por área, avance automático y trazabilidad (I-01, I-05, I-06, I-09, I-10, I-18, I-19) |
| Alcance a confirmar | Rutas de etapas por tipo de trabajo (S4), matriz de permisos (P1), infraestructura (P2) |
| Metodología | Scrum (Schwaber y Sutherland, 2020) con tablero Kanban y sprints de una semana, elegida en la sección 9 del Informe 1 frente a Cascada, Kanban puro, XP y Design Thinking porque hay supuestos por validar y el equipo es de dos personas. Dueño del producto: administración de Kotoduo (encargada de producción como usuaria clave); Scrum Master rotativo; desarrollo: Marcos y Luis |

### 4.1.2 Lluvia de ideas y cobertura

| Categoría | Ideas |
|---|---|
| A. Información de la orden | I-01 Orden digital única con ficha · I-02 Ficha variable por tipo · I-03 Importar el Excel · I-04 Código QR |
| B. Visibilidad | I-05 Tablero por área · I-06 Vista "Mi área" con la tarea actual y la siguiente · I-07 Pantalla en el taller · I-08 App nativa · I-09 Web adaptable instalable (PWA) |
| C. Autonomía | I-10 Avance automático · I-11 Tomar la siguiente tarea del área · I-12 Detener con motivo |
| D. Diseño | I-13 Versiones de diseño con aceptación · I-14 Enlace al archivo fuente en la nube |
| E. Coordinación | I-15 Notificaciones WhatsApp/correo/push · I-16 Alertas visuales en el tablero · I-17 Consultas por orden |
| F. Control | I-18 Roles y matriz de permisos · I-19 Historial de cambios · I-20 Indicadores de tiempos · I-21 Integración Softland/ERP · I-22 Asistente con IA · I-23 Sensores IoT/RFID |

| Requerimiento | Ideas candidatas antes de priorizar | Cobertura después de priorizar |
|---|---|---|
| N1 · RF01, RF03 | I-01, I-02, I-03 | Sí: I-01, I-02 (I-03 postergada) |
| N2 · RF05, RF06 | I-05, I-06, I-07, I-10 | Sí: todas |
| N3 · RF04, RF07, RF08 | I-10, I-11, I-12 | Sí: todas |
| N4 · RF09, RF10 | I-13, I-14 | Sí: ambas |
| N5 · RF02 | I-01, I-02 | Sí |
| N6 · RF11, RF12 | I-15, I-16, I-17 | Parcial: I-16 cubre RF12; RF11 postergado (Should) |
| N7 · RF13, RF14 | I-18, I-19 | Sí |
| N8 · RF15 | I-05, I-20 | Parcial: I-05 da la vista global; indicadores postergados (Could) |
| RNF02 acceso móvil | I-08, I-09 | Sí: I-09 (I-08 descartada sin perder cobertura) |

Ningún requerimiento Must quedó sin idea. Dependen de validación I-02, I-07, I-11, I-13 e I-14, ligadas a los supuestos S1, S4 y S5 y a los cambios C6 y C7. RF11 y los indicadores de RF15 quedan postergados, no descartados.

### 4.1.3 Matriz de priorización

Cada idea se evaluó de 1 a 5 en impacto, facilidad y urgencia, con pesos iguales; en facilidad, 5 significa menor esfuerzo. La puntuación es del equipo y debe contrastarse con la contraparte.

| Idea | Impacto | Facilidad | Urgencia | Total | Decisión y justificación |
|---|---|---|---|---|---|
| I-01 Orden única con ficha | 5 | 4 | 5 | 14 | Seleccionada: base de N1 |
| I-05 Tablero por área | 5 | 4 | 5 | 14 | Seleccionada: causa directa de las detenciones (N2) |
| I-06 Vista "Mi área" | 5 | 4 | 5 | 14 | Seleccionada: el operario sabe qué hacer (N3) |
| I-10 Avance automático | 5 | 4 | 5 | 14 | Seleccionada: reemplaza la instrucción verbal |
| I-18 Roles y permisos | 5 | 4 | 5 | 14 | Seleccionada: obligatoria por seguridad |
| I-16 Alertas visuales | 4 | 5 | 4 | 13 | Seleccionada (S2): RF12 sin servicios externos |
| I-19 Historial de cambios | 5 | 4 | 4 | 13 | Seleccionada: trazabilidad y respaldo al trabajador |
| I-07 Pantalla de taller | 4 | 5 | 3 | 12 | Seleccionada: misma vista, sin costo (S5) |
| I-09 Web adaptable / PWA | 4 | 4 | 4 | 12 | Seleccionada: "app" con un solo código |
| I-11 Tomar siguiente tarea | 4 | 4 | 4 | 12 | Seleccionada: iniciativa propia (RF07) |
| I-12 Detener con motivo | 4 | 4 | 4 | 12 | Seleccionada (S2): previene errores (RF08) |
| I-13 Versiones de diseño | 5 | 3 | 4 | 12 | Seleccionada (S2): evita producir una versión errónea (N4) |
| I-02 Ficha variable | 4 | 4 | 3 | 11 | Seleccionada: un formulario para todos los tipos |
| I-14 Enlace a la nube | 3 | 5 | 3 | 11 | Seleccionada: complementa I-13 sin duplicar archivos |
| I-17 Consultas por orden | 3 | 4 | 2 | 9 | Postergada: I-12 e I-16 cubren lo urgente |
| I-04 Código QR | 3 | 3 | 2 | 8 | Postergada: mejora opcional |
| I-15 Notificaciones externas | 3 | 2 | 3 | 8 | Postergada: I-16 cubre el aviso; WhatsApp tiene costo |
| I-03 Importar Excel | 3 | 2 | 2 | 7 | Postergada: falta definir qué se migra (P3) |
| I-20 Indicadores | 3 | 3 | 1 | 7 | Postergada: los eventos ya guardan los datos |
| I-08 App nativa | 3 | 1 | 2 | 6 | Descartada: I-09 cubre la necesidad |
| I-21 Integración Softland/ERP | 2 | 1 | 1 | 4 | Descartada: fuera de alcance confirmado |
| I-22 Asistente con IA | 2 | 1 | 1 | 4 | Descartada: no ataca la causa raíz |
| I-23 IoT / RFID | 2 | 1 | 1 | 4 | Descartada: costo alto sin presupuesto |

### 4.1.4 Tareas, dependencias, responsables y tiempos

En la tabla, M corresponde a Marcos, responsable del backend, la infraestructura, los datos y la seguridad, y L a Luis, responsable de la planificación, las interfaces y las pruebas. La prioridad es la MoSCoW del ítem de backlog que la tarea entrega y la duración se expresa en días hábiles.

| ID | Tarea | Resultado | Depende de: motivo | Resp. | Prio. | Fechas |
|---|---|---|---|---|---|---|
| T01 | Lluvia de ideas y priorización | Ideas seleccionadas | — inicio | L | Must | 12 nov · 1 d |
| T02 | Backlog y cronograma | Backlog y Gantt | T01: usa las ideas elegidas | L | Must | 13 nov · 1 d |
| T03 | Arquitectura 4+1 | Vistas y decisiones (4.2) | T01: responde a las ideas | M | Must | 13–16 nov · 2 d |
| T04 | Modelo de datos | DER, modelo lógico (4.4) | T03: entidades de la vista lógica | M | Must | 17 nov · 1 d |
| T05 | Interfaces y guía de estilo | Fichas UI y guía (4.3) | T02: siguen el backlog | L | Must | 16–17 nov · 2 d |
| T06 | Seguridad y permisos | Controles SEG (4.5) | T04: roles y datos | M | Must | 18 nov · 1 d |
| T07 | Plan de pruebas | Casos CP (4.6) | T05, T06: pantallas y controles (cierra con T06) | L | Must | 18 nov · 1 d |
| T08 | Validación con Kotoduo | Supuestos revisados | T07: diseño completo | M+L | Must | 19 nov · 1 d |
| T09 | Entorno y configuración segura | Django + PostgreSQL | T08: diseño validado | M | Must | 20 nov · 1 d |
| T10 | Usuarios, roles y permisos | Login y matriz en código | T09, T06: entorno y matriz | M | Must | 23 nov · 1 d |
| T11 | Modelos y migraciones | Tablas del modelo | T09, T04; tras T10 por carga de M | M | Must | 24 nov · 1 d |
| T12 | Servicios del flujo | Crear, liberar, tomar, avanzar | T11: usan los modelos | M | Must | 25–26 nov · 2 d |
| T13 | Pantallas UI-01 a UI-05 | Interfaz adaptable | T10, T05: login y diseño | L | Must | 24–26 nov · 3 d |
| T14 | Datos de demostración | Datos ficticios | T11; tras T12 por carga de M | M | Must | 27 nov · 1 d |
| T15 | Pruebas Sprint 1 | CP-01 a CP-19 y CP-32 | T12, T13: servicios y pantallas | L | Must | 27 nov · 1 d |
| T16 | Edición de ficha | HU01 completa | T15: núcleo probado | M | Must | 30 nov · 1 d |
| T17 | Prioridad y asignación | HU02 CA2 | T16: se edita la orden | M | Must | 1 dic · 1 d |
| T18 | Detener, reanudar, avisos | HU04, RF12 | T17: afecta la cola | M | Must | 2–3 dic · 2 d |
| T19 | Diseños y aceptación | HU05, archivos | T15: núcleo probado | L | Must | 30 nov–2 dic · 3 d |
| T20 | Bloqueo de login y errores | SEG-08, SEG-10 | T18: cierre del sprint | M | Must | 4 dic · 1 d |
| T21 | Pruebas Sprint 2 | CP-25 a CP-29 | T17–T20: en paralelo, cierra con T20 | L | Must | 3–4 dic · 2 d |
| T22 | Rendimiento con Locust | CP-23 formal | T21: versión estable | M | Should | 7 dic · 1 d |
| T23 | OWASP ZAP y pip-audit | CP-24, CP-31 | T22: versión estable | M | Should | 8–9 dic · 2 d |
| T24 | Validación con usuarios | CP-22, retroalimentación | T21: versión completa | L | Must | 7–8 dic · 2 d |
| T25 | PWA y revisión adaptable | Manifiesto, CP-21 | T24: ajustes por retroalimentación | L | Should | 9 dic · 1 d |
| T26 | Informe final y presentación | Entregables | T23, T25: resultados finales | M+L | Must | 10–11 dic · 2 d |

La ruta crítica es T01 → T03 → T04 → T06 → T07 → T08 → T09 → T10 → T11 → T12 → T15 → T16 → T17 → T18 → T20 → T21 → T22 → T23 → T26. Las cadenas paralelas T02 → T05, T13, T14, T19 y T24 → T25 terminan el mismo día que la tarea crítica con la que convergen, por lo que el plan no tiene holgura. Por eso se ejecuta primero lo que desbloquea a otros, como el entorno, los roles y el modelo antes que las pantallas, y luego lo de mayor puntaje; si un sprint se atrasa, se recortan las tareas Should, primero T25 y luego T23 y T22, y nunca las Must.

Los recursos necesarios son el tiempo de Marcos y Luis, estimado en unas 15 horas semanales cada uno; una hora semanal de la contraparte en la revisión de sprint; 30 minutos de cada uno de cinco operarios en el Sprint 3; dos PC y un celular Android; software libre: Python, Django, PostgreSQL, pytest, Locust, OWASP ZAP, Git, uv y PlantUML; y, para producción, una VM Linux de 2 vCPU y 4 GB, que depende de P2. Las ceremonias son la planificación de cada sprint, de una hora; un seguimiento diario por chat; la revisión con la contraparte al cierre de cada sprint, en los hitos H1 a H4; y una retrospectiva de 30 minutos.

### 4.1.5 Cronograma e hitos

![Figura 1. Diagrama de Gantt tentativo (fechas ajustables al calendario oficial de la asignatura).](../diagramas/img/gantt.png)

| Hito | Evidencia | Fecha |
|---|---|---|
| H1 Diseño revisado | Informe de diseño y validación con Kotoduo | 19 nov |
| H2 Núcleo funcionando | Demo: registrar, liberar y avanzar una orden hasta terminarla; pruebas S1 | 27 nov |
| H3 Control y diseños | Demo de detener/reanudar y aceptación de diseño; pruebas S2 | 4 dic |
| H4 Pruebas y entrega | Resultados de rendimiento, seguridad y usabilidad; informe y presentación | 11 dic |

### 4.1.6 Artefactos ágiles y justificación

La tabla siguiente presenta el product backlog priorizado, estimado en puntos de historia; los criterios de aceptación completos están en el Anexo A.

| Orden | Ítem | Épica · HU · RF | MoSCoW | Puntos | Sprint |
|---|---|---|---|---|---|
| 1 | Usuarios, roles, permisos e historial | EP5 · HU06 · RF13, RF14 | Must | 5 | 1 |
| 2 | Registrar orden con ficha | EP1 · HU01 · RF01, RF02 | Must | 3 | 1 |
| 3 | Liberar orden; etapas configurables | EP2 · HU02 CA1, CA3 · RF03, RF04 | Must | 2 | 1 |
| 4 | Mi área, tomar y terminar etapa; tablero | EP2 · HU03 · RF05–RF07 | Must | 5 | 1 |
| 5 | Editar orden y validar ficha completa | EP1 · HU01 · RF02 | Must | 2 | 2 |
| 6 | Prioridad, asignación y reasignación | EP2 · HU02 CA2 · RF04 | Must | 2 | 2, adelantado |
| 7 | Detener con motivo, reanudar y aviso | EP2 · HU04 · RF08, RF12 | Must | 3 | 2, adelantado |
| 8 | Diseño: versiones, validación y aceptación | EP3 · HU05 · RF09, RF10 | Must | 5 | 2, adelantado |
| 9 | Bloqueo de inicio de sesión y páginas de error | EP5 · RNF06 | Must | 1 | 2 |
| 10 | Rendimiento, seguridad, usabilidad y PWA | RNF01–RNF05 | Should | 5 | 3 |
| 11 | Consultas por orden | EP4 · RF11 | Should | 3 | Backlog |
| 12 | Indicadores de tiempos | EP6 · RF15 | Could | 5 | Backlog |
| 13 | QR por orden, PIN de operario, notificaciones push | I-04, RNF06, I-15 | Could | 5 | Backlog |

El plan del Sprint 1 se resume a continuación.

| Elemento | Contenido |
|---|---|
| Objetivo | Que la encargada libere una orden registrada por ventas y que cada área vea su tarea actual y la siguiente y la avance sin instrucciones verbales, con usuarios por rol y registro de cada cambio |
| Duración | 20 al 27 de noviembre de 2026; revisión con la contraparte el 27 de noviembre |
| Ítems y tareas | Backlog 1 a 4 (15 puntos); tareas T09–T15 |
| Definición de terminado | Criterios de aceptación cumplidos, pruebas automatizadas en verde, estándares E1–E9 y controles ASVS de 4.5 revisados, y validación de la contraparte, según el Informe 1, §9.2 |

El tablero Kanban refleja el estado al 15 de noviembre; el tablero operativo está en `Planificacion_Kotoduo.xlsx`, descrito en el Anexo B. El Sprint 1 y las tareas T17 a T19 del Sprint 2 se construyeron por adelantado como prototipo para apoyar la validación T08, y el escaneo de seguridad de T23 también se adelantó; todo ello permanece en revisión hasta ajustarlo según el resultado de esa validación.

| Por hacer | En curso | En revisión | Terminado |
|---|---|---|---|
| T08 (M+L) · T16, T20–T22, T24–T26 | — | T09–T12, T14, T17, T18, T23 (M) · T13, T15, T19 (L) | T01–T07 |

El plan parte por el diseño y la validación de supuestos para no construir funciones no confirmadas. El Sprint 1 entrega el flujo mínimo que resuelve el problema central, para que la contraparte lo pruebe temprano; lo que depende de los supuestos S1 a S3, aún sin validar, se planificó para el Sprint 2 y se adelantó al prototipo como propuesta concreta que la contraparte puede probar y corregir; el Sprint 3 concentra las pruebas no funcionales y la validación con usuarios.
