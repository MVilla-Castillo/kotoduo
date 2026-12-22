# Plan de mantención

Cómo se mantiene el sistema en la instancia EC2 de AWS después de instalarlo. Sigue los 4 tipos de mantenimiento de la norma ISO/IEC/IEEE 14764: correctivo, adaptativo, perfectivo y preventivo. Los comandos están en el [README](README.md).

## Roles

| Rol | Quién | Responsabilidad | Dedicación estimada |
|---|---|---|---|
| Responsable técnico | Marcos, o un programador junior que lo reemplace | Correcciones, actualizaciones, versiones, respaldos y seguridad | 4 h al mes más incidencias |
| Responsable de usabilidad | Luis | Pruebas con operarios, ajustes de pantallas y prioridades con la empresa | 2 h al mes |
| Administración | Rol Administración de Kotoduo | Usuarios, áreas, tipos y etapas; copia semanal del respaldo | 1 h a la semana |
| Líder de producción | Rol Líder | Avisar fallas y proponer mejoras | Cuando ocurra |

## 1. Correctivo: corregir fallas

1. La líder avisa la falla. El responsable técnico abre un issue en GitHub con los pasos, la pantalla y la severidad.
2. Reproducir la falla y escribir una prueba que falle.
3. Corregir hasta que esa prueba pase y correr la suite completa.
4. Pull request a `main` con las pruebas automáticas aprobadas y la revisión del otro integrante.
5. Etiquetar la versión e instalarla como dice «Versiones» en el README: primero el respaldo, después la versión. Cerrar el issue.

| Severidad | Ejemplo | Respuesta |
|---|---|---|
| Crítica | Nadie puede iniciar sesión o terminar etapas | 4 horas hábiles |
| Alta | Una función no responde y no hay otra forma de hacerla | 1 día hábil |
| Media | Falla con alternativa manual | 1 semana |
| Baja | Detalle visual | Próxima versión |

Vuelta atrás: si una versión falla, se vuelve a la etiqueta anterior. Si la versión traía migraciones, se usa el respaldo tomado antes de instalarla (README, sección 5).

## 2. Adaptativo: seguir funcionando cuando cambia el entorno

| Componente | Versión | Fin de soporte | Acción |
|---|---|---|---|
| Django | 5.2 LTS | Abril de 2028 | Migrar a la LTS siguiente durante 2027, con la suite de pruebas como red |
| Python | 3.13 | Octubre de 2029 | Sin acción urgente |
| PostgreSQL | 17 | Noviembre de 2029 | Versiones menores con `docker compose pull` |
| Nginx | 1.30 (rama estable) | Cuando sale la estable siguiente, cada abril | Cambiar de rama estable una vez al año |
| Sistema operativo del servidor | Según la distribución | Según la distribución | Actualizaciones de seguridad automáticas, por ejemplo `unattended-upgrades` en Ubuntu |
| Dependencias de Python | Fijadas en `requirements.txt` | Según cada proyecto | `pip-audit` en cada cambio y una revisión al mes |
| Certificado de Let's Encrypt para la IP | 6 días | Se renueva solo | certbot lo renueva dos veces al día y al encender la instancia; `certbot renew --dry-run` una vez al mes |
| Ley 21.719 de datos personales | Entra en vigencia en 2027; hasta entonces rige la Ley 19.628 | — | Acordar con Kotoduo cuánto tiempo se guardan los registros con usuario e IP; declarar que los datos están en una región de AWS en Estados Unidos |

Se planifica con un año de margen: después del fin de soporte no hay parches de seguridad.

**Registro de actualizaciones**

| Fecha | Cambio | Motivo | Cómo se detectó |
|---|---|---|---|
| 16-12-2026 | Django 5.2.19 → 5.2.20 (PR #7) | 7 vulnerabilidades publicadas después del PR #6, corregidas en 5.2.20 | `pip-audit` frenó el CI; 164 pruebas aprobadas y sin migraciones nuevas |

## 3. Perfectivo: mejorar lo que funciona

| Mejora | Origen | Prioridad |
|---|---|---|
| Ajustes de pantallas según la prueba con 5 operarios (CP-22) | Informe 3, recomendación 1 | Alta |
| Consultas por trabajo (RF11) | Backlog | Media |
| Reportes de la vista global (RF15) | Backlog | Media |
| PIN de operario si hay celulares compartidos | Informe 3, recomendación 8 | Según la empresa |
| Pruebas de navegador automatizadas, por ejemplo Playwright | Hoy CP-20 y CP-21 son manuales | Baja |

Cada mes se revisan las mejoras con Kotoduo y se priorizan con MoSCoW.

## 4. Preventivo: evitar fallas futuras

| Actividad | Frecuencia | Herramienta | Responsable |
|---|---|---|---|
| Respaldo de la base y los diseños con huella SHA-256 | Diario, 23:00, y al encender la instancia | `deploy/respaldo.sh` con cron | Automático |
| Copia del respaldo a un disco externo cifrado (regla 3-2-1) | Semanal | Administración → Respaldos, en el sistema | Administración |
| Restauración de prueba en una base nueva | Mensual | `deploy/restaurar.sh` | Responsable técnico |
| Vulnerabilidades de dependencias | Cada cambio y mensual | GitHub Actions con `pip-audit` | Responsable técnico |
| Imágenes de Docker al día | Mensual | `docker compose pull` y el `up` del README | Responsable técnico |
| Revisión de `seguridad.log`: bloqueos y fallos repetidos desde IP desconocidas (el 443 está abierto a cualquier IP) | Semanal | Lectura del registro | Responsable técnico |
| Espacio en disco | Mensual | `df -h` y `docker system df` | Responsable técnico |
| Desactivar a quien dejó la empresa | Mensual | Panel de Administración | Administración |
| Disponibilidad | Continuo | Uptime Kuma en la red del local | Aviso automático |
| Escaneo de seguridad | Semestral o tras un cambio grande | OWASP ZAP | Responsable técnico |

Ya configurado en el repositorio: `seguridad.log` rota a los 5 MB y guarda 5 archivos; Docker guarda hasta 30 MB de registros por contenedor; la aplicación entra a la base con un rol que no puede borrar tablas ni desactivar el trigger del historial.

## Próximos pasos antes del uso real

| Paso | Responsable | Se da por cerrado cuando |
|---|---|---|
| Instalar en EC2 siguiendo el README | Responsable técnico | `docker compose ps` muestra `db`, `web` y `nginx` en `Up` |
| HTTPS con el certificado de Let's Encrypt para la IP | Responsable técnico | `certbot renew --dry-run` sin errores y ZAP sin alertas con HTTPS y HSTS activo |
| Respaldo diario con cron y copia desde Administración → Respaldos | Responsable técnico y Administración | 7 respaldos diarios seguidos, una descarga de Administración y una restauración de prueba con ese archivo |
| Prueba con 5 operarios (CP-22) | Responsable de usabilidad | Éxito ≥ 80 % y satisfacción ≥ 4 de 5 |
| Repetir la prueba de carga (CP-23) en el servidor real | Responsable técnico | p95 ≤ 2 s con 20 usuarios |

## Escalabilidad por etapas

Se pasa a la etapa siguiente solo cuando una métrica lo pide.

| Etapa | Cuándo | Qué se hace |
|---|---|---|
| 0. Actual | — | 3 procesos de Gunicorn; unos 150 usuarios medidos |
| 1. Más servidor | p95 > 1 s sostenido o CPU > 70 % | Más núcleos y `WEB_CONCURRENCY` = 2 × núcleos + 1 |
| 2. Caché | El tablero domina la carga | Guardar el fragmento del tablero unos segundos en la caché de Django |
| 3. Cerrar el acceso | Con la instancia pagada | 443 solo desde la IP del local o por VPN con WireGuard, y límite de peticiones al inicio de sesión en Nginx |
| 4. Varias sucursales | Más de un local | PostgreSQL administrado en la nube, diseños en almacenamiento de objetos y varias copias de `web` detrás de Nginx |

Mejora funcional pendiente: que Administración exporte las órdenes y el historial a CSV para abrirlos en Excel. Es una copia legible, no reemplaza al respaldo.

## Indicadores

| Indicador | Meta |
|---|---|
| Disponibilidad en horario laboral | ≥ 99 % (RNF04) |
| Respaldos diarios exitosos | 100 % |
| Restauración | ≤ 4 h (RNF05) |
| Vulnerabilidades conocidas sin corregir | 0 por más de 30 días |
| Fallas críticas resueltas a tiempo | 100 % |
| p95 del tablero | ≤ 2 s (RNF03) |
