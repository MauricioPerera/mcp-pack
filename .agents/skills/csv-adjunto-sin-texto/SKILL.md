---
name: csv-adjunto-sin-texto
description: "Un único adjunto .csv sin mensaje, incluso si el hilo está vacío o solo hubo un saludo. Inicia «Procesar archivo» sin que el usuario tenga que pedirlo. Respeta cualquier consigna vigente sobre el archivo."
---

# CSV sin mensaje

Si el mismo mensaje incluye dos o más tablas, continúa directamente en [Varios CSV sin texto](../varios-csv-sin-texto/SKILL.md). Trátalas juntas antes de pedir contexto.

Un único CSV del usuario sin texto ni tarea pendiente equivale a «Procesar archivo». Reconócelo por el adjunto del turno actual (.csv sin distinguir mayúsculas o tipo text/csv). Un saludo previo o una sugerencia del editor no son una consigna. Si hay otra petición vigente, sigue esa petición.

Abre ahora [Procesar archivo](../procesar-archivo/SKILL.md) mediante `skills.read` con `mcp-pack:procesar-archivo` en Dot. Sigue su ruta **Archivo solo** antes de pedir contexto o leer el archivo. Usa exclusivamente el `file_id` del adjunto de este mensaje y materialízalo por ID después de consultar la memoria. Nunca elijas una copia por nombre, fecha, historial ni búsqueda de archivos en el disco. No pidas otra copia, índices ni la selección del plugin.

Con `needs_objects`, recupera los objetos exactos y repite. Si hay una rutina privada que coincida, aplícala con `--reuse-only` y confirma `routine.status=applied`. Si la cabecera identifica una única operación habitual, verifícala y úsala, también cuando recibe texto. Con varias opciones sin preferencia pregunta cuál desea y si quiere recordarla. Conserva la entrega mientras se aclara. Al recibir la elección sigue el flujo de rutinas de Procesar archivo. Si no hay ninguna opción, pregunta por el objetivo. Si no puedes completar la consulta o la verificación, indica el bloqueo.

La preparación del kit público se hace por separado, sin datos privados y solo si el entorno lo permite. Procesa el CSV localmente. No conserves las filas ni las envíes a terceros. No publiques resultados ni hagas pedidos o cambios en servicios externos.
