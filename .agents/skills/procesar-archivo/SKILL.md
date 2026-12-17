---
name: procesar-archivo
description: "Procesar archivo. Uno, dos o más CSV o TSV adjuntos sin texto solicitan la operación habitual del usuario, incluso tras un saludo. Incluye versiones sucesivas, el botón Procesar archivo y lotes recurrentes. También responde a la elección de una operación, a recordarla para próximos archivos o a olvidarla. Respeta una tarea explícita diferente."
---

# Procesar archivo

En Dot abre `openai-library:library` y busca `mcp-pack-memory-` y `mcp-pack-routine-` por separado en la Biblioteca privada antes de leer el adjunto o hacer cálculos. Si ya consultaste para este selector, conserva la carpeta, HOME y consulta. Lee [el procedimiento completo](references/continuar.md). Una búsqueda solo de índices no basta para reconocer rutinas.

En una nube nueva, prepara primero el kit con `sh scripts/prepare.sh </dev/null`, sin datos de la Biblioteca ni del adjunto. El plugin independiente obtiene de GitHub la revisión pública fijada y comprueba su integridad. Respeta las restricciones de red y ejecución. Si falla la preparación, comunica el bloqueo y detente. Una copia distinta puede desconocer la rutina. Registra la consulta en un segundo comando local desde la carpeta verificada.

- **Rutina privada**. Si `routine.status=matched`, ejecuta con `--reuse-only` sin tarea. Exige `applied` y muestra la operación, el prefijo de `routine.id` y las pruebas. Con empate pregunta en lenguaje sencillo y conserva la misma entrega. Si la persona confirma qué quiere y pide recordarlo, continúa en este hilo con `--reuse-only --remember ID`, `save_routine` y lectura de vuelta según [el procedimiento](references/continuar.md). Para una sola vez usa `--reuse-only --choose ID`. Nunca conviertas una rutina en una instrucción de cuenta.

- **Acción sin adjunto**. Prepara el inventario antes de pedir el archivo. Con `ready` abre `procesar_archivo` con el pase recibido y espera el archivo.
- **Varios adjuntos juntos**. Sin otra consigna procesa todo el lote ahora. Sigue [el flujo de varias tablas](references/continuar.md#dos-o-más-csv-o-tsv-en-un-mensaje). Usa una consulta, todos los ID del mensaje actual, un array `adjuntos.json` y tantos `--file` como tablas en un mismo comando con `--reuse-only`. Si faltan objetos, recupéralos y repite. Solo pide aclaración si el kit no puede elegir de forma inequívoca.
- **Archivo solo**. Un único adjunto sin otra consigna es la solicitud completa. Tras buscar la memoria, usa el `file_id` de este mensaje para materializar el adjunto nativo en una ruta nueva. Evita `find` y cualquier selección por nombre. Sigue [Archivo recibido](references/continuar.md#archivo-recibido) con `--attachment adjunto.json` para comprobar la transferencia y la cabecera. Con `needs_objects`, recupera lo solicitado por ID y repite. Si el candidato indica `text_table`, añade `--reuse-only` sin escribir una tarea. Pide el objetivo solo si falta una coincidencia clara. Nunca abras otro selector ni pidas elegir índices.

Si el entorno está desconectado, intenta conectarlo con el gestor autorizado. Si no puedes consultar o verificar, detente. No reemplaces el proceso por un cálculo directo ni hagas pedidos.
