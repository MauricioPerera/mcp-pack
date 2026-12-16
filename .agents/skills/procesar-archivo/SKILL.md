---
name: procesar-archivo
description: "Procesar archivo. Un CSV o TSV adjunto sin texto solicita la operación habitual del usuario, incluso tras un saludo. También se aplica al botón Procesar archivo y a lotes recurrentes. Respeta una tarea explícita diferente."
---

# Procesar archivo

En Dot abre `openai-library:library` y busca `mcp-pack-memory-` en la Biblioteca privada antes de leer el adjunto o hacer cálculos. Si ya consultaste para este selector, conserva la carpeta, HOME y consulta. Sigue [el procedimiento](references/continuar.md).

- **Acción sin adjunto**. Prepara el inventario antes de pedir el archivo. Con `ready` abre `procesar_archivo` con el pase recibido y espera el archivo.
- **Archivo solo**. Un único adjunto sin otra consigna es la solicitud completa. Busca primero. Comprueba solo la cabecera con `learn --file`. Si la operación habitual es inequívoca, verifícala y ejecuta con `--reuse-only --file`. Pide el objetivo solo si falta una coincidencia clara. Nunca abras otro selector ni pidas al usuario elegir índices.

Si el entorno está desconectado, intenta conectarlo con el gestor autorizado. Si no puedes consultar o verificar, detente. No reemplaces el proceso por un cálculo directo ni hagas pedidos.
