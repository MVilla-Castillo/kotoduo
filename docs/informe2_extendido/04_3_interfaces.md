## 4.3 Criterio 2.1.3 – Diseño de interfaces de usuario

### 4.3.1 Perfiles de usuario

| Perfil | Quién | Contexto de uso | Necesidad principal |
|---|---|---|---|
| Operario | Trabajadores de bordado, sublimación, confección, impresión, grabado, instalación | Dispositivo de la empresa en el taller o celular propio de uso voluntario (Informe 1, §10.2); manos ocupadas, poco tiempo | Saber qué hacer ahora y qué sigue; marcar avance rápido |
| Diseño | Diseñadores | PC | Ver sus etapas (p. ej. ponchado o arte final) y avanzarlas |
| Ventas | Vendedores | PC u oficina | Registrar la orden completa una sola vez y ver su estado |
| Coordinación | Encargada de producción | PC y celular | Liberar órdenes y ver todo el taller de un vistazo |
| Administración | Gerencia | PC | Usuarios, roles, configuración e historial |
| Pantalla de taller | TV en el taller (cuenta de dispositivo) | Lectura a distancia (~3 m) | Ver colas por área sin interacción |

### 4.3.2 Jerarquía de la información

Cada pantalla responde primero la pregunta del usuario; los detalles quedan un nivel más abajo:

- **Nivel 1 (siempre visible):** qué orden, qué etapa, qué sigue, botón de acción principal.
- **Nivel 2 (en la tarjeta o ficha):** producto, cantidad, técnica, fecha de entrega, ficha variable (tallas, medidas, colores).
- **Nivel 3 (detalle de la orden):** ruta completa de etapas, materiales e historial (solo Administración).

La barra superior muestra el nombre del usuario, su rol y su área, y solo los enlaces que su rol puede usar.

### 4.3.3 Mapa de navegación

![Figura 8. Mapa de navegación por rol.](../diagramas/img/navegacion.png)

Después de iniciar sesión, operario y diseño llegan a **Mi área**; coordinación, ventas, administración y pantalla llegan al **Tablero**. Ocultar un enlace no reemplaza la autorización: cada acción se valida en el servidor (SEG-01).

### 4.3.4 Fichas de pantallas

Prioridad de las pantallas: UI-02 y UI-03 (núcleo de HU03), luego UI-04 y UI-05, y UI-06 y UI-07 como soporte. Las Figuras 9 y 10 son capturas del prototipo funcional del Sprint 1 con datos ficticios.

| ID / pantalla | Propósito y salida esperada | Rol y requisito | Entradas y acciones | Validaciones y mensajes | Estado alternativo |
|---|---|---|---|---|---|
| UI-01 Inicio de sesión | Identificar a la persona; lleva a Mi área o al Tablero según su rol | Todos · RNF06, HU06 | Usuario, contraseña, botón "Ingresar" | Campos obligatorios; mensaje genérico "Usuario o contraseña incorrectos" | Credenciales inválidas o usuario inactivo: mismo mensaje genérico |
| UI-02 Mi área | Saber qué hacer ahora y qué sigue; la orden pasa sola al área siguiente | Operario, Diseño · HU03, RF05–RF07 | Tarjeta "En curso" con ficha, "Después va a…" y botón **Terminar etapa** (confirma con un segundo toque); tarjeta "Siguiente disponible" con botón **Tomar este trabajo** | Solo órdenes de su área; aviso "La orden ya fue avanzada por otra persona" si otro la avanzó | Sin trabajo propio: "No tienes un trabajo en curso"; cola vacía: "No hay trabajos esperando en tu área" |
| UI-03 Tablero de producción | Visión común del taller; muestra pendientes, colas por área, atrasadas y terminadas | Todos (Pantalla solo lectura) · RF05, RF15 parcial | Columnas por área con tarjetas; columnas "Pendientes de liberación" y "Terminadas recientes"; enlace "Nueva orden" en la barra superior según rol | Refresco automático cada 5 s; tarjeta marcada "Atrasada" si la fecha de entrega ya pasó | Área sin órdenes: "Sin trabajos" |
| UI-04 Nueva orden | Registrar una sola vez la ficha completa; crea la orden OT-xxxx "Pendiente de liberación" | Ventas, Coordinación, Administración · HU01, RF01, RF02 | Tipo de trabajo, producto, cantidad, técnica, materiales, fecha de entrega, ficha (líneas "dato: valor") | Obligatorios marcados con *; cantidad > 0; fecha no anterior a hoy; ficha ≤ 20 líneas "dato: valor" sin datos repetidos; sin campos de precio ni contacto | Errores junto a cada campo, sin perder lo escrito |
| UI-05 Detalle de orden | Consultar ficha y ruta; ejecutar la acción que corresponde al rol | Todos · HU01, HU02, HU06 | Ficha, ruta de etapas (hecha / actual / pendiente), botones permitidos (Liberar, Tomar, Terminar etapa), historial | Botones solo si el rol lo permite; el servidor responde 403 si se fuerza la acción | Historial visible solo para Administración |
| UI-06 Administración | Configurar el flujo y las cuentas sin programar | Administración · HU06, RF03, RF13 | Usuarios (rol, área, activo), áreas, tipos de trabajo con sus etapas; órdenes y eventos en solo lectura | Rol obligatorio; área obligatoria para Operario y Diseño; secuencia de etapa única por tipo; contraseña con los validadores de SEG-02 | Órdenes y eventos no editables ni eliminables |
| UI-07 Diseños [S2] | Asegurar que se produce la versión aceptada; habilita la liberación | Diseño, Coordinación, Ventas · HU05 | Subir versión (PNG/JPG/PDF), validar o rechazar con comentario, registrar aceptación del cliente | Tipo y tamaño de archivo; comentario obligatorio al rechazar | Liberación bloqueada sin versión aceptada |

![Figura 9. Prototipo en celular (375 px): Mi área del operario con la tarea en curso y la siguiente; tablero con columnas por área que se desplazan en horizontal; nueva orden con el error junto a cada campo.](../diagramas/img/cap_movil.png)

![Figura 10. Prototipo en PC (1366 px): mismo tablero, con más columnas visibles y las mismas tarjetas, colores y botones de la guía de estilo.](../diagramas/img/cap_tablero_pc.png)

**Secuencia completa de uso (escenario E2):** el operario inicia sesión (UI-01) → llega a Mi área (UI-02) → toca **Tomar** en la siguiente disponible → al terminar toca **Terminar etapa** y confirma → la orden desaparece de su área y aparece en la columna del área siguiente en el tablero (UI-03) de todos en ≤ 5 s.
**Caso de error:** un operario de Terminación envía directamente el formulario de avance de una orden que está en Bordado → el servidor responde 403 "No tiene permiso para esta acción" y la orden no cambia (CP-15).

### 4.3.5 Usabilidad, accesibilidad y adaptabilidad

- **Adaptable (RNF02):** una columna en celular (≥ 360 px); columnas por área con desplazamiento horizontal propio en tablet y PC; la página nunca se desplaza en horizontal (verificado en CP-21; Figuras 9 y 10).
- **Toques (RNF01):** acción principal a pantalla completa, alto ≥ 48 px; terminar una etapa = 2 toques.
- **Lectura:** texto base 16 px; modo tablero con títulos ≥ 20 px, legible a 3 m; contraste ≥ 4,5:1 (WCAG 2.2 AA; World Wide Web Consortium, 2023).
- **Estados con texto y color**, nunca solo color (Atrasada, Pendiente, Terminada).
- **Etiquetas visibles** en todos los campos; foco visible para navegación con teclado en PC.
- **Mensajes** en español, breves y orientados a la acción; errores genéricos en el inicio de sesión.

### 4.3.6 Guía de estilo

| Elemento | Definición |
|---|---|
| Color primario | `#2F5597` (azul Kotoduo propuesto): botones principales, encabezados |
| Superficie | `#EEF4FB` (tarjetas), fondo `#F7F9FC`, texto `#1F2937` |
| Estados | Éxito `#1B7F3B` · Advertencia/atrasada `#B45309` · Error `#B91C1C` · Neutro `#4B5563` (texto secundario; contraste 6,8:1 sobre las tarjetas) |
| Tipografía | Fuente del sistema (system-ui), 16 px base, 1,5 de interlineado |
| Botones | Primario relleno, secundario con borde, éxito verde (confirmar), peligro rojo (detener, Sprint 2); alto mínimo 48 px |
| Tarjeta de orden | Código OT en negrita, producto y cantidad, etapa actual, "Sigue: etapa (área)", fecha de entrega |
| Espaciado | Múltiplos de 8 px |
| Íconos [S3] | Acompañan el texto de las acciones principales y nunca lo reemplazan (resguardo ético del Informe 1, §10.2) |

La guía se implementa como variables CSS en `static/css/app.css`, por lo que todas las pantallas comparten los mismos valores.

### 4.3.7 Retroalimentación de usuarios

**Protocolo (revisión de cada sprint):** sesión de 30 minutos con la encargada de producción, dos operarios y un vendedor usando el prototipo con datos ficticios. Tareas: (1) operario: encontrar su tarea y terminarla; (2) vendedor: registrar una orden; (3) encargada: liberarla y seguirla en el tablero. Se mide éxito sin ayuda, número de toques, tiempo y satisfacción (1 a 5), y se registran comentarios.

| ID | Fecha | Fuente | Hallazgo | Cambio en el diseño | Estado |
|---|---|---|---|---|---|
| R-01 | 12 nov | Revisión heurística del equipo | Un toque accidental podría avanzar una orden | Confirmación en el botón "Terminar etapa" | Aplicado |
| R-02 | 12 nov | Revisión heurística del equipo | Estados distinguidos solo por color | Etiquetas de texto en cada estado | Aplicado |
| R-03 | 12 nov | Revisión heurística del equipo | El operario no necesita ver todas las áreas | Pantalla de inicio "Mi área" para operario y diseño | Aplicado |
| R-04 | 27 nov | Contraparte (revisión Sprint 1) | Pendiente | Pendiente | Pendiente |
| R-05 | 8 dic | Operarios (prueba CP-22) | Pendiente | Pendiente | Pendiente |
