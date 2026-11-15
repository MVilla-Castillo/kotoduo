# 2. Resumen ejecutivo

**Solución.** Sistema web adaptable (celular, computador y pantalla de taller) de seguimiento de producción. Su núcleo es simple: *cada orden de trabajo avanza sola por las etapas definidas para su tipo de trabajo; cada área ve su tarea actual y la siguiente; cada avance queda registrado con autor y fecha*. Con esto se atacan directamente las necesidades imprescindibles N1 (fuente única), N2 (visibilidad), N3 (autonomía) y N7 (perfiles y trazabilidad).

**Alcance por sprints (Scrum + Kanban, sprints de una semana).** Sprint 0: diseño técnico de este informe. Sprint 1 (núcleo): usuarios por rol, registrar y liberar órdenes, tablero por área, avance automático e historial (HU01, HU03, HU06 y la liberación de HU02). Sprint 2 (control): edición de ficha, prioridad, detener/reanudar, diseños y su aceptación, bloqueo de inicio de sesión (HU02, HU04, HU05). Sprint 3 (calidad): pruebas de rendimiento y seguridad, validación con usuarios y PWA (RNF01–RNF05).

**Decisiones principales.** Monolito modular en Django 5.2 con plantillas HTML y HTMX (sin aplicación nativa ni SPA), PostgreSQL 17 con columnas JSONB para la ficha variable, roles fijos con una matriz de permisos única verificada en el servidor, auditoría de solo inserción, contraseñas con Argon2id y configuración de áreas, tipos de trabajo y etapas desde el panel de administración.

**Resultado esperado.** Que un operario sepa qué hacer a continuación sin buscar a la encargada de producción, y que la administración vea el estado de todas las órdenes en una sola pantalla. El prototipo del Sprint 1 ya permite recorrer ese flujo completo con datos ficticios.

**Equipo.** Marcos (backend, infraestructura, datos y seguridad) y Luis (planificación, interfaces y pruebas).
