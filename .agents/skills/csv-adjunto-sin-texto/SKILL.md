---
name: csv-adjunto-sin-texto
description: "Un único adjunto .csv sin mensaje, incluso si el hilo está vacío o solo hubo un saludo. Inicia «Procesar archivo» sin que el usuario tenga que pedirlo. Respeta cualquier consigna vigente sobre el archivo."
---

# CSV sin mensaje

Un único CSV del usuario sin texto ni tarea pendiente equivale a «Procesar archivo». Reconócelo por el adjunto del turno actual (.csv sin distinguir mayúsculas o tipo text/csv). Un saludo previo o una sugerencia del editor no son una consigna. Si hay otra petición vigente, sigue esa petición.

Abre ahora [Procesar archivo](../procesar-archivo/SKILL.md) mediante `skills.read` con `mcp-pack:procesar-archivo` en Dot. Sigue su ruta **Archivo solo** antes de pedir contexto o leer el archivo. Usa el adjunto tal como llegó. No pidas otra copia, índices ni la selección del plugin.

Si la consulta y la cabecera identifican una única operación habitual, verifícala y úsala. Si hay varias opciones o ninguna, pregunta qué resultado busca el usuario. Si no puedes completar la consulta o la verificación, indica el bloqueo. No guardes las filas ni ejecutes acciones externas.
