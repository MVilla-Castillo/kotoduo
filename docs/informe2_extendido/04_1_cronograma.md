# 4. Desarrollo de los criterios de evaluación

## 4.1 Criterio 2.1.1 – Diseño de la solución: cronograma y metodología

### 4.1.1 Decisión inicial

| Elemento | Registro |
|---|---|
| Necesidad | Que cada trabajador sepa en qué etapa está cada trabajo y qué sigue, sin depender de la encargada de producción (N1, N2, N3) |
| Propuesta seleccionada | Sistema web adaptable de seguimiento de órdenes por etapas, con tablero por área, avance automático y trazabilidad (ideas I-01, I-05, I-06, I-09, I-10, I-18, I-19) |
| Alcance a confirmar | Plantillas de etapas por tipo de trabajo (S4), matriz de permisos (P1), infraestructura (P2) |
| Metodología | Scrum (Schwaber y Sutherland, 2020) con tablero Kanban, sprints de una semana y revisión con la contraparte al cierre de cada sprint, elegida frente a Cascada, Kanban puro, XP y Design Thinking en el Informe 1 (sección 9) porque hay supuestos por validar y el equipo es de dos personas. Roles: dueño del producto = administración de Kotoduo (encargada de producción como usuaria clave); Scrum Master rotativo; equipo de desarrollo = Marcos y Luis |

### 4.1.2 Lluvia de ideas

Ideas generadas por el equipo a partir de los siete puntos del diagnóstico, agrupadas por categoría.

| Categoría | Ideas |
|---|---|
| A. Información de la orden | I-01 Orden digital única con ficha de producción · I-02 Ficha variable por tipo de trabajo · I-03 Importar el Excel actual · I-04 Código QR por orden |
| B. Visibilidad | I-05 Tablero de producción por área · I-06 Vista "Mi área": tarea actual y siguiente · I-07 Pantalla compartida en el taller · I-08 Aplicación móvil nativa · I-09 Aplicación web adaptable instalable (PWA) |
| C. Autonomía | I-10 Avance automático a la siguiente etapa · I-11 Tomar la siguiente tarea disponible del área · I-12 Detener con motivo |
| D. Diseño | I-13 Versiones de diseño con aceptación registrada · I-14 Enlace al archivo fuente en la nube |
| E. Coordinación | I-15 Notificaciones por WhatsApp, correo o push · I-16 Alertas visuales en el tablero · I-17 Consultas y respuestas por orden |
| F. Control | I-18 Usuarios con roles y matriz de permisos · I-19 Historial de cambios · I-20 Indicadores de tiempos de proceso · I-21 Integración con Softland/ERP · I-22 Asistente con IA para dudas de proceso · I-23 Sensores IoT o RFID en máquinas |

### 4.1.3 Matriz de priorización

Escala 1 (muy bajo) a 5 (muy alto); en Facilidad, 5 = menor esfuerzo. Pesos iguales. Puntuación del equipo, pendiente de contrastar impacto y urgencia con la contraparte.

| Idea | Impacto | Facilidad | Urgencia | Total /15 | Decisión y justificación |
|---|---|---|---|---|---|
| I-01 Orden única con ficha | 5 | 4 | 5 | 14 | Seleccionada: base de N1; elimina duplicación |
| I-05 Tablero por área | 5 | 4 | 5 | 14 | Seleccionada: ataca la causa directa de las detenciones (N2) |
| I-06 Vista "Mi área" | 5 | 4 | 5 | 14 | Seleccionada: el operario ve qué hacer sin preguntar (N3) |
| I-10 Avance automático | 5 | 4 | 5 | 14 | Seleccionada: reemplaza la instrucción verbal |
| I-18 Roles y permisos | 5 | 4 | 5 | 14 | Seleccionada: requisito confirmado; obligatoria por seguridad |
| I-16 Alertas visuales | 4 | 5 | 4 | 13 | Seleccionada (S2): cubre RF12 sin servicios externos |
| I-19 Historial de cambios | 5 | 4 | 4 | 13 | Seleccionada: trazabilidad y respaldo al trabajador |
| I-07 Pantalla de taller | 4 | 5 | 3 | 12 | Seleccionada: misma vista del tablero, sin costo adicional (S5) |
| I-09 Web adaptable / PWA | 4 | 4 | 4 | 12 | Seleccionada: responde a la expectativa de "app" con un solo código |
| I-11 Tomar siguiente tarea | 4 | 4 | 4 | 12 | Seleccionada: materializa la iniciativa propia (RF07) |
| I-12 Detener con motivo | 4 | 4 | 4 | 12 | Seleccionada (S2): previene errores (RF08) |
| I-13 Versiones de diseño | 5 | 3 | 4 | 12 | Seleccionada (S2): evita producir una versión equivocada (N4) |
| I-02 Ficha variable | 4 | 4 | 3 | 11 | Seleccionada: un solo formulario sirve a todos los tipos de trabajo |
| I-14 Enlace a fuente en la nube | 3 | 5 | 3 | 11 | Seleccionada como complemento de I-13: no duplica archivos de trabajo |
| I-17 Consultas por orden | 3 | 4 | 2 | 9 | Postergada (backlog): Should; I-12 e I-16 cubren lo urgente |
| I-04 Código QR | 3 | 3 | 2 | 8 | Postergada: mejora opcional una vez estable el flujo |
| I-15 Notificaciones externas | 3 | 2 | 3 | 8 | Postergada: I-16 cubre el aviso; WhatsApp requiere integración y costo |
| I-03 Importar Excel | 3 | 2 | 2 | 7 | Postergada: falta definir qué se migra (P3) |
| I-20 Indicadores | 3 | 3 | 1 | 7 | Postergada (Could): los eventos ya guardan los datos para medir después |
| I-08 App nativa | 3 | 1 | 2 | 6 | Descartada: I-09 cubre la misma necesidad (caso A) |
| I-21 Integración Softland/ERP | 2 | 1 | 1 | 4 | Descartada: fuera de alcance confirmado |
| I-22 Asistente con IA | 2 | 1 | 1 | 4 | Descartada: no ataca la causa raíz; el flujo explícito ya responde "qué sigue" |
| I-23 IoT / RFID | 2 | 1 | 1 | 4 | Descartada: costo alto sin presupuesto definido |

### 4.1.4 Matriz de cobertura (antes y después de priorizar)

| Requerimiento | Ideas candidatas | Cobertura después de priorizar |
|---|---|---|
| N1 · RF01, RF03 | I-01, I-02, I-03 | Sí: I-01, I-02 (I-03 postergada) |
| N2 · RF05, RF06 | I-05, I-06, I-07, I-10 | Sí: todas |
| N3 · RF04, RF07, RF08 | I-10, I-11, I-12 | Sí: todas |
| N4 · RF09, RF10 | I-13, I-14 | Sí: I-13 + I-14 |
| N5 · RF02 | I-01, I-02 | Sí |
| N6 · RF11, RF12 | I-15, I-16, I-17 | Parcial: I-16 cubre RF12; RF11 postergado por acuerdo de alcance (Should) |
| N7 · RF13, RF14 | I-18, I-19 | Sí |
| N8 · RF15 | I-20, I-05 | Parcial: I-05 da la vista global; indicadores postergados (Could) |
| RNF02 acceso móvil | I-08, I-09 | Sí: I-09 (I-08 descartada sin perder cobertura) |

Ningún requerimiento Must quedó sin idea seleccionada. Ideas seleccionadas que dependen de validación: I-02 (S4), I-07 (S5), I-11 (C7), I-13 (S1) e I-14 (C6). RF11 y los indicadores de RF15 quedan **postergados** (no descartados) y siguen en el backlog.

### 4.1.5 Tareas, dependencias, responsables y tiempos

Responsables: **M** = Marcos (backend, infraestructura, datos, seguridad); **L** = Luis (planificación, interfaces, pruebas). Prioridad MoSCoW heredada del ítem de backlog que cada tarea entrega. Duración en días hábiles.

| ID | Tarea | Resultado esperado | Depende de: motivo | Resp. | Prio. | Fechas (duración) |
|---|---|---|---|---|---|---|
| T01 | Lluvia de ideas y matriz de priorización | Ideas seleccionadas (4.1.2–4.1.4) | — (inicio del proyecto) | L | Must | 12 nov (1 d) |
| T02 | Backlog, plan de sprints y cronograma | Product backlog y Gantt | T01: el backlog se arma con las ideas seleccionadas | L | Must | 13 nov (1 d) |
| T03 | Arquitectura 4+1 y decisiones técnicas | Vistas y decisiones AD (4.2) | T01: la arquitectura responde a las ideas seleccionadas | M | Must | 13–16 nov (2 d) |
| T04 | Modelo de datos | DER, modelo lógico y diccionario (4.4) | T03: las entidades salen de la vista lógica | M | Must | 17 nov (1 d) |
| T05 | Interfaces y guía de estilo | Navegación, fichas UI, guía (4.3) | T02: las pantallas siguen el backlog priorizado | L | Must | 16–17 nov (2 d) |
| T06 | Seguridad y matriz de permisos | Controles SEG (4.5) | T04: los controles dependen de roles y datos | M | Must | 18 nov (1 d) |
| T07 | Plan de pruebas | Casos CP y trazabilidad (4.6) | T05, T06: los casos derivan de pantallas y controles (los de seguridad se cierran con T06 el mismo día) | L | Must | 18 nov (1 d) |
| T08 | Validación con Kotoduo | Supuestos y matriz revisados | T07: se valida el diseño completo | M+L | Must | 19 nov (1 d) |
| T09 | Entorno y configuración segura | Proyecto Django + PostgreSQL | T08: no se programa sin diseño validado | M | Must | 20 nov (1 d) |
| T10 | Usuarios, roles y permisos | Login, roles, matriz en código | T09, T06: requiere entorno y matriz de permisos | M | Must | 23 nov (1 d) |
| T11 | Modelos y migraciones | Tablas del modelo lógico | T09, T04: requiere entorno y modelo lógico (tras T10 por carga de M) | M | Must | 24 nov (1 d) |
| T12 | Servicios crear, liberar, tomar, avanzar | Lógica del flujo con auditoría | T11: los servicios usan los modelos | M | Must | 25–26 nov (2 d) |
| T13 | Pantallas UI-01 a UI-05 | Interfaz adaptable | T10, T05: requiere login, roles y diseño de pantallas | L | Must | 24–26 nov (3 d) |
| T14 | Datos de demostración | Áreas, tipos, usuarios y órdenes ficticias | T11: requiere tablas (se programa tras T12 por carga de M) | M | Must | 27 nov (1 d) |
| T15 | Pruebas automatizadas Sprint 1 | CP-01 a CP-19 y CP-32 ejecutados | T13, T12: prueba pantallas y servicios | L | Must | 27 nov (1 d) |
| T16 | Edición y validación de ficha | HU01 completa, RF02 | T15: parte sobre el núcleo probado | M | Must | 30 nov (1 d) |
| T17 | Prioridad y asignación | HU02 CA2 | T16: la prioridad se edita sobre la orden | M | Must | 1 dic (1 d) |
| T18 | Detener, reanudar y avisos | HU04, RF12 | T17: la detención afecta la cola priorizada | M | Must | 2–3 dic (2 d) |
| T19 | Diseños, validación y aceptación | HU05, archivos | T15: los diseños se agregan al núcleo probado | L | Must | 30 nov–2 dic (3 d) |
| T20 | Bloqueo de inicio de sesión y páginas de error | SEG-08, SEG-10 | T18: cierre de seguridad del sprint | M | Must | 4 dic (1 d) |
| T21 | Pruebas Sprint 2 | CP-25 a CP-29 | T17–T20: prueba lo nuevo del Sprint 2; se ejecuta en paralelo y cierra con T20 | L | Must | 3–4 dic (2 d) |
| T22 | Rendimiento con Locust | CP-23 | T21: rendimiento sobre versión estable | M | Should | 7 dic (1 d) |
| T23 | OWASP ZAP y pip-audit | CP-24, CP-31 | T22: escaneo sobre versión estable | M | Should | 8–9 dic (2 d) |
| T24 | Validación con usuarios | CP-22, registro de retroalimentación | T21: usuarios prueban la versión completa | L | Must | 7–8 dic (2 d) |
| T25 | PWA y revisión adaptable | Manifiesto, CP-21 | T24: ajustes según la retroalimentación | L | Should | 9 dic (1 d) |
| T26 | Informe final y presentación | Entregables | T23, T25: el informe incluye los resultados finales | M+L | Must | 10–11 dic (2 d) |

**Ruta crítica:** T01 → T03 → T04 → T06 → T07 → T08 → T09 → T10 → T11 → T12 → T15 → T16 → T17 → T18 → T20 → T21 → T22 → T23 → T26. Las cadenas paralelas (T02 → T05, T13, T14, T19, T24 → T25) terminan el mismo día que la tarea crítica con la que convergen, así que el plan no tiene holgura: un atraso en cualquiera mueve el hito siguiente, y la regla de prioridades define qué se recorta.

**Prioridades:** dentro de cada sprint se ejecuta primero lo que desbloquea a otros (entorno, roles y modelo antes que pantallas) y luego lo de mayor puntaje en la matriz. Si un sprint se atrasa, se recortan primero las tareas *Should* (T25, luego T23 y T22), nunca las *Must*. Las pruebas se ejecutan de forma continua y se consolidan al cierre del sprint.

**Recursos necesarios**

| Recurso | Detalle | Uso |
|---|---|---|
| Humano: equipo | Marcos y Luis, ~15 h por semana cada uno (supuesto) | Diseño, desarrollo y pruebas |
| Humano: contraparte | Encargada de producción 1 h por semana (revisión de sprint, con 2 operarios y 1 vendedor); 5 operarios 30 min cada uno en el Sprint 3 (CP-22) | Validación y retroalimentación |
| Equipamiento | 2 PC de desarrollo, 1 celular Android de prueba | Desarrollo y pruebas adaptables |
| Software (sin costo) | Python, Django, PostgreSQL, uv, Git, PlantUML, pytest, Locust, OWASP ZAP | Construcción y pruebas |
| Infraestructura de producción | VM Linux 2 vCPU / 4 GB (pendiente P2; sin presupuesto definido) | Despliegue posterior al proyecto |

**Ceremonias Scrum:** planificación al inicio de cada sprint (1 h), seguimiento diario breve por chat del equipo, revisión con la contraparte al cierre (hitos H1–H4) y retrospectiva de 30 minutos.

### 4.1.6 Cronograma e hitos

![Figura 1. Diagrama de Gantt tentativo (fechas ajustables según el calendario oficial de la asignatura).](../diagramas/img/gantt.png)

| Hito | Evidencia | Fecha |
|---|---|---|
| H1 Diseño revisado | Informe de diseño + validación con Kotoduo (revisión de Sprint 0) | 19 nov |
| H2 Núcleo funcionando | Demo: registrar, liberar y avanzar una orden hasta terminarla; pruebas S1 | 27 nov |
| H3 Control y diseños | Demo de detener/reanudar y aceptación de diseño; pruebas S2 | 4 dic |
| H4 Pruebas ejecutadas y entrega | Resultados de rendimiento, seguridad y usabilidad; informe y presentación | 11 dic |

### 4.1.7 Artefactos ágiles

**Product backlog priorizado** (estimación en puntos de historia; criterios de aceptación completos en el Anexo A).

| Orden | Ítem | Épica · Historia · RF | MoSCoW | Puntos | Sprint |
|---|---|---|---|---|---|
| 1 | Usuarios, roles, permisos e historial | EP5 · HU06 · RF13, RF14 | Must | 5 | 1 |
| 2 | Registrar orden con ficha | EP1 · HU01 · RF01, RF02 | Must | 3 | 1 |
| 3 | Liberar orden a producción; etapas configurables en administración | EP2 · HU02 CA1, CA3 · RF03, RF04 | Must | 2 | 1 |
| 4 | Mi área, tomar y terminar etapa; tablero | EP2 · HU03 · RF05, RF06, RF07 | Must | 5 | 1 |
| 5 | Editar orden y validar ficha completa | EP1 · HU01 · RF02 | Must | 2 | 2 |
| 6 | Prioridad, asignación y reasignación | EP2 · HU02 CA2 · RF04 | Must | 2 | 2 |
| 7 | Detener con motivo (motivos configurables, RNF09), reanudar y aviso en tablero | EP2 · HU04 · RF08, RF12 | Must | 3 | 2 |
| 8 | Diseño: versiones, validación y aceptación | EP3 · HU05 · RF09, RF10 | Must | 5 | 2 |
| 9 | Bloqueo de inicio de sesión y páginas de error | EP5 · RNF06 · SEG-08, SEG-10 | Must | 1 | 2 |
| 10 | Rendimiento, seguridad, usabilidad y PWA | RNF01–RNF05 | Should | 5 | 3 |
| 11 | Consultas por orden | EP4 · RF11 | Should | 3 | Backlog |
| 12 | Indicadores de tiempos | EP6 · RF15 | Could | 5 | Backlog |
| 13 | QR por orden, PIN de operario, notificaciones push | I-04, RNF06, I-15 | Could | 5 | Backlog |

**Plan del Sprint 1**

| Elemento | Contenido |
|---|---|
| Objetivo | Que la encargada de producción libere una orden registrada por ventas y que cada área vea su tarea actual y la siguiente y la avance sin instrucciones verbales, con usuarios por rol y registro de cada cambio |
| Duración | 20 al 27 de noviembre de 2026 (6 días hábiles); revisión con la contraparte el 27 de noviembre |
| Ítems seleccionados | Backlog 1 a 4 (15 puntos) |
| Tareas | T09–T15 (tabla 4.1.5) |
| Definición de terminado | Cumple criterios de aceptación, pruebas automatizadas en verde, revisión de permisos y controles OWASP ASVS seleccionados (4.5) y validación de la contraparte (Informe 1, §9.2) |

**Tablero Kanban** (estado al 12 de noviembre; tablero operativo en `entrega/Planificacion_Kotoduo.xlsx`). El Sprint 1 se construyó **por adelantado** como prototipo para apoyar la validación T08, por lo que sus tareas quedan "En revisión" hasta ajustarlas según T08.

| Por hacer | En curso | En revisión | Terminado |
|---|---|---|---|
| T08 Validación con Kotoduo (M+L) · T16–T26 | — | T09–T12 y T14 (M) · T13 y T15 (L): prototipo adelantado | T01–T07 (Sprint 0) |

### 4.1.8 Justificación del plan

Se parte por el diseño y la validación de supuestos para no construir funciones no confirmadas. El Sprint 1 entrega el flujo mínimo que resuelve el problema central (una orden que avanza y es visible para todos) para que la contraparte lo pruebe temprano; lo que depende de supuestos aún no validados (S1–S3) va al Sprint 2, y el Sprint 3 concentra las pruebas no funcionales y la validación con usuarios. Las fechas se ajustarán al calendario oficial de la asignatura.
