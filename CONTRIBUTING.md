# Cómo trabajamos

## Ramas

- `main`: lo entregado en la Evaluación 2. No se modifica.
- `implementacion`: rama de integración de la Evaluación 3.
- Una rama por tarea, creada desde `implementacion`: `tarea/editar-orden`, `tarea/respaldo`, etc.

## Flujo de una tarea

1. Tomar la tarea del tablero del proyecto en GitHub y moverla a "En curso".
2. Crear la rama, programar y agregar o ajustar su prueba.
3. Correr `pytest` en local: todo en verde.
4. Abrir un pull request hacia `implementacion`. Las pruebas automáticas de GitHub (`.github/workflows/pruebas.yml`) deben pasar.
5. El otro integrante revisa con la lista de abajo y aprueba. Nadie aprueba su propio cambio.
6. Unir el pull request y mover la tarea a "Hecho".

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
