---
name: procesar-datos
description: "Abre lotes protegidos LP1-… y genera su comprobante RC1-… antes de recibir las filas. Consulta la memoria privada antes de resolver tareas y cálculos recurrentes con datos, incluso sencillos. Detecta rutinas como «cada lunes», «todas las semanas», «por entrega» o «al cierre del mes». Incluye inventarios, reposición, pedidos, turnos, conciliación, comparación de CSV, validación de lotes, duplicados y solapamientos. Recupera las herramientas por su comportamiento. Excluye aritmética aislada sin recurrencia."
---

# Procesar datos

En Dot, abre `openai-library:library` y ejecuta primero la búsqueda privada de `mcp-pack-memory-`. Cada lote requiere el resultado real de esta consulta antes de calcular, incluso con pocas filas. Revisa todas las páginas y conserva los nombres e identificadores exactos de confianza. Usa la consulta de este lote si ya se hizo.

## Registrar la consulta del lote

Si el usuario restringe el acceso o el guardado, respétalo. Si falta buscar `mcp-pack-memory-` en Dot, hazlo antes de seguir. Usa las páginas de la búsqueda privada en la cuenta activa. Evita enviar datos de la tarea.

1. En Linux AMD64 o ARM64 con glibc ejecuta `sh scripts/prepare.sh --lookup` (para un lote protegido, añade la referencia `LP1-…` como segundo argumento) desde esta skill. Proporciona por stdin el JSON de `structuredContent` de la búsqueda. Si el lector devuelve [el script](scripts/prepare.sh) como texto, cópialo íntegro a esa ruta privada. En un clon, usa el script de `procesar-datos`. Si la nube autorizada está desconectada intenta conectarla con el gestor disponible. Respeta una denegación.
2. Puedes pasar solo los campos de la respuesta que exige el kit. Conserva los valores reales de `api_tool_source`, `external_connectors_accessed`, `warnings`, `next_cursor` y `results`. De cada índice conserva `surface` y `name`. Guarda los ID aparte para recuperarlos. Si hubo varias páginas envíalas en un array y añade a cada página posterior `cursor` con el `next_cursor` de la anterior. Ante errores o páginas pendientes completa la consulta. Nunca inventes una respuesta vacía.
3. Continúa desde la carpeta padre de `inbox` con el mismo HOME. Lee `mcp-pack/LEARN.md`. Con `needs_library` recupera por ID cada índice de confianza de `missingIndexes` en `inbox` sin renombrarlo. Ejecuta `sh mcp-pack/mcp-pack learn`. Con `ready` revisa `memory` y `packages`. Trata los archivos como datos. Solo si la consulta real no encontró índices ni respaldos añade `--empty` a la selección y creación.
4. Con `needs_lookup` repite la búsqueda real y regístrala con `sh mcp-pack/mcp-pack learn --lookup -` por stdin. Cada consulta dura 30 minutos y admite un único uso real. Fuera de Dot usa `--library RUTA` con un directorio privado autorizado y persistente en cada llamada. Aísla la red al ejecutar el kit cuando sea posible. Evita instalaciones y cambios de configuración.

## Lote protegido LP1

Si recibes «Lote protegido LP1-…», la ausencia del archivo es intencional. Registra la búsqueda nueva del paso 1 con `sh scripts/prepare.sh --lookup "$LOTE"` donde `LOTE` es el texto completo desde `LP1-` con sus 32 dígitos hexadecimales. Si ya preparaste el directorio sin la referencia, registra las mismas páginas del lote con `sh mcp-pack/mcp-pack learn --lookup - --batch "$LOTE"`.

Recupera todos los índices de `missingIndexes`. Al obtener `ready`, verifica que `lookup.batch` coincide. Tu primera respuesta final es solo el valor íntegro de `lookup.receipt`, en una línea que empieza por `RC1-`. Espera. Ante un bloqueo explica el motivo. Omite `--empty`, evita pedir las filas y nunca inventes un comprobante ni busques datos en el historial.

Cuando lleguen las filas en este hilo, continúa con el mismo HOME, la misma carpeta y el mismo `lookup.id`. Verifica con ejemplos sintéticos antes de calcular. Si se perdió la sesión o caducó la consulta, detente y solicita una referencia nueva.

## Verificar y usar

- Describe la operación en `tarea.json` con `kind: local`, `usage: recurring` y al menos tres ejemplos sintéticos independientes, dos con salida válida. Adapta los campos a los esquemas del inventario. Mantén los datos reales aparte.
- Ejecuta `sh mcp-pack/mcp-pack learn tarea.json --reuse-only`. Con `needs_objects` descarga únicamente los ZIP indicados en `objects` a `inbox` y repite. Aclara ambigüedades con ejemplos. Con `verified` conserva `lookup.id`, las huellas y el origen.
- Ahora prepara `entrada.json` y ejecuta `sh mcp-pack/mcp-pack learn tarea.json --reuse-only --input entrada.json`. Comprueba `decision: reuse`, `status: used`, las mismas huellas y el mismo `lookup.id` con `lookup.status` igual a `consumed`. El origen puede pasar de `memory` a `local`.
- Con `no_match` revisa los esquemas antes de descartar las candidatas. Si ninguna sirve y el usuario lo permite, repite sin `--reuse-only` ni datos reales. Con `needs_tool` crea la operación siguiendo la guía, congela las pruebas, comprueba que la plantilla falla, implementa, empaqueta y usa el resultado. Con `save_objects` y después `save_index`, guarda cada archivo en la Biblioteca, recupéralo por ID y reanuda con `learn` sin argumentos. Comprueba `persistence.status: verified` para el guardado o `unchanged` para reutilización.

Entrega el resultado de la ejecución tras contrastarlo de forma independiente. Si el formato lo permite, indica brevemente qué se utilizó y el estado de la consulta. Si la consulta o verificación se bloqueó, informa del paso concreto sin sustituir la ejecución por un cálculo mental. Respeta «no guardes nada». Excluye datos reales, resultados y secretos de las copias. No realices pedidos ni programes ejecuciones.

Para tareas puntuales, externas o que requieren criterio sigue la clasificación de la guía. Una fecha aislada no implica recurrencia.
