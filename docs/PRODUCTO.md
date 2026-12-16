# Documento de producto de mcp-pack

16 de diciembre de 2026. [Código de referencia](https://github.com/MauricioPerera/mcp-pack/tree/330f264bc107832d0712c4f0b8b7de02a1307cba) y [especificación técnica](ESPECIFICACION.md).

**mcp-pack permite usar herramientas desde GitHub y conservar las que un agente crea para tareas recurrentes.** El usuario explica qué necesita. El agente puede ejecutar un paquete existente o, si la tarea lo justifica, definir una herramienta, probarla y recuperarla en otra sesión.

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

Para distinguir una reutilización de un cálculo nuevo, comprueba qué paquete eligió Dot, qué pruebas pasó y si conserva las huellas originales.

### Trabajar con un archivo sin instrucciones adicionales

En un hilo de Dot con nube Linux, adjunta una o varias tablas CSV o TSV en un mismo mensaje sin texto. Si no hay otra tarea pendiente, Dot puede iniciar **Procesar archivo** automáticamente. El kit busca una operación guardada compatible con todo el lote y la verifica con ejemplos antes de entregarle las filas. El usuario no tiene que seleccionar índices, cifrar los archivos ni elegir una herramienta.

Para una serie de versiones, conserva el mismo nombre base y añade un sufijo como `_v1` o `_v2`. Si las cabeceras no distinguen las entradas, el kit asigna las versiones de menor a mayor en el orden de entradas obligatorias del contrato. El resultado permite revisar la asignación. Si queda más de una posibilidad se pide aclarar el orden o el objetivo.

El archivo se identifica por el adjunto de ese mensaje, aunque otra tabla tenga el mismo nombre. Se admiten herramientas que reciben listas de registros y herramientas que leen el CSV como texto cuando sus ejemplos guardados permiten comprobar la compatibilidad. Ante una discrepancia de identidad o de contenido el proceso se detiene.

Para separar la consulta de la entrega, inicia **Procesar archivo** y espera a que el kit valide la memoria. Los clientes con la vista integrada permiten pulsar **Elegir archivo**. En el resto se usa el clip del mismo hilo. El botón de la ficha general de ChatGPT prepara el mensaje en un chat nuevo que puede tener herramientas diferentes de las de Dot.

Dot decide qué skill abrir. Si el cliente necesita una indicación, se puede elegir **MCP Pack · Procesar archivo** con `@`. El adjunto nativo está disponible para el chat desde el envío. Para trabajo con requisitos de confidencialidad adicionales se conservan las modalidades de entrega protegida.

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

## Cómo evaluar el producto

| Pregunta | Evidencia suficiente |
| --- | --- |
| ¿Funcionó desde cero? | Un entorno compatible obtiene el paquete, descubre sus herramientas y completa una petición sin instalar dependencias en destino. |
| ¿Se resolvió la tarea correcta? | Las pruebas distinguen las reglas relevantes y una comprobación independiente coincide con la respuesta. |
| ¿Se reutilizó una herramienta? | Una sesión limpia recupera el índice y los objetos necesarios. Coinciden las huellas originales y pasan los casos nuevos y los anteriores. |
| ¿Quedó guardada? | Los objetos y después el índice se leen de vuelta desde el destino privado. Si el guardado falla, se comunica por separado del resultado. |
| ¿Se publicó una actualización? | El mismo artefacto supera las pruebas en ambas arquitecturas y hay un commit de publicación en la URL existente. Una comprobación sin cambios no cuenta como actualización. |

El [catálogo de referencia](https://github.com/MauricioPerera/mcp-pack/blob/330f264bc107832d0712c4f0b8b7de02a1307cba/site/catalog.json) contiene **10 fichas y 135 nombres de herramientas**. Nueve fichas corresponden a paquetes generados y una a la demo inicial. Estas cifras miden el inventario. La [evidencia de pruebas](ESPECIFICACION.md#evidencia-de-ejecución) indica qué operaciones se ejecutaron.

## Alcance y límites

- El destino necesita una consola Linux compatible y permiso para ejecutar archivos. La descarga del kit, las transferencias privadas y la publicación requieren acceso a sus respectivos servicios. Las operaciones locales pueden funcionar sin red una vez preparados los archivos.
- El agente aporta la interpretación y el código nuevo. El kit realiza la selección por esquemas y ejemplos, sin embeddings ni llamadas a otro modelo. La selección automática de la skill depende del cliente.
- Si faltan permisos, datos decisivos o una forma de distinguir dos candidatos, el agente debe explicar qué falta. La ausencia de acceso a una biblioteca no demuestra que esté vacía.
- La memoria de herramientas, los datos que guarda un servidor y el catálogo público tienen ciclos independientes. Guardar una herramienta privada no autoriza su publicación.
- Queda por verificar la importación del ZIP en una cuenta de Dot completamente nueva y la selección espontánea de la skill en esa cuenta. La descarga del archivo y la ejecución del kit se pueden comprobar por separado.
