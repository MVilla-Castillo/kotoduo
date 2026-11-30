# 3. Antecedentes, alcance y trazabilidad

El cliente es Kotoduo, empresa de fabricación textil, publicidad y señalética. Según el Informe 1, los trabajadores no conocen la etapa actual ni la siguiente actividad de cada trabajo y, cuando la encargada de producción no está, el trabajo se detiene. El criterio de éxito confirmado por la empresa es la independencia e iniciativa de los trabajadores. Por acuerdo con la contraparte, quedan fuera del alcance los contactos de clientes, los precios, la facturación, la cobranza y los pagos, la integración con Softland o el ERP, la contabilidad y las remuneraciones.

## 3.1 Requisitos priorizados

Los códigos N, HU, RF, RNF, EP y S1–S5 son los del Informe 1, con la relación necesidad → RF de su sección 8.3. En tablas y diagramas, la etiqueta [S2] o [S3] indica el sprint de implementación; sin etiqueta, el elemento corresponde al Sprint 1 o es transversal.

| MoSCoW | Necesidad | Historias | RF | Sprint |
|---|---|---|---|---|
| Must | N1 Fuente única por trabajo | HU01 | RF01, RF03 | 1 |
| Must | N2 Visibilidad de estado y siguiente actividad | HU03 | RF05, RF06 | 1 |
| Must | N3 Respaldo para avanzar con autonomía | HU02, HU03, HU04 | RF04, RF07, RF08 | 1 y 2 |
| Must | N4 Aceptación del diseño | HU05 | RF09, RF10 | 2 |
| Must | N7 Perfiles y trazabilidad | HU06 | RF13, RF14 | 1 |
| Should | N5 Información mínima previa | HU01, HU05 | RF02 | 1 y 2 |
| Should | N6 Consultas y alertas | HU04 | RF11, RF12 | 2, RF12 como aviso; RF11 al backlog |
| Could | N8 Indicadores | — | RF15 | 1 parcial, solo el tablero global; resto al backlog |

## 3.2 Cambios respecto del Informe 1

| # | Cambio | Motivo |
|---|---|---|
| C1 | Sprint 1 = HU01, HU03, HU06 y liberación de HU02; Sprint 2 = prioridad de HU02, HU04 y HU05, adelantadas al prototipo de esta entrega | Validar primero con usuarios el flujo completo de una orden y mostrar cada interacción clave; lo adelantado depende de S1 a S3 |
| C2 | Se difiere el PIN de operario (RNF06, HU03 CA1); todos ingresan con usuario y contraseña | Depende de si habrá dispositivos compartidos (S5) |
| C3 | Rol explícito Pantalla de taller, de solo lectura, ya presente en la matriz de permisos | Supuesto S5 sin permisos de escritura |
| C4 | Operario y Diseño solo avanzan órdenes cuya etapa actual pertenece a su área | Mínimo privilegio |
| C5 | Acción "Registrar aceptación del cliente" para Ventas | Ventas gestiona la aceptación, según el Informe 1, §3.4 |
| C6 | El diseño se sube como archivo inmutable a un repositorio documental local y el operario ve la versión aceptada en su ficha; el enlace a la carpeta en la nube pasa al backlog | El operario ve exactamente la versión aceptada (N4) sin depender de servicios externos |
| C7 | "Tomar la siguiente tarea" (RF07) como cola por área; al priorizar una orden, Coordinación la asigna a una persona del área | Autonomía sin esperar asignación; lo urgente tiene un responsable inmediato |
| C8 | Aviso a la encargada (RF12) dentro del sistema; WhatsApp o push al backlog | Sin servicios externos ni costo |
| C9 | Etapas configurables (RNF09); el motivo de detención es un comentario libre obligatorio; estados del ciclo de vida fijos | Los motivos son muy variados; permisos y transiciones dependen de los estados |
| C10 | OWASP ASVS 4.0.3 → 5.0.0 | Versión estable vigente |

## 3.3 Pendientes de validación con la contraparte

| ID | Pendiente | Afecta |
|---|---|---|
| S1 | La encargada valida el diseño antes de enviarlo al cliente | HU05, implementada con este supuesto |
| S2 | Cualquier trabajador puede detener un trabajo indicando el motivo | HU04, implementada con este supuesto |
| S3 | Solo coordinación y administración reanudan o cierran | HU04: reanudar implementado; cerrar en el backlog |
| S4 | Rutas de etapas por tipo de trabajo; las del prototipo son supuestas | RF03, datos de demostración |
| S5 | Pantalla compartida en el taller como complemento del celular | Rol Pantalla, despliegue |
| P1 | Matriz de permisos con los cambios C3–C5 | 4.5 |
| P2 | Servidor propio o nube, Wi-Fi del taller, dispositivos y acceso desde terreno | Vista física, RNF04 |
| P3 | Qué datos del Excel actual se migran | Backlog |
| P4 | Detalle de materiales e insumos, hoy en texto libre | Modelo de datos |

## 3.4 Trazabilidad entre requisitos y artefactos de diseño

La siguiente matriz relaciona cada historia con sus requisitos, pantallas, controles y casos de prueba; la sección 4.6.4 la completa con los RNF.

| HU | RF / RNF | Pantallas | Controles | Casos de prueba | Estado |
|---|---|---|---|---|---|
| HU01 Registrar orden | RF01, RF02, RF14 | UI-04, UI-05 | SEG-01, 03, 05, 06, 16 | CP-05 a CP-09 | Implementada (S1 y edición en S2) |
| HU02 Liberar y priorizar | RF03, RF04, RF14 | UI-03, UI-05, UI-06 | SEG-01 | CP-11, CP-12, CP-19, CP-29 | Implementada: liberar en S1 y prioridad con asignación como adelanto de S2 |
| HU03 Siguiente tarea y avance | RF05, RF06, RF07 | UI-02, UI-03 | SEG-01 | CP-13 a CP-16, CP-20, CP-22 | Implementada (S1), con el diseño aceptado en la ficha; PIN diferido (C2) |
| HU04 Detener con motivo | RF08, RF12, RF14 | UI-02, UI-03, UI-05 | SEG-01, 09 | CP-27 | Implementada como adelanto de S2; cerrar en el backlog |
| HU05 Diseño y aceptación | RF09, RF10, RF02 | UI-05, UI-07 | SEG-01, 12 | CP-26, CP-28 | Implementada como adelanto de S2; enlace a la nube en el backlog |
| HU06 Usuarios, roles e historial | RF13, RF14, RNF06, RNF08 | UI-01, UI-05, UI-06 | SEG-01, 02, 07, 08, 09 | CP-01 a CP-04, CP-10, CP-17, CP-18, CP-25, CP-32 | Implementada (S1); bloqueo por intentos implementado en S2 |
