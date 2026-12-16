# Ejecutar el lote

## Consultar el inventario

Si falta buscar `mcp-pack-memory-` en la Biblioteca privada, completa primero ese paso. Respeta los permisos de acceso y el almacenamiento privado autorizado.

1. En Linux AMD64 o ARM64 con glibc ejecuta `sh scripts/prepare.sh --lookup` desde la skill, con el JSON de `structuredContent` de la búsqueda por stdin. Si el lector entrega el script como texto, cópialo íntegro en una carpeta privada. En el repositorio usa [el original de procesar-datos](../../procesar-datos/scripts/prepare.sh). Si la nube está desconectada usa el gestor autorizado.
2. Conserva los campos reales `api_tool_source`, `external_connectors_accessed`, `warnings`, `next_cursor` y `results` con `surface` y `name` de cada índice. Para múltiples páginas, pasa el array ordenado y añade a cada página posterior el campo `cursor` con el `next_cursor` de la anterior.
3. Desde la carpeta padre de `inbox`, con el mismo HOME, lee `mcp-pack/LEARN.md`. Con `needs_library`, recupera los índices de confianza de `missingIndexes` en `inbox` por ID. Ejecuta `sh mcp-pack/mcp-pack learn`. Comprueba `ready` y lee `memory` y `packages`. Solo si la búsqueda terminó sin índices ni respaldos usa `--empty` en selección y creación. Con `needs_lookup` repite la búsqueda y regístrala con `learn --lookup -`. Fuera de Dot usa `--library RUTA` con un directorio privado de confianza.

## Resolver

Prepara `tarea.json` con `kind: local`, `usage: recurring` y tres ejemplos sintéticos independientes adaptados a los esquemas encontrados. Ejecuta `sh mcp-pack/mcp-pack learn tarea.json --reuse-only`. Con `needs_objects` recupera únicamente los ZIP solicitados y repite. Aclara ambigüedades.

Con `verified`, prepara `entrada.json` y ejecuta `sh mcp-pack/mcp-pack learn tarea.json --reuse-only --input entrada.json`. Comprueba `used`, `reuse`, las mismas huellas y el mismo `lookup.id` con estado `consumed`. El origen puede pasar de `memory` a `local`.

Con `no_match` revisa las interfaces y sigue la guía para crear, verificar y guardar una operación nueva solo si hace falta. Verifica las copias recuperadas. Respeta «no guardes nada». Conserva las entradas reales fuera de la memoria.

Contrasta después el resultado y comunica qué se utilizó. Si falla el procedimiento informa del bloqueo y evita sustituirlo por un cálculo mental. No hagas pedidos ni programes ejecuciones.
