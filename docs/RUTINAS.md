# Memoria privada de rutinas de MCP Pack

Una herramienta guardada indica qué cálculo puede hacer el agente. Una rutina indica qué operación eligió la persona para una estructura de archivos. Dot puede recordar esa decisión al recibir otro CSV o TSV, incluso en una nube sin caché.

## Uso

1. Adjunta un archivo. Si dos herramientas pueden procesarlo y ninguna es la habitual, Dot puede preguntar «¿Quieres el saldo total o solo el saldo pendiente?».
2. Contesta «Solo el pendiente. Recuérdalo para estos archivos». El agente usa esa operación, comprueba el resultado MCP y guarda una decisión privada. Una elección sin permiso para recordar vale para esa entrega.
3. En otro hilo adjunta una tabla con las mismas columnas, en cualquier orden. Dot puede aplicar la decisión, recuperar el paquete fijado y volver a ejecutar las pruebas antes de entregar las filas.
4. Puedes pedir «Esta vez calcula el total», «En adelante usa el total» u «Olvida la elección para estas tablas». Si hay dudas sobre el alcance, el agente debe preguntar.

Los ejemplos suponen que el usuario ya tiene herramientas compatibles en su Biblioteca. Cada cuenta conserva sus propios paquetes. El plugin no trae datos ni decisiones de otras cuentas.

## Contrato del ejecutable

El [procedimiento de Dot](../LEARN.md#recordar-una-operación-o-cambiar-de-elección) utiliza `learn`. El agente transmite una búsqueda completa de la Biblioteca y materializa los adjuntos del mensaje actual. La consola compara las cabeceras, los esquemas y los ejemplos sin modelos, embeddings, servicios de similitud ni reglas por servidor.

| Acción | Comando o señal |
| --- | --- |
| Registrar la consulta | `learn --lookup -` acepta las páginas de la búsqueda por `mcp-pack-` o un objeto con dos consultas, `indexes` y `routines`. Cada una conserva su propia cadena de cursores. |
| Preparar las copias | Recuperar por ID `missingIndexes` y `missingRoutines`. Llamar a `learn` hasta `ready`. Para objetos que falten, usar exclusivamente `needs_objects`. |
| Ver candidatos | `learn --file datos.csv --attachment adjunto.json --choices`. Omite la preferencia durante la inspección y devuelve `choices` sin ejecutar las herramientas. |
| Elegir una vez | Añadir `--choose ID --reuse-only` a los argumentos de archivo sin `--choices`. Usar el identificador de la opción confirmada, nunca su posición en el inventario. |
| Recordar o cambiar | Usar `--remember ID --reuse-only`. La opción se registra después de una llamada satisfactoria. |
| Aplicar | `learn --file datos.csv --attachment adjunto.json --reuse-only`. Exigir `used`, `decision=reuse` y `routine.status=applied`. |
| Olvidar | Con una nueva consulta, `learn --forget-routine SHAPE` usa el `shapeSha256` del inventario. Crea una revocación privada sin tocar los paquetes. |
| Confirmar persistencia | Ante `save_routine`, guardar el JSON con el nombre original, descargarlo por ID a la bandeja y repetir `learn` sin datos. Solo `saved` con `persistence.status=verified` acredita la lectura de vuelta. |

La consulta caduca a los 30 minutos. El ejecutable puede inspeccionar varias veces y entregar las filas una sola vez. Los nuevos intentos de guardado no deben repetir la operación real. En caso de fallo, la respuesta del cálculo y el estado del guardado se informan por separado.

### Forma de los datos y roles

La huella de cada tabla nueva combina el separador y los nombres de columna ordenados tras recortar espacios y aplicar `casefold`. Se rechazan nombres vacíos y duplicados. La huella del conjunto incluye las repeticiones y prescinde del orden de adjuntar. Otro nombre de archivo, otros valores y otra cantidad de filas son válidos. Cambiar el separador, añadir, quitar o renombrar columnas requiere una nueva coincidencia.

El kit genera las pruebas en el orden del adjunto y mueve cada valor sintético junto con su columna. Para comprobar la huella de las pruebas reconstruye el orden de la decisión. El MCP recibe el archivo en el orden original de entrega, tras verificar los bytes y las pruebas. Una herramienta que depende de una posición fija puede fallar en estas pruebas antes de recibir las filas.

Las decisiones anteriores a 1.13.1 conservan su identificador. El kit contrasta las huellas antiguas con la cabecera y los ejemplos positivos del contrato verificado, sin generar permutaciones ni reescribir la Biblioteca. Si el orden antiguo no puede demostrarse, no se aplica esa decisión. Si dos decisiones activas de estructuras distintas coinciden tras cambiar el orden, se informa de un conflicto. Una elección puntual permite procesar el envío sin cambiar las preferencias.

Con varias tablas hay un argumento `--file` por entrada. Para guardar una serie numérica como `lista_v10.csv`, `lista_v2.csv`, el agente debe confirmar los campos de menor a mayor versión mediante `--roles base,actual`. Los roles explícitos prevalecen sobre la convención de `required`. Los nombres pueden cambiar si conservan una serie inequívoca. Sin esa evidencia, el motor pide confirmación. Para columnas distinguibles conserva la relación entre cada campo y su huella de cabeceras. Cada contrato debe proporcionar al menos dos ejemplos positivos de tabla adaptables.

### Registro e integridad

Cada archivo `mcp-pack-routine-<sha256>.json` es un registro canónico de tipo `mcp-pack/routine-v1`. Los [registros](../authoring/routines.py) son independientes de los índices de herramientas v1.

- `shapeSha256` identifica la estructura. `parents` enumera las decisiones de esa estructura que esta revisión reemplaza.
- `selection` fija el nombre de la operación, las huellas de paquete, implementación, contrato y objeto, el vínculo de las entradas y la huella de los ejemplos sintéticos con sus respuestas esperadas.
- La [selección](../authoring/routine_selection.py) comprueba esos valores, regenera los casos desde el contrato y verifica el comportamiento real por MCP. Los ejemplos generados miden compatibilidad. El propósito lo confirma la persona.
- Una revocación tiene `selection=null`. El ejecutable ignora las revisiones sustituidas. Dos decisiones simultáneas exigen aclaración. La hora, el nombre de archivo y el orden de descarga no rompen empates.
- Un cambio de huella, una versión ausente, una cadena incompleta o pruebas fallidas bloquean la aplicación. El agente puede solicitar una elección nueva. Una decisión explícita para un solo envío no cambia la preferencia.

El registro omite nombres de archivos, valores, filas, rutas, mensajes, credenciales y resultados reales. Conserva identificadores de operaciones y campos del contrato. Olvidar revoca la elección y conserva las revisiones anteriores para que no vuelvan a estar vigentes al mezclar índices antiguos. El usuario controla los archivos de su Biblioteca. Las huellas detectan cambios en los bytes y no sustituyen la confianza en el origen.

## Límites y verificación

La preferencia solo dirige cálculos locales de tablas dentro del flujo de adjuntos de `learn`. No concede permisos para publicar, escribir en servicios externos ni programar acciones. Dot interpreta el lenguaje y decide si abre la skill. Una búsqueda remota suministrada por el cliente carece de firma. La memoria de rutinas no cambia la disponibilidad de un adjunto nativo para el chat.

Las [pruebas unitarias](../test_routines.py) cubren integridad, lecturas parciales, elecciones cruzadas, revocación y fallos. El [ensayo en Linux sin red](../automation/learning.py) crea dos MCP con la misma interfaz, guarda una elección, recupera un único objeto en otro entorno y comprueba las alternativas. También verifica listas de registros y versiones con orden de llegada inverso. La Biblioteca de este ensayo es simulada. La prueba del cliente se evalúa por separado.
