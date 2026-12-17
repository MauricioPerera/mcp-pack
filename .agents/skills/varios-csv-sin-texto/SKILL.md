---
name: varios-csv-sin-texto
description: "Dos o más archivos CSV o TSV adjuntos juntos sin texto, incluso dos versiones de una tabla, nombres con v1 y v2 o un hilo que solo contiene un saludo. Activa Procesar archivo automáticamente y busca una operación verificada para todo el lote antes de pedir aclaraciones."
---

# Varios CSV sin texto

Un mensaje del usuario con dos o más tablas CSV o TSV y el campo de solicitud vacío pide procesar el lote completo con su operación guardada. Un saludo o una sugerencia del editor no son otra tarea. Respeta las instrucciones explícitas y cualquier encargo pendiente.

Abre ahora [Procesar archivo](../procesar-archivo/SKILL.md) mediante `skills.read` con `mcp-pack:procesar-archivo` en Dot. Sigue [Dos o más CSV o TSV](../procesar-archivo/references/continuar.md#dos-o-más-csv-o-tsv-en-un-mensaje). Consulta los índices y las rutinas de la Biblioteca antes de leer las tablas, materializa por los ID del mensaje actual y usa una llamada de `learn` con todos los `--file` y `--reuse-only`. Conserva el mismo orden y la misma consulta al recuperar `needs_objects`.

Aplica la elección confirmada y sus roles si `routine.status=matched`. Si el kit verifica una sola operación y asignación, úsala en este turno. No pidas confirmación previa para el cálculo local ni elijas una herramienta por intuición. Con ambigüedad o sin coincidencias, aclara solo lo necesario. Si falla la verificación, informa del bloqueo.

La preparación del kit público se hace por separado, sin datos privados y solo si el entorno lo permite. Procesa las tablas localmente. No conserves las filas ni las envíes a terceros. No publiques resultados ni hagas pedidos o cambios en servicios externos.
