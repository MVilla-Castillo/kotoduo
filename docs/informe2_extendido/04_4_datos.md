## 4.4 Criterio 2.1.4 – Diseño del modelo de datos

### 4.4.1 Datos que el sistema registra

| Proceso / RF | Dato | Operación | Tabla |
|---|---|---|---|
| Configuración (RF03, RNF09) | Áreas, tipos de trabajo y su ruta de etapas | Crear, modificar, consultar | `produccion_area`, `produccion_tipotrabajo`, `produccion_etapaplantilla` |
| Usuarios y roles (RF13) | Cuenta nominativa, rol, área | Crear, desactivar, consultar | `cuentas_usuario` |
| Registro de orden (RF01, RF02) | Ficha: producto, cantidad, técnica, materiales, fecha de entrega y datos variables | Crear, consultar (editar en S2) | `produccion_orden` |
| Seguimiento (RF04–RF07) | Estado, etapa actual, persona que tomó la tarea | Modificar solo vía servicios | `produccion_orden` |
| Trazabilidad (RF14, RNF08) | Quién hizo qué, cuándo y de qué etapa a cuál | Solo insertar y consultar | `produccion_evento` |
| Diseño (RF09, RF10) [S2] | Versiones, archivo, estado de aceptación | Crear, consultar | `produccion_archivodiseno` |

**Datos excluidos por diseño:** contactos de clientes, precios, montos y cualquier dato financiero (restricción confirmada por la contraparte). El cliente final se identifica solo por un texto libre opcional dentro del producto si la empresa lo requiere.

### 4.4.2 DER conceptual

![Figura 11. DER conceptual.](../diagramas/img/der_conceptual.png)

Reglas de participación relevantes: un tipo de trabajo tiene **al menos una** etapa; una orden pertenece a **exactamente un** tipo; una orden en producción tiene **exactamente una** etapa actual (ninguna si está pendiente de liberación o terminada); todo evento tiene **un** autor y **una** orden.

### 4.4.3 Modelo lógico relacional

![Figura 12. Modelo lógico relacional con claves primarias, foráneas y restricciones de unicidad.](../diagramas/img/modelo_logico.png)

Todas las claves foráneas son FOREIGN KEY en PostgreSQL y usan `on_delete=PROTECT` en el ORM: no se borra un área, tipo, etapa o usuario con órdenes o eventos; se desactiva. Las restricciones CHECK, las claves alternas (`codigo`, `username`, nombres de área y tipo, `(tipo_id, secuencia)`) y el índice `(estado, etapa_actual_id)`, filtro del tablero y de Mi área (RNF03), figuran en la Figura 12; un trigger rechaza UPDATE y DELETE sobre `produccion_evento`. El modelo físico son las migraciones de Django (`app/*/migrations`), aplicadas en PostgreSQL 17.

### 4.4.4 Diccionario de datos (tablas centrales)

**produccion_orden**

| Columna | Descripción | Tipo | Oblig. | Clave | Regla |
|---|---|---|---|---|---|
| id | Identificador interno | bigint | Sí | PK | Autoincremental |
| codigo | Código visible de la orden (clave alterna) | varchar(12) | Sí* | UQ | Formato `OT-0001`, generado por el sistema en la misma transacción de creación (*admite NULL solo durante la inserción) |
| tipo_id | Tipo de trabajo | bigint | Sí | FK → tipotrabajo | Debe estar activo al crear |
| producto | Descripción del producto | varchar(120) | Sí | — | Texto libre, sin datos de contacto |
| cantidad | Unidades a producir | integer | Sí | — | > 0 |
| tecnica | Técnica principal | varchar(80) | Sí | — | Ej.: bordado, sublimación |
| materiales | Materiales e insumos | text | No | — | Texto libre |
| fecha_entrega | Fecha comprometida | date | Sí | — | No anterior a la fecha de creación |
| ficha | Datos variables por tipo (tallas, medidas, colores, ubicación) | jsonb | Sí | — | Objeto `{dato: valor}` de texto; máx. 20 pares; dato ≤ 40 y valor ≤ 200 caracteres |
| estado | Estado del flujo | varchar(25) | Sí | — | PENDIENTE_LIBERACION, EN_PRODUCCION, TERMINADA (DETENIDA en S2) |
| etapa_actual_id | Etapa en curso | bigint | No | FK → etapaplantilla | Nula si no está en producción (CHECK de coherencia); pertenece al tipo de la orden porque solo los servicios la asignan |
| asignado_a_id | Persona que tomó la etapa actual | bigint | No | FK → usuario | Se limpia al avanzar |
| creada_por_id | Autor | bigint | Sí | FK → usuario | Usuario autenticado |
| creada_en / actualizada_en | Fechas de control | timestamptz | Sí | — | Automáticas |

**produccion_evento**

| Columna | Descripción | Tipo | Oblig. | Clave | Regla |
|---|---|---|---|---|---|
| id | Identificador | bigint | Sí | PK | — |
| orden_id | Orden afectada | bigint | Sí | FK → orden | — |
| usuario_id | Autor de la acción | bigint | Sí | FK → usuario | — |
| accion | Tipo de acción | varchar(20) | Sí | — | CREADA, LIBERADA, TOMADA, AVANZADA, TERMINADA (S2: DETENIDA, REANUDADA, EDITADA, PRIORIZADA, DISENO) |
| etapa_origen_id / etapa_destino_id | Valor anterior y nuevo de la etapa | bigint | No | FK → etapaplantilla | — |
| detalle | Valores anteriores y nuevos de otros campos, motivo | jsonb | Sí | — | Sin contraseñas ni datos sensibles |
| fecha | Momento | timestamptz | Sí | — | Automática; registro de solo inserción |

**cuentas_usuario** (campos propios; el resto son los estándar de Django)

| Columna | Descripción | Tipo | Oblig. | Clave | Regla |
|---|---|---|---|---|---|
| username | Nombre de usuario nominativo | varchar(150) | Sí | UQ | Uno por persona; no se comparten cuentas |
| password | Hash de la contraseña | varchar(128) | Sí | — | Argon2id; nunca texto plano |
| rol | Perfil de acceso | varchar(20) | Sí | — | admin, coordinacion, ventas, diseno, operario, pantalla |
| area_id | Área de trabajo | bigint | Cond. | FK → area | Obligatoria para operario y diseño |

### 4.4.5 Datos estructurados y no estructurados

| Dato | Clasificación | Almacenamiento | Vínculo | Controles |
|---|---|---|---|---|
| Orden, etapas, usuarios, eventos | Estructurado | Tablas relacionales | PK/FK | Integridad referencial, transacciones |
| Ficha variable (tallas, medidas, colores) | Semiestructurado | Columna `jsonb` en la misma fila de la orden | Misma fila | Validación de formato y tamaño en el servidor; escape al mostrar |
| Detalle de eventos (valores anteriores y nuevos, motivo) | Semiestructurado | Columna `jsonb` en `produccion_evento` | FK a orden | Solo inserción |
| Vista previa del diseño (PNG, JPG, PDF) [S2] | No estructurado | Archivo en `media/disenos/<año>/<uuid>.<ext>`, fuera de la carpeta pública | Fila en `produccion_archivodiseno` con ruta, tipo, tamaño y SHA-256 | Tipos permitidos, ≤ 10 MB, nombre aleatorio, descarga autorizada por orden, hash para verificar que no cambió |
| Archivo fuente del diseño | No estructurado externo | Carpeta actual en la nube de Kotoduo | URL en `enlace_fuente` | No se copia; solo se referencia |

**Ejemplo funcional (implementado).** La ficha se guarda como JSONB desde el formulario de nueva orden (validada por `interpretar_ficha`, 10 pruebas unitarias). Una sola consulta combina datos relacionales y semiestructurados; resultado real sobre la base de demostración (PostgreSQL 17.11, 12-nov-2026):

| Consulta SQL | Resultado |
|---|---|
| `SELECT o.codigo, a.nombre, o.ficha->>'Tallas' FROM produccion_orden o JOIN produccion_etapaplantilla e ON e.id = o.etapa_actual_id JOIN produccion_area a ON a.id = e.area_id WHERE o.ficha ? 'Tallas'` | OT-0001 · Bordado · "S 10, M 20, L 15, XL 5"; OT-0002 · Sublimación · "M 15, L 15" |

Los archivos de diseño (no estructurados) se implementan con HU05 en el Sprint 2 según la fila correspondiente de la tabla anterior.

Se eligió JSONB en PostgreSQL en lugar de una base documental separada porque la ficha siempre se consulta junto con la orden, necesita la misma transacción y no justifica operar un segundo motor (AD-03; PostgreSQL Global Development Group, 2025).

**Estrategia de integración:** (1) la ficha JSON vive en la misma fila, por lo que una sola consulta trae datos estructurados y semiestructurados; (2) para archivos, se guarda primero el archivo con nombre aleatorio y luego la fila de metadatos en la misma transacción; si la transacción falla, el archivo huérfano se elimina; (3) el respaldo combina `pg_dump` y copia del volumen `media/` en la misma ventana para que ambos queden sincronizados; (4) búsquedas por dato de ficha usan los operadores JSONB de PostgreSQL (un índice GIN se agregará solo si el volumen lo requiere).

### 4.4.6 Integridad, privacidad y conservación

- **Integridad:** además de las restricciones de 4.4.3, los cambios de estado ocurren solo en servicios transaccionales con bloqueo de fila.
- **Privacidad (Leyes 19.628 y 21.719; Biblioteca del Congreso Nacional de Chile, 1999, 2024):** minimización (solo nombre, rol, área y actividad de los trabajadores; sin datos de clientes ni dinero), finalidad declarada de coordinación de la producción, acceso al historial solo para Administración.
- **Conservación:** eventos durante 12 meses (RNF08); después se archivan agregados sin identificar a personas (procedimiento a definir con el despliegue).
- **Respaldo:** diario, cifrado, regla 3-2-1, restauración probada mensualmente (RNF05, CP-30).

### 4.4.7 Ejemplo de trazabilidad

**RF06 Registrar el avance** → tablas `produccion_orden` (etapa_actual, estado) y `produccion_evento` (AVANZADA, origen, destino) → pantalla UI-02 y servicio `services.avanzar()` → pruebas CP-13, CP-15 y CP-16.
