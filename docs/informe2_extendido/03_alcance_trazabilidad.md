# 3. Antecedentes, alcance y trazabilidad

## 3.1 Cliente y problema

**Cliente:** Kotoduo (fabricación textil, publicidad y señalética). **Problema central (Informe 1):** los trabajadores no conocen la etapa actual ni la siguiente actividad de cada trabajo; cuando la encargada de producción no está, el trabajo se detiene. **Criterio de éxito confirmado:** independencia e iniciativa de los trabajadores.

## 3.2 Requisitos priorizados para esta entrega

**Notación:** los códigos N, HU, RF, RNF, EP (épicas) y S1–S5 (supuestos) son los del Informe 1; la relación necesidad → RF es la de su sección 8.3. La etiqueta **[S2]** o **[S3]** en tablas y diagramas indica que el elemento se implementa en el Sprint 2 o 3; sin etiqueta, está en el Sprint 1 o es transversal.

| Prioridad (MoSCoW) | Necesidad | Historias | RF | Sprint |
|---|---|---|---|---|
| Must (1) | N1 Fuente única por trabajo | HU01 | RF01, RF03 | 1 |
| Must (2) | N2 Visibilidad de estado y siguiente actividad | HU03 | RF05, RF06 | 1 |
| Must (3) | N3 Respaldo para avanzar con autonomía | HU02, HU03, HU04 | RF04, RF07, RF08 | 1 y 2 |
| Must (4) | N4 Aceptación del diseño | HU05 | RF09, RF10 | 2 |
| Must (5) | N7 Perfiles y trazabilidad | HU06 | RF13, RF14 | 1 |
| Should (6) | N5 Información mínima previa | HU01, HU05 | RF02 | 1 (obligatorios); 2 (diseño aceptado) |
| Should (7) | N6 Consultas y alertas | HU04 | RF11, RF12 | 2 (RF12 como aviso en tablero); RF11 al backlog |
| Could (8) | N8 Indicadores | — | RF15 | 1 parcial (tablero global y órdenes atrasadas); resto al backlog |

**Fuera de alcance (confirmado por la contraparte):** contactos de clientes, precios, facturación, cobranza y pagos, integración con Softland o el ERP, contabilidad, ventas completas y remuneraciones.

## 3.3 Cambios respecto del Informe 1

| # | Cambio | Motivo |
|---|---|---|
| C1 | Reasignación de historias a sprints: Sprint 1 = HU01, HU03, HU06 y la liberación de HU02; Sprint 2 = prioridad de HU02, HU04 y HU05 | Validar primero con usuarios el flujo completo de una orden |
| C2 | El PIN de operario (RNF06, HU03 CA1) se difiere; en Sprint 1 todos ingresan con usuario y contraseña | Requiere confirmar si habrá dispositivos compartidos en el taller (S5) |
| C3 | Se explicita el rol **Pantalla de taller** (solo lectura), que ya figuraba como columna en la matriz de permisos | Supuesto S5: cuenta de dispositivo sin escritura |
| C4 | Operario y Diseño solo pueden registrar avance en órdenes cuya etapa actual pertenece a su área | Mínimo privilegio; evita avances por error en otra área |
| C5 | Se agrega la acción "Registrar aceptación del cliente" para Ventas | El Informe 1 indica que los vendedores gestionan la aceptación del diseño (sección 3.4) |
| C6 | Diseños: además del enlace a la nube se guarda una **vista previa inmutable** de la versión aceptada | El operario ve exactamente la versión aceptada, sin acceso a carpetas administrativas (N4) |
| C7 | El "tomar la siguiente tarea" (RF07) se implementa como cola por área: el operario toma la primera orden disponible de su área | Fomenta la autonomía sin esperar asignación de la encargada |
| C8 | La notificación a la encargada (RF12, HU04 CA2) se implementa como aviso destacado dentro del sistema (tablero y contador); WhatsApp o push quedan en el backlog (I-15) | Sin servicios externos ni costo; la encargada usa el tablero en la jornada |
| C9 | RNF09: etapas (y en S2 motivos de detención) configurables sin código; los estados del ciclo de vida (pendiente, en producción, detenida, terminada) son fijos | Permisos y transiciones dependen de los estados; lo que varía por tipo son las etapas |
| C10 | La referencia de seguridad pasa de OWASP ASVS 4.0.3 (Informe 1) a ASVS 5.0.0 | Versión estable vigente, recomendada por la guía del Informe 2 |

## 3.4 Pendientes de validación con la contraparte

| ID | Pendiente | Afecta |
|---|---|---|
| S1 | La encargada valida internamente el diseño antes de enviarlo al cliente | HU05, Sprint 2 |
| S2 | Cualquier trabajador puede detener un trabajo indicando motivo | HU04, Sprint 2 |
| S3 | Solo coordinación y administración reanudan o cierran | HU04, Sprint 2 |
| S4 | Los tipos de trabajo se modelan con plantillas de etapas configurables; las plantillas cargadas en el prototipo son supuestas | RF03, datos de demostración |
| S5 | Pantalla compartida en el taller complementa al celular | Rol Pantalla, despliegue |
| P1 | Matriz de permisos con los cambios C3–C5 | Sección 4.5 |
| P2 | Servidor propio o nube, conectividad Wi-Fi del taller, dispositivos disponibles y acceso para la instalación en terreno (datos móviles) | Vista física, RNF04 |
| P3 | Qué datos del Excel actual se migran | Backlog |
| P4 | Nivel de detalle de materiales e insumos (hoy texto libre en la ficha) | Modelo de datos |

## 3.5 Trazabilidad entre requisitos y artefactos de diseño

Matriz única historia → requisito → pantalla → control → caso de prueba (la sección 4.6.5 la completa con los RNF).

| HU | RF / RNF | Pantallas | Controles | Casos de prueba | Estado |
|---|---|---|---|---|---|
| HU01 Registrar orden | RF01, RF02, RF14 | UI-04, UI-05 | SEG-01, SEG-03, SEG-05, SEG-06, SEG-16 | CP-05 a CP-09 | Implementada (S1); edición en S2 |
| HU02 Liberar y priorizar | RF03, RF04, RF14 | UI-03, UI-05, UI-06 | SEG-01 | CP-11, CP-12, CP-19, CP-29 | Liberar implementado (S1); prioridad en S2 |
| HU03 Siguiente tarea y avance | RF05, RF06, RF07 | UI-02, UI-03 | SEG-01 | CP-13 a CP-16, CP-20, CP-22 | Implementada (S1); el diseño en la ficha llega con HU05 (S2) y el PIN se difiere (C2) |
| HU04 Detener con motivo | RF08, RF12, RF14 | UI-02, UI-05 | SEG-01, SEG-09 | CP-27 | Planificada (S2) |
| HU05 Diseño y aceptación | RF09, RF10, RF02 | UI-07 | SEG-12 | CP-26, CP-28 | Implementada (S2) |
| HU06 Usuarios, roles e historial | RF13, RF14, RNF06, RNF08 | UI-01, UI-05, UI-06 | SEG-01, SEG-02, SEG-07, SEG-08, SEG-09 | CP-01 a CP-04, CP-10, CP-17, CP-18, CP-25, CP-32 | Implementada (S1); bloqueo por intentos (CP-25) implementado en S2 |
