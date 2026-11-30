## 4.4 Criterio 2.1.4 – Diseño del modelo de datos

### 4.4.1 Datos y procesos

| Proceso / RF | Dato | Operación | Tabla |
|---|---|---|---|
| Configuración (RF03, RNF09) | Áreas, tipos de trabajo y ruta de etapas | Crear, modificar, consultar | `produccion_area`, `_tipotrabajo`, `_etapaplantilla` |
| Usuarios (RF13) | Cuenta nominativa, rol y área | Crear, desactivar, consultar | `cuentas_usuario` |
| Registro (RF01, RF02) | Producto, cantidad, técnica, materiales, entrega y ficha variable | Crear, consultar (editar en S2) | `produccion_orden` |
| Seguimiento (RF04–RF08) | Estado, etapa actual, quién tomó la tarea, prioridad y motivo de detención | Modificar solo vía servicios | `produccion_orden` |
| Trazabilidad (RF14, RNF08) | Quién hizo qué, cuándo y entre qué etapas | Solo insertar y consultar | `produccion_evento` |
| Diseño (RF09, RF10) | Versiones, archivo, huella y aceptación | Crear, cambiar estado vía servicios, consultar | `produccion_versiondiseno` y `media/disenos/` |

Por diseño, y según lo confirmado por la contraparte, el sistema no guarda contactos de clientes, precios, montos ni ningún otro dato financiero.

### 4.4.2 DER conceptual y modelo lógico

![Figura 9. DER conceptual en notación pata de gallo: entidades y cardinalidades.](../diagramas/img/der_conceptual.png)

![Figura 10. Modelo lógico relacional con claves primarias, foráneas, únicas, índice y restricciones CHECK.](../diagramas/img/modelo_logico.png)

Las reglas de participación son las siguientes: un tipo de trabajo tiene al menos una etapa; una orden pertenece a exactamente un tipo; una orden en producción tiene exactamente una etapa actual, y ninguna si está pendiente o terminada; todo evento tiene un autor y una orden; y una versión de diseño pertenece a una orden, que tiene a lo más una versión en revisión o aceptada.

Las claves foráneas son FOREIGN KEY en PostgreSQL con `on_delete=PROTECT` en el ORM: lo que tiene órdenes o eventos no se borra, se desactiva. Un trigger rechaza UPDATE y DELETE sobre `produccion_evento`. El modelo físico son las migraciones de Django, aplicadas en PostgreSQL 17.

### 4.4.3 Diccionario de datos de las tablas centrales

La tabla siguiente describe `produccion_orden`.

| Columna | Tipo | Oblig. | Clave | Regla |
|---|---|---|---|---|
| id | bigint | Sí | PK | Autoincremental |
| codigo | varchar(12) | Sí | UQ | `OT-0001`, generado en la misma transacción de creación |
| tipo_id | bigint | Sí | FK → tipotrabajo | Tipo activo al crear |
| producto · tecnica | varchar(120) · varchar(80) | Sí | — | Texto libre sin datos de contacto |
| cantidad | integer | Sí | — | CHECK > 0 |
| materiales | text | No | — | Texto libre (detalle pendiente P4) |
| fecha_entrega | date | Sí | — | No anterior a la creación |
| ficha | jsonb | Sí | — | `{dato: valor}`; máx. 20 pares; dato ≤ 40 y valor ≤ 200 caracteres |
| estado | varchar(25) | Sí | — | CHECK: pendiente_liberacion, en_produccion, terminada |
| etapa_actual_id | bigint | No | FK → etapaplantilla | CHECK: no nula solo en producción; la asignan solo los servicios |
| asignado_a_id · creada_por_id | bigint | No · Sí | FK → usuario | Quién tomó la etapa o a quién se asignó al priorizar · autor |
| prioritaria | boolean | Sí | — | Ordena primero en todas las colas (HU02 CA2) |
| motivo_detencion | text | Sí | — | Vacío = no detenida; comentario obligatorio al detener (HU04) |
| creada_en · actualizada_en | timestamptz | Sí | — | Automáticas; índice `(estado, etapa_actual_id)` para el tablero |

La tabla `produccion_evento`, de solo inserción, se describe a continuación.

| Columna | Tipo | Oblig. | Clave | Regla |
|---|---|---|---|---|
| id · orden_id · usuario_id | bigint | Sí | PK · FK → orden · FK → usuario | Autor y orden afectada |
| accion | varchar(20) | Sí | — | creada, liberada, tomada, avanzada, terminada, priorizada, detenida, reanudada, diseno_subido, diseno_validado, diseno_aceptado, diseno_rechazado (editada en S2) |
| etapa_origen_id · etapa_destino_id | bigint | No | FK → etapaplantilla | Valor anterior y nuevo de la etapa |
| detalle | jsonb | Sí | — | Otros valores anteriores y nuevos y el motivo; sin datos sensibles |
| fecha | timestamptz | Sí | — | Automática |

La tabla `produccion_versiondiseno` guarda los metadatos de cada archivo de diseño.

| Columna | Tipo | Oblig. | Clave | Regla |
|---|---|---|---|---|
| id · orden_id · subida_por_id | bigint | Sí | PK · FK → orden · FK → usuario | Orden y responsable de la versión |
| numero | smallint | Sí | UQ (orden_id, numero) | 1, 2, 3… en orden de subida |
| archivo · nombre_original | varchar(100) · varchar(255) | Sí | — | Ruta `disenos/<uuid>.<ext>` · nombre que solo se muestra |
| sha256 | varchar(64) | Sí | — | Huella del contenido para verificar su integridad |
| estado | varchar(12) | Sí | UQ parcial | por_validar, validada, aceptada o rechazada; a lo más una no rechazada por orden |
| comentario · subida_en | text · timestamptz | Sí | — | Motivo del rechazo o nota de aceptación · automática |

### 4.4.4 Datos estructurados y no estructurados

| Dato | Clasificación | Almacenamiento y vínculo | Controles | Estado |
|---|---|---|---|---|
| Orden, etapas, usuarios, eventos | Estructurado | Tablas relacionales con PK/FK | Integridad referencial, transacciones | Implementado |
| Ficha variable (tallas, medidas, colores) | Semiestructurado | Columna `jsonb` en la fila de la orden | Formato y tamaño validados en el servidor; escape al mostrar | Implementado |
| Detalle de eventos | Semiestructurado | `jsonb` en `produccion_evento` | Solo inserción | Implementado |
| Archivo de diseño (PNG, JPG, PDF) | No estructurado | Repositorio documental local `media/disenos/<uuid>.<ext>`, sin URL pública; fila en `produccion_versiondiseno` con ruta, nombre original, SHA-256 y estado | Tipo, tamaño ≤ 10 MB y firma del contenido; nombre aleatorio; descarga autorizada por orden | Implementado (HU05) |
| Archivo fuente editable del diseño | No estructurado externo | Carpeta actual en la nube | Solo se referenciaría por URL | Backlog (C6) |

Como ejemplos funcionales, la ficha se guarda como JSONB desde UI-04 y se valida con `interpretar_ficha`, cubierta por 10 pruebas unitarias, y el diseño se sube desde UI-07 y se valida con `validar_archivo_diseno`, que verifica CP-28. Las consultas siguientes combinan tablas relacionales con JSONB y con los metadatos de los archivos; sus resultados reales sobre la base de demostración en PostgreSQL 17.11, del 15 de noviembre de 2026, son los siguientes.

| Consulta SQL | Resultado |
|---|---|
| `SELECT o.codigo, a.nombre, o.ficha->>'Tallas' FROM produccion_orden o JOIN produccion_etapaplantilla e ON e.id = o.etapa_actual_id JOIN produccion_area a ON a.id = e.area_id WHERE o.ficha ? 'Tallas'` | OT-0001 · Bordado · "S 10, M 20, L 15, XL 5"; OT-0002 · Sublimación · "M 15, L 15" |
| `SELECT o.codigo, v.numero, v.estado, left(v.sha256, 12), v.archivo FROM produccion_versiondiseno v JOIN produccion_orden o ON o.id = v.orden_id` | OT-0004 · 1 · aceptada · 6ddd405fbaff · `disenos/3cf9f6c1…ed00e.png` |

Para la ficha se usa JSONB en PostgreSQL y no una base de datos documental aparte, porque la ficha siempre se consulta con su orden y en la misma transacción, y no justifica operar un segundo motor (PostgreSQL Global Development Group, 2025). Los archivos de diseño, en cambio, van a un repositorio documental en disco, porque son binarios inmutables que no se consultan por su contenido.

La integración entre ambos tipos de datos se resuelve así: una sola consulta trae juntos los datos relacionales y los semiestructurados; el archivo de diseño, su fila de metadatos y su evento se registran en la misma operación, y un archivo sin fila no se puede descargar, porque la descarga se hace por el identificador de la fila; y el respaldo copia `pg_dump` y la carpeta `media/` en la misma ventana.

### 4.4.5 Privacidad, conservación y trazabilidad

En privacidad, conforme a las Leyes 19.628 y 21.719 (Biblioteca del Congreso Nacional de Chile, 1999, 2024), se aplica minimización: de los trabajadores solo se guarda nombre, rol, área y actividad, la finalidad declarada es coordinar la producción y el historial es visible solo para Administración. Según RNF08, los eventos se conservan 12 meses, con el procedimiento de archivo pendiente del despliegue; según RNF05, el respaldo es diario, cifrado y con regla 3-2-1, lo que verificará CP-30. Como ejemplo de trazabilidad, RF06 se implementa en `produccion_orden` y `produccion_evento`, se usa en UI-02 mediante `services.avanzar()` y se verifica con CP-13, CP-15 y CP-16.
