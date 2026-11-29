# Cómo trabajamos

## Ramas

- `main`: la versión entregada y estable. Solo cambia por un pull request desde `implementacion`.
- `implementacion`: donde se junta el trabajo en curso.
- Una rama por tarea, creada desde `implementacion`: `tarea/editar-orden`, `tarea/respaldo`, etc.

## Flujo de una tarea

1. Tomar la tarea del tablero del proyecto en GitHub y moverla a "En curso".
2. Crear la rama desde la versión más nueva:

   ```powershell
   git checkout implementacion
   git pull
   git checkout -b tarea/nombre-corto
   ```

3. Programar siguiendo «Dónde va cada cambio» y agregar o ajustar su prueba.
4. Correr `pytest` en local, como dice la sección 3 del README: sin `failed`.
5. Subir la rama con `git push -u origin tarea/nombre-corto` y abrir en GitHub un pull request hacia `implementacion`. Las pruebas automáticas de GitHub (`.github/workflows/pruebas.yml`) deben pasar.
6. El otro integrante revisa con la lista de abajo y aprueba. Nadie aprueba su propio cambio.
7. Unir el pull request y mover la tarea a "Hecho".

## Dónde va cada cambio

Una acción nueva, por ejemplo «Terminar etapa», pasa por estos archivos en este orden:

| Paso | Archivo | Qué se hace |
|---|---|---|
| 1 | `produccion/models.py` | Solo si hace falta un dato nuevo. Después: `.venv\Scripts\python manage.py makemigrations` |
| 2 | `cuentas/permisos.py` | Agregar la acción a `MATRIZ` con los roles que pueden hacerla |
| 3 | `produccion/services.py` | La regla: `permisos.exigir(...)`, validar, guardar y crear el `Evento` |
| 4 | `produccion/forms.py`, `views.py`, `urls.py` | La vista recibe el formulario, llama al servicio y redirige |
| 5 | `templates/produccion/` | El botón o el formulario, solo si `{% puede %}` lo permite |
| 6 | `tests/` | Una prueba del camino normal y otra del acceso denegado |

La configuración del rol Administración (usuarios, áreas, tipos y etapas) va en `administracion/`, con formularios de Django.

## Lista de revisión

- ¿Cumple el RF o RNF de la tarea?
- ¿Toda acción nueva revisa permisos en `services.py` con `permisos.exigir`?
- ¿Toda acción que cambia una orden deja un `Evento`?
- ¿Tiene prueba, incluida la de acceso denegado?
- ¿El código se entiende sin comentarios?

## Estándares de código

- Python según PEP 8, nombres en español y descriptivos, líneas de hasta 120 caracteres.
- Código que entienda un programador junior: funciones cortas, ciclos `for` explícitos, sin alias de una letra ni expresiones compactas.
- Las reglas del negocio van solo en `produccion/services.py`; los permisos, solo en `cuentas/permisos.py`.
- Las vistas no cambian datos directamente: llaman a un servicio.
- Las consultas usan el ORM de Django, nunca SQL armado con texto.
- Los secretos van en `app/.env`, que no se sube al repositorio.
