# mcp-pack

[Explorar herramientas y copiar prompts para Dot](https://mcp-pack.automators.work/) · [Código de la página](site/)

[Documento de producto](docs/PRODUCTO.md) · [Pruebas con archivos en Dot](docs/PRODUCTO.md#qué-se-comprobó-en-dot) · [Especificación técnica](docs/ESPECIFICACION.md) · [Evidencia de ejecución](docs/ESPECIFICACION.md#evidencia-de-ejecución)

mcp-pack convierte servidores MCP por stdio en paquetes para Linux y permite que un agente cree, pruebe y reutilice herramientas privadas. El cliente incluido se comunica con el servidor por JSON-RPC. Para ejecutar un paquete compatible no hace falta instalar dependencias, usar FUSE ni registrar el servidor.

- **Resolver una tarea con Dot.** [Descarga el plugin y prueba el ejemplo de reservas](https://mcp-pack.automators.work/#dot). Después puedes pedir la tarea con tus propias palabras.
- **Usar un servidor existente.** Elige un paquete del [catálogo](https://mcp-pack.automators.work/#catalogo) y copia su prompt. Esta opción funciona sin el plugin.
- **Distribuir un servidor propio.** [Publica con GitHub](https://mcp-pack.automators.work/#publicar) y sigue las pruebas de ambas arquitecturas en el repositorio de destino.

**[Probar el paquete ya generado con Dot](https://github.com/MauricioPerera/mcp-time-portable)** · [Fuente de mcp-time](https://github.com/TheoBrigitte/mcp-time/tree/275571e41cb5da687c623df96023f292d18ca563)

## Perfiles portables de Python

La variante explícita v2-r19 se selecciona con `python prepare_bootstrap.py --profile v2 --bootstrap v2-r19`. Para su distribución añade `--bootstrap v2-r19` junto a `--profile v2`. Usa `mcp-pack-v2-r19`, sin fallback fuera de Linux AMD64/ARM64; las selecciones predeterminadas anteriores se conservan.

El perfil predeterminado permanece en `no-berkeley-db-v1`. Para crear paquetes Python con protección fail-closed ante marcadores NDBM usa el bootstrapper inmutable v2 preparado en el kit: ejecuta `python prepare_runtime_v2.py` para generar sus runtimes versionados y luego `python prepare_bootstrap.py --profile v2`. En el checkout completo ejecuta sh mcp-pack-v2; la distribución exclusiva v2 usa ese launcher como mcp-pack. Genera el artefacto con python3 automation/profile_distribution.py --profile v2 --commit <sha-completo> --output <archivo.tar.gz>. Ese launcher fija internamente `MCP_PACK_RUNTIME_PROFILE=no-berkeley-db-v2`; no selecciona el perfil a partir de una preferencia del proyecto. V2 parchea solo el dispatcher genérico `dbm`; el acceso explícito a `dbm.dumb` queda fuera del control. Revisa `THIRD_PARTY_NOTICES.md` para el alcance y límites.

## Empezar con la skill incluida

> Compara estos dos CSV y dime qué cambió.

**En el proyecto**, abre el clon de confianza en Codex o en un agente que lea `.agents/skills`. La skill [procesar-datos](.agents/skills/procesar-datos/SKILL.md) ya viene habilitada para selección automática. Usa el kit local y trabaja fuera del repositorio. [Cómo se descubren las skills](https://learn.chatgpt.com/docs/build-skills).

**Con Dot en la nube**, [descarga MCP Pack para Dot](https://github.com/MauricioPerera/mcp-pack/raw/refs/heads/main/integrations/mcp-pack.zip). En ChatGPT web abre **Plugins → Añadir archivo ZIP**, elige el archivo y activa el plugin si se solicita. Hazlo una vez por cuenta donde la importación esté disponible. Si ya tienes MCP Pack, evita instalar otra copia. [Importación de plugins](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt) · [Plugins compatibles con Dot](https://learn.chatgpt.com/docs/dots).

**Procesar archivo en Dot**. Si ya tienes una operación guardada, adjunta uno o varios CSV o TSV en un mensaje sin texto. Para dos versiones usa nombres como `datos_v1.csv` y `datos_v2.csv`. El [ensayo con el orden invertido](docs/ESPECIFICACION.md#comparación-en-dot-con-el-orden-invertido) comprobó qué ocurre al subir primero v2. Dot puede iniciar el flujo si no hay otra tarea pendiente. El kit verifica el conjunto antes de entregar las filas al servidor. Si faltan reglas o hay varias opciones, aclara el objetivo o el orden.

**Recordar una elección.** Si dos operaciones sirven para el mismo CSV, puedes contestar «Quiero el total de unidades aceptadas. Recuérdalo para los próximos archivos con estas columnas». Dot puede [guardar la rutina](docs/RUTINAS.md) en tu Biblioteca privada y recuperarla en otro hilo aunque cambien el nombre del archivo, las filas o el orden de las columnas. Mantén los mismos nombres de columna y el mismo separador. Una elección para esta vez deja la preferencia intacta.

**Para consultar antes de entregar los datos**, inicia «Procesar archivo» en el hilo de Dot y espera la confirmación de que las operaciones están listas. Después adjunta las tablas en el mismo hilo. Los clientes con vistas de hilo ofrecen **Elegir archivos**. En otros, usa el clip. La ficha del plugin también incluye un botón de inicio que prepara el mensaje en un nuevo chat de ChatGPT. Ese chat necesita una consola Linux y acceso a la Biblioteca para completar el proceso.

El chat recibe un adjunto nativo desde el envío. El kit exige la consulta antes de abrir la tabla y una única operación verificada antes de procesar las filas. La selección automática depende del cliente. También puedes elegir **MCP Pack · Procesar archivo** con `@` o pedir «Procesar archivo» en el mismo hilo si el CSV ya está adjunto. [Funcionamiento y límites](LEARN.md#procesar-archivo).

**En otros clientes** que acepten skills individuales, [descarga solo procesar-datos](https://github.com/MauricioPerera/mcp-pack/raw/refs/heads/main/integrations/procesar-datos.zip). Elige una de las opciones según tu cliente.

Después pide la tarea con tus palabras. La selección depende del agente. La ejecución requiere Linux AMD64 o ARM64 con glibc. Fuera del proyecto la skill obtiene el kit verificado en cada entorno nuevo. Cada usuario empieza con su propia memoria privada. Los ZIP solo incluyen instrucciones, el arranque y los recursos de la integración.

Para rutinas como «Cada semana calculo los minutos de retraso de estas entregas», [calculos-recurrentes](.agents/skills/calculos-recurrentes/SKILL.md) y `procesar-datos` indican a Dot que consulte primero los índices de la Biblioteca privada. La búsqueda usa un prefijo fijo, sin datos del encargo. El agente prueba las candidatas con ejemplos sintéticos y `--reuse-only` antes de procesar el lote real. Si falta una herramienta compatible, puede crearla y verificar su guardado. Puedes pedir un cálculo puntual o indicar «no guardes nada». La frecuencia no programa ejecuciones.

**Para reservar las filas hasta comprobar la consulta**, abre el [emisor de lotes protegidos](docs/LOTE-PROTEGIDO.md) en tu equipo. Elige «Cifrar para Dot» para enviar la tarea y el lote cifrado en un solo mensaje. El kit debe verificar una operación antes de descifrar las filas. Si prefieres revisar personalmente la búsqueda antes de entregar el archivo, usa la opción en dos pasos. Requiere una memoria existente. Los mensajes y adjuntos que Dot ya puede leer quedan fuera de este control.

Para comprobar la reutilización, busca `decision: reuse` y `status: used` en la ejecución. La selección puede indicar `origin: memory` y la llamada posterior `origin: local` porque el paquete ya está en caché. Deben coincidir las huellas de contrato, implementación y paquete. [Flujo y estados de aprendizaje](LEARN.md).

En Dot, `sh scripts/prepare.sh --lookup` recibe por stdin la respuesta de la búsqueda. El [control de ejecución](LEARN.md#1-recupera-el-inventario) de `learn` exige una consulta por lote, contrasta las huellas de todos los índices y consume la consulta justo antes de abrir la entrada real. Con `--library` consulta directamente el directorio autorizado. Las instrucciones de la skill guían a Dot. El plugin carece de control sobre un cálculo hecho directamente en el chat.

## Resolver tareas con memoria privada

[Guía del flujo y alternativa sin plugin](LEARN.md)

`sh mcp-pack learn` coordina la recuperación selectiva, la decisión y el guardado. Si hay varias herramientas plausibles, compara su comportamiento. Si necesita una operación repetible nueva, Dot escribe la lógica y el kit congela las pruebas, verifica y empaqueta. Los datos reales se proporcionan por separado.

Dot usa sus funciones de Biblioteca para transferir archivos privados con los nombres indicados. El kit comprueba primero cada ZIP recuperado y después el índice acumulativo. Ante una interrupción, `learn` sin argumentos reanuda el guardado sin repetir la tarea. Si ya dispones de un directorio privado persistente, `--library RUTA` permite leer y escribir directamente en él. El kit opera sin red, sin un servicio adicional y sin embeddings.

## Recuperar herramientas desde otra nube

[Guía para Dot con una Biblioteca privada](MEMORY.md)

El kit separa un índice de esquemas y un ZIP compacto por paquete. Dot guarda estos archivos en su Biblioteca privada y los recupera en la sesión siguiente. El clon aporta los intérpretes y clientes compartidos. No se necesita un servicio adicional, tokens ni registro MCP.

En un entorno limpio, después de que Dot recupere el índice, el kit puede decidir qué archivo necesita a partir de ejemplos sintéticos. La tarea no señala ninguna herramienta.

```sh
sh mcp-pack memory import mcp-pack-memory-*.json
sh mcp-pack inventory
sh mcp-pack auto tarea.json --reuse-only
# Recupera de la Biblioteca solo los ZIP solicitados en objects.
sh mcp-pack memory import mcp-pack-object-*.zip
sh mcp-pack auto tarea.json --reuse-only --input entrada.json
```

Para respaldos anteriores, `sh mcp-pack memory migrate archivo.tar.gz` conserva el paquete original. El kit comprueba la integridad, repite la aceptación y prueba los ejemplos nuevos antes de enviar datos reales. `--reuse-only` impide crear una herramienta de reemplazo.

## Darle un problema a Dot

[Guía de decisión y ejecución para Dot](AUTONOMY.md)

Con `mcp-pack auto`, Dot interpreta un problema y decide si puede resolverlo directamente. Para tareas repetibles, el kit compara ejemplos sintéticos con los paquetes locales de confianza. Si encuentra una sola herramienta compatible, verifica sus pruebas y la reutiliza. Cuando hace falta crear una herramienta, fija el contrato, prueba la plantilla inicial y deja a Dot escribir la lógica. Al reintentar, comprueba la huella original, prueba el código, construye el paquete y lo usa por MCP en una sesión nueva.

```sh
sh mcp-pack inventory --store ../biblioteca
sh mcp-pack auto ../tarea.json --store ../biblioteca
```

El problema se describe en `tarea.json` sin elegir de antemano una herramienta. Dot prepara ese archivo siguiendo la guía. Los datos reales se entregan por separado con `--input`. La biblioteca puede conservarse entre lotes sin registrar un servidor ni instalar dependencias.

## Perfil de runtime Python sin Berkeley DB

El launcher Linux exige el bootstrapper fijo `portable/mcp-pack-bootstrap-v1-{arch}` y no hace fallback a BDB; la preparación reproducible está en `prepare_bootstrap.py` (Go 1.26.4). El kit completo conserva runtimes históricos para paquetes y memorias anteriores. Una distribución exclusiva del perfil debe excluir los dos archivos BDB `runtime-amd64.tar.gz` y `runtime-arm64.tar.gz`. El generador offline `python3 automation/profile_distribution.py --commit <sha-completo> --output <archivo.tar.gz>` utiliza solo archivos versionados del commit, verifica los hashes portátiles y emite ese kit sin ambos runtime históricos. Tal kit puede crear y ejecutar paquetes nuevos; las pruebas de compatibilidad histórica y la restauración de respaldos previos requieren el kit original correspondiente.

Los paquetes Python nuevos cuyo kit declara `no-berkeley-db-v1` usan los archivos versionados `runtime-no-bdb-v1-{arch}.tar.gz`, y el bundle los copia al nombre habitual del runtime. Solo se excluye el ELF opcional `_dbm.cpython-312-{x86_64,aarch64}-linux-gnu.so`. NDBM no está disponible: no se migran datos y un MCP que requiera `_dbm`/NDBM debe fallar la verificación, sin fallback al runtime antiguo. Esto no detecta ni promete detectar todos los imports futuros. Los runtimes históricos y paquetes existentes no cambian.

## Crear un MCP desde cero

Dot puede definir una herramienta nueva en `capabilities.json`, fijar sus pruebas antes de programarla y escribir solo `implementation.py`. El kit incluye CPython y el cliente para Linux AMD64 y ARM64. Tras clonar el repositorio, todo el recorrido de creación con la biblioteca estándar funciona sin Internet, instalaciones, compilación ni registro MCP.

**[Instrucciones para Dot](DOT.md)** · [Formato del contrato y ejemplo completo](AUTHORING.md)

```sh
sh mcp-pack init mi-mcp --language python
# Sustituye el ejemplo en capabilities.json y conserva la huella fuera del proyecto.
sh mcp-pack validate mi-mcp --digest > contrato.sha256
HASH=$(cat contrato.sha256)
# Implementa call(tool, args) y conserva las pruebas originales.
sh mcp-pack test mi-mcp --contract-sha256 "$HASH"
sh mcp-pack build mi-mcp -o mi-paquete --contract-sha256 "$HASH"
sh mcp-pack verify mi-paquete --contract-sha256 "$HASH"
(cd mi-paquete && sh mcp accept)
```

El contrato es opcional para servidores existentes. La conversión de proyectos con dependencias externas conserva los requisitos de construcción que se detallan más abajo.

## Publicar con una URL

En Windows abre **Publicar.cmd** y pega la URL. También puedes ejecutar desde la raíz de mcp-pack:

~~~sh
python publish.py https://github.com/TheoBrigitte/mcp-time
~~~

En Linux o macOS usa `./mcp-pack publish URL`. El lanzador solo necesita Python 3.10+ y GitHub CLI autenticado con permisos para crear repositorios públicos y escribir workflows. No descarga ni ejecuta el servidor en tu equipo. Compila y publica en GitHub Actions. El ejemplo de arriba generó [mcp-time-dot](https://github.com/MauricioPerera/mcp-time-dot) en [esta ejecución](https://github.com/MauricioPerera/mcp-time-dot/actions/runs/49616698195).

1. Introduce la URL de un repositorio público de confianza que tengas permiso para redistribuir. Para un monorepo usa `https://github.com/OWNER/REPO/tree/REF/DIRECTORIO` con una referencia sin barras, como un SHA.
2. El lanzador fija los commits del servidor y del convertidor, crea un repositorio público con el sufijo `-dot` e incorpora el flujo de construcción. Si el nombre está ocupado, genera uno nuevo. No reemplaza paquetes existentes.
3. Actions construye un paquete para Linux AMD64 y ARM64. Dos ejecutores nativos validan el mismo artefacto en paralelo. Solo si ambos terminan correctamente se habilita el trabajo de publicación con permiso de escritura.
4. Espera a que **Convert and publish MCP** termine en verde en la URL de Actions impresa. Dale a Dot la URL pública del destino y la tarea. Si la conversión falla, el repositorio conserva el workflow y los registros de diagnóstico. No se publica el paquete fallido.

### Actualizaciones en el mismo repositorio

Cada destino nuevo consulta el origen a las 00:17, 06:17, 12:17 y 18:17 UTC. La primera construcción usa la revisión solicitada. Si la URL indica una rama, el flujo sigue esa rama. Para una URL sin referencia, una etiqueta o un SHA, las siguientes comprobaciones siguen la rama predeterminada del origen. El convertidor queda fijado por commit.

En un monorepo se compara el árbol del subdirectorio y una lista de [archivos compartidos](automation/upstream.py) de sus directorios superiores. Las dependencias externas a esas rutas y los cambios exclusivos de los registros de paquetes no disparan una actualización. Sin cambios relevantes las consultas programadas y manuales solo ejecutan `check`. Un cambio del workflow de destino también reconstruye y valida, pero solo publica si hay cambios de origen o es la primera publicación.

Si hay cambios, el flujo fija un SHA, reconstruye y prueba el mismo artefacto en Linux AMD64 y ARM64. Antes de publicar comprueba el origen, la revisión anterior y los hashes de los archivos gestionados. Elimina las herramientas obsoletas, conserva los archivos ajenos al paquete fuera de `bin/`, `tools/` y `licenses/` y sube un único commit sin forzar el push. Si falla, la versión publicada sigue disponible y la siguiente comprobación vuelve a intentarlo. Las actualizaciones usan el token del propio destino y mantienen la URL que usa Dot.

Para comprobar ahora, abre **Actions → Convert and publish MCP → Run workflow** en el destino o ejecuta `gh workflow run bundle.yml -R OWNER/REPO`. El lanzador inicial `publish.py URL` siempre solicita un destino nuevo.

Para migrar un paquete anterior con validación nativa, ejecuta `python publish.py --enable-updates OWNER/REPO`. Este comando sustituye el workflow generado del destino por la plantilla actual y activa una comprobación si cambió la plantilla o el commit del convertidor. Guarda antes cualquier personalización de ese workflow. Las migraciones de paquetes antiguos siguen la rama predeterminada.

GitHub puede retrasar ejecuciones y [desactiva la programación tras 60 días sin actividad en repositorios públicos](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). Puedes reactivarla desde Actions.

### Validación nativa antes de publicar

Cada nueva conversión usa el [flujo de pruebas nativas](.github/workflows/native.yml) fijado al mismo commit de mcp-pack que el constructor. El repositorio público de destino se crea primero para alojar el workflow. Hasta que ambas pruebas pasan, el paquete no se sube a su rama principal.

| Ejecutor de GitHub | Arquitectura exigida | Comprobaciones |
| --- | --- | --- |
| `ubuntu-24.04` | AMD64, x86_64 | Cliente y servidor o intérprete Linux, CLI, sesión stdio y catálogo |
| `ubuntu-24.04-arm` | ARM64, aarch64 | Las mismas comprobaciones sobre hardware ARM64 |

El constructor sube una sola copia. Ambas máquinas y el trabajo de publicación descargan el mismo ID de artefacto y verifican su integridad, procedencia y SHA-256. Cada prueba restaura los permisos de ejecución, comprueba la cabecera ELF para su CPU y ejecuta el cliente incluido con un PATH reducido a sh, uname y dirname. Luego inicia `mcp serve`, negocia MCP, recorre todas las páginas de `tools/list`, compara nombres y esquemas de entrada y salida y exige un cierre limpio tras cerrar stdin. Se toleran diferencias en el texto descriptivo y el orden de los campos requeridos.

#### Pruebas de Dot sin red

La compilación, la descarga del artefacto y la preparación de la imagen de prueba requieren Internet. Después, cada ejecutor arranca un contenedor sin privilegios con `--network=none`, los archivos de entrada en modo de solo lectura y un directorio temporal vacío. [El script de prueba](automation/offline.sh) crea un commit local del candidato y lo clona con profundidad 1 dentro del contenedor. Ese commit temporal sirve para probar el contenido antes de publicarlo. El SHA de origen y el ID del artefacto identifican la versión validada. Dot no necesita Docker.

El verificador exige que solo exista la interfaz local, ejecuta `test`, `list` y `describe` para todas las herramientas y compara el catálogo con la sesión MCP. Al terminar vuelve a verificar los hashes y exige un árbol Git limpio. Los registros incluyen tiempos, arquitectura, runtime declarado, servidor, protocolo y resultados.

* **Time** consulta la hora de Ciudad de México, convierte 12:00 UTC a Tokio, 18:30 de Madrid a Ciudad de México y 23:45 de Nueva York a Londres. Valida las fechas y desfases con la base de zonas horarias y comprueba hace 2 h 30 min. La revisión histórica de la prueba de recuperación carece de `get_time_ago` y omite solo esa llamada.
* **Sequential Thinking** registra A–E por stdio en un proceso, exige los contadores 1–5, cierra el proceso y exige 1 al registrar F en otro proceso.

#### Pruebas generadas para cada servidor

En cada arquitectura, [el generador](automation/generated.py) usa el catálogo vivo de `tools/list` en una sesión independiente. Se ejecuta para todas las conversiones sin modelos, embeddings ni plantillas por servidor. Las pruebas de Time y Sequential Thinking se conservan como comprobaciones adicionales de resultados concretos.

1. Selecciona herramientas de solo lectura o declaradas a la vez no destructivas y sin interacción externa. Excluye operaciones marcadas como destructivas o abiertas al exterior, efectos sin especificar y algunos campos sensibles. Estas anotaciones las declara el servidor. La prueba se ejecuta sin acceso a la red, sin credenciales del publicador y en una copia desechable.
2. Genera una entrada mínima y, para consultas, otra con campos opcionales. Usa constantes, valores predeterminados, ejemplos, enumeraciones, límites, tipos y formatos habituales. Resuelve referencias locales que atraviesan objetos y listas. En una tupla aplica el esquema de cada posición y el de los elementos adicionales según el dialecto de JSON Schema. Descarta argumentos inválidos y deduplica por valor JSON. Los ejemplos `true` y `1` generan llamadas distintas, incluso dentro de listas u objetos. El límite es de 32 llamadas positivas por sesión.
3. Aplaza consultas que requieren un identificador (`id`, `*_id` o `*Id`). Intenta reutilizar las claves del registro devuelto en `structuredContent` cuando la consulta las admite. Ejecuta `tools/call` por stdio. Un error, una respuesta mal formada o un `structuredContent` que incumple el `outputSchema` declarado bloquean la publicación. Además comprueba que el servidor rechace una herramienta inexistente.
4. Revisa `GENERATED`, `SKIP` y `Generated functional coverage` en el registro de cada ejecutor. Si ninguna herramienta admite un ejemplo seguro, se ejecutan las comprobaciones de protocolo y la prueba negativa. En ese caso, la cobertura funcional positiva es cero.

El filtro comprueba también las claves de los argumentos finales, incluso dentro de listas. Por ejemplo, si `required` exige `token` sin declararlo en `properties`, el generador descarta esa llamada. Lo mismo ocurre con `password`, `secret`, `authorization` y las variantes `apiKey`, `api_key` y `api-key`. Las comparaciones ignoran las mayúsculas y exigen el nombre completo. Un campo `token_count` sigue disponible.

Los indicadores de efectos de `annotations` deben ser booleanos cuando aparecen. Por ejemplo, `destructiveHint` con el número `1` descarta la llamada aunque el servidor anuncie una lectura. Los perfiles de referencia admiten servidores antiguos sin anotaciones. Si una herramienta declara efectos destructivos o interacción con el exterior, la sesión la rechaza antes de enviar `tools/call`.

El [verificador de respuestas](automation/mcp_results.py) compara el identificador JSON-RPC con el de la petición pendiente. Por ejemplo, ni `true` ni `"1"` corresponden a la petición `1`. Si la respuesta incluye `structuredContent`, debe ser un objeto incluso cuando la herramienta omite `outputSchema`. Cada bloque de `content` debe incluir los campos de su tipo (`text`, `image`, `audio`, `resource` o `resource_link`). Los enlaces recibidos por stdio deben incluir `uri` y `name`.

Un mensaje con `method` debe usar un nombre de texto y carecer de `result` y `error`. El verificador rechaza una trama mixta antes de contestar a `ping`. En cada [sesión de publicación](automation/verify_native.py) valida los esquemas de la página antes de seguir su cursor. Los perfiles de referencia comprueban todos los bloques antes de interpretar el texto JSON del primero. Toda sonda verificada exige que `structuredContent` cumpla el esquema de salida declarado. La sonda conserva la precisión de los decimales del catálogo y las respuestas. Puede reenviar `0.125`. Si al convertir el valor para la llamada se pierde precisión o se excede el tamaño permitido, se detiene antes del envío. Las consultas genéricas siguen usando los tipos de `json.loads`.

Para la herramienta inexistente se acepta un error JSON-RPC con código `-32601` o `-32602` y un `message` de texto. Si el servidor responde con un resultado MCP, debe incluir `isError: true` y superar las mismas comprobaciones de contenido que las demás llamadas.

Un esquema puede aceptar argumentos sin sentido para el dominio. Una llamada que los rechace requiere revisar el registro. Pasar la prueba confirma el contrato probado y no garantiza la exactitud de un cálculo, el comportamiento con credenciales reales ni las integraciones externas.

Para cadenas temporales sin ejemplos ni formato explícito, el generador usa una fecha con hora UTC o una duración como `1h`. Si se declara `format: duration`, usa `PT1H`. Los valores declarados por el esquema y los filtros de efectos conservan su prioridad. Desde Draft 7, `format: time` requiere la zona horaria, por ejemplo `12:00:00Z`. El verificador comprueba la cadena completa en la entrada y la salida y rechaza incluso un salto de línea final.

El [validador numérico](automation/generated_numbers.py) conserva la precisión del catálogo y de las respuestas. Acepta recuentos enteros escritos como `2.0` o `1e4096`, también dentro de las alternativas del metaesquema. Un valor de `1` incumple un mínimo de `1.0000000000000001` y es múltiplo de `1e-4097`. El generador omite los ejemplos que exceden su presupuesto de cálculo, superan los 4096 caracteres de argumentos JSON o perderían precisión al enviarlos.

El [lector de esquemas](automation/tool_schemas.py) conserva los enteros muy largos como decimales exactos cuando superan el límite local de conversión. Durante la validación, un error en una rama de `anyOf` permite probar la siguiente sin convertir el número a texto mediante `int`. El verificador deja intacto el límite de Python. Si el identificador no cabe en la llamada, se conservan los ejemplos válidos de la consulta.

El [verificador de recursos](automation/generated_resources.py) comprueba por separado cada esquema integrado en el documento. Una tupla de Draft 7 puede convivir con un esquema de 2020-12. El dialecto del destino determina si se aplican restricciones junto a `$ref`. Al generar ejemplos, las tuplas heredan el dialecto de su recurso y los punteros locales se resuelven desde la raíz de ese recurso. El verificador conserva como datos los objetos de `const`, `enum`, `default` y `examples`.

En Draft 4, `exclusiveMinimum: true` y `exclusiveMaximum: true` excluyen el límite correspondiente antes de elegir un múltiplo válido. Por ejemplo, un entero con mínimo exclusivo de 5 admite la muestra 6. En los dialectos posteriores, el propio límite exclusivo es un número.

El generador reutiliza los identificadores de texto y los enteros que caben en la llamada. Si una escritura devuelve `9007199254740993.0` o `1e2`, la consulta recibe respectivamente `9007199254740993` o `100`. Los booleanos y los números con parte fraccionaria quedan fuera de esa sustitución.

Las [consultas](automation/record_lookups.py) que requieren `id` o un campo terminado en `_id` o `Id` se posponen hasta después de las escrituras, incluso si la obligación viene de `allOf`, de una referencia local o de todas las ramas de `anyOf` o `oneOf`. Una consulta que exige esa clave queda fuera de la prueba de ausencia inicial. El generador prefiere el campo del mismo nombre. Si la consulta requiere un solo identificador, también puede usar el `id` devuelto por la escritura. Por ejemplo, si `put` devuelve `{"id":37}`, se llama a `get` con `{"recordId":37}` cuando el esquema lo admite.

El [análisis de requisitos](automation/record_requirements.py) cruza las alternativas de fragmentos hermanos y aplica las dependencias antes de extraer las claves comunes. Al evaluar [condiciones de presencia](automation/record_presence.py), descarta combinaciones que contradicen `not` o satisfacen varias ramas de `oneOf`. La exploración de referencias comparte el presupuesto de la muestra y conserva la profundidad de los campos inferidos. El límite para generarlos es de siete niveles. Si se agota el presupuesto, una selección parcial de ramas no basta para declarar obligatoria una clave. Por ejemplo, si `else` exige `recordId` y la condición exige `flag`, una dependencia de `flag` que requiere `recordId` aplaza la consulta en ambas ramas.

El generador reúne los argumentos que acompañan al identificador en cada alternativa de `anyOf` y `oneOf`. Si el valor recibido activa una condición que añade `flag`, otra condición puede exigir `page` al detectar ese campo. El orden de esas dos condiciones en `allOf` no cambia la consulta. Una condición de presencia puede activarse en cuanto se sabe que la clave es obligatoria, aunque todavía falte construir su valor. El generador vuelve a evaluar las condiciones y valida el mensaje completo antes del envío.

El [generador de campos](automation/generated_fields.py) reúne las declaraciones de `allOf` también en objetos anidados. Respeta las reglas de `additionalProperties` de cada fragmento y valida el resultado completo. Si un fragmento exige un entero y otro permite cadenas o enteros con mínimo 42, puede elegir 42 en ambos órdenes. Si el mínimo es 5 y otro fragmento exige un múltiplo de 3, puede elegir 6. Cuando el primer tipo o ejemplo es incompatible, prueba otras [alternativas del campo](automation/generated_choices.py) dentro del mismo presupuesto y valida el valor contra la declaración original, incluida la exclusividad de `oneOf`.

El [generador numérico](automation/generated_bounds.py) prueba valores interiores en los intervalos abiertos. Si el punto medio se redondea a un extremo excluido, comprueba los números representables vecinos. Si un entero coincide con las dos ramas de `oneOf`, puede probar una fracción. Por ejemplo, entre `0` y `1`, con una rama `number` y otra `integer`, puede elegir `0.5`. Valida el decimal que llega al servidor y respeta `multipleOf`.

Si el primer ejemplo falla, el generador prueba los siguientes aunque el campo tenga un solo tipo. También considera los valores de `enum` aunque exista un valor predeterminado. El ejemplo mínimo conserva su presupuesto cuando una variante opcional es costosa. Los argumentos de cada llamada admiten hasta 40 campos, incluidos los identificadores recibidos.

Si el esquema exige una clave como `rec-101`, el generador prueba el valor recibido aunque la cadena de ejemplo `sample` incumpla el patrón. Los filtros de efectos y los límites de envío se aplican a la llamada. Un error al construir o validar una muestra opcional deja disponibles las demás muestras válidas. Una URI activa mal formada detiene la comprobación del catálogo antes de pedir la página siguiente.

Si la escritura devuelve una fila anidada con los datos enviados, el [selector de identificadores](automation/record_ids.py) toma las claves de esa fila. Por ejemplo, ante `{"id":47,"record":{"data":"sample","recordId":101}}`, una consulta por `recordId` usa `101`. También se admite un recibo con una sola clave de registro. Si la fila reproduce los datos sin devolver una clave, el identificador de la envoltura queda fuera de la consulta. Si hay varias filas candidatas, el generador conserva los ejemplos de la consulta.

Cuando la escritura devuelve un acuse sin los datos enviados, las claves declaradas en la rama activa de `outputSchema` tienen prioridad sobre los identificadores incidentales. Por ejemplo, si el esquema declara `id` y llega `{"id":101,"audit":{"recordId":999}}`, la consulta usa `101`. Un recibo tipado con identificador y versión puede aparecer bajo el mismo nombre que la entrada. Si devuelve una copia parcial o modificada de los datos enviados, la sonda exige que la identidad esté acreditada en la propia fila. Por ejemplo, tras enviar `{"data":{"items":[{"id":47}]}}`, un acuse `{"data":{"id":47,"version":2}}` puede ser una proyección del valor original. La consulta no reutiliza ese `47` como identificador externo.

La fila puede añadir metadatos a los objetos enviados. Si se guarda `{"data":{"text":"sample"}}` y la respuesta es `{"id":47,"data":{"recordId":101,"data":{"text":"sample","version":2}}}`, la consulta también usa `101`. Se comprueban los campos originales y el orden de los elementos de cada lista.

Antes de invocar herramientas, el perfil de publicación [resuelve las referencias de salida](automation/generated_references.py) sin acceder a la red. Comprueba los punteros, los identificadores y las anclas en el ámbito de cada recurso. Dos identificadores que resuelven a la misma dirección o dos anclas con el mismo nombre dentro de un recurso detienen la página. La comprobación incluye `$recursiveRef` en 2019-09 y `$dynamicRef` en 2020-12. Un ancla recursiva solo participa si su dialecto la activa. Un puntero de salida a `true` o `false` se rechaza en Draft 4 y se interpreta como esquema booleano desde Draft 6.

El [verificador de URI](automation/generated_uris.py) rechaza caracteres sin escapar, secuencias porcentuales mal formadas y puertos con caracteres no numéricos. Una referencia como `//:80/x` también necesita un servidor válido al heredar HTTP o HTTPS. Admite `%20`, rutas relativas y direcciones IPv6 entre corchetes. Antes de pedir otra página, comprueba también las referencias activas de entrada que apuntan a extensiones, aunque un esquema intermedio no sirva para generar ejemplos. El ámbito y el dialecto definitivos determinan qué destinos se comprueban. La autoridad relativa se valida con la base de ese recurso. Así, `///ok` puede identificar `file:///ok` en un recurso local aunque el esquema exterior emplee HTTPS. El resto de la extensión conserva sus datos literales.

El registro y la consulta de recursos conservan los segmentos vacíos de las rutas. Así, `a//b` y `a/b` pueden identificar esquemas distintos, mientras que `./a/b` y `a/b` identifican el mismo recurso bajo la misma base. Para las [anclas de dialectos anteriores](automation/generated_identifiers.py) se resuelve el identificador y se decodifica el fragmento una vez. Así, `#dato` y `#%64ato` dentro del mismo recurso designan el mismo destino. Al reintentar un puntero se conserva el dialecto del antecesor válido más cercano. Las URI HTTP y HTTPS requieren un servidor. Las direcciones IPv6 e IPvFuture se comprueban sin consultar la red.

Para `unevaluatedProperties` y `unevaluatedItems`, el [cálculo de propiedades e índices evaluados](automation/generated_evaluated.py) sigue el destino estático de `$ref`. Solo `$dynamicRef` y `$recursiveRef` pueden cambiar de destino según las anclas del recorrido y el dialecto.

El índice de recursos puede descubrir la base de un padre a través de la referencia absoluta de un hijo. Tras excluir un destino opcional inválido, el verificador vuelve a resolver las referencias activas con sus bases definitivas. Si `///ok` pasa de una base `file` a una base HTTPS, se rechaza la URI resultante `https:///ok` antes de pasar a la siguiente página. Si la entrada mínima sigue siendo válida, puede usarse. En Draft 2019-09, una referencia recursiva sigue las anclas consecutivas del recorrido actual, incluso al volver a un recurso ya visitado.

En `unevaluatedItems` la validación de cada elemento termina al encontrar su primer error, incluso dentro de una alternativa que recopila todos los errores. En `unevaluatedProperties` se recopilan todos los errores de la propiedad.

La [comprobación de ciclos](automation/generated_applicators.py) detecta rutas que vuelven a evaluar el mismo dato, como `{"allOf":[{"$ref":"#"}]}`. Una propiedad hija sí puede apuntar al esquema raíz. Una alternativa posterior a una coincidencia puede ser necesaria para comprobar `unevaluatedProperties` o `unevaluatedItems`. Cuando la elección depende de los datos, la validación de la respuesta real sigue siendo necesaria. Las sondas de persistencia aplican las mismas comprobaciones.

El [análisis de condiciones](automation/generated_guards.py) distingue las ramas que pueden validar, fallar o repetir la comprobación sobre el mismo dato. Por ejemplo, si una rama exige una clave y la siguiente exige su ausencia, el primer error puede impedir alcanzar una referencia posterior. Una alternativa que necesita recopilar todos los errores puede llegar a esa referencia. Para acotar el trabajo se conservan hasta 32 combinaciones por resultado. Si se supera ese límite, la comprobación previa pierde precisión y la respuesta real sigue sujeta al esquema.

Las reglas de `dependencies`, `dependentSchemas` y `dependentRequired` se aplican al mismo objeto cuando existe la clave que las activa y el dialecto las admite. La condición `{"properties":{"x":false}}` solo se cumple en un objeto si falta `x`. Si la presencia de la clave activa una referencia al esquema raíz y su ausencia conduce a la misma referencia, el verificador detecta el ciclo antes de invocar herramientas.

El verificador [compara las condiciones](automation/generated_conditions.py) en el ámbito de cada recurso. Si una rama recurre cuando `x` es texto y otra recurre cuando la misma condición falla, detiene el catálogo. Si una condición garantiza que falta `x`, omite el descenso a esa propiedad solo en esa ruta. Cuando se recopilan todos los errores, un fallo anterior todavía puede dejar accesible una referencia posterior. Cuando el tamaño máximo ya se alcanza con campos obligatorios o con el prefijo evaluado de una lista, se omiten los descensos que no caben. La comprobación de `contains` requiere que la ruta al array sea alcanzable.

Un objeto cerrado admite solo claves que empiezan por `x` con valores de texto. Si otra regla exige números para los nombres adicionales, el resultado depende de lo que permita expresamente para `x`. Si admite texto en `x`, queda una plaza. Si prohíbe `x` o exige allí un número, solo cabe el objeto vacío. El [análisis de cobertura](automation/generated_coverage.py) separa los nombres explícitos del resto del patrón. También distingue ambos casos para calcular los tipos alcanzables de `unevaluatedProperties` en objetos abiertos.

El verificador [compara los predicados](automation/generated_predicates.py) por su significado en la posición de esquema. `type` admite una cadena o una lista equivalente. Reordenar o repetir términos de `allOf` o añadir el esquema neutro `true` conserva la condición. Por ejemplo, añadir `allOf: [true]` junto a una negación o a una referencia activa conserva su significado. La validación sigue el orden original. Las posiciones de una tupla mantienen su orden. En Draft 4 se tienen en cuenta los indicadores booleanos `exclusiveMinimum` y `exclusiveMaximum`. Las anotaciones `title` y `description` no cambian una condición. Los nombres de propiedades y los datos de `const` o `enum` conservan sus claves, incluso cuando un puntero también los utiliza como esquema.

Al comparar condiciones, el orden de las alternativas de `anyOf` y `oneOf` es indiferente. En `oneOf` se cuenta cada repetición porque debe coincidir exactamente una alternativa. Una conjunción de restricciones independientes como `type` y `minLength` puede escribirse en un objeto o en fragmentos de `allOf`. La [comparación de conjunciones](automation/generated_conjunctions.py) reduce negaciones dobles al comparar condiciones de verdad. En los contextos que usan las anotaciones de evaluación, las conserva. Las reglas que dependen de palabras vecinas mantienen su ámbito. La validación recorre las ramas en el orden original.

El [análisis de anotaciones](automation/generated_annotations.py) tiene en cuenta los campos y las posiciones que ya cubren las ramas activas. Por ejemplo, si `contains` acepta todos los elementos, `unevaluatedItems` carece de posiciones que comprobar. Cuando `if` exige que un campo presente sea texto, la rama `then` puede descartar el descenso a las propiedades de un objeto en ese campo. Una condición que prohíbe todos los nombres de propiedad solo se cumple en un objeto vacío.

La [comprobación de cobertura](automation/generated_coverage.py) combina los nombres evaluados en las ramas de `allOf`. Si se exigen dos propiedades, ambas están cubiertas y el máximo es dos, `unevaluatedProperties` carece de claves adicionales que comprobar. Los patrones y las reglas de propiedades adicionales restringen solo los campos a los que se aplican. Si dos patrones universales exigen tipos incompatibles, solo el objeto vacío puede satisfacerlos. Al cruzar un patrón y su complemento, las propiedades declaradas por nombre pueden conservar excepciones. El análisis de ciclos también conserva el tipo exigido al entrar en una propiedad sin evaluar.

El verificador prepara `jsonschema==4.23.0` en su imagen de CI antes de aislar la red. Esta dependencia queda fuera de los paquetes de Dot. Con esa versión instalada, ejecuta estas pruebas desde la raíz del repositorio.

```sh
python -m unittest test_generated test_generated_schema test_generated_numbers test_generated_dialects test_generated_temporal test_publication_numbers test_numeric_limits test_numeric_dialects test_clock_formats test_wire_examples test_generated_lookups test_nested_lookups
python -m unittest test_schema_resources test_schema_counts test_schema_pointers test_output_references test_reference_targets test_dynamic_scope test_resource_identity test_output_cycles test_reference_guards test_reference_paths test_reference_evaluation test_reference_modes test_key_guards test_guard_reachability test_dependency_guards test_property_conditions test_condition_paths test_condition_context
python -m unittest test_persistence test_records test_probe_schemas test_record_link_numbers test_persistence_dialects test_label_variants test_effective_labels test_record_identity test_record_shapes test_record_evidence test_record_paths test_owner_paths test_record_boundaries test_record_ownership test_schema_boundaries test_record_consistency test_parent_boundaries test_record_claims test_record_aliases test_parent_identities test_directed_ids test_marker_descendants test_parent_layouts test_relation_bindings
python -m unittest test_compat test_retry_diagnostics test_notice_recovery
python -m unittest test_owner_identity test_annotation_paths test_reference_semantics test_generated_binding test_label_positions test_integration_boundaries test_nested_schema_inputs test_verifier_context
python -m unittest test_predicate_annotations test_literal_targets test_unevaluated_items test_enriched_lookups test_observed_edges
python -m unittest test_parent_payloads test_parent_composition test_parent_fragments test_echo_boundaries test_row_conjunctions
python -m unittest test_review_predicates test_review_reachability test_review_candidates
python -m unittest test_review_edges test_review_receipts test_review_lookups test_review_collections
python -m unittest test_schema_predicates test_envelope_fallback test_parent_alternatives test_edge_collections test_label_alternatives test_mcp_results test_response_ids
python -m unittest test_condition_equivalence test_example_literals test_link_containers test_link_continuity test_lookup_alternatives test_negative_results test_parent_conditions test_parent_inputs test_resource_uris
python -m unittest test_resource_segments test_predicate_choices test_nested_claims test_collection_keys test_conditional_lookups test_sensitive_arguments test_uri_authorities test_exclusive_samples test_label_discovery
python -m unittest test_reference_retries test_predicate_sets test_condition_coverage test_conjunctive_examples test_declared_receipts test_effective_arguments test_lookup_obligations
python -m unittest test_graph_continuity test_group_markers test_owner_evidence test_publication_frames
python -m unittest test_schema_views test_callback_numbers test_verified_calls
python -m unittest test_reference_dialects test_conjunction_guards test_relative_authorities test_uncovered_kinds
python -m unittest test_collection_order test_collection_owners test_unmarked_copies test_graph_locations
python -m unittest test_compound_receipts test_shared_writer test_remaining_labels
python -m unittest test_inherited_lookups test_companion_arguments test_scoped_samples test_field_samples test_versioned_receipts
python -m unittest test_singleton_conjunctions test_pattern_slots test_remaining_fields test_scope_authorities test_inactive_vocabulary
python -m unittest test_displaced_scalars test_scalar_multiplicity test_graph_envelopes test_current_lookup_rows
python -m unittest test_unmarked_collections test_parallel_collections test_nested_projections test_probe_forwarding
python -m unittest test_guarded_obligations test_branch_companions test_joint_field_values
python -m unittest test_repeated_observations test_graph_peers test_collection_claims test_collection_snapshots test_path_receipts
python -m unittest test_crossed_obligations test_persistence_bindings test_provisional_companions test_field_alternatives test_fractional_windows
python -m unittest test_neutral_siblings test_field_exceptions test_final_scopes test_extension_descendants
```

#### Persistencia entre reinicios

[El verificador de persistencia](automation/persistence.py) genera una prueba independiente del nombre del servidor. Usa la primera escritura que declare explícitamente `readOnlyHint: false`, `destructiveHint: false` y `openWorldHint: false` y admita los tres marcadores aleatorios. Si ninguna escritura sirve para los tres, descarta el plan antes de escribir. Busca hasta seis consultas de lectura elegibles y da prioridad a las que necesitan menos argumentos. Vuelve a comprobar las anotaciones y los esquemas en cada sesión.

Cada ejecutor, sin red y con datos desechables, arranca cuatro procesos sucesivos mediante `mcp serve`. Cada uno negocia MCP y enumera sus herramientas. Debe terminar con código cero antes del siguiente arranque. La sonda conserva las restricciones numéricas originales, valida los argumentos después de insertar marcadores e identificadores y comprueba la respuesta de cada llamada. Si un identificador no se puede reenviar con precisión, la prueba falla antes de consultar otro registro.

1. [El generador de registros](automation/records.py) crea tres registros con marcadores aleatorios distintos. Comprueba la ausencia de cada marcador antes de escribirlo, crea los vínculos compatibles y guarda huellas SHA-256 del contenido recuperado.
2. Reinicia el servidor con los mismos datos, vuelve a leer los tres registros y comprueba los vínculos y las huellas.
3. Con almacenamiento vacío, exige que ninguno de los tres marcadores o recursos aparezca.
4. Vuelve al almacenamiento original y repite las lecturas sin escribir. La pérdida o alteración de datos y vínculos bloquea la publicación.

La prueba selecciona una modalidad según los esquemas y las anotaciones del catálogo, sin modelos ni configuración por servidor.

| Modalidad | Comprobación |
| --- | --- |
| `directed` | Crea A → B y B → C. Si la escritura solo confirma el éxito, obtiene `sourceId` y `targetId` de las filas que contienen los marcadores en la primera lectura. Antes de enlazar exige tres identificadores distintos. Después comprueba su estabilidad y la dirección de ambos enlaces. |
| `parent` | Enlaza cada fila con su antecesora mediante la clave externa correspondiente y exige tres identificadores distintos. La clave de lectura puede ser diferente. |
| `shared-labels` | A y B comparten una etiqueta, B y C otra. Comprueba la pertenencia exacta de cada registro. Este caso acredita agrupación, sin afirmar que existan enlaces directos. |
| `unavailable` | Comprueba los registros e informa de cero vínculos verificables. |

La sonda compara las anotaciones con sus tipos JSON originales. Un cambio de `false` a `0` bloquea la llamada. Cuando la escritura proporciona una identidad, incluso dentro de un registro anidado, el identificador y el marcador deben pertenecer a la misma fila en cada lectura. Si `list` los reparte entre dos filas, una consulta posterior mediante `get` no puede subsanar la contradicción. El vínculo con el padre debe estar en el campo previsto y conservar el tipo de su identificador.

La [verificación de las filas](automation/record_rows.py) distingue el identificador externo de los que forman parte del dato enviado. Por ejemplo, una consulta por `record_id` puede leer un registro cuyo campo `data` contiene su propio `id`. El marcador debe conservarse dentro del valor compuesto. Una colección puede llamarse igual que un campo de cada fila. Si una envoltura declara la misma clave que la fila devuelta, sus valores deben coincidir en toda la ruta hasta la fila. Las claves de una rama de auditoría independiente quedan fuera de esa comparación.

La sonda [distingue los identificadores externos](automation/record_layout.py) de los que forman parte del valor enviado, incluso cuando el esquema usa referencias, composiciones o metadatos opcionales. Si una envoltura tiene el mismo nombre que un campo enviado, se comprueba que pueda alojar el valor completo. Para `parent_record_id` se prefiere `record_id` a `id`, aunque `id` aparezca primero en el catálogo.

La sonda reúne las propiedades de una misma fila declaradas en fragmentos de `allOf`. Cada [alternativa](automation/record_variants.py) de `anyOf` y `oneOf` hereda las reglas comunes y conserva su ámbito. Si el primer fragmento solo declara un campo opcional, el generador intenta reunir los argumentos obligatorios dentro del presupuesto de la muestra y valida la escritura completa. La sonda busca `parent_id` también en referencias y conjunciones de la entrada. Los argumentos y el acuse determinan qué condiciones y dependencias se aplican. En cada paso de la ruta del acuse se contrastan las declaraciones por nombre, por patrón y por propiedades adicionales. Para listas se comprueba el esquema activo de la posición. La primera respuesta permite confirmar si un objeto es una copia del dato o una fila que lo envuelve. Un campo de versión opcional ausente no invalida un recibo que identifica el registro.

Cada exploración admite hasta 512 bifurcaciones adicionales. Si el catálogo supera el límite, la sonda aplaza la selección del padre hasta recibir el primer acuse. Si la respuesta todavía deja demasiadas alternativas, la comprobación se detiene sin acreditar un vínculo.

Una [confirmación de escritura](automation/record_identity.py) puede usar el mismo nombre que el campo de entrada. Si el valor enviado en `data` tiene un `id` de texto y el acuse en `data` exige un `id` entero, la sonda identifica el entero como clave del registro. Si el catálogo también admite una copia exacta de la entrada, la primera respuesta permite distinguir las dos posibilidades. Un recibo con una clave externa distinta permite enlazar los registros. Una copia del valor original conserva su identificador interno. Un `id` declarado en la raíz mantiene su función aunque los metadatos de auditoría tengan un `recordId`.

La sonda comprueba los identificadores `id`, `record_id` y `recordId` devueltos por la escritura incluso si el catálogo carece de `get`. Si la fila devuelve varias de estas claves, cada una debe conservar su valor. Si `put` devuelve `id` igual a `1` y la primera lectura de esa fila añade `recordId` igual a `101`, la consulta por `recordId` usa `101`. Al reabrir se conserva esa identidad. Las descripciones y el orden de `required` pueden variar entre sesiones. Los cambios de restricciones o efectos invalidan la comprobación.

Si la escritura solo confirma el éxito, la consulta usa la clave observada en la fila, incluso cuando aparece en una lectura posterior. Si la fila solo aporta un `id` inequívoco, puede servir de clave para `recordId`. Los identificadores de una auditoría ajena a la fila no cuentan. Cada `get` se contrasta con esa primera observación y con el listado que acaba de devolver el servidor. Puede omitir metadatos exclusivos de la colección, pero debe conservar los campos enviados que mostró la primera lectura y respetar todos los valores compartidos.

Cuando `get` necesita un único identificador y otros parámetros obligatorios, la sonda genera los acompañantes para el ID de cada fila. Por ejemplo, puede enviar `{"recordId":101,"page":4}`. Si solo puede construir un ejemplo con otra clave, la comprobación falla antes de llamar a `get`. El control con almacenamiento vacío omite estas consultas.

La primera lectura fija la identidad de la colección, incluso cuando el grupo es la raíz de la respuesta. Antes de escribir o enlazar y en cada lectura posterior, la sonda verifica todas las filas conocidas de la misma vista. Dos lecturas son equivalentes si consultan el mismo recurso o llaman a la misma herramienta con los mismos argumentos. Las filas y los grupos pueden cambiar de orden, incluso en colecciones separadas. Las listas internas de una fila y los datos auxiliares conservan su orden. Una copia en el historial o en otro grupo no acredita la persistencia. En consultas paralelas, un indicador de selección puede depender del ID solicitado. La sonda compara las demás filas, la selección, los totales y el resto de los metadatos de cada respuesta con los de la misma consulta al reabrir.

Si se envía el marcador en varios campos, la lectura debe conservarlos todos en una única fila. Una segunda fila que repita uno de esos valores impide acreditar la persistencia, incluso si se oculta en metadatos añadidos o en un campo que se envió sin marcador. La comprobación también se aplica a filas sin identificador y a escrituras que solo confirman la operación. Se admiten metadatos adicionales y colecciones con el mismo nombre que un campo, incluso si ese campo se envió vacío. Un grupo con identificador puede contener bajo ese nombre una lista de filas completas. En una colección de textos se cuenta cada coincidencia exacta del marcador. Una fila escalar duplicada o un marcador en los metadatos de una fila que perdió su valor impiden acreditar la persistencia. En las lecturas de texto y de recursos, el marcador debe ser un valor completo. Una clave JSON o una coincidencia parcial no acreditan la persistencia.

La [agrupación](automation/record_labels.py) requiere un array homogéneo de cadenas. En `anyOf` y `oneOf`, una misma variante debe admitir las etiquetas de los tres registros y cada escritura debe cumplir el esquema completo. La sonda sigue las referencias y las condiciones activas de cada dialecto. En cada rama, `additionalProperties` afecta a la etiqueta solo si su nombre queda fuera de `properties` y de los patrones de `patternProperties`. La sonda aplica `unevaluatedProperties` a los campos restantes en el ámbito de la regla. Si una restricción posicional afecta a uno de los grupos o una referencia impide comprobarlo, prueba el siguiente campo disponible.

La sonda busca `tags`, `labels` y `categories` también cuando solo están declarados mediante un patrón o una referencia dinámica activa. Si una alternativa de `tags` solo admite una etiqueta y la otra exige dos, la sonda prueba `categories` cuando está disponible. La regla se aplica incluso si ambas alternativas comparten la misma declaración de tipo. Desde 2019-09, `unevaluatedItems` puede declarar una lista de cadenas si cubre todas las posiciones. Las tuplas y las listas con posiciones sin esa garantía quedan fuera de la agrupación.

La agrupación debe conservar el marcador de cada registro. Si `tags` ya lo contiene, la sonda busca otro campo compatible. Cuando no encuentra ninguno, verifica los registros sin atribuirles vínculos.

Antes de cada `connect`, la sonda realiza una lectura para comprobar que el [vínculo dirigido](automation/record_links.py) es nuevo. Los pares de extremos enviados dentro de una plantilla del nodo no acreditan un enlace. Tras escribir, la sonda exige las dos relaciones y compara también los atributos situados fuera del objeto que contiene los extremos. Un peso de `0.1` coincide con `1e-1`. Si el servidor devuelve `0.10000000000000001`, la sonda detecta el cambio, incluso dentro de un array.

La escritura y la lectura siguen la misma ruta de los extremos, incluidos los índices de las listas. Un par de campos homónimos en la auditoría no sustituye ese par. Ambos vínculos deben persistir en la colección inicial aunque el servidor devuelva después otra copia.

Los dos enlaces deben permanecer juntos en su colección original. Tras crear la cadena, la sonda comprueba ambos enlaces en cada lectura de la misma herramienta con los mismos argumentos o del mismo recurso. Otras consultas filtradas pueden mostrar solo una parte del grafo. La sonda distingue grupos hermanos aunque tengan los mismos nombres de campo y cambien de orden. Si un grupo aparece al crear el segundo enlace, su copia del primero no demuestra que ambos se hayan guardado juntos. Ese grupo puede desaparecer si la cadena original permanece intacta. Un extremo escalar puede repetir el marcador de su nodo. Un objeto o una lista dentro de `sourceId` o `targetId` que contenga otra copia del marcador invalida la comprobación.

Cuando hay varias copias del primer enlace, la sonda elige la colección más cercana a los nodos. A partir de entonces comprueba ambas conexiones en la colección original aunque aparezca una copia más cercana. Dos grafos con el mismo identificador pueden distinguirse por su nombre incluso cuando están dentro de otro objeto. Si la respuesta solo muestra una copia sin información sobre su origen, la sonda puede verificar su estabilidad, pero no determinar si procede de un diario o de un grafo.

Si dos grupos comparten `id`, las claves adicionales como `graphId` y `collectionId` permiten distinguirlos. Si también coinciden esas claves, los marcadores de los nodos permiten distinguir los grafos hermanos. Si un grafo solo contiene referencias, la sonda las compara con los identificadores acreditados de los nodos. La copia de los enlaces en el otro grupo no sustituye la colección original. La sonda también rechaza que una segunda fila identificada contenga el marcador en un campo renombrado dentro de sus metadatos, aunque la copia persista entre sesiones.

Los registros de Actions muestran `Records write`, `Records restart`, `Records control` y `Records recovery`. Las huellas se comparan completas y se muestran abreviadas. El número `1e4096` y su expansión entera producen la misma huella. Un cambio de valor o de tipo JSON, como pasar de `1` a `true`, sí altera la huella.

Si la consulta solo devuelve metadatos, el verificador puede recuperar el texto por MCP. Solo sigue enlaces `resource_link` devueltos por la escritura y añadidos a `resources/list` en esa sesión. Exige encontrar el marcador en `resources/read` al escribir, al reiniciar y al recuperar el almacenamiento original. En el control negativo exige que el URI no aparezca en el catálogo vacío.

La prueba usa un directorio privado como directorio de trabajo y HOME. Para Node.js y Python también busca en el código empaquetado una única variable de entorno de almacenamiento reconocible, por ejemplo una terminada en `_FILE_PATH` con prefijo de datos. La apunta dentro del directorio privado. El paquete de Dot conserva su comportamiento habitual. Para mantener datos reales entre ejecuciones, configura una ruta estable fuera del runtime temporal según las instrucciones del servidor.

Busca `PASS persistence` o `SKIP persistence` en los registros de cada arquitectura. Si el esquema no permite inferir una pareja de escritura y lectura, se informa la omisión y se mantienen las pruebas funcionales generales. Si se genera una prueba, cualquier fallo bloquea la publicación. Esta inferencia puede fallar con identificadores asignados por el servidor, dependencias entre operaciones, varias rutas de almacenamiento o datos que solo viven en sesión. Se comprueba el reinicio del proceso, no el reinicio de la máquina.

Si una arquitectura falla, la otra sigue ejecutándose para completar el diagnóstico. Un fallo, una cancelación o una validación omitida bloquea la publicación. Los trabajos de compilación y pruebas solo tienen permisos de lectura. La publicación se ejecuta en un entorno independiente y no inicia el servidor.

Para repetir la prueba sin publicar, usa [Dependency recovery regression](https://github.com/MauricioPerera/mcp-pack/actions/workflows/compat.yml). Deja `negative` desmarcado para probar ambas arquitecturas con la revisión original de MCP Time. Marcado, sustituye el cliente ARM64 por el AMD64 en una copia de prueba y recalcula su hash. El resultado esperado es AMD64 correcto, ARM64 fallido y `release-check` omitido.

### Formulario de GitHub sin terminal

El formulario [Publicar MCP para Dot](https://github.com/MauricioPerera/mcp-pack/actions/workflows/publish.yml) usa el mismo lanzador. Solo puede iniciarlo el propietario desde main. En **Run workflow** el único dato es la URL. El resumen enlaza a la segunda ejecución en el destino. El primer check confirma el lanzamiento, el segundo confirma la publicación.

La opción web requiere configurar una vez el [secreto de Actions](https://github.com/MauricioPerera/mcp-pack/settings/secrets/actions/new) `MCP_PACK_PUBLISH_TOKEN`. El [token integrado](https://docs.github.com/en/actions/concepts/security/github_token) no puede crear otro repositorio. Usa una credencial dedicada con fecha de expiración que permita [crear un repositorio personal](https://docs.github.com/en/rest/repos/repos#create-a-repository-for-the-authenticated-user) y [añadir un workflow](https://docs.github.com/en/rest/repos/contents#create-or-update-file-contents) en el nuevo destino. Un token de permisos específicos requiere Administration, Contents y Workflows con escritura y acceso a los repositorios nuevos. Configúralo directamente en GitHub, nunca como entrada del formulario. El secreto solo se usa en el lanzador. Si prefieres no conceder ese acceso, usa el lanzador local con gh.

### Qué URL funciona

Admite proyectos autónomos que arranquen con stdio sin argumentos obligatorios ni credenciales. Detecta Go, Python con pyproject.toml o requirements.txt y Node.js con package.json y un bin JS ya construido o un script build que lo genere. Requiere un único punto de entrada identificable. Para proyectos ambiguos, servidores que requieren secretos, repositorios privados o procesos de compilación especiales usa la construcción local con los parámetros adecuados. El flujo no decide si la licencia permite redistribuir el código.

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

Usa `--arch amd64` si solo quieres Linux x86-64. Los paquetes publicados incluyen también ARM64. La construcción local comprueba la arquitectura del equipo que la ejecuta. La publicación automática exige ambas.

- **Python** admite paquetes PyPI con versión exacta y ruedas compatibles con CPython 3.12, o proyectos pyproject.toml que produzcan una rueda universal. El punto de entrada se toma de console_scripts. Puedes indicar `--entry nombre` y repetir `--require` para acotar dependencias. Los proyectos con pyproject.toml se construyen con uv build. Si solo hay requirements.txt y un paquete en la raíz con __init__.py y __main__.py, el adaptador instala los requisitos en el artefacto e incluye el paquete para ejecutarlo como módulo.
- **Node.js** admite paquetes npm con versión exacta y proyectos package.json con un campo bin. En las copias temporales de GitHub, si falta el archivo bin, el constructor instala las dependencias de desarrollo del subproyecto y ejecuta su script build una vez. Los proyectos locales se empaquetan con npm pack. Deben contener el JavaScript compilado y publicado. El constructor omite scripts de instalación y no compila extensiones nativas. Usa `--entry nombre` para elegir un bin entre varios.
- Para directorios o repositorios GitHub, elige el proyecto con `--subdir` y el adaptador con `--adapter python` o `--adapter node` si la detección es ambigua. Un paquete de monorepo debe poder compilarse de forma independiente.
- Las versiones transitivas resueltas se registran por arquitectura en manifest.json. Pueden cambiar en una reconstrucción. El manifiesto no sustituye un archivo de bloqueo. Verifica licencias y requisitos nativos de cada dependencia antes de publicar.

### Recuperación automática de dependencias

Las conversiones nuevas permiten hasta dos reintentos durante el descubrimiento por stdio. El lanzador y Actions lo activan por defecto. No hace falta editar la URL ni cambiar el commit del servidor. Para limitar o desactivar los intentos extra en una construcción local usa `--retries 1` o `--retries 0`.

* **Python.** Si falla una importación de un símbolo o submódulo, el conversor busca su distribución en los registros RECORD de las ruedas instaladas. Solo actúa cuando encuentra un único propietario. Consulta las versiones de producción de uv.lock con uv export --frozen. Si el bloqueo indica una rama mayor anterior, intenta la versión más reciente permitida de esa rama y luego la versión exacta. Sin una versión de bloqueo inequívoca, puede probar la rama mayor inmediatamente anterior a partir de la versión 2. Respeta las restricciones del paquete y excluye las distribuciones indicadas en --require.
* **Node.js.** Ante una exportación ausente o una subruta no exportada, intenta instalar la versión exacta identificada en package-lock.json del subproyecto. No fuerza versiones mediante overrides ni ignora requisitos de pares.
* **Comprobación.** Cada intento usa directorios nuevos y aplica las restricciones a todas las arquitecturas. Se comprueban el catálogo y la negociación sobre la arquitectura del constructor. La sección resolution de manifest.json registra los intentos, la dependencia, la versión fallida y la regla aplicada. Las versiones resultantes figuran en dependencies por arquitectura.

Los errores de red, compilación, autenticación, dependencias imposibles de resolver o fallos sin una causa identificable detienen el flujo. El mecanismo no corrige cambios de API que solo aparezcan al invocar una herramienta. No se publica un paquete que falle la validación. Los repositorios ya generados conservan el commit del convertidor que se fijó al crearlos.

**Prueba de regresión.** Ejecuta [Dependency recovery regression](https://github.com/MauricioPerera/mcp-pack/actions/workflows/compat.yml) para reconstruir MCP Time en la revisión que importaba McpError del SDK 1.x. Esta prueba no publica el resultado ni requiere el secreto de publicación. Para repetirla localmente:

~~~sh
./mcp-pack build https://github.com/modelcontextprotocol/servers \
  --ref c8f8779f7769797ceb26c1e5dac58b045f6b51cd --subdir src/time -o dist/legacy
./mcp-pack verify dist/legacy
python3 test_portable.py dist/legacy
~~~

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
4. Genera catalog.json, accesos en tools/, AGENTS.md, README.md y SHA256SUMS. El constructor rechaza catálogos vacíos y nombres duplicados o con separadores de línea. `verify` comprueba los archivos y compara nombres y esquemas de entrada y salida con el catálogo en vivo. Para servidores sin contrato acepta diferencias de texto descriptivo y de orden de campos obligatorios. Los paquetes con contrato conservan la comparación estricta y sus pruebas de aceptación.

El cliente y el verificador nativo admiten hasta 1000 páginas de `tools/list`. Cada página debe contener una lista de objetos bajo la clave exacta `tools`. Una página intermedia puede estar vacía. Si aparece `nextCursor`, debe ser una cadena. Un cursor vacío o ausente indica el final. Se rechazan los cursores repetidos y los valores nulos.

El verificador nativo valida los nombres y esquemas de cada página antes de pedir la siguiente. Si encuentra una herramienta inválida o un nombre repetido, incluso en páginas distintas, detiene la consulta. El catálogo completo debe incluir al menos una herramienta.

La comparación distingue valores booleanos de números en `const` y `enum`, incluso dentro de objetos o listas. Por ejemplo, cambiar `true` por `1` cambia la firma. Las reglas para descripciones y campos obligatorios también se aplican a subesquemas como `then` y `contains`. Una propiedad llamada `description` y las claves dentro de un valor literal conservan su significado.

La [firma del catálogo](automation/tool_schemas.py) interpreta una extensión como esquema cuando una referencia local apunta a ella. En `{"$ref":"#/x","x":{"description":"A"}}` cambiar la descripción es válido. En `{"$ref":"#/$defs","$defs":{"const":{"description":"A"}}}` la descripción forma parte del valor exigido por `const`. Cambiarla altera el contrato. Las palabras que no están activas en un dialecto siguen la misma regla. En Draft 7, `prefixItems` conserva sus datos literales salvo en los destinos que se usan como esquemas. Un puntero independiente a un descendiente válido sigue identificando ese esquema aunque falle la validación del contenedor opcional. En ese caso se conserva el ámbito del antecesor válido. Los identificadores del contenedor descartado no cambian la base de sus vecinos ni convierten sus valores literales en esquemas.

El constructor guarda el JSON del catálogo descubierto sin redondear los valores numéricos. La comparación local y la nativa conservan la precisión decimal, también en notación exponencial. Por ejemplo, `9.007199254740993e15` equivale a `9007199254740993` y se distingue de `9007199254740992`. La publicación comprueba los recuentos antes de redondear. En `minProperties`, acepta `1.0` y rechaza `1.000000000000000000000001`.

Antes de escribir los accesos, el kit comprueba la estructura de los subesquemas, los tipos y las listas de campos obligatorios. Si la raíz de `inputSchema` declara `type`, debe admitir `object`, porque la CLI envía los argumentos como objeto JSON. Se permiten propiedades de tipo array y esquemas sin tipo explícito.

Para los dialectos declarados Draft 4, 6, 7 y 2019-09, `items` admite una lista ordenada de esquemas. Con Draft 2020-12 o sin dialecto declarado, usa `prefixItems` para las tuplas. El control local es estructural. Durante la publicación, `jsonschema` valida cada `inputSchema` y, si existe, cada `outputSchema` según su dialecto antes de solicitar otra página. Esta comprobación incluye herramientas sin ejemplos seguros y herramientas que exceden el límite de llamadas. Validar sus esquemas no invoca esas herramientas.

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

En una sesión única el cliente limita la espera de `stdout` y `stderr` aunque un proceso descendiente conserve las tuberías abiertas. Si se cierra el lector de diagnósticos o una escritura tarda más de 200 ms, el cliente deja de reenviar los mensajes del servidor y sigue leyendo para que este pueda terminar. En ese caso pueden perderse diagnósticos. El código de salida se conserva aunque falle la entrega del mensaje final.

Cada comprobación que `build` o `verify` lanza mediante `probe` tiene un límite de 90 segundos, incluido el arranque del entorno. Python espera hasta 500 ms para entregar un diagnóstico, incluidos los avisos de reintento de dependencias y de licencias ausentes en proyectos Node y binarios ELF. Si el lector de `stderr` se cierra o bloquea, pueden perderse mensajes. El constructor conserva el resultado de la comprobación y los reintentos permitidos.

El cliente comprueba el plazo al leer de la tubería. Si una lectura incluye una notificación y la respuesta final completa, el tiempo que lleva procesar la notificación no invalida la respuesta. Cuando la respuesta llega y el servidor termina antes de los 60 segundos, se conserva el resultado, el código de salida o la señal original aunque el procesamiento local o la espera de tuberías heredadas se prolonguen más allá del plazo. Si falta una respuesta, queda otra página pendiente o el servidor sigue activo al agotarse el tiempo, la orden informa del vencimiento. El cliente espera a que termine el proceso principal antes de cerrar las tuberías. Así evita provocar una señal `SIGPIPE` si el servidor sigue enviando notificaciones.

El constructor portátil `sh mcp-pack` y los adaptadores de `serve` y `accept` transmiten los flujos y el código de salida del proceso hijo sin duplicar sus diagnósticos. Si el hijo termina por una señal, el lanzador elimina los temporales y devuelve el código histórico 255 en Linux. Los errores de arranque, como una suma incorrecta del runtime, conservan su diagnóstico. El modo `serve` sin adaptador sigue ejecutando directamente el servidor.

Las respuestas JSON-RPC deben devolver el identificador numérico de la petición. Para una petición con ID `1` se aceptan `1.0` y `100e-2`. Se rechazan la cadena `"1"`, el booleano `true` y un número distinto, incluso si el redondeo a coma flotante lo haría indistinguible. El cliente conserva los campos de extensión del resultado y reconoce el indicador booleano `isError` con esa capitalización exacta.

En las órdenes de una sola sesión, el cliente cierra la entrada del servidor tras recibir la respuesta y sigue leyendo su salida durante el cierre. Las notificaciones finales se descartan sin mezclarlas con el resultado. Si el servidor termina con código 17 después de responder con éxito, la orden devuelve 17 y descarta la respuesta. Si sigue activo un segundo después de cerrar la entrada, el cliente lo detiene e informa del fallo. Los errores de protocolo conservan su diagnóstico. Cuando `isError` vale `true`, la orden entrega el contenido del error y termina con fallo, incluso si el servidor sale con 17 o incluye una propiedad distinta llamada `IsError`. Los [paquetes restaurados](MEMORY.md) conservan su cliente original.

## Pruebas de desarrollo

El [flujo de regresión](.github/workflows/tests.yml) ejecuta las pruebas en Linux AMD64 y ARM64 al abrir o actualizar una solicitud de cambio y al actualizar `main`. Para reproducirlas desde la raíz del clon, usa Linux con Git, Python 3.12 en un entorno virtual, Go 1.26.4 y Node 24.24.0.

~~~sh
python3 -m pip install --only-binary=:all: jsonschema==4.23.0
(cd portable && sha256sum --strict -c SHA256SUMS)
python3 -B automation/skill.py --check
go test ./...
node --test marketplace/*.test.mjs
python3 -B -m unittest discover -v
~~~

El descubrimiento incluye las regresiones del cliente distribuido. Para probar los servidores de ejemplo ya construidos, ejecuta aparte `python3 test_time.py dist/time` y `python3 test_portable.py dist/python dist/node`. Los recorridos más largos sin red se mantienen en el [flujo de autoría](.github/workflows/authoring.yml).

## Alcance y requisitos de ejecución

Servidores MCP stdio con herramientas. Se admiten Go sin CGO, ELF estáticos, Python y Node.js bajo las condiciones anteriores. El paquete no proporciona servicios externos, credenciales, permisos especiales ni componentes del sistema requeridos por terceros. Los ejemplos de Python y Node.js usan glibc. Los servidores HTTP sin transporte stdio quedan fuera del alcance.

La construcción, verificación y ejecución inician código de terceros con los permisos del proceso. Usa fuentes de confianza en entornos aislados. Revisa el catálogo, las licencias y el contenido antes de redistribuir. Los argumentos se guardan en texto plano en manifest.json. No incluyas secretos. Los hashes comprueban la integridad respecto del manifiesto local, no la identidad del editor.

## Licencias y avisos de terceros

El archivo [LICENSE](LICENSE) aplica a código propio de MCP Pack; no concede ni sustituye los términos de componentes upstream, servidores o dependencias. Los paquetes nuevos incluyen avisos separados para el código y los runtimes que distribuyen. Consulta [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) y revisa los archivos del paquete concreto antes de redistribuirlo. La composición de licencias y las obligaciones para una distribución concreta requieren revisión humana; esta documentación no afirma exhaustividad ni constituye un dictamen jurídico.

## Marketplace

### Publicación con GitHub App

1. Abre [Publica tu MCP](https://mcp-pack.automators.work/#publicar) y pulsa **Iniciar sesión con GitHub**.
2. La primera vez, autoriza [MCP Pack Automators](https://github.com/apps/mcp-pack-automators)
   e instálala en tu cuenta personal. Puedes limitarla a repositorios seleccionados.
3. Pega la URL de un repositorio público activo de tu cuenta y pulsa **Publicar MCP**.
   También se admite una subcarpeta con el formato `/tree/main/src/servidor`.
   Comprueba antes que tienes derecho a redistribuir el proyecto y sus dependencias.

La app crea un destino público terminado en `-dot`, añade el workflow fijado a
una revisión de mcp-pack y devuelve los enlaces al repositorio y sus pruebas.
Si el nombre está ocupado, usa un sufijo aleatorio. Una solicitud repetida para
la misma URL devuelve el destino registrado. Las actualizaciones del origen
siguen el calendario del workflow del paquete. Para repositorios de organizaciones
o proyectos ajenos usa las opciones manuales cuando tengas autorización.

La app solicita permisos de administración para crear el repositorio, escritura
de contenido y workflows, y lectura de Actions. El destino se crea sin secretos
de la aplicación. El backend usa una sesión de 30 minutos y almacena el token
de usuario cifrado en D1. No pide tokens personales. Para desconectarte usa
**Cerrar sesión**. Puedes revocar el acceso desde los ajustes de GitHub.

El paquete queda en la cola de moderación sin abrir un issue. El mantenedor
revisa las licencias, los permisos y el resultado, inicia sesión en el mismo
panel y aprueba el SHA completo del commit publicado. El indexador comprueba
la evidencia de ambas arquitecturas antes de incluir la versión. El mantenedor
puede retirarla desde el panel. La aprobación del catálogo es independiente de
la publicación automática en el repositorio del autor.

### Alternativa manual por GitHub Issues

En **Otras opciones de publicación** puedes convertir manualmente o presentar un
paquete ya generado.

1. Para convertir, indica la URL del repositorio y tu usuario. Crea el destino
   público con README en main. Revisa y pega el flujo generado en
   `.github/workflows/bundle.yml`. Usa un repositorio nuevo sin secretos y revisa
   que puedas redistribuir el software. También puedes usar `python publish.py URL`.
2. Cuando termine la publicación en tu cuenta, comprueba la URL del paquete en
   el formulario. Abre la solicitud, describe los permisos y servicios necesarios
   y envíala desde la cuenta propietaria. El título debe empezar por `[Marketplace] `.
   Mantén abierta la solicitud mientras quieras aparecer.
3. El mantenedor revisa licencias, código, permisos, origen, versión y resultados.
   Para admitir una versión comenta en la solicitud, en una sola línea,
   `/aprobar usuario/proyecto-dot@SHA_COMPLETO` con el hash de 40 caracteres
   de la publicación. Solo se procesa la aprobación de MauricioPerera para el
   propio repositorio de quien abrió la solicitud. Si cambia el paquete, solicita
   en el mismo hilo una nueva revisión del commit. La actualización del repositorio
   sigue siendo automática. La ficha comunitaria y su prompt se fijan al commit
   aprobado hasta que se apruebe otro.
4. Para retirar la ficha, el mantenedor comenta `/retirar` o el autor cierra la
   solicitud. Los comentarios de moderación disparan el flujo. Los cierres se
   recogen en el siguiente barrido. El respaldo estático omite paquetes de terceros.

El indexador comprueba el flujo fijado a mcp-pack, los trabajos de Actions,
el manifiesto y los hashes de metadatos sin ejecutar código de terceros.
Las comprobaciones funcionales no son una auditoría de seguridad. Los paquetes
comunitarios muestran las pruebas, la versión y su solicitud si procede de Issues.
GitHub aporta el historial y las estrellas. Los favoritos son locales al navegador.

El [JSON para agentes](https://raw.githubusercontent.com/MauricioPerera/mcp-pack/refs/heads/main/site/catalog.json?market=1)
incluye `url`, `commit`, `source`, `tools`, `description` y `task`. Comprueba el
origen y usa la revisión indicada en un entorno aislado. El campo `demo` identifica
el ejemplo original, sin manifiesto portátil.

## Catálogo de la landing

Al crear un destino público en MauricioPerera, publish.py solicita una ejecución de
[Catálogo de MCP para Dot](https://github.com/MauricioPerera/mcp-pack/actions/workflows/catalog.yml).
Espera hasta 20 minutos a que aparezca el commit de publicación. Cada 20 minutos
otra ejecución recoge las actualizaciones y las conversiones más largas, incluso
si el usuario que lanzó la conversión no tenía permiso para iniciar el flujo.
GitHub puede retrasar los horarios programados.

El índice lee los repositorios públicos activos con el nombre y la descripción
que genera publish.py. Comprueba el commit de publicación, el manifiesto y los
hashes de manifest.json y catalog.json sin ejecutar los paquetes. Agrupa por
origen y subdirectorio, conservando los enlaces destacados. El flujo solo
guarda site/catalog.json cuando cambia. Se puede regenerar con
`python automation/catalog.py` y GitHub CLI autenticada.

[La landing](https://mcp-pack.automators.work/#catalogo) consulta el JSON público al
abrirse. Conserva los ejemplos personalizados y añade las fichas nuevas a Utilidades
con una descripción y una tarea en español para Dot. La descripción se genera con
vocabularios independientes de acciones, objetos y magnitudes. Para cada herramienta
se combinan el identificador, los campos de entrada y las opciones enumeradas de
JSON Schema. Los pares de origen y destino deben compartir un concepto dentro
de la misma herramienta. Se prioriza la acción con más herramientas distintas y
se resumen hasta cuatro objetos. Si faltan indicios, se indican los tipos admitidos o se
invita a consultar las operaciones en Dot. El texto de origen se ignora. Al cambiar
las reglas, incrementa DESCRIPTION_VERSION para renovar las fichas existentes.
La caché de GitHub puede añadir unos minutos. Si GitHub no responde, usa la copia
del último despliegue de Pages. No se necesitan modelos ni secretos de Cloudflare.
