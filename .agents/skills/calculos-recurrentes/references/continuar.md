# Ejecutar el lote

## Consultar el inventario

Si falta buscar `mcp-pack-memory-` en la Biblioteca privada, completa primero ese paso. Respeta los permisos de acceso y el almacenamiento privado autorizado.

1. En Linux AMD64 o ARM64 con glibc ejecuta `sh scripts/prepare.sh --lookup` (para un lote protegido, añade la referencia `LP1-…` o `LP2-…` hasta el primer punto como segundo argumento) desde la skill, con el JSON de `structuredContent` de la búsqueda por stdin. Si el lector entrega el script como texto, cópialo íntegro en una carpeta privada. En el repositorio usa [el original de procesar-datos](../../procesar-datos/scripts/prepare.sh). Si la nube está desconectada usa el gestor autorizado.
2. Conserva los campos reales `api_tool_source`, `external_connectors_accessed`, `warnings`, `next_cursor` y `results` con `surface` y `name` de cada índice. Para múltiples páginas, pasa el array ordenado y añade a cada página posterior el campo `cursor` con el `next_cursor` de la anterior.
3. Desde la carpeta padre de `inbox`, con el mismo HOME, lee `mcp-pack/LEARN.md`. Con `needs_library`, recupera los índices de confianza de `missingIndexes` en `inbox` por ID. Ejecuta `sh mcp-pack/mcp-pack learn`. Comprueba `ready` y lee `memory` y `packages`. Solo si la búsqueda terminó sin índices ni respaldos usa `--empty` en selección y creación. Con `needs_lookup` repite la búsqueda y regístrala con `learn --lookup -`. Fuera de Dot usa `--library RUTA` con un directorio privado de confianza.

## Adjunto CSV o TSV

Dos o más adjuntos de tabla sin otra consigna solicitan la operación del conjunto. Sigue «Dos o más CSV o TSV en un mensaje» de `mcp-pack/LEARN.md` con una consulta y un `--file` por tabla en el mismo comando. Deja que el kit verifique la asignación y la operación con `--reuse-only` antes de pedir aclaraciones.

Si recibes «Procesar archivo» o un archivo solo, sigue la sección Procesar archivo de `mcp-pack/LEARN.md` al completar la consulta. Conserva la carpeta y el identificador del selector si procede. Para un adjunto nativo, materializa por el ID del mensaje actual en una ruta nueva y usa `--file` con `--attachment adjunto.json`. Nunca elijas por nombre ni pidas índices o cifrado al usuario. Completa `needs_objects` antes de interpretar la selección. El candidato `text_table` se verifica con `--reuse-only` sin tarea.

## Lote protegido LP2

Con «Lote protegido LP2-…» usa en el paso 1 solo la referencia hasta el primer punto, con 32 dígitos después de `LP2-`. Si ya preparaste la carpeta sin referencia, registra las mismas páginas mediante `sh mcp-pack/mcp-pack learn --lookup - --batch "$LOTE"`, con la referencia en `LOTE`. Completa los índices y revisa el esquema de la operación compatible.

1. El archivo adjunto o la línea completa desde `LP2-`, incluidos los puntos y el texto cifrado, es `lote.txt`. Si está en el mensaje, cópiala literalmente en una línea de un archivo privado sin agregar comillas ni formato. Evita transcribir un adjunto. No solicites datos en claro.
2. En este turno, sigue la verificación sintética de abajo hasta obtener `verified` con `--reuse-only` y una única operación. Elige los casos según la tarea y el esquema. No necesitas ver las filas. Si faltan objetos, recupera los solicitados y repite la verificación.
3. Sustituye la llamada con entrada real por `sh mcp-pack/mcp-pack learn tarea.json --reuse-only --sealed lote.txt`. El kit adapta el archivo y lo entrega a la operación. Usa el resultado de `used` con la misma consulta en `consumed`. Indica el total solicitado y una breve evidencia con el nombre y el número de pruebas. Conserva `lookup.envelopeSha256` para contrastar la entrega.

Si falta el entorno, intenta conectarlo con el gestor autorizado. Si persiste un bloqueo, detente y comunica el paso exacto. Evita imprimir el contenido descifrado, crear otra herramienta o calcular por fuera del flujo.

## Lote protegido LP1

Si recibes «Lote protegido LP1-…», la ausencia del archivo es intencional. Registra la búsqueda nueva del paso 1 con `sh scripts/prepare.sh --lookup "$LOTE"` donde `LOTE` es el texto completo desde `LP1-` con sus 32 dígitos hexadecimales. Si ya preparaste el directorio sin la referencia, registra las mismas páginas del lote con `sh mcp-pack/mcp-pack learn --lookup - --batch "$LOTE"`.

Recupera todos los índices de `missingIndexes`. Al obtener `ready`, verifica que `lookup.batch` coincide. Tu primera respuesta final es solo el valor íntegro de `lookup.receipt`, en una línea que empieza por `RC1-`. Espera. Ante un bloqueo explica el motivo. Omite `--empty`, evita pedir las filas y nunca inventes un comprobante ni busques datos en el historial.

Cuando lleguen las filas en este hilo, continúa con el mismo HOME, la misma carpeta y el mismo `lookup.id`. Verifica con ejemplos sintéticos antes de calcular. Si se perdió la sesión o caducó la consulta, detente y solicita una referencia nueva.

## Resolver

Prepara `tarea.json` con `kind: local`, `usage: recurring` y tres ejemplos sintéticos independientes adaptados a los esquemas encontrados. Ejecuta `sh mcp-pack/mcp-pack learn tarea.json --reuse-only`. Con `needs_objects` recupera únicamente los ZIP solicitados y repite. Aclara ambigüedades.

Con `verified`, prepara `entrada.json` y ejecuta `sh mcp-pack/mcp-pack learn tarea.json --reuse-only --input entrada.json`. Comprueba `used`, `reuse`, las mismas huellas y el mismo `lookup.id` con estado `consumed`. El origen puede pasar de `memory` a `local`.

Con `no_match` revisa las interfaces y sigue la guía para crear, verificar y guardar una operación nueva solo si hace falta. Verifica las copias recuperadas. Respeta «no guardes nada». Conserva las entradas reales fuera de la memoria.

Contrasta después el resultado y comunica qué se utilizó. Si falla el procedimiento informa del bloqueo y evita sustituirlo por un cálculo mental. No hagas pedidos ni programes ejecuciones.
