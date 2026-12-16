# Entregar un lote después de consultar la memoria

Usa esta modalidad cuando quieras que las filas sigan fuera del alcance de Dot hasta que consulte su memoria privada. Hace falta al menos un índice de confianza. Para iniciar una biblioteca vacía prepara primero la herramienta con ejemplos sintéticos.

## Un mensaje cifrado

Usa esta opción cuando el agente ya tiene una herramienta compatible en su Biblioteca. El kit la recupera y comprueba dentro de un mismo turno. Si faltan permisos, memoria o una operación que pase las pruebas, conserva el archivo cifrado.

1. Guarda y abre el [HTML del emisor](https://github.com/MauricioPerera/mcp-pack/raw/refs/heads/main/integrations/lote-privado.html) en tu equipo. Selecciona las copias originales de **todos** tus índices privados `mcp-pack-memory-*.json` y un archivo UTF-8 de hasta 2 MiB. El equipo que cifra debe ser de confianza.
2. Pulsa **Cifrar para Dot**. Describe la tarea y pega el mensaje cifrado en el mismo envío. Para evitar errores al transcribir, usa **Adjuntar el lote como archivo**. Descarga el TXT cifrado, adjúntalo y añade solo la referencia que muestra la página. Conserva el original fuera del hilo.
3. Comprueba que la actividad del hilo muestre la búsqueda privada y la recuperación de los índices. Verifica que `lookup.envelopeSha256` coincide con la huella mostrada por el emisor, que la decisión fue `reuse` y que aparecen `used` y `consumed`.

Desde un equipo Linux también puedes ejecutar lo siguiente. Comparte solo el valor de `message`.

```sh
sh mcp-pack gate --seal --library /ruta/privada/indices --data /ruta/privada/lote.csv
```

Los argumentos JSON deben coincidir con el esquema de la operación. Se admite texto para una herramienta con un único campo de texto. Para una tabla CSV o TSV con encabezados, la herramienta debe recibir un solo campo de tipo lista de registros. El kit compara cada encabezado con los campos sin distinguir mayúsculas ni acentos. También admite la última palabra de un encabezado cuando identifica un campo simple y único. Usa JSON si la correspondencia no es clara.

**Límites de confianza.** El cifrado depende de que el contenido de los índices sea privado y difícil de reconstruir. Toda persona con copias idénticas puede descifrar el lote, incluso fuera del kit. La caducidad de 30 minutos la aplica el cliente. El bloqueo de un segundo uso se conserva en el mismo almacén y no se comparte entre nubes independientes. El resultado de una operación puede incluir datos del archivo. Usa únicamente herramientas de confianza y comparte solo los datos imprescindibles.

## Dos mensajes con comprobante previo

1. [Guarda el emisor en tu equipo](https://github.com/MauricioPerera/mcp-pack/raw/refs/heads/main/integrations/lote-privado.html) y abre el HTML local con un navegador moderno. Funciona sin conexión. Mantén el emisor y el archivo en un equipo o cuenta que Dot no pueda leer ni controlar.
2. Selecciona las copias originales de **todos** tus índices `mcp-pack-memory-*.json`. También puedes pegar el nombre y el texto exactos desde la vista previa de la Biblioteca. El emisor valida sus huellas. Selecciona el CSV, TSV, JSON o texto local, de hasta 8 MiB en UTF-8.
3. Pulsa **Generar referencia**. Deja abierta la pestaña. En un hilo independiente, describe la tarea y pega únicamente la línea que comienza por «Lote protegido». Conserva las filas, la ruta y el archivo fuera del hilo, de su Biblioteca y de las carpetas compartidas.
4. Confirma en la actividad del hilo que hubo una búsqueda nueva de `mcp-pack-memory-` en Biblioteca y que se recuperaron los índices. Si la actividad falta o hay discrepancias, cancela el lote. El mensaje de Dot por sí solo no confirma esa búsqueda.
5. Pega el comprobante completo `RC1-…` y pulsa **Comprobar y abrir**. La página abre el archivo tras validar la respuesta. Revisa las filas y envíalas al mismo hilo. El último paso lo controla el emisor. Cierra el lote cuando termines.

Cada referencia dura 30 minutos y admite un intento. Si un comprobante falla, una página está incompleta o cambió el inventario, comprueba los archivos y genera otra referencia. Mantén en privado los índices y los comprobantes. El emisor no tiene servicio remoto, historial ni almacenamiento persistente. Si copias los datos, tu sistema puede conservarlos en el portapapeles.

### Desde un proceso de confianza

En un equipo Linux del emisor con el kit, guarda los índices en un directorio privado, separado del archivo de datos. Desde la raíz del proyecto ejecuta lo siguiente.

```sh
sh mcp-pack gate --library /ruta/privada/indices --data /ruta/privada/lote.csv
```

El proceso imprime una línea JSON con `status=sealed`, `batch` y `expiresIn`. Envía al hilo solamente la tarea y «Lote protegido » seguido de `batch`. Mantén el proceso abierto. Tras comprobar la actividad de Biblioteca, escribe en stdin el comprobante y un salto de línea. Con `status=released`, el campo `data` contiene el texto destinado a ese hilo. Comprueba que `lookupId` y `snapshotSha256` coincidan con la ejecución posterior.

Al integrarlo en un cliente, conserva la relación entre proceso, referencia e hilo fuera del agente. Envía la segunda línea solo al destinatario original. Con cualquier error, cierre, espera agotada o cambio de hilo, descarta la entrega. Evita registrar stdin, stdout o el texto del lote. El receptor nunca necesita la ruta del archivo.

### Qué se comprueba en la entrega en dos mensajes

- El agente recibe una referencia aleatoria. Si omite el procedimiento y pide el archivo, el emisor conserva los datos.
- El [kit del receptor](../LEARN.md#cuando-recibes-un-lote-protegido) exige la búsqueda, el conjunto exacto de índices y sus huellas. El emisor verifica un comprobante ligado a la referencia y al identificador de consulta. Un listado de nombres, una captura del estado `ready` o un comprobante de otro lote resultan insuficientes.
- El comprobante acredita conocimiento de los bytes privados. Una caché idéntica permite calcularlo. Para confirmar una consulta remota nueva, el emisor debe verificar de forma independiente la actividad del proveedor. La protección depende de que los índices sean privados y de que Dot carezca de otra vía de acceso a los datos.
- La entrega termina cuando compartes las filas. Para comprobar la reutilización posterior, revisa que `verified` y `used` lleven el mismo `lookup.id` del comprobante y que la consulta termine en `consumed`. Ese seguimiento se describe en la [especificación](ESPECIFICACION.md#entrega-de-lotes-protegidos).
