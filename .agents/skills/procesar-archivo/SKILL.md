---
name: procesar-archivo
description: "Procesar archivo. Actívate cuando el usuario elige esta acción o envía un CSV o TSV solo, incluso sin texto, o un adjunto de inventario, reservas u otro lote recurrente. Identifica la operación habitual en su Biblioteca y verifícala antes de calcular. Excluye peticiones explícitas de solo abrir, traducir o cambiar formato."
---

# Procesar archivo

En Dot abre `openai-library:library` y busca `mcp-pack-memory-` en la Biblioteca privada antes de leer el adjunto o hacer cálculos. Si ya consultaste para este selector, conserva la carpeta, HOME y consulta. Sigue [el procedimiento](references/continuar.md).

- **Acción sin adjunto**. Prepara el inventario antes de pedir el archivo. Con `ready` abre `procesar_archivo` con el pase recibido y espera el archivo.
- **Archivo solo**. Es la solicitud completa si hay una operación habitual inequívoca. Verifica y ejecuta con `--file`. Nunca abras otro selector ni pidas al usuario elegir índices.

Si el entorno está desconectado, intenta conectarlo con el gestor autorizado. Si no puedes consultar o verificar, detente. No reemplaces el proceso por un cálculo directo ni hagas pedidos.
