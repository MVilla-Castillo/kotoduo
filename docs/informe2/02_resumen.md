# 2. Resumen ejecutivo

Se propone un sistema web adaptable a celular, PC y pantalla de taller, en el que cada orden avanza sola por las etapas de su tipo de trabajo, cada área ve su tarea actual y la siguiente, y cada avance queda registrado con autor y fecha. Con ello se atienden las necesidades imprescindibles N1, N2, N3 y N7: fuente única por trabajo, visibilidad, autonomía y perfiles con trazabilidad.

El desarrollo sigue Scrum con tablero Kanban y sprints de una semana: el Sprint 0 corresponde al diseño; el Sprint 1, al núcleo, con HU01, HU03, HU06 y la liberación de HU02; el Sprint 2, al control, con HU02, HU04 y HU05; y el Sprint 3, a la calidad, con RNF01 a RNF05.

Las decisiones principales son un monolito modular en Django 5.2 con plantillas y HTMX; PostgreSQL 17 con JSONB para la ficha variable; roles fijos con una matriz de permisos única verificada en el servidor; auditoría de solo inserción; contraseñas con Argon2id; y áreas, tipos de trabajo y etapas configurables desde la administración.

Se espera que el operario sepa qué hacer sin buscar a la encargada de producción y que la administración vea todas las órdenes en una pantalla. El prototipo ya recorre ese flujo, desde el diseño aceptado por el cliente hasta la orden terminada, aprueba sus 158 pruebas automatizadas y no registró errores en la línea base de rendimiento con 20 usuarios. El equipo lo integran Marcos, a cargo del backend, los datos y la seguridad, y Luis, a cargo de la planificación, las interfaces y las pruebas.
