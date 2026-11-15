## 4.3 Criterio 2.1.3 – Diseño de interfaces de usuario

### 4.3.1 Perfiles y navegación

| Perfil | Contexto de uso | Necesidad principal |
|---|---|---|
| Operario | Dispositivo de la empresa o celular propio voluntario, según el Informe 1, §10.2; manos ocupadas | Saber qué hacer ahora y qué sigue; marcar el avance rápido |
| Diseño | PC | Ver y avanzar sus etapas (ponchado, arte final) |
| Ventas | PC | Registrar la orden completa una sola vez |
| Coordinación | PC y celular | Liberar órdenes y ver todo el taller |
| Administración | PC | Usuarios, roles, configuración e historial |
| Pantalla de taller | TV, lectura a ~3 m | Ver las colas por área sin interactuar |

![Figura 6. Mapa de navegación por rol.](../diagramas/img/navegacion.png)

Al iniciar sesión, operario y diseño llegan a Mi área; el resto, al Tablero. La barra superior muestra solo los enlaces que el rol puede usar, pero ocultar un enlace no reemplaza la autorización en el servidor que exige SEG-01. Cada pantalla responde primero la pregunta del usuario: qué orden, qué etapa, qué sigue y cuál es el botón principal; la ficha queda en la tarjeta, y la ruta completa y el historial, en el detalle.

### 4.3.2 Fichas de pantallas

Las pantallas se priorizan así: primero UI-02 y UI-03, núcleo de HU03; luego UI-04 y UI-05; y finalmente UI-06 y UI-07 como soporte.

| Pantalla | Propósito y salida | Rol · requisito | Entradas, validaciones y mensajes | Estado alternativo |
|---|---|---|---|---|
| UI-01 Inicio de sesión | Identificar; lleva a Mi área o al Tablero | Todos · RNF06, HU06 | Usuario y contraseña obligatorios; mensaje genérico "Usuario o contraseña incorrectos" | Usuario inactivo: mismo mensaje |
| UI-02 Mi área | Qué hacer ahora y qué sigue; la orden pasa sola al área siguiente | Operario, Diseño · HU03, HU04, RF05–RF08 | "En curso" con ficha y diseño aceptado, "Después va a…", Terminar etapa (confirma con un segundo toque) y Detener (comentario obligatorio); "Siguiente disponible" con Tomar; Diseño ve además "Diseños por subir". Solo órdenes de su área | "No tienes un trabajo en curso"; "La orden ya fue avanzada por otra persona"; orden detenida sin botón Terminar |
| UI-03 Tablero | Visión común: pendientes con el estado de su diseño, colas por área, atrasadas, terminadas | Todos (Pantalla solo lectura) · RF05, RF12, RF15 parcial | Refresco automático cada 5 s que conserva la posición; etiquetas "Prioritaria", "Detenida", "Vence hoy", "Vence mañana", "Vence en 2 días" y "Atrasada"; aviso "Trabajos detenidos" con el motivo; bandeja "Esperan tu respuesta" según el rol | Áreas sin órdenes: juntas en la columna "Sin trabajos", salvo la del propio usuario; en la pantalla del taller, todas las columnas en filas |
| UI-04 Nueva orden | Registrar la ficha completa una vez; crea OT-xxxx "Pendiente de liberación" | Ventas, Coordinación, Admin. · HU01, RF01, RF02 | Obligatorios con *; cantidad > 0; fecha no pasada; ficha ≤ 20 líneas "dato: valor"; sin precio ni contacto | Error junto a cada campo, sin perder lo escrito |
| UI-05 Detalle de orden | Ficha, ruta (hecha/actual/pendiente) y acciones del rol: liberar, tomar, terminar, detener, reanudar, priorizar y asignar | Todos · HU01, HU02, HU04, HU06 | Botones solo si el rol lo permite; 403 si se fuerza la acción; se asigna solo a personas del área de la etapa actual; "Terminar etapa" es la acción principal solo para quien hace el trabajo y, para Coordinación, dice en nombre de quién termina | Historial con detalle (antes → después) solo para Administración |
| UI-06 Administración | Configurar flujo y cuentas sin programar | Administración · HU06, RF03, RF13 | Rol obligatorio; área obligatoria para Operario y Diseño; secuencia única por tipo | Órdenes y eventos de solo lectura |
| UI-07 Diseño (sección de UI-05) | Producir la versión aceptada; habilita la liberación | Diseño sube, Coord. valida, Ventas registra la respuesta del cliente · HU05 | PNG/JPG/PDF ≤ 10 MB con contenido acorde a la extensión; comentario obligatorio al rechazar | "Para liberar falta el diseño aceptado por el cliente" |

![Figura 7. Prototipo en celular (375 px): Mi área del operario con una orden prioritaria y su diseño aceptado; tablero con el aviso de trabajos detenidos y columnas que se desplazan en horizontal; y nueva orden con el error junto a cada campo. La barra muestra con qué cuenta se trabaja.](../diagramas/img/cap_movil.png)

![Figura 8. Prototipo en PC (1366 px): el mismo tablero con la bandeja “Esperan tu respuesta”, el aviso de trabajos detenidos, las etiquetas Prioritaria y Detenida, todas las áreas con trabajo a la vista y las vacías juntas en “Sin trabajos”.](../diagramas/img/cap_tablero_pc.png)

La secuencia completa del escenario E2 es la siguiente:

1. El operario inicia sesión en UI-01 y llega a Mi área, UI-02.
2. Toca "Tomar" en la siguiente orden disponible.
3. Al terminar, toca "Terminar etapa" y confirma.
4. En 5 s o menos, la orden aparece en el área siguiente del tablero de todos, UI-03.

Como caso de error, un operario de Terminación fuerza el avance de una orden que está en Bordado: el servidor responde 403 y la orden no cambia, como verifica CP-15.

### 4.3.3 Consistencia visual y adaptabilidad

La guía de estilo está implementada como variables CSS en `static/css/app.css`; todas las pantallas usan los mismos valores, como se ve en las Figuras 7 y 8.

| Elemento | Definición |
|---|---|
| Colores | Primario `#2F5597` (botones y encabezados); tarjetas `#EEF4FB`, fondo `#F7F9FC`, texto `#1F2937` |
| Estados | Éxito `#1B7F3B` · Por vencer `#B45309` · Atrasada, detenida y error `#B91C1C` · Neutro `#4B5563` con contraste 6,8:1 |
| Tipografía y espaciado | system-ui, 16 px base, interlineado 1,5; espaciado en múltiplos de 8 px |
| Botones | Primario relleno, secundario con borde, éxito (confirmar) y peligro (detener); alto mínimo 48 px |
| Tarjeta de orden | Código OT, etiquetas Prioritaria, Detenida, Vence pronto o Atrasada, producto y cantidad, etapa actual, "Sigue: etapa (área)", fecha de entrega |
| Íconos [S3] | Acompañan el texto, nunca lo reemplazan, según el Informe 1, §10.2 |

El diseño es adaptable, como pide RNF02: usa una columna en celulares desde 360 px y columnas por área con desplazamiento propio en tablet y PC, sin que la página se desplace en horizontal, lo que se verificó en CP-21. Las áreas sin trabajos se juntan en una columna final, así en PC caben a la vista las que sí tienen; en la pantalla del taller, que nadie toca, las columnas se reparten en filas a todo el ancho. Para el uso táctil y la lectura que pide RNF01, la acción principal ocupa todo el ancho y terminar una etapa toma dos toques; el texto base es de 16 px y, en la pantalla del taller, toda la página crece a una base de 20 px, con títulos de 25 px y la fecha de entrega en negrita, legibles a 3 m. En accesibilidad, el contraste es de al menos 4,5:1, el nivel AA de WCAG 2.2 (World Wide Web Consortium, 2023); los estados se indican con texto y no solo con color, las etiquetas y el foco son visibles y los mensajes son breves y en español.

### 4.3.4 Retroalimentación de usuarios

En cada revisión de sprint se realiza una sesión de 30 minutos con la encargada, dos operarios y un vendedor, con datos ficticios. El operario debe encontrar su tarea y terminarla; el vendedor, registrar una orden; y la encargada, liberarla y seguirla en el tablero. Se miden el éxito sin ayuda, los toques, el tiempo y la satisfacción en una escala de 1 a 5.

| ID | Fecha | Fuente | Hallazgo | Cambio en el diseño | Estado |
|---|---|---|---|---|---|
| R-01 | 12 nov | Revisión heurística del equipo | Un toque accidental podría avanzar una orden | Confirmación en "Terminar etapa" | Aplicado |
| R-02 | 12 nov | Revisión heurística del equipo | Estados distinguidos solo por color | Etiqueta de texto en cada estado | Aplicado |
| R-03 | 12 nov | Revisión heurística del equipo | El operario no necesita ver todas las áreas | Inicio en "Mi área" para operario y diseño | Aplicado |
| R-04 | 27 nov | Contraparte (revisión Sprint 1) | Pendiente | Pendiente | Pendiente |
| R-05 | 8 dic | Operarios (CP-22) | Pendiente | Pendiente | Pendiente |
| R-06 | 15 nov | Revisión heurística del equipo | En la pantalla del taller no se veían todas las áreas | Columnas en filas a todo el ancho | Aplicado |
| R-07 | 15 nov | Revisión heurística del equipo | Coordinación y Ventas debían buscar en el tablero lo que esperaba su respuesta | Bandeja "Esperan tu respuesta" | Aplicado |
| R-08 | 15 nov | Revisión heurística del equipo | El historial mostraba nombres técnicos | Detalle en palabras ("Pendiente de liberación → En producción") | Aplicado |
| R-09 | 15 nov | Revisión heurística del equipo | La barra superior ocupaba el 13 % del celular y repetía datos | Barra compacta, sin subtítulo en celular | Aplicado |
| R-10 | 15 nov | Revisión UX/UI del equipo | Coordinación veía "Terminar etapa" como acción principal en el trabajo de otro operario | Botón secundario que dice en nombre de quién se termina | Aplicado |
| R-11 | 15 nov | Revisión UX/UI del equipo | En PC se veían cuatro columnas y media, y las áreas vacías ocupaban el mismo ancho | Áreas sin trabajos juntas en "Sin trabajos"; en PC las columnas se reparten el ancho | Aplicado |
| R-12 | 15 nov | Revisión UX/UI del equipo | La urgencia solo se marcaba con la entrega ya vencida | Etiquetas "Vence hoy", "Vence mañana" y "Vence en 2 días" | Aplicado |
| R-13 | 15 nov | Revisión UX/UI del equipo | En Mi área de Diseño, los diseños por subir quedaban al final | Se muestran primero, porque sin diseño aceptado nada se libera | Aplicado |
| R-14 | 15 nov | Revisión UX/UI del equipo | En celular no se veía con qué cuenta se trabajaba y en PC se repetían nombre y rol | Nombre en una línea propia; el área o el rol se omite si el nombre ya lo dice | Aplicado |
| R-15 | 15 nov | Revisión UX/UI del equipo | En la pantalla del taller, la fecha de entrega y "Sigue" medían 13,6 px | La escala se aplica a toda la página, ver INC-08 | Aplicado |
| R-16 | 15 nov | Revisión UX/UI del equipo | "Toma el siguiente disponible" aparecía sin trabajos en cola y el tipo de trabajo partía en una línea de guiones | "Esta lista se actualiza sola" y "Elige el tipo de trabajo" | Aplicado |
