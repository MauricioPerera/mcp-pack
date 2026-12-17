# Documento de producto de mcp-pack

16 de diciembre de 2026, Ciudad de México. [Código de referencia 9a32a4a](https://github.com/MauricioPerera/mcp-pack/tree/9a32a4ad14a53bee129fc472ec9246a6a3a42e99) y [especificación técnica](ESPECIFICACION.md).

**mcp-pack permite ejecutar servidores MCP desde GitHub y conservar herramientas privadas para tareas recurrentes.** El agente puede crear una operación a partir de ejemplos, comprobarla y recuperarla en una sesión nueva. Con el plugin de Dot 1.13.2 y una operación compatible ya guardada, el usuario puede repetir la tarea adjuntando uno o varios CSV o TSV en un mensaje sin texto.

MCP significa [Model Context Protocol](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports). En mcp-pack, un cliente inicia el programa que ofrece las herramientas y se comunica con él de forma local. El paquete reúne ese cliente, el servidor y los componentes necesarios para ejecutarlos en Linux.

## El problema que resuelve

Quien revisa reservas cada viernes necesita saber qué reuniones se cruzan y cuántos minutos comparten. Al empezar otra sesión en la nube, puede haber perdido el programa que resolvió el cálculo anterior. Volver a escribirlo obliga a verificar otra vez las reglas. Registrar un servidor por tarea también requiere mantener la configuración de cada entorno.

mcp-pack ofrece dos formas de empezar. Para una operación conocida, el [catálogo](https://mcp-pack.automators.work/#catalogo) proporciona el paquete y una petición de ejemplo. Para trabajar con datos propios, el [plugin de Dot](https://mcp-pack.automators.work/#dot) permite pedir la tarea directamente. La [disponibilidad de la integración](https://learn.chatgpt.com/docs/dots) depende de la cuenta y de las capacidades del agente.

## La primera tarea y la siguiente

> Cada viernes reviso las reservas del lunes. ¿Qué reservas confirmadas se solapan en la misma sala y por cuántos minutos? Si una termina cuando empieza otra, no hay conflicto.

| ID | Sala | Inicio | Fin | Estado |
| --- | --- | --- | --- | --- |
| A | Atlas | 09:00 | 10:00 | Confirmada |
| B | Atlas | 09:40 | 10:30 | Confirmada |
| C | Atlas | 10:30 | 11:00 | Confirmada |
| D | Luna | 09:15 | 10:00 | Confirmada |
| E | Atlas | 09:30 | 10:00 | Cancelada |

**El único conflicto es entre A y B.** Coinciden en Atlas durante 20 minutos, de 09:40 a 10:00. B y C solo se tocan. D está en otra sala y E está cancelada.

1. **Importa el plugin una vez.** Descarga [MCP Pack para Dot](https://github.com/MauricioPerera/mcp-pack/raw/refs/heads/main/integrations/mcp-pack.zip) y guarda el ZIP sin descomprimirlo. En [Plugins de ChatGPT](https://chatgpt.com/plugins), elige «Añadir archivo ZIP» si tu cuenta [admite la importación](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt). Activa MCP Pack si se solicita.
2. **Pega el ejemplo en una conversación con Dot.** La skill [procesar-datos](../.agents/skills/procesar-datos/SKILL.md) indica al agente cómo consultar su inventario privado y probar candidatos con datos ficticios. Si ninguno sirve, la repetición semanal justifica crear y probar una herramienta.
3. **Comprueba las parejas y los minutos.** Contrasta la respuesta de Dot con el resultado esperado. Para conservar la herramienta, Dot guarda el paquete compacto y el índice en la Biblioteca privada y vuelve a leerlos.
4. **Repite la tarea con un cambio.** Si B empieza a las 10:00 y el resto queda igual, el resultado esperado es cero conflictos. En otra nube, la prueba de reutilización consiste en recuperar la herramienta, contrastar sus huellas y aplicar las reglas sin reconstruirla.

La primera vez conviene explicar la regla de negocio y dar un ejemplo del resultado esperado. Cuando la operación ya está guardada, Dot puede reconocer el siguiente lote sin que el usuario recuerde el nombre de la herramienta. La frecuencia indicada describe la tarea. No programa ejecuciones.

### Adjuntar archivos sin repetir la consigna

**Un archivo.** En un hilo de Dot con nube Linux y acceso a la Biblioteca privada, adjunta el CSV o TSV sin texto. Si no hay otra consigna pendiente, Dot puede iniciar **Procesar archivo**. El kit identifica el adjunto del mensaje actual y comprueba la operación con ejemplos antes de entregarle las filas. Se admiten tablas como texto y listas de registros.

**Varios archivos.** Adjúntalos juntos. El kit busca una sola operación que acepte el conjunto completo. Para distinguir versiones de la misma tabla, usa un nombre común y sufijos como `_v1` y `_v2`. Si las cabeceras no bastan, el kit asigna las versiones de menor a mayor a las entradas obligatorias en el orden declarado por el autor. El orden de subida puede ser cualquiera.

**Si falta información.** Cuando faltan ejemplos, no hay una operación compatible o quedan varias asignaciones posibles, el flujo pide aclarar el objetivo o el orden. El agente puede crear una herramienta a partir de una tarea explícita. Los adjuntos solos sirven para reutilizar una operación existente.

**Si quieres consultar primero.** Inicia **Procesar archivo** y espera a que la memoria esté lista. Usa **Elegir archivos** si el cliente muestra el selector o el clip del mismo hilo. Un adjunto nativo está disponible para el chat desde el envío. Para retener los datos fuera del hilo hasta verificar la consulta, sigue la [guía de lotes protegidos](LOTE-PROTEGIDO.md).

Dot decide qué skill abrir. Si necesita una indicación, elige **Procesar archivo** en el menú de MCP Pack con `@`. El kit hace la selección y ejecuta las comprobaciones sin pedir al usuario que elija índices, copie comandos o cifre los archivos.

### Elegir una vez entre operaciones compatibles

Si el mismo archivo permite calcular tanto las unidades aceptadas como las rechazadas, la cabecera por sí sola no indica cuál interesa. Dot puede preguntar, aplicar la respuesta una vez o, si se lo pides, [recordarla en la Biblioteca privada](RUTINAS.md). Al adjuntar otro lote con las mismas columnas en cualquier orden y el mismo separador, verifica la misma operación y muestra el resultado junto con el identificador de la rutina. Una regla nueva o una interpretación distinta del archivo requiere confirmación. Se puede olvidar la preferencia sin borrar las herramientas.

## Quién hace qué

| Participante | Responsabilidad |
| --- | --- |
| Persona que pide la tarea | Define las reglas relevantes, aporta los datos y decide si desea conservar una herramienta o publicar código. |
| Dot u otro agente compatible | Interpreta el encargo, prepara ejemplos, resuelve ambigüedades, escribe la lógica si hace falta y contrasta el resultado. |
| mcp-pack | Comprueba contratos y paquetes, ejecuta pruebas por MCP, compara candidatos y verifica las copias recuperadas. |
| Autor de un servidor | Elige un origen que pueda redistribuir, revisa los permisos y conserva el repositorio público del paquete. |
| Responsable del catálogo | Revisa las solicitudes de la comunidad, aprueba una revisión concreta y puede retirar su ficha. |

## Qué recibe cada usuario

**Para usar una herramienta publicada**, el agente clona el repositorio del paquete en Linux, comprueba la integridad y llama al servidor por entrada y salida estándar (`stdio`). GitHub distribuye archivos. El proceso se ejecuta en el entorno del agente. Basta con el paquete compatible. El usuario puede omitir el plugin y ejecutar el servidor sin instalar dependencias, montar FUSE ni registrarlo en el cliente.

**Para resolver una tarea propia**, el agente decide si resuelve la tarea directamente, reutiliza una capacidad, crea otra o necesita más información. La [memoria privada](../MEMORY.md) conserva herramientas verificadas con sus contratos y ejemplos sintéticos. Cada cuenta empieza con su propio inventario. Un clon del proyecto público no contiene las herramientas personales de otros usuarios.

**Para publicar un servidor**, el autor abre [Publica tu MCP](https://mcp-pack.automators.work/#publicar), inicia sesión con GitHub, autoriza la aplicación y aporta la URL de un repositorio público de su cuenta personal. GitHub Actions prepara y valida el paquete en Linux AMD64 y ARM64. Los cambios pertinentes se publican en el mismo destino. Aparecer en la colección comunitaria requiere una aprobación aparte.

## Qué se comprobó en Dot

Las pruebas se hicieron con datos ficticios, en hilos independientes de una misma cuenta con el plugin y herramientas privadas ya disponibles. Cada envío inicial contenía solo los adjuntos. Para guardar una rutina se respondió a la pregunta de Dot en el primer hilo. No se nombró la herramienta ni se eligió el plugin manualmente.

| Plugin | Envío | Resultado observado |
| --- | --- | --- |
| 1.10.1 | Un inventario | Dot recuperó la operación de reposición y calculó 10 cajas. |
| 1.11.0 | Un archivo de reservas | Identificó los seis cruces y sus duraciones. Una prueba anterior de inventario había usado el mismo nombre de archivo. |
| 1.11.0 | Dos versiones de un catálogo | Pidió confirmación. El hilo terminó sin resultado ni evidencia de ejecución. |
| 1.12.0 | Primero v1 y luego v2 | Comparó de v1 a v2 y obtuvo 3 altas, 1 baja y 2 modificaciones. |
| 1.12.0 | Primero v2 y luego v1 | Identificó v1 como base y devolvió los mismos recuentos sin pedir aclaraciones. |
| 1.13.0 | Un CSV con dos operaciones posibles | Preguntó cuál usar. Al pedirle recordar las unidades aceptadas, devolvió 146 y guardó la elección. |
| 1.13.0 | Otro CSV con las mismas columnas en otro hilo | Recuperó la rutina sin otra indicación y devolvió 186 unidades aceptadas. |
| 1.13.0 | Mismos datos con las columnas en otro orden | Con el orden original devolvió 306 aceptadas. Al mover la última columna al principio, pidió elegir la operación. |
| 1.13.1 | CSV reordenado, con descarga del kit bloqueada | Un hilo usó una copia local de versión desconocida y volvió a preguntar. Otro se detuvo al no poder verificar el kit. |
| 1.13.2 | El mismo CSV reordenado en un hilo nuevo | Dot aplicó la rutina anterior y devolvió 306 unidades aceptadas, sin pedir la operación. |

**Qué recuerda la [rutina](ESPECIFICACION.md#elección-y-recuperación-en-dos-hilos-de-dot).** Dos operaciones admitían las mismas columnas. El primer hilo pidió elegir. El segundo recibió únicamente otro CSV y usó la preferencia guardada para calcular el resultado nuevo.

**Qué cambia al mover una columna.** La prueba con Dot movió la última columna al principio. La [prueba independiente de los seis órdenes](ESPECIFICACION.md#cambio-de-orden-de-las-columnas) comprobó que la misma rutina devuelve el mismo resultado en todos ellos.

**Por qué importa invertir el envío.** De v1 a v2 el catálogo creció de 7 a 9 registros. Compararlo al revés habría dado 1 alta y 3 bajas. El total de seis cambios era igual en ambos sentidos. La [comprobación de las versiones](ESPECIFICACION.md#comparación-en-dot-con-el-orden-invertido) distingue los dos resultados.

## Cómo evaluar el producto

| Pregunta | Evidencia suficiente |
| --- | --- |
| ¿Funcionó desde cero? | Un entorno compatible obtiene el paquete, descubre sus herramientas y completa una petición sin instalar dependencias en destino. |
| ¿Se resolvió la tarea correcta? | Las pruebas distinguen las reglas relevantes y una comprobación independiente coincide con la respuesta. |
| ¿Se reutilizó una herramienta? | Una sesión limpia recupera el índice y los objetos necesarios. Coinciden las huellas originales y pasan los casos nuevos y los anteriores. |
| ¿Quedó guardada? | Los objetos y después el índice se leen de vuelta desde el destino privado. Si el guardado falla, se comunica por separado del resultado. |
| ¿Se recordó una elección? | Con los mismos datos existe un empate sin la rutina. Tras recuperar la decisión guardada en otro hilo, coinciden su identidad, la operación y el resultado independiente. |
| ¿Se publicó una actualización? | El mismo artefacto supera las pruebas en ambas arquitecturas y hay un commit de publicación en la URL existente. Una comprobación sin cambios no cuenta como actualización. |

El [catálogo de referencia](https://github.com/MauricioPerera/mcp-pack/blob/7bd91f26bfe64453b9d4338e500b92b60dd405ed/site/catalog.json) contiene **10 fichas y 135 nombres de herramientas**. Nueve fichas corresponden a paquetes generados y una a la demo inicial. Estas cifras miden el inventario. La [evidencia de pruebas](ESPECIFICACION.md#evidencia-de-ejecución) indica qué operaciones se ejecutaron.

## Alcance y límites

- El destino necesita una consola Linux compatible y permiso para ejecutar archivos. La descarga del kit, las transferencias privadas y la publicación requieren acceso a sus respectivos servicios. Las operaciones locales pueden funcionar sin red una vez preparados los archivos.
- El agente aporta la interpretación y el código nuevo. El kit realiza la selección por esquemas y ejemplos, sin embeddings ni llamadas a otro modelo. La selección automática de la skill depende del cliente.
- Si faltan permisos, datos decisivos o una forma de distinguir dos candidatos, el agente debe explicar qué falta. La ausencia de acceso a una biblioteca no demuestra que esté vacía.
- La memoria de herramientas, los datos que guarda un servidor y el catálogo público tienen ciclos independientes. Guardar una herramienta privada no autoriza su publicación.
- Queda por comprobar el recorrido completo en una cuenta nueva de Dot, desde importar el ZIP con la Biblioteca vacía hasta crear, guardar y reutilizar la primera herramienta en otro hilo. Los ensayos actuales tampoco miden con qué frecuencia se activará la skill en otras cuentas.
