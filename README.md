# mcp-pack

Convierte un servidor MCP por stdio en un directorio Linux listo para clonar y ejecutar. El cliente incluido habla JSON-RPC por tuberías con el **servidor original**. No replica sus funciones. Sin FUSE ni instalación en destino.

**[Probar el paquete ya generado con Dot](https://github.com/MauricioPerera/mcp-time-portable)** · [Fuente de mcp-time](https://github.com/TheoBrigitte/mcp-time/tree/275571e41cb5da687c623df96023f292d18ca563)

## Paquetes listos para Dot

| Servidor | Intérprete incluido | Prueba |
| --- | --- | --- |
| [MCP Time de Python](https://github.com/MauricioPerera/mcp-time-python-portable) | CPython 3.12.13 | Convierte horas entre zonas IANA |
| [Sequential Thinking de Node.js](https://github.com/MauricioPerera/mcp-sequential-thinking-portable) | Node.js 22.24.0 | Registra pasos numerados en una sesión |
| [MCP Time de Go](https://github.com/MauricioPerera/mcp-time-portable) | Ejecutable estático | Convierte fechas y calcula intervalos |

Después de clonar cualquiera de los paquetes, entra en su directorio y ejecuta `sh mcp test` y `sh mcp list`. Para las dos primeras opciones necesitas Linux con glibc, permiso de ejecución y un directorio temporal que permita ejecutar programas. Reserva 300 MiB libres por proceso. Si /tmp está montado con noexec, selecciona un directorio privado ejecutable mediante TMPDIR. El cliente descomprime solo la arquitectura local en un directorio temporal nuevo y lo elimina al terminar normalmente. No ejecuta pip ni npm. Una terminación forzada puede dejar archivos temporales.

Ejemplo para el paquete Python:

~~~sh
sh tools/convert_time '{"source_timezone":"UTC","time":"12:00","target_timezone":"Asia/Tokyo"}'
~~~

Ejemplo para el paquete Node.js:

~~~sh
sh tools/sequentialthinking '{"thought":"Registro A","thoughtNumber":1,"totalThoughts":1,"nextThoughtNeeded":false}'
~~~

Sequential Thinking registra la entrada proporcionada. No ejecuta un modelo de IA. Para conservar el historial entre llamadas, abre una sesión con `sh mcp serve` y envía varias solicitudes por el mismo flujo stdio.

## Usar el ejemplo Go en Linux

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

### Adaptadores Python y Node.js

Solo en el equipo de construcción, instala uv para Python o npm para Node.js además de los requisitos comunes. Los intérpretes Linux provienen de [python-build-standalone](https://github.com/astral-sh/python-build-standalone) y los paquetes npm node-linux-x64 y node-linux-arm64. El constructor verifica sus hashes fijados en adapters.py. Usa `--cache` para elegir el directorio de descargas.

Los ejemplos publicados usan las versiones indicadas de los [servidores de referencia MCP](https://github.com/modelcontextprotocol/servers). Incluye el aviso de licencia del servidor si su distribución lo omite. Estos dos paquetes usaban el mismo aviso MIT en sus revisiones originales.

~~~sh
curl -fsSL https://raw.githubusercontent.com/modelcontextprotocol/servers/2d18c2308dfb2c751bc31498edfbefe103849b7c/LICENSE -o server-license.txt
./mcp-pack build pypi:mcp-server-time==2025.9.25 --require mcp==1.30.0 --license server-license.txt -o dist/python
./mcp-pack build npm:@modelcontextprotocol/server-sequential-thinking@2025.12.18 --license server-license.txt -o dist/node
./mcp-pack verify dist/python
./mcp-pack verify dist/node
~~~

Usa `--arch amd64` si solo quieres Linux x86-64. Los paquetes publicados incluyen también ARM64. El protocolo y las herramientas se comprueban sobre la arquitectura del equipo que ejecuta la prueba.

- **Python** admite paquetes PyPI con versión exacta y ruedas compatibles con CPython 3.12, o proyectos pyproject.toml que produzcan una rueda universal. El punto de entrada se toma de console_scripts. Puedes indicar `--entry nombre` y repetir `--require` para acotar dependencias. Los proyectos fuente se construyen con uv build.
- **Node.js** admite paquetes npm con versión exacta y proyectos package.json con un campo bin. Los proyectos locales se empaquetan con npm pack. Deben contener el JavaScript compilado y publicado. El constructor omite scripts de instalación y no compila extensiones nativas. Usa `--entry nombre` para elegir un bin entre varios.
- Para directorios o repositorios GitHub, elige el proyecto con `--subdir` y el adaptador con `--adapter python` o `--adapter node` si la detección es ambigua. Un paquete de monorepo debe poder compilarse de forma independiente.
- Las versiones transitivas resueltas se registran por arquitectura en manifest.json. Pueden cambiar en una reconstrucción. El manifiesto no sustituye un archivo de bloqueo. Verifica licencias y requisitos nativos de cada dependencia antes de publicar.

### Prueba de integración

En Linux con Python **en el equipo de pruebas**, ejecuta desde este repositorio:

~~~sh
python3 test_portable.py dist/python dist/node
~~~

La prueba restringe el PATH de los servidores a sh, dirname y uname, consulta los esquemas, ejecuta los accesos directos y realiza dos llamadas por sesión. Para bloquear la red durante la prueba en sistemas que permitan namespaces de usuario, antepón `unshare -Urn` al comando. Dot solo necesita clonar el paquete que va a usar.

### Qué hace el convertidor

1. Descarga una revisión de GitHub o lee una ruta local. Compila Go sin CGO, copia el ELF o prepara el intérprete y las dependencias para Linux.
2. Añade el cliente y registra procedencia, argumentos, versiones de módulos y avisos de licencia disponibles.
3. Arranca el servidor y ejecuta initialize, notifications/initialized y tools/list con paginación. No llama automáticamente a las herramientas del servidor.
4. Genera catalog.json, accesos en tools/, AGENTS.md, README.md y SHA256SUMS. Verify comprueba archivos y compara nombres con el catálogo en vivo.

Para publicar el resultado conserva los permisos ejecutables. Desde la raíz del paquete ya preparado con Git:

~~~sh
git add .
git update-index --chmod=+x mcp bin/client-* tools/*
# También para Go y ELF
if test -f bin/server-amd64 || test -f bin/server-arm64; then git update-index --chmod=+x bin/server-*; fi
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

## Alcance de la versión 0.2

Servidores MCP stdio con herramientas. Se admiten Go sin CGO, ELF estáticos, Python y Node.js bajo las condiciones anteriores. El paquete no proporciona servicios externos, credenciales, permisos especiales ni componentes del sistema requeridos por terceros. Los ejemplos usan glibc y se probaron en Linux x86-64. Los servidores HTTP sin transporte stdio quedan fuera del alcance.

La construcción, verificación y ejecución inician código de terceros con los permisos del proceso. Usa fuentes de confianza en entornos aislados. Revisa el catálogo, las licencias y el contenido antes de redistribuir. Los argumentos se guardan en texto plano en manifest.json. No incluyas secretos. Los hashes comprueban la integridad respecto del manifiesto local, no la identidad del editor.
