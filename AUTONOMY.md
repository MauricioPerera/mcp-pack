# Dot · Resolver un problema con mcp-pack

Para resolver una tarea, reutilizar o crear una herramienta y confirmar su guardado privado en un solo flujo, sigue [LEARN.md](LEARN.md).

Tu objetivo es resolver la tarea del usuario. Decide si compensa crear una herramienta. Tú interpretas el enunciado, eliges ejemplos y escribes la lógica cuando haga falta. El kit aplica las reglas de decisión, verifica el comportamiento por MCP y empaqueta la implementación. No necesita un modelo adicional ni embeddings.

## Memoria entre sesiones

Si el usuario pide recuperar herramientas desde otra nube, sigue [MEMORY.md](MEMORY.md) antes de crear un proyecto. Recupera primero los índices privados. Si todavía no existen, migra los respaldos de paquetes completos que conservaste anteriormente. Para una prueba exclusiva de recuperación usa `--reuse-only`. Mantén el mismo directorio de biblioteca para `inventory`, `memory` y `auto`. La guía de memoria usa el directorio por defecto. Si usas `--store ./biblioteca`, aplícalo a todos los comandos.

## Prepara el entorno

Trabaja en Linux AMD64 o ARM64 con glibc 2.28 o posterior. Usa un directorio de trabajo fuera del clon, con espacio temporal y permiso de ejecución. Estos comandos suponen que el clon se llama `mcp-pack`. Mantén la misma biblioteca entre tareas.

```sh
git -C mcp-pack rev-parse HEAD
uname -sm
(cd mcp-pack/portable && sha256sum --strict -c SHA256SUMS)
sh mcp-pack/mcp-pack inventory --store ./biblioteca
```

Después del clon trabaja sin red. Aísla la red si el entorno lo permite e indica si pudiste hacerlo. No instales, compiles, publiques ni registres nada. Usa solo código de confianza. `inventory` lee metadatos sin ejecutar las herramientas. `auto` puede ejecutarlas. Si el usuario aporta otro paquete local de confianza con contrato, puedes añadir `--candidate RUTA` a ambos comandos. Solo se consideran paquetes con contrato `mcp-pack/v1`. No descargues candidatos ni busques en carpetas ajenas.

## 1. Decide a partir del problema

Identifica los datos, reglas, frecuencia y resultado solicitado. Separa las decisiones que requieren criterio de los cálculos deterministas. Cuando el usuario repite la misma transformación de datos con reglas claras, usa `local` y `recurring` desde la primera ejecución, incluso para un cálculo sencillo. Una fecha o la cantidad de filas por sí solas no indican recurrencia. Si una regla esencial es ambigua, aclárala antes de congelar las pruebas.

Escribe `tarea.json` con estos campos. No incluyas el nombre de una herramienta ni una decisión predeterminada.

| Campo | Cómo elegirlo |
| --- | --- |
| `goal` | Describe la operación sin datos privados. El texto formará parte del contrato si se crea un MCP. |
| `kind` | `local` para una transformación pura con la biblioteca estándar de Python 3.12, `native` para una función existente que cubre la operación completa, `judgment` si exige juicio, `external` si requiere acceso externo o efectos fuera del alcance. Poder calcular el resultado mentalmente no convierte la tarea en `native`. |
| `usage` | `once` para un encargo puntual, `recurring` para varios lotes o ejecuciones futuras, `shared` para una operación que debe poder usar otra persona o proceso. |
| `checks` | Para crear o comparar herramientas, define casos sintéticos con `id`, `input` y `expected` o `expected_error`. Omite este campo para una respuesta directa sin candidatos. |

Se necesitan al menos dos entradas positivas diferentes con sus objetos de salida exactos. Calcula los resultados independientemente, varía las salidas y cubre límites, errores y posibles interpretaciones incorrectas. Puedes incluir hasta 128 casos. Usa `expected_error` con `{"code":"invalid_input"}` para errores de esquema o `{"code":"tool_error","message":"mensaje exacto"}` para errores de dominio. Consulta el [formato de los esquemas](AUTHORING.md).

Si el inventario contiene herramientas plausibles, adapta los nombres de campos de tus ejemplos a su interfaz sin alterar el significado del problema. No copies sus respuestas esperadas. Mantén el lote real aparte en `entrada.json`, como objeto de argumentos. Nunca uses sus datos para escribir el contrato, los ejemplos o el código.

```sh
sh mcp-pack/mcp-pack auto tarea.json --store ./biblioteca
```

Lee `decision` y `status` del JSON antes de actuar.

- `direct` pide que resuelvas el problema directamente. No crees un paquete. Una tarea local puntual sin candidato compatible sigue esta vía.
- `defer` con `needs_checks` pide más ejemplos o eliminar duplicados. Con `ambiguous`, añade un caso que distinga las herramientas y repite. Si no puedes diferenciarlas, explica la duda. Con `external_access_required`, explica el recurso que falta. No simules resultados externos.
- `reuse` significa que un único candidato superó sus propias pruebas y tus ejemplos nuevos. Ejecuta el paso 3 con el mismo archivo de tarea. No reescribas la herramienta.
- `create` con `needs_tool` indica que el trabajo es recurrente o compartido y que ningún candidato superó las pruebas. Continúa con el paso 2.

## 2. Si hace falta crear

Diseña una herramienta general para esa operación. Escribe `herramienta.json` con un solo objeto con los campos `name`, `description`, `inputSchema` y `outputSchema`. Ambos esquemas raíz son de tipo `object`. Declara los campos obligatorios, límites y tipos. Usa `additionalProperties: false` si sobran campos. No incluyas código ni respuestas en este archivo.

```sh
sh mcp-pack/mcp-pack auto tarea.json --store ./biblioteca --tool herramienta.json
```

El kit crea el contrato a partir de tus ejemplos y ejecuta una plantilla sin lógica. Comprueba `status: implement`, `baseline.failed` mayor que cero y la ruta `source`. Conserva el valor literal de `contractSha256` fuera del proyecto. En una reanudación, usa la huella original.

Edita únicamente `implementation.py` dentro de `source`. Implementa `call(tool, args)` con la biblioteca estándar de Python 3.12 y devuelve un diccionario JSON. Para errores de dominio lanza `ValueError` con el mensaje acordado. No leas las pruebas desde el código, no codifiques sus respuestas y no hagas llamadas externas. Usa los argumentos recibidos.

## 3. Verifica y usa

Para una herramienta nueva, sustituye `HUELLA_ORIGINAL` por los 64 caracteres de la huella guardada.

```sh
sh mcp-pack/mcp-pack auto tarea.json --store ./biblioteca --contract-sha256 HUELLA_ORIGINAL --input entrada.json
```

Para reutilizar un paquete verificado basta este comando.

```sh
sh mcp-pack/mcp-pack auto tarea.json --store ./biblioteca --input entrada.json
```

- Con `repair`, revisa los fallos y stderr. Corrige solo la implementación y repite con la misma huella. Si la especificación es contradictoria, detente y explica la discrepancia. No cambies expectativas para aprobar.
- Con `verified`, faltó indicar `--input`. Con `used`, lee `result.structuredContent` y comprueba el resultado por separado. El lote real se envía en una sesión MCP nueva y no se guarda en la biblioteca. Si recibes `failed`, explica el fallo antes de cambiar nada.
- Para otro lote, conserva la biblioteca y vuelve al paso 1. Puedes verificar el paquete por separado con `sh mcp test` y `sh mcp accept` desde la ruta `package`. El proyecto fuente también sirve para reconstruirlo con `mcp-pack build`.

Entrega primero la solución al problema. Resume tu decisión, los casos que la respaldan, la salida real y la arquitectura ejecutada. Si creaste un MCP, conserva las rutas `source` y `package`, el contrato y su huella. Si el usuario solicita los archivos y el paquete supera el límite del canal, entrega la fuente con el contrato y la revisión del kit para reconstruirlo.

## Guardar un paquete para la próxima nube

Cuando `auto` termina de crear un MCP, devuelve `memory.objects` y `memory.index` con las rutas de los archivos compactos. Si el usuario quiere conservarlo, guarda primero los objetos y después el índice en la Biblioteca privada con sus nombres intactos. Las transferencias de Biblioteca son independientes del proceso que ejecuta el MCP sin red. Consulta [MEMORY.md](MEMORY.md) si recibes `needs_objects`.

## Alcance de la comprobación

`auto` comprueba integridad, esquemas, ejemplos y cierre de los procesos. Dos implementaciones pueden coincidir en los ejemplos y diferir en otros datos. Elige ejemplos discriminantes y contrasta siempre el resultado. La huella detecta cambios respecto a la referencia conservada. No certifica la procedencia del código. El entorno temporal no impide acceso a red o disco.

Los paquetes se conservan en `--store` mientras exista esa carpeta. Sin ese parámetro, se usa `~/.local/share/mcp-pack`. En una nube efímera, los archivos que guarde Dot en la Biblioteca privada son el puente a la próxima sesión. El kit solo accede a archivos locales.
