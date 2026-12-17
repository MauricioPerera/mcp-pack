# Especificación técnica de mcp-pack

16 de diciembre de 2026, Ciudad de México. La [revisión 3e853ce](https://github.com/MauricioPerera/mcp-pack/tree/3e853cee0f0f4e316c403dd4b6d73fb33748df9a) corresponde al plugin 1.13.2. El [documento de producto](PRODUCTO.md) define los casos de uso y sus criterios de éxito.

## Arquitectura y versiones

Hay dos entradas al sistema. El convertidor prepara servidores ya existentes para distribuirlos. El agente puede crear herramientas privadas a partir de un problema y un contrato. Ambos recorridos producen un paquete que ejecuta un servidor MCP por [entrada y salida estándar](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) (`stdio`).

| Componente | Entrada y salida |
| --- | --- |
| [Constructor](../pack.py) | Recibe un proyecto, una referencia de distribución o un ejecutable compatible. Produce un directorio con cliente, servidor, catálogo y manifiesto. |
| [Cliente integrado](../client.go) | Recibe órdenes de consola. Inicia el servidor local, negocia MCP e intercambia mensajes JSON-RPC. |
| [Autoría](../authoring/project.py) | Convierte un contrato y una implementación Python en un paquete con pruebas de aceptación repetibles. |
| [Selección](../authoring/autonomy.py) y [memoria](../authoring/learning.py) | Comparan ejemplos con herramientas de confianza y coordinan la recuperación y el guardado. Dot transporta los archivos de su Biblioteca. |
| [Publicador](../marketplace/worker.mjs) e [indexador](../automation/catalog.py) | El primero prepara el repositorio del autor. El segundo verifica publicaciones y compone el catálogo web. |

El [plugin de Dot](../integrations/plugin.json) es la versión **1.13.2**. El [servicio del selector](../marketplace/processor.mjs) declara `1.1.0` y el [generador](../pack.py) declara `mcp-pack/0.4.0`. Se versionan por separado. El contrato de autoría usa `mcp-pack/v1` y el índice privado, `mcp-pack/memory-v1`. Cada paquete identifica su generador y origen en el manifiesto.

La [memoria de rutinas](RUTINAS.md) añade registros independientes de los índices. Se consulta antes de resolver empates. La elección explícita se vincula a la estructura de las tablas, la identidad del paquete y la verificación con ejemplos sintéticos. Las preferencias incompatibles, revocadas o con huellas desactualizadas nunca autorizan por sí solas el uso de datos.

## Distribución y ejecución

El [ZIP de MCP Pack 1.13.2](https://github.com/MauricioPerera/mcp-pack/raw/3e853cee0f0f4e316c403dd4b6d73fb33748df9a/integrations/mcp-pack.zip) contiene cinco skills, el arranque y la configuración de la integración. Las herramientas personales se recuperan de la Biblioteca de cada usuario. Esta es la huella SHA-256 del ZIP público.

```text
22a6dd2226393aa812e0ede466a556d68627032302802ac496c0d1288681199c
```

El [arranque](../.agents/skills/procesar-datos/scripts/prepare.sh) crea un directorio privado. En el repositorio usa el kit del clon. En una instalación independiente obtiene la [revisión b6b31a2 del kit](https://github.com/MauricioPerera/mcp-pack/tree/b6b31a2b48609d9849472698fdc07855da4db7aa), comprueba el commit y verifica `portable/SHA256SUMS`. Preparar una nube nueva requiere Git y red. Para CSV y TSV, el plugin 1.13.2 ejecuta primero `sh scripts/prepare.sh </dev/null` sin datos de Biblioteca y después registra los índices y las rutinas con `sh mcp-pack/mcp-pack learn --lookup -` en la carpeta devuelta. Una denegación del cliente detiene la preparación. El selector no debe usar una copia sin verificar.

El entorno de destino debe usar Linux AMD64 o ARM64 y disponer de `sh`, `uname`, `dirname` y permiso de ejecución. El paquete debe incluir esa arquitectura. Los intérpretes incluidos requieren glibc compatible y espacio temporal ejecutable. El kit de autoría usa [CPython 3.12.13](../portable/sources.json) y requiere glibc 2.28 o posterior. El cliente extrae el intérprete de la arquitectura local. Las dependencias de construcción quedan fuera del entorno de uso.

### Contenido del paquete

- `mcp` selecciona el cliente de `bin/`. El servidor es un ejecutable o un programa con su intérprete y dependencias. `licenses/` reúne los avisos disponibles.
- `manifest.json` declara transporte, arquitecturas, argumentos y generador. Según el origen, añade revisión, subdirectorio, versiones, resolución de dependencias y huellas del contrato.
- `catalog.json` y `tools/` reflejan el descubrimiento durante la construcción. Las consultas de la CLI hablan con el servidor en ejecución.
- `SHA256SUMS` permite verificar los archivos contra la copia recibida. Se necesita una referencia de confianza independiente para atribuir el paquete a un editor.

### Sesiones y protocolo

Estas órdenes comprueban la integridad, el inicio y el catálogo desde la raíz de un paquete generado de confianza.

```sh
set -eu
sha256sum --strict -c SHA256SUMS
sh mcp test
sh mcp list
```

`sh mcp describe NOMBRE` muestra el esquema. `sh mcp call NOMBRE -` lee un objeto JSON por la entrada estándar y devuelve el resultado MCP. Un error de protocolo o `isError: true` produce una salida distinta de cero. Cada invocación ordinaria de la CLI abre una sesión nueva con un plazo de 60 segundos.

Para conservar el estado entre llamadas, un cliente mantiene abierto `sh mcp serve`. Envía `initialize`, espera la respuesta, notifica `notifications/initialized`, recorre `tools/list` y usa `tools/call`. Cierra la entrada al terminar y comprueba la salida del proceso. El cliente propone `2025-11-25` y también acepta `2025-06-18`, `2025-03-26` y `2024-11-05`. El servidor debe anunciar la capacidad `tools`.

## Conversión de servidores existentes

La publicación por URL requiere un repositorio público con una entrada identificable y un servidor que pueda iniciarse sin credenciales ni argumentos obligatorios. La [construcción local](../README.md#generar-un-paquete) permite especificar `--ref`, `--subdir`, `--entry`, `--arch` y otros parámetros. Un servidor exclusivamente HTTP queda fuera de este flujo.

| Origen | Condición de construcción |
| --- | --- |
| Go | Un paquete ejecutable sin CGO. La detección busca `main.go` o una única entrada bajo `cmd/`. |
| Python | Proyecto con `pyproject.toml` o estructura admitida con `requirements.txt`. También se acepta una versión exacta de PyPI con dependencias compatibles. |
| Node.js | Proyecto con `package.json` y `bin` o versión exacta de npm. El adaptador puede construir un subproyecto remoto. No compila extensiones nativas. |
| ELF estático | El constructor local verifica un ejecutable sin intérprete dinámico para una arquitectura. Un binario único no acredita las dos plataformas. |

Los [adaptadores](../adapters.py) fijan y comprueban los intérpretes. La [resolución de incompatibilidades](../compat.py) permite hasta dos reintentos adicionales durante el descubrimiento. Python identifica la distribución implicada y usa la versión de bloqueo o una rama mayor anterior cuando procede. Node.js busca una versión exacta en `package-lock.json`. Las restricciones se aplican a las arquitecturas solicitadas. `resolution` conserva los intentos y `dependencies` recoge las versiones resultantes.

Los fallos de red, autenticación, compilación o compatibilidad sin diagnóstico suficiente interrumpen la conversión. Un cambio de API que se manifiesta únicamente al llamar a una herramienta puede escapar al descubrimiento.

## Autoría por contrato

Desde el directorio que contiene el clon, `sh mcp-pack/mcp-pack init proyecto --language python` crea una plantilla funcional en una carpeta hermana del kit. El autor define antes de programar un archivo `capabilities.json` con `format`, `name`, `version`, `purpose`, `tools` y `acceptance_tests`. Cada herramienta declara nombre, descripción, esquema de entrada y esquema de salida. Los dos esquemas raíz son objetos del [subconjunto admitido de JSON Schema](../AUTHORING.md#contrato-v1).

Cada caso lleva `id`, `tool`, `input` y exactamente uno de `expected` o `expected_error`. Se exige al menos un éxito por herramienta. `invalid_input` exige una infracción del esquema y error JSON-RPC `-32602`. `tool_error` exige una entrada válida y el mensaje de dominio exacto. La [aceptación](../authoring/accept.py) comprueba la identidad del servidor, el protocolo `2025-11-25`, el catálogo, la concordancia entre texto y `structuredContent` y el resultado completo.

Desde ese mismo directorio, define el contrato en `proyecto/`, registra su huella antes de implementar y consérvala fuera del proyecto.

```sh
set -eu
kit=mcp-pack/mcp-pack
sh "$kit" validate proyecto --digest > contrato.sha256
```

Edita únicamente `implementation.py`. La función `call(tool, args)` usa la biblioteca estándar y devuelve un objeto JSON o lanza `ValueError` para un error de dominio declarado. Comprueba el código y el paquete con la huella original.

```sh
set -eu
kit=mcp-pack/mcp-pack
hash=$(cat contrato.sha256)
sh "$kit" test proyecto --contract-sha256 "$hash"
sh "$kit" build proyecto -o paquete --contract-sha256 "$hash"
sh "$kit" verify paquete --contract-sha256 "$hash"
(cd paquete && sh mcp accept)
```

`validate` comprueba el contrato sin ejecutar la implementación. `test` lo prueba en origen. `build` crea un destino nuevo. `verify` verifica las sumas y consulta el servidor. Los paquetes con contrato incorporan `accept` para repetir los casos. Los servidores externos pueden empaquetarse sin este contrato.

## Decisión y uso de herramientas privadas

Cuando la persona describe una tarea, el agente la traduce a `tarea.json`. El campo `goal` expresa el objetivo, `kind` clasifica el trabajo, `usage` indica si es puntual, recurrente o compartido y `checks` contiene ejemplos sintéticos. El kit compara esquemas y resultados sin embeddings ni llamadas a un modelo. Para [varias tablas adjuntas](#varias-entradas-tabulares) el propio kit deriva los casos conjuntos de contratos guardados.

Este ejemplo aísla el cálculo de minutos compartidos una vez filtradas las reservas confirmadas de la misma sala. Cada intervalo contiene los minutos transcurridos desde medianoche.

```json
{
  "goal": "Calcular los minutos comunes a dos intervalos",
  "kind": "local",
  "usage": "recurring",
  "checks": [
    {"id":"cruce","input":{"a":[10,35],"b":[20,45]},"expected":{"minutos":15}},
    {"id":"borde","input":{"a":[10,20],"b":[20,30]},"expected":{"minutos":0}},
    {"id":"dentro","input":{"a":[10,50],"b":[20,25]},"expected":{"minutos":5}}
  ]
}
```

[`auto`](../AUTONOMY.md) trabaja sobre el inventario local. [`learn`](../LEARN.md) añade sincronización y recuperación. En Dot, `sh mcp-pack/mcp-pack learn --lookup -` registra por stdin las páginas de la búsqueda privada. `learn` sin argumentos permite inspeccionar o reanudar transferencias. `learn tarea.json` evalúa la tarea y `--input entrada.json` entrega los datos a la herramienta que supera la selección.

| Condición | Respuesta y acción |
| --- | --- |
| Falta una consulta vigente para el lote en Dot | `needs_lookup`. Busca de nuevo en la Biblioteca y registra las páginas antes de evaluar la tarea. |
| `native` o `judgment` | `direct`. El agente usa su capacidad existente o aplica su criterio. |
| `external` | `defer`. Se necesita acceso externo. |
| `local` con ejemplos insuficientes o repetidos | `needs_checks`. Corrige los casos antes de comparar. Un uso `once` sin ejemplos se resuelve directamente. |
| Faltan paquetes compatibles | `needs_objects`. Recupera únicamente los ZIP solicitados y repite la decisión. |
| Pasan dos o más candidatos | `ambiguous`. Añade un ejemplo que los distinga o aclara la regla con el usuario. |
| Pasa un único candidato | `reuse`. `verified` confirma las pruebas. `used` incluye el resultado de la llamada real. |
| Ningún candidato pasa | `once` permite una respuesta directa. `recurring` y `shared` conducen a `create`. Compartir como motivo de uso no autoriza publicar. |

La [validación de la tarea](../authoring/autonomy.py) admite hasta 128 casos y requiere al menos dos entradas distintas con resultado esperado para comparar. La guía de Dot pide tres o más casos para comparar o crear. Un resultado de cero minutos cuenta como caso de éxito. Con `--reuse-only` se bloquean la creación y la sustitución por una respuesta directa. Si no hay candidato válido se devuelve `no_match` o se solicita la evidencia que falte.

### Creación y reparación

Con `needs_tool`, el agente propone una interfaz mediante `--tool herramienta.json`. El kit fija los ejemplos en el contrato y exige que falle la plantilla sin implementar. En `implement`, el agente conserva `contractSha256` fuera del borrador y edita solo `implementation.py`. Para verificar y usar el borrador, ejecuta `sh mcp-pack/mcp-pack learn tarea.json --contract-sha256 "$hash" --input entrada.json` con el valor de `contractSha256` del borrador en `hash`. Ante `repair` corrige el código y reintenta con la huella original. `learn` vuelve a comprobar si apareció una alternativa compatible antes de construir.

Las huellas usan SHA-256. La huella del contrato identifica los bytes de `capabilities.json`. La huella de implementación identifica `implementation.py`. `packageSha256` identifica el archivo `SHA256SUMS` del paquete completo. Coincidir en unos ejemplos no demuestra equivalencia para cualquier entrada. Por eso se contrasta la respuesta de negocio con un cálculo independiente.

## Memoria y recuperación

El [control de consulta](../authoring/lookup.py) valida la procedencia declarada, errores, avisos y continuidad de las páginas de `files/search`. Admite hasta 8 MiB y 1024 páginas. La bandeja guarda en `.lookup-v1.json` el número de páginas, los nombres de los índices, el momento de emisión, un identificador aleatorio y una huella de las rutas de trabajo. Descarta el resto de la respuesta. Caduca a los 30 minutos. Un intento de renovación fallido invalida la consulta anterior.

La inspección y las pruebas sintéticas dejan disponible la consulta. `learn` vuelve a verificar los índices antes de leer la entrada real y reclama el archivo de estado por renombrado atómico para impedir dos usos simultáneos. El mismo control cubre la creación y la reutilización. `--library` enumera directamente un directorio privado en cada llamada. `--empty` por sí solo no habilita una tarea en Dot.

**Alcance del control.** La consulta es obligatoria dentro de `learn`. Las respuestas de búsqueda provienen del cliente y carecen de firma. Para comprobar la consulta remota hay que inspeccionar la actividad de Biblioteca. El identificador enlaza la verificación y el uso dentro del kit. Un cliente que vea los datos en el mensaje puede calcular fuera de él. El plugin orienta la elección de Dot y no controla todos los cálculos del chat.

La [memoria de herramientas](../authoring/memory.py) admite paquetes Python de autoría con contrato. Las órdenes `inventory` y `memory import` inspeccionan o incorporan archivos sin ejecutar la implementación. `memory export` prepara la copia compacta. Un índice acumulativo `mcp-pack-memory-<sha256>.json` describe los paquetes. Cada `mcp-pack-object-<sha256>.zip` contiene los archivos propios de un paquete. Los nombres incluyen la huella de los bytes de cada archivo. El límite por índice es 16 MiB y por objeto, 32 MiB. Los clientes e intérpretes comunes se recuperan del kit compatible.

1. **Descubrir.** Con `needs_library`, Dot recupera los índices y las rutinas privadas de confianza en `mcp-pack-inbox/`. `--empty` solo corresponde a una búsqueda completa sin índices ni respaldos. `--migrate` permite incorporar respaldos compatibles. Un índice local conocido que falta en la vista recuperada impide seguir como si la biblioteca estuviera vacía.
2. **Seleccionar.** `ready` permite consultar el inventario sin ejecutar herramientas. El kit verifica cada objeto solicitado y reconstruye el paquete temporalmente. Para reutilizarlo deben pasar los casos originales y los actuales. `origin: memory` indica recuperación y `origin: local` indica uso de la copia local.
3. **Confirmar.** Con `persistence.status` igual a `save_objects`, Dot guarda los ZIP y devuelve copias leídas del destino. Con `save_index` hace lo mismo con el índice. `verified` confirma la comprobación de las copias. `unchanged` indica que no había archivos nuevos.
4. **Reanudar.** Una transferencia pendiente tiene prioridad sobre la siguiente tarea. `needs_save` o `saved` pueden referirse a una operación anterior. Si una llamada válida termina con `persistence.status` igual a `failed`, conserva el resultado, corrige el almacenamiento y reintenta `learn` con `persistence.retry`, sin volver a enviar la tarea ni los datos.

El proceso puede salir con código 1 y conservar una respuesta válida si falla el guardado. Hay que leer el JSON además del código de salida. Con `--library RUTA` el propio kit usa un directorio persistente de confianza separado de `--store`. En el modo de Dot, una copia local en la bandeja no acredita una transferencia remota.

### Activación y selector de archivo en Dot

Las guías [procesar-datos](../.agents/skills/procesar-datos/SKILL.md) y [calculos-recurrentes](../.agents/skills/calculos-recurrentes/SKILL.md) cubren encargos explícitos y recurrentes. Las guías [csv-adjunto-sin-texto](../.agents/skills/csv-adjunto-sin-texto/SKILL.md) y [varios-csv-sin-texto](../.agents/skills/varios-csv-sin-texto/SKILL.md) dirigen los adjuntos a [procesar-archivo](../.agents/skills/procesar-archivo/SKILL.md). Un saludo previo permite este flujo. Una tarea pendiente o una consigna explícita tiene prioridad.

Dot decide si activa la skill. Para un adjunto nativo usa `--file` y `--attachment` sin abrir el selector. El kit exige que el identificador del archivo adjunto en el mensaje coincida con el de la transferencia. También coteja el tamaño y el SHA-256 proporcionados por el cliente. Una huella temporal vincula el archivo y su ruta a la consulta e impide sustituirlos al reintentar. Estos controles dependen de que el cliente entregue los metadatos reales del turno.

El [manifiesto del plugin](../integrations/plugin.json) indica `requires_local_executor: false` para habilitar el inicio en la nube. En Dot, la mención **MCP Pack · Procesar archivo** permite dirigir un adjunto al plugin en un solo envío. La ficha de ChatGPT incluye «Procesar archivo» en `defaultPrompt` y prepara el mensaje en una conversación nueva. El entorno debe permitir ejecutar el kit en Linux. Si carece de esa capacidad, una búsqueda de la Biblioteca por sí sola no constituye una verificación.

El manifiesto [mcp.json](../integrations/mcp.json) configura el servidor HTTP de [la vista de hilo](../marketplace/processor.mjs) para clientes con soporte de MCP Apps. El botón **Procesar archivo** inicia la consulta privada. El servidor sirve la interfaz y solo admite el argumento opcional `ticket`. No accede a las credenciales ni al almacén privado. El selector valida el lote completo y envía un único `ui/message` al hilo activo con un recurso de texto por tabla. El servicio web no recibe las filas.

El [kit](../authoring/attachment.py) genera `lookup.fileTicket` a partir del ID y el vencimiento de una consulta completa con índices. El servidor solo comprueba su estructura y fecha. La referencia permite correlacionar el adjunto con su consulta local. La verificación de la búsqueda y el consumo único ocurren dentro de `learn`. El servidor no puede certificar de forma independiente que Dot consultó la Biblioteca. Adjuntar por el chat directamente deja el contenido a disposición del cliente desde el envío.

`learn --file` sin tarea inspecciona la cabecera y compara dos clases de entradas. Las listas de objetos se cotejan con las columnas de su esquema. Para una herramienta de un solo campo de texto, el [generador de pruebas](../authoring/table_probes.py) lee únicamente el contrato del paquete local o del objeto compacto verificado. Los índices v1 siguen siendo válidos. Mientras falten contratos posibles devuelve `needs_objects`, aun si ya existe un candidato estructurado.

La ruta de texto exige al menos dos ejemplos positivos con tablas distintas, dos o más columnas únicas, el mismo separador y los mismos nombres de columna en cualquier orden. Recorta los espacios de los extremos y aplica `casefold` a cada nombre. Descarta ejemplos negativos y filas inconsistentes. Genera hasta tres variantes de los ejemplos en CSV o TSV. Coloca cada valor sintético bajo su nombre de columna en el orden del adjunto y exige la salida original. Estas pruebas comprueban que la operación respeta la representación tabular. No demuestran por sí mismas la intención del usuario.

Con una sola coincidencia de texto, `learn --file … --reuse-only` limita la selección a ese paquete y operación, ejecuta las pruebas originales y las variantes por MCP y consume la consulta antes de leer las filas. Si hay varias opciones sin preferencia confirmada, el kit pide elegir. Sin candidatos se detiene. Para listas de objetos admite una tarea con ejemplos nuevos o una elección confirmada con pruebas regeneradas desde el contrato. La respuesta registra la huella y el tamaño originales. CI comprueba ambas rutas en entornos nuevos y sin conexión. La activación del agente se verifica en el cliente. [Procedimiento y límites](../LEARN.md#procesar-archivo).

### Memoria de rutinas

Dot busca por separado los índices y los archivos `mcp-pack-routine-<sha256>.json`. Una [rutina](RUTINAS.md) relaciona la estructura del lote con una decisión verificada. Al consultar, `--choices` enumera las opciones. `--reuse-only --choose ID` elige para el envío actual. `--reuse-only --remember ID` solicita guardar la elección tras el éxito de la llamada. Para una rutina de versiones con columnas indistinguibles se confirma además el orden de los parámetros.

Desde 1.13.1, la huella de una tabla combina el separador y los nombres normalizados en orden lexicográfico. Cada tabla conserva su papel en la operación. El kit comprueba las decisiones anteriores con la cabecera y los ejemplos positivos del contrato verificado. Si no puede reconstruir la huella anterior, descarta esa coincidencia. Si hay decisiones incompatibles, pide aclaración. El archivo original y los registros guardados se conservan intactos.

Con `save_routine` se transfiere el registro y se vuelve a leer desde la Biblioteca. La comprobación debe terminar en `saved`, `verified` y `remembered`. En otro hilo, `matched` identifica al candidato. `applied` exige la verificación del paquete y de sus ejemplos, el consumo de la consulta y el uso correcto de la herramienta. Un conflicto o una rutina obsoleta exigen confirmación. `--forget-routine` registra una revocación para esa estructura.

### Varias entradas tabulares

Cada archivo representa una entrada. El kit admite CSV o TSV en UTF-8 de hasta 2 MiB por archivo y 8 MiB por lote. Cada cabecera debe estar en una sola línea de hasta 16 KiB, terminar en salto de línea y contener nombres de columna únicos. El kit inspecciona las cabeceras tras recuperar los índices. Reserva la lectura de filas para la operación verificada.

En una [entrega nativa](../.agents/skills/procesar-archivo/references/continuar.md#dos-o-más-csv-o-tsv-en-un-mensaje), el agente crea un array privado con un registro por archivo en el orden de los argumentos `--file`. Cada registro incluye `message_file_id`, `file_id`, `file_name`, `size_bytes` y `workspace_sha256`. El agente toma la huella esperada de la transferencia original. Si los archivos proceden del selector, sustituye `--attachment adjuntos.json` por `--ticket "$PASE"` con el mismo pase para todo el lote.

Ejemplo de invocación del agente después de obtener `ready`. Las variables apuntan a las copias privadas recibidas en orden inverso.

```sh
sh mcp-pack/mcp-pack learn --file "$V2" --file "$V1" \
  --attachment adjuntos.json --reuse-only
```

Con `needs_objects` se recuperan los objetos solicitados y se repite la orden con la misma consulta y los mismos archivos en el mismo orden. Se rechazan identificadores duplicados, archivos repetidos y sustituciones entre intentos.

El [selector](../authoring/multi_table.py) busca una correspondencia uno a uno entre archivos y entradas de texto o listas de objetos. Omite ajustes opcionales cuando las entradas obligatorias bastan. Solicita solo los objetos de memoria cuyo número y tipo de entradas permiten usar el lote. Las cabeceras se contrastan con esquemas o ejemplos positivos. Usa emparejamiento bipartito y comprueba si existe una alternativa al retirar cada asignación. Un nombre base igual al campo puede identificar su entrada. En caso de empate una serie explícita con un prefijo común y versiones numéricas distintas se asigna según la lista `required`. Esta convención de mcp-pack se declara en `mapping=versions`. JSON Schema por sí solo no establece una cronología.

El [generador de pruebas conjuntas](../authoring/table_probes.py) conserva juntas las entradas de cada caso positivo y exige al menos dos casos distintos. Usa hasta tres. Para texto, conserva las columnas compartidas de la muestra, asigna las demás por orden estable de los nombres de destino y rellena las adicionales con un valor constante. Para listas, codifica y decodifica la muestra con las columnas de destino y exige igualdad. Solo se adaptan ejemplos sintéticos. Deben producir las salidas originales.

El kit ejecuta la aceptación original y los casos conjuntos de cada candidato. Con una asignación ambigua, más de un ganador o ninguna coincidencia, devuelve `ambiguous` o `no_match` sin consumir la consulta ni leer las filas. Con un único ganador consume la consulta y valida cada entrada antes de hacer una sola llamada real. Si falla la huella de un adjunto nativo, no entrega ninguna de las tablas al servidor y hace falta una nueva consulta.

#### Cómo interpretar la ejecución

Para un contrato con `required=["base","actual"]` y archivos `datos_v2.csv`, `datos_v1.csv` en ese orden, la correspondencia esperada es `{"base":2,"actual":1}`. Las posiciones cuentan desde 1. Es un ejemplo de la convención de versiones. Un nombre sin versión y una cabecera indistinguible pueden requerir aclaración.

Comprueba `decision=reuse`, `status=used`, el nombre de la operación y el resultado MCP. Busca el mismo `lookup.id` con `lookup.status=consumed`. En una entrega nativa debe aparecer `lookup.attachment=matched_transfer`. Contrasta `table.candidates[].inputs` del ganador con la posición, el campo, el tamaño y la huella de cada elemento de `lookup.inputs`. El estado `verified` por sí solo acredita las pruebas previas.

Para acreditar la identidad de una herramienta, compara `contractSha256`, `implementationSha256` y `packageSha256` con una referencia anterior. La huella del ZIP compacto identifica el objeto de memoria. Encontrar su nombre en una búsqueda acredita que está disponible. Para demostrar una transferencia nueva se necesita el registro de transferencia.

### Entrega de lotes protegidos

#### Entrega en dos pasos

El [emisor independiente](LOTE-PROTEGIDO.md) mantiene el archivo fuera de la cuenta y del sistema de archivos del receptor. La [consola](../authoring/gate.py) y el [HTML local](../integrations/lote-privado.html) solo consultan los metadatos del archivo al preparar el lote. Se admite texto UTF-8 de hasta 8 MiB.

1. El emisor genera `LP1-` y 16 bytes aleatorios en hexadecimal minúsculo. Conserva el estado en ese proceso o pestaña durante 30 minutos.
2. `learn --lookup - --batch LP1-…` liga la referencia a la consulta nueva. Exige uno o más índices. Al reunir exactamente los archivos esperados, `learn` devuelve `lookup.receipt`. El formato es `RC1-<id>-<etiqueta>`. El identificador tiene 32 caracteres y la etiqueta 64, en hexadecimal minúsculo.
3. Ambos extremos ordenan por nombre los índices únicos. La clave es SHA-256 del prefijo ASCII `mcp-pack/private-index/v1` seguido de un byte cero y de cada índice precedido de su longitud de ocho bytes sin signo en orden de red. Se usan los bytes originales, incluido el salto de línea final. La etiqueta es HMAC-SHA-256 de la referencia completa, un LF y el identificador en ASCII. La huella de los nombres unidos por LF sirve para auditoría.
4. El emisor acepta un único intento. Comprueba la etiqueta y el plazo antes de leer el archivo. La consola revalida también los índices y los metadatos del archivo. El navegador mantiene la selección original. Tras entregar el texto, el cliente conserva en el mismo hilo la relación entre referencia e identificador hasta consumir la consulta.

Este protocolo presupone que solo las partes autorizadas tienen el contenido de los índices. Carece de una firma del proveedor que acredite cuándo se recuperaron. El emisor contrasta la actividad del hilo antes de autorizar la entrega. Quedan fuera del alcance los datos ya compartidos y el control general del cliente después de entregar las filas.

[Pruebas de rechazo](../test_learning.py) · [Interoperabilidad con WebCrypto](../automation/gate.mjs) · [Flujo aislado en Linux](../automation/learning.py).

#### Lote cifrado en un mensaje

La alternativa LP2 evita enviar texto claro en un segundo turno. [El emisor web](../integrations/lote-privado.html) y `gate --seal` admiten archivos UTF-8 de hasta 2 MiB. Cada mensaje tiene el formato `LP2-<sal>.<fecha>.<tipo>.<cuerpo>`. La sal son 16 bytes aleatorios en hexadecimal, la fecha son segundos Unix y el tipo es `csv`, `tsv`, `json` o `txt`. Los tres primeros campos unidos por puntos forman la cabecera autenticada. El cuerpo en base64url sin relleno concatena un IV aleatorio de 12 bytes, el texto cifrado y la etiqueta de 16 bytes.

La clave de 32 bytes por lote se deriva mediante [HKDF-SHA-256](https://www.rfc-editor.org/rfc/rfc5869) con la sal del lote, el resumen de los bytes de los índices descrito arriba y el contexto ASCII `mcp-pack/sealed/v2`. El navegador usa [AES-GCM de Web Crypto](https://developer.mozilla.org/en-US/docs/Web/API/AesGcmParams) y el [cliente Linux incluido](../cmd/lote/main.go) usa [AES-GCM de Go](https://pkg.go.dev/crypto/cipher#NewGCM). El cliente verifica la huella del ejecutable. La clave y el contenido se transfieren por tuberías, fuera de los argumentos y del entorno.

El [receptor](../authoring/sealed.py) exige `--reuse-only` y un único candidato del inventario privado que supere las pruebas originales y sintéticas. Una consulta LP2 rechaza la entrada en claro. Tras consumir la consulta, comprueba la referencia, la antigüedad y la huella de los índices. Reserva el identificador en el almacén mediante creación exclusiva antes de abrir el contenido. La apertura fallida agota el intento. La entrada se adapta al esquema en memoria y se entrega por stdio. `lookup.envelopeSha256` identifica el mensaje cifrado, sin el prefijo «Lote protegido » ni el salto final.

La garantía frente a un lector del mensaje depende de que los índices sean privados e impredecibles. Quien posee los mismos bytes puede descifrar fuera del cliente. El cumplimiento de la selección, el plazo de 30 minutos y el bloqueo de repetición dependen del cliente y de conservar el almacén. El proveedor carece de una constancia firmada de consulta nueva. Comprueba la actividad del hilo por separado.

## Publicación y actualizaciones

El [publicador web](../README.md#publicación-con-github-app) acepta un repositorio público activo de la cuenta personal autenticada. La GitHub App necesita autorización e instalación. Registra la solicitud y devuelve el destino ya asociado si se repite. El [lanzador local](../publish.py) usa GitHub CLI y solicita un destino nuevo en cada lanzamiento. También existe un [formulario para el propietario](../.github/workflows/publish.yml). El repositorio puede existir antes de que haya un paquete disponible.

La [plantilla del destino](../automation/bundle.yml.in) fija el convertidor por commit y separa cuatro trabajos.

1. `check` resuelve el origen y compara la revisión con la última publicación. Tras el primer paquete sigue la rama indicada o la predeterminada si se recibió una etiqueta, un SHA o una URL sin rama.
2. `build` prepara y verifica una sola copia y sube un artefacto identificado por ID. Una actualización del propio flujo puede forzar esta prueba aunque el origen no haya cambiado.
3. `validate` descarga ese ID en ejecutores nativos de Linux AMD64 y ARM64. Las dos comprobaciones tienen que terminar correctamente.
4. `publish` requiere cambios de origen o una primera publicación. Es el único trabajo de esa plantilla con escritura en el repositorio. [Comprueba](../automation/stage.py) procedencia, estructura, hashes y versión anterior sin ejecutar el candidato. Publica en el mismo destino sin forzar la actualización de Git. Si falla un control obligatorio, la versión anterior sigue disponible.

La programación solicita una revisión a las 00:17, 06:17, 12:17 y 18:17 UTC. Para un monorepo, [el detector](../automation/upstream.py) compara el subdirectorio y determinados archivos compartidos de sus antecesores. Un cambio aislado en un registro externo de dependencias no activa el flujo. Los horarios son solicitudes de ejecución, sin garantía de latencia.

## Qué validan las pruebas

### Protocolo y funciones

La construcción y la obtención del artefacto necesitan red. En la [validación nativa](../.github/workflows/native.yml), un contenedor sin red externa ni privilegios clona una copia local del candidato. El [verificador](../automation/verify_native.py) comprueba CPU y binarios, sumas, `test`, `list`, `describe`, esquemas y catálogo paginado por MCP. Comprueba que el proceso termine con código cero, que las sumas se conserven y que el clon quede limpio. Si existe contrato, repite `accept`.

El [generador de pruebas](../automation/generated.py) selecciona lecturas y operaciones que declaran efectos compatibles. Excluye operaciones destructivas, abiertas al exterior o con determinados campos sensibles. Genera argumentos acotados, contrasta los esquemas y limita la sesión a 32 llamadas positivas. Aplaza ciertas consultas hasta disponer de un identificador. El verificador también exige el rechazo de una herramienta inexistente. [Time y Sequential Thinking](../automation/dot_cases.py) tienen comprobaciones adicionales de dominio.

Una llamada generada que falla bloquea la publicación. `SKIP` identifica una omisión. La cobertura positiva puede ser cero aunque el protocolo pase. Las anotaciones proceden del servidor y el aislamiento de CI no se traslada automáticamente al entorno del usuario.

### Persistencia de datos del servidor

El servidor puede guardar registros en disco o conservarlos solo durante una sesión. Esta prueba mide qué datos reaparecen después de cerrar el proceso y volver a iniciarlo.

El [planificador](../automation/persistence.py) busca una escritura con `readOnlyHint`, `destructiveHint` y `openWorldHint` explícitamente falsos, capaz de admitir un marcador, y hasta seis lecturas compatibles. Si no puede inferir el recorrido, informa `SKIP persistence`. Si lo inicia, cualquier incumplimiento bloquea la publicación.

| Sesión | Almacenamiento | Condición de aceptación |
| --- | --- | --- |
| 1. Escritura | Original | Verificar la ausencia inicial, escribir tres marcadores distintos y registrar contenido y relaciones. |
| 2. Reinicio | Original | Volver a leer los tres registros y comprobar las huellas y los vínculos. |
| 3. Control negativo | Vacío e independiente | Ningún marcador ni recurso original debe aparecer. |
| 4. Recuperación | Original | Recuperar los tres registros anteriores con sus relaciones, sin repetir escrituras. |

Cada sesión abre y cierra un proceso. El [verificador de relaciones](../automation/records.py) distingue enlaces dirigidos, referencias al padre y etiquetas compartidas. Las etiquetas acreditan agrupación. Si no hay relación inferible, `unavailable` limita la prueba a los registros. Cuando solo se obtienen metadatos, se pueden leer recursos anunciados por el servidor. El alcance es el reinicio del proceso, con un directorio de almacenamiento separado para el control.

## Catálogo, permisos y datos

La [landing](https://mcp-pack.automators.work/) se sirve desde Cloudflare Pages. Su [Worker](../marketplace/README.md) usa D1 para las sesiones y solicitudes del publicador. Las sesiones de GitHub vencen a los 30 minutos y el token se almacena cifrado. El autor controla el repositorio de destino. El mantenimiento de la web requiere desplegar los archivos de `site/` junto con el Worker para conservar la API. La memoria privada del agente no forma parte de esa base de datos.

El [flujo de catálogo](../.github/workflows/catalog.yml) admite ejecución manual, eventos de moderación y comprobaciones programadas cada 20 minutos. El indexador valida las sumas de los metadatos y agrupa las publicaciones propias por origen y subdirectorio. Genera descripciones en español a partir de identificadores, campos, enumeraciones y vocabularios de acciones y objetos. El [catálogo público](../site/catalog.json) ofrece una tarea de ejemplo y la web compone el prompt. La demo original tiene una ficha especial.

Para la comunidad, el responsable aprueba un commit mediante la aplicación o una solicitud en GitHub. El indexador comprueba el flujo fijado al convertidor, los trabajos requeridos y la procedencia de esa publicación. Una actualización del repositorio no concede aprobación automática a su nuevo commit. El respaldo estático de la web excluye las fichas comunitarias.

**El código se ejecuta con los permisos del proceso**, tanto al construir el servidor como al usarlo. Revisa procedencia, permisos y licencias antes de usarlo o redistribuirlo. Los argumentos del servidor figuran en texto claro en el manifiesto. Mantén secretos y datos reales fuera de argumentos publicados, código, ejemplos y contratos. El kit no añade las entradas reales de `--input` ni sus resultados a los objetos de memoria. Un programa de terceros puede tener su propio almacenamiento.

## Evidencia de ejecución

### Comparación en Dot con el orden invertido

El 16 de diciembre de 2026 se usaron dos CSV sintéticos con una clave `id`, filas reordenadas, un valor con una coma entre comillas y un registro con dos campos modificados. El control independiente comparó por clave y contó cada registro modificado una sola vez. De siete registros en v1 y nueve en v2, cuatro se mantuvieron iguales, dos cambiaron, tres se añadieron y uno desapareció.

Con el plugin 1.11.0, Dot pidió confirmar la comparación. Con 1.12.0, dos hilos nuevos recibieron los mismos archivos sin texto, primero en orden v1, v2 y después en orden v2, v1. Se comprobaron el orden de transferencia y las huellas de los dos archivos. En ambos hilos Dot informó que reutilizó la operación guardada, superó 12 pruebas originales y 3 adicionales, y devolvió 3 altas, 1 baja y 2 modificaciones. Seguir el orden de envío en el segundo hilo habría invertido las altas y bajas.

La actividad mostró dos índices y un objeto pertinente. En el primer hilo se observó la transferencia del objeto. En el segundo, la búsqueda mostró el mismo nombre con huella y el mismo tamaño. La interfaz no mostró una segunda transferencia del ZIP ni la salida completa de la CLI. Los ensayos se hicieron en una cuenta ya preparada. La [tabla de resultados](PRODUCTO.md#qué-se-comprobó-en-dot) incluye las pruebas con un único archivo.

### Elección y recuperación en dos hilos de Dot

El 16 de diciembre de 2026 dos hilos nuevos de la misma cuenta comenzaron con un saludo. El inventario privado contenía cinco operaciones, dos compatibles con la cabecera sintética `lote,recibidas,rechazadas`. Una sumaba las rechazadas y la otra restaba las rechazadas de las recibidas. En cada hilo se adjuntó solo un CSV con un nombre neutro.

1. El primer hilo encontró tres índices y ninguna rutina. Preguntó qué calcular y si debía recordarlo. Tras elegir las aceptadas y autorizar el guardado, devolvió **146** para cuatro filas, con 166 recibidas y 20 rechazadas. La actividad de Biblioteca mostró la creación y la solicitud de lectura del JSON de 718 bytes.
2. En el segundo hilo cambiaron el nombre del CSV, los datos y el número de filas. La Biblioteca devolvió tres índices y una rutina. La transferencia solicitada incluía el mismo archivo de decisión, con el mismo identificador de archivo, nombre con huella y tamaño. Dot devolvió **186** para cinco filas, con 213 recibidas y 27 rechazadas. No hubo otra pregunta ni mensajes de seguimiento en este hilo.

En ambos hilos Dot informó de tres pruebas originales y tres adicionales. En el segundo citó ocho caracteres de la huella, frente a los doce solicitados por la guía. La transferencia permitió cotejar el nombre completo. El historial visible permitió comparar las búsquedas y la transferencia de la rutina. La salida íntegra de `learn` y el ZIP de herramienta utilizado en el segundo hilo no quedaron visibles. La activación y el resultado se observaron en el cliente, y la ejecución detallada se verificó por separado.

Como control independiente se ejecutó el kit en Linux sin red con los mismos dos paquetes sintéticos y los mismos CSV. En directorios personales vacíos, el segundo CSV sin la preferencia produjo `ambiguous` y ningún resultado. Con el registro reconstruido, cuya huella coincidió con el nombre del archivo de Biblioteca, solo pidió el objeto elegido y terminó en `used`, `origin: memory` y `routine.status: applied` con 186.

### Cambio de orden de las columnas

El control usó seis filas sintéticas, una de ellas con una coma dentro de un campo entrecomillado. Se verificaron los seis archivos por SHA-256 y se comparó cada fila por nombre de columna. La suma independiente dio 336 recibidas y 30 rechazadas, es decir, 306 aceptadas.

En Linux AMD64 sin red, la versión anterior aplicó la rutina en un solo orden de los seis. Al invocar el MCP directamente, los seis devolvieron 306. El fallo se localizó en la selección y las pruebas del kit. Con 1.13.1 se recuperó la misma rutina en los seis órdenes, cada uno desde un directorio personal vacío. En cada ejecución se recuperó solo el objeto de la operación elegida, pasaron tres pruebas originales y tres adaptadas, y el resultado fue 306. Se conservaron los cuatro registros de la memoria de prueba.

La prueba en Dot se hizo por separado, con un solo CSV sin texto en cada hilo. El orden original era `lote,recibidas,rechazadas`. En 1.13.0, al cambiar a `rechazadas,lote,recibidas`, Dot pidió que se indicara la operación. Tras actualizar el plugin, un primer intento con el mismo archivo reordenado quedó sin resultado. Dot informó de que se había bloqueado la descarga del kit y usó una copia local cuya versión no se pudo verificar. Otro hilo con 1.13.1 también informó de un bloqueo de la descarga y se detuvo. No se contestó a ninguno de los dos. La versión del plugin que aparece en la cuenta no basta para identificar el kit ejecutado.

Con el plugin 1.13.2, otro hilo empezó con un saludo y recibió únicamente el mismo CSV reordenado. La actividad de Biblioteca mostró tres índices y cuatro registros de rutina. La transferencia final coincidió con el adjunto por identificador, tamaño y SHA-256. La búsqueda del paquete devolvió un único objeto cuyo nombre y tamaño coincidieron con los del control de aceptadas. Dot indicó que aplicó la rutina guardada, citó ocho caracteres de su huella e informó de tres pruebas originales y tres adicionales superadas. Respondió **306 unidades aceptadas** sin pedir otra indicación. La interfaz no mostró la salida completa de la CLI. El identificador completo de la rutina aplicada y el estado `applied` se comprobaron en el control independiente.

### Validación del kit en GitHub Actions

Las ejecuciones de [1.13.2](https://github.com/MauricioPerera/mcp-pack/actions/runs/49967714394) y [1.13.1](https://github.com/MauricioPerera/mcp-pack/actions/runs/49963709817) completaron cuatro trabajos cada una. En Linux AMD64 y ARM64 pasaron 92 pruebas de Python y 7 del selector por arquitectura. Cada entorno ejecutó sin red las seis permutaciones de tres columnas con una rutina del formato anterior, un directorio personal vacío por permutación y un solo objeto recuperado por caso. Se usaron muestras sintéticas del repositorio. También se verificó la asignación de versiones con los archivos en orden inverso y las columnas de uno de ellos reordenadas. Los otros dos trabajos recuperaron herramientas entre arquitecturas en ambos sentidos.

La [ejecución de la versión 1.13.0](https://github.com/MauricioPerera/mcp-pack/actions/runs/49946533281) completó cuatro trabajos. Cada arquitectura pasó 89 pruebas unitarias de Python, además de los ensayos sin conexión de elección, recuperación en otra sesión, cambio, revocación y asignación explícita de versiones. Dos trabajos adicionales verificaron la recuperación cruzada de herramientas entre AMD64 y ARM64.

La [ejecución de la versión 1.12.0](https://github.com/MauricioPerera/mcp-pack/actions/runs/49934037846) completó cuatro trabajos. En Linux AMD64 y ARM64 pasaron 78 pruebas unitarias de Python por arquitectura. Las pruebas sin red cubrieron la autoría, el guardado, la recuperación y el procesamiento de adjuntos. Los otros dos trabajos recuperaron en cada arquitectura herramientas guardadas en la otra.

La [prueba de varias entradas](../automation/learning.py) envió v10 antes de v2, usó cabeceras nuevas y comprobó las vías de adjunto nativo y selector. Bloqueó una huella incorrecta, una asignación ambigua y un intento de repetir la entrega. Entre dos servidores con los mismos esquemas, solo uno superó los casos conjuntos. Las [pruebas de asignación](../test_tables.py) también cubren tres entradas con CSV y TSV. Estas pruebas ejecutan el kit con datos sintéticos. La activación de las skills se observa en Dot.

### Paquetes publicados y revalidados

Las siguientes ejecuciones tienen trabajos nativos satisfactorios en las dos arquitecturas. La columna de cobertura cuenta herramientas con al menos una llamada positiva generada sobre el total anunciado. La evidencia corresponde a la revisión probada en cada ejecución.

| Ejecución | Cobertura por CPU | Qué quedó probado |
| --- | --- | --- |
| [Memory](https://github.com/MauricioPerera/memory-dot/actions/runs/49644675233) | 6 de 9 | Tres registros y dos enlaces dirigidos en cuatro sesiones. |
| [Notas SQLite](https://github.com/MauricioPerera/mcp-knowledge-server-dot/actions/runs/49644678206) | 4 de 6 | Tres registros y dos agrupaciones por etiquetas en cuatro sesiones. |
| [Unconventional Thinking](https://github.com/MauricioPerera/Unconventional-thinking-dot/actions/runs/49644676430) | 3 de 3 | Tres registros y dos referencias al padre en cuatro sesiones. |
| [Time](https://github.com/MauricioPerera/time-dot-b3573f3b/actions/runs/49631337150) | 3 de 3 | Consultas y conversiones horarias. |
| [Sequential Thinking](https://github.com/MauricioPerera/sequentialthinking-dot-94b79d1a/actions/runs/49631327953) | 1 de 1 | Historial de sesión y reinicio del contador. |
| [Calculator](https://github.com/MauricioPerera/mcp-calculator-dot/actions/runs/49651702859) | 0 de 101 | Publicación con protocolo validado, sin llamadas positivas generadas. |
| [Unit Converter](https://github.com/MauricioPerera/mcp-unit-converter-dot/actions/runs/49654234546) | 0 de 4 | Publicación con protocolo validado, sin llamadas positivas generadas. |
| [Diff Python](https://github.com/MauricioPerera/mcp-server-diff-python-dot/actions/runs/49656750600) | 0 de 1 | Publicación con protocolo validado, sin llamadas positivas generadas. |

Las cinco primeras ejecuciones revalidaron candidatos y omitieron `publish`. Las tres últimas sí publicaron. El [manifiesto histórico de Time](https://github.com/MauricioPerera/time-dot-ff747a86/blob/47c631e191e84a729db2472652e1b509f32c9c15/manifest.json) registra la recuperación de una dependencia en dos intentos. El generador `0.3.0` pasó de `mcp 2.3.0` a `1.30.0` al aplicar la restricción `>=1.0.0,<2` deducida de `uv.lock`.

La [prueba anterior de autoría y memoria](https://github.com/MauricioPerera/mcp-pack/actions/runs/49702818975) cubrió el guardado interrumpido, la selección ambigua y la recuperación cruzada con transferencias controladas.

### Comprobación del ejemplo de reservas

El 16 de diciembre de 2026 se ejecutó el ejemplo de intervalos con la [revisión 330f264 del proyecto](https://github.com/MauricioPerera/mcp-pack/tree/330f264bc107832d0712c4f0b8b7de02a1307cba) en Linux AMD64, sin red. Se usaron dos directorios `HOME` vacíos y una biblioteca temporal compartida mediante `--library`.

1. Al crear la herramienta, los tres casos de `tarea.json` fallaron con la plantilla. Tras implementar la intersección, los tres pasaron con el mismo contrato. Para A y B, `{"a":[540,600],"b":[580,630]}` devolvió `{"minutos":20}`. El kit confirmó el guardado con `persistence.status` igual a `verified`.
2. En el segundo entorno, `learn tarea.json --reuse-only` recuperó un objeto y devolvió `origin: memory`. Al mover el inicio de B al minuto 600, la llamada con `--input` devolvió `{"minutos":0}` y `origin: local`. Coincidieron las huellas del contrato, la implementación y el paquete.

Esta comprobación cubre la intersección y la recuperación desde un directorio. La selección de sala y estado se contrastó por separado con las cinco filas del [ejemplo de producto](PRODUCTO.md#la-primera-tarea-y-la-siguiente). La transferencia por la Biblioteca de Dot queda fuera de esta prueba.
