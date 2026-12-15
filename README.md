# mcp-pack

Convierte un servidor MCP por stdio en un directorio Linux listo para clonar y ejecutar. El cliente incluido habla JSON-RPC por tuberías con el **servidor original**. No replica sus funciones. Sin FUSE ni instalación en destino.

**[Probar el paquete ya generado con Dot](https://github.com/MauricioPerera/mcp-time-portable)** · [Fuente de mcp-time](https://github.com/TheoBrigitte/mcp-time/tree/275571e41cb5da687c623df96023f292d18ca563)

## Usar el ejemplo en Linux

~~~sh
git clone --depth 1 https://github.com/MauricioPerera/mcp-time-portable.git
cd mcp-time-portable
sh mcp test
sh mcp list
sh mcp describe convert_timezone
sh tools/convert_timezone '{"time":"2026-01-15T12:00:00Z","input_timezone":"UTC","output_timezone":"Asia/Tokyo","format":"2006-01-02 15:04:05 -07:00"}'
~~~

El resultado esperado contiene `2026-01-15 21:00:00 +09:00`. El equipo de destino solo necesita Linux x86-64 o ARM64, permiso de ejecución, sh, dirname y uname una vez descargado el repositorio.

## Generar un paquete

En el equipo de construcción hacen falta Python 3.10+, Git y Go 1.22+ o la versión que requiera el proyecto. El ejemplo requiere Go 1.24.2 o posterior. En Windows usa `python pack.py` desde PowerShell con WSL Ubuntu disponible para probar los binarios. La distribución se elige con MCP_PACK_WSL. En Linux usa `./mcp-pack`. El constructor descarga los módulos Go si no están en caché.

Desde la raíz del convertidor, con un directorio de salida que no exista:

~~~sh
./mcp-pack build https://github.com/TheoBrigitte/mcp-time \
  --ref 275571e41cb5da687c623df96023f292d18ca563 -o dist/time
./mcp-pack verify dist/time
python3 test_time.py dist/time
~~~

El último comando prueba este servidor específico. Para otros servidores, verifica con `verify` y añade pruebas de sus operaciones.

| Entrada | Ejemplo |
| --- | --- |
| Módulo Go local | `./mcp-pack build ../my-server --package ./cmd/server -o dist/my-server` |
| ELF estático local | `./mcp-pack build ../server --arch amd64 --license ../LICENSE -o dist/server` |
| Argumentos de arranque | `--arg=--transport --arg=stdio` |

La detección automática busca main.go en la raíz o una única entrada cmd/*/main.go. Para un monorepo selecciona el módulo local con go.mod. Por defecto genera amd64 y arm64 para Go. El constructor necesita ejecutar una de las arquitecturas elegidas para consultar el catálogo. El modo ELF acepta un único ejecutable de la arquitectura local y comprueba la cabecera y la ausencia de intérprete dinámico.

### Qué hace el convertidor

1. Descarga una revisión de GitHub o lee una ruta local. Compila para Linux con CGO desactivado o copia el ELF.
2. Añade el cliente y registra procedencia, argumentos, versiones de módulos y avisos de licencia disponibles.
3. Arranca el servidor y ejecuta initialize, notifications/initialized y tools/list con paginación. No llama automáticamente a las herramientas del servidor.
4. Genera catalog.json, accesos en tools/, AGENTS.md, README.md y SHA256SUMS. Verify comprueba archivos y compara nombres con el catálogo en vivo.

Para publicar el resultado conserva los permisos ejecutables. Desde la raíz del paquete ya preparado con Git:

~~~sh
git add .
git update-index --chmod=+x mcp bin/* tools/*
~~~

## Comandos del paquete

| Comando | Función |
| --- | --- |
| `sh mcp test` | Negocia MCP y cuenta las herramientas disponibles |
| `sh mcp list` / `sh mcp catalog` | Nombres o catálogo JSON completo en vivo |
| `sh mcp search TIME` | Busca texto en nombres y descripciones |
| `sh mcp describe NAME` | Devuelve la definición y el esquema |
| `sh mcp call NAME '{}'` | Devuelve el resultado MCP original y sale con error si isError es verdadero |
| `sh tools/NAME -` | Lee el objeto de argumentos JSON de stdin |
| `sh mcp serve` | Ejecuta directamente el servidor para clientes MCP persistentes |

Cada orden CLI abre una sesión nueva de hasta 60 segundos. Los servidores con estado en memoria requieren un cliente persistente. Los accesos directos reflejan el catálogo inicial. Las llamadas de la CLI utilizan el servidor en vivo.

## Alcance de la versión 0.1

Solo servidores stdio con herramientas, compilables en Go sin CGO o ya disponibles como ELF autónomo. No empaqueta Node, Python, servicios HTTP ni archivos de datos externos. Tampoco proporciona servicios, credenciales o permisos que necesite el servidor. El servidor de tiempo probado lleva sus zonas horarias integradas.

La construcción, verificación y ejecución inician código de terceros con los permisos del proceso. Usa fuentes de confianza en entornos aislados. Revisa el catálogo, las licencias y el contenido antes de redistribuir. Los argumentos se guardan en texto plano en manifest.json. No incluyas secretos. Los hashes comprueban la integridad respecto del manifiesto local, no la identidad del editor.
