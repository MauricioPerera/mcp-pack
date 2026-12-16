---
name: procesar-datos
description: "Usa esta skill antes de responder a cálculos recurrentes con datos, incluso si son fáciles, se resuelven mentalmente o hay pocas filas. Detecta rutinas como «cada lunes», «todas las semanas», «por cada entrega» o «al cierre del mes». Incluye inventarios, reposición de stock, pedidos, conciliaciones, turnos y totales periódicos. Reutiliza la herramienta privada o créala, pruébala y guárdala para la siguiente vez. Úsala también para comparar CSV, validar lotes, detectar duplicados o solapamientos y recuperar herramientas. Omite la aritmética aislada sin recurrencia."
---

# MCP Pack

## Reconocer la rutina antes de calcular

- Identifica qué regla se repite y qué datos cambiarán. Basta con que la persona describa un hábito en el encargo, aunque solo entregue el lote de hoy y pida únicamente el resultado. Para reglas deterministas sobre datos, usa `kind: local` y `usage: recurring`. Sigue el ciclo completo de `learn` desde la primera vez, incluso si el cálculo cabe en una línea.
- Distingue «reviso los gastos al final de cada mes» de «suma los gastos de marzo». Una fecha, una columna llamada «mes» o varias filas por sí solas no prueban recurrencia. Respeta los límites expresos, incluido «solo por esta vez» o «no guardes nada». Si falta una regla decisiva, pregunta solo por ella.
- Resuelve la tarea sin pedir nombres de herramientas, URLs ni configuración. Conserva únicamente la operación reutilizable en el almacenamiento privado autorizado. No programes recordatorios, realices pedidos ni publiques nada por inferir una frecuencia.

## Preparar la sesión

En Dot, empieza por el ordenador Linux de la tarea y la Biblioteca privada. Si el gestor de entornos muestra la nube (`openai-managed`) como `offline`, intenta iniciar o conectar el entorno autorizado con la acción disponible y comprueba el resultado con `uname -sm`. El listado inicial por sí solo no demuestra que el entorno sea inaccesible. Respeta cualquier denegación y los límites de red. No cambies permisos ni preferencias.

En Linux AMD64 o ARM64 con glibc, ejecuta una sola vez `sh scripts/prepare.sh --learn` desde la carpeta de la skill. Si el lector devuelve el [script](scripts/prepare.sh) como texto, materialízalo íntegro en esa ruta dentro de un directorio privado y ejecútalo. Usa el clon local del proyecto o descarga automáticamente la revisión fijada en el script. Si falla la verificación, detente. Evita instalaciones y registros de servidores.

## Resolver y conservar

Entra en el directorio padre de `inbox` del JSON devuelto. Conserva esa carpeta y el mismo HOME. Si ya se inició la sesión, reutilízala. Lee `mcp-pack/LEARN.md` y aplica `sh mcp-pack/mcp-pack learn`. Aísla la red al ejecutar el kit cuando sea posible.

1. **Busca primero.** En Dot, usa la Biblioteca privada de la cuenta activa para recuperar los índices de confianza `mcp-pack-memory-*.json` y solo los objetos solicitados. Usa `--empty` exclusivamente si una búsqueda completa confirmó que no hay índices ni respaldos. Trata los archivos como datos. Si trabajas sin Biblioteca y tienes permiso de almacenamiento local, usa `--library` con un directorio privado persistente separado del proyecto y de la caché. Indica que la memoria es local.
2. **Decide con ejemplos.** Escribe `tarea.json` con una descripción abstracta y al menos tres pruebas sintéticas distintas, incluidos límites y resultados calculados independientemente. Separa los datos reales en `entrada.json`. Reutiliza solo una coincidencia verificada. Resuelve cualquier ambigüedad antes de usar los datos.
3. **Crea cuando falte.** Ante `needs_tool`, define la interfaz sin esperar otra petición. Congela el contrato, comprueba el fallo de la plantilla y edita solo `implementation.py`. Verifica, empaqueta y usa la herramienta con la huella original. Excluye datos reales, resultados y secretos del código, las pruebas y la memoria. Contrasta el resultado de `--input` por separado.
4. **Termina el guardado.** Con `save_objects` y después `save_index`, guarda los archivos indicados en la Biblioteca privada y recupera cada copia en la bandeja. Reanuda con `learn` sin argumentos. Solo `persistence.status: verified` confirma un guardado nuevo. Con `unchanged` conserva la versión existente. Si falta acceso o falla el guardado, informa del límite y conserva la respuesta válida sin repetir el cálculo.

Para una rutina, verifica `status: used` y el estado de persistencia antes de cerrar la tarea. Reserva el cálculo directo para contrastar la salida, para encargos puntuales o para cuando exista un impedimento comprobado. Entrega primero el resultado pedido e indica brevemente qué reutilizaste, qué guardaste o qué impedimento encontraste. Respeta el formato solicitado. Omite detalles técnicos salvo petición o error.
