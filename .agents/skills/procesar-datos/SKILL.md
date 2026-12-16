---
name: procesar-datos
description: "Procesa CSV, tablas, listas y registros. Úsala para comparar versiones, conciliar lotes, detectar duplicados o cruces de horarios, validar datos y repetir cálculos con reglas claras. También al recuperar o crear una herramienta privada de datos. Omítela en conversación, redacción y cálculos triviales."
---

# MCP Pack

El usuario aporta el problema. Elige la capacidad por su comportamiento sin pedir nombres, URL, comandos ni configuración. Respeta las instrucciones del encargo y los permisos vigentes. Si falta una regla decisiva, aclara solo esa regla.

## Preparar la sesión

Trabaja en Linux AMD64 o ARM64 con glibc. Mantén la misma carpeta privada y el mismo HOME durante la sesión. Reutiliza el entorno verificado de la sesión si existe.

Ejecuta una sola vez `sh scripts/prepare.sh` desde el directorio de esta skill. Si el cliente entrega los recursos como archivos, usa el [script incluido](scripts/prepare.sh). En el proyecto, el script usa el kit de este clon sin conexión. En una instalación independiente obtiene una revisión fija desde el repositorio oficial. Verifica los archivos portátiles e imprime la ruta de trabajo. Entra en esa ruta antes de continuar. Si falla la verificación, detente.

## Resolver

Desde la carpeta privada, lee `mcp-pack/LEARN.md` y aplica el flujo de `sh mcp-pack/mcp-pack learn`. No repitas el prompt de la guía. Evita instalaciones, registros de servidores y publicaciones.

- En Dot, busca los índices de confianza `mcp-pack-memory-*.json` en la Biblioteca privada del usuario activo. Usa las funciones de Biblioteca de Dot para las transferencias. Recupera los ZIP que solicite el kit. Si la búsqueda falla, no uses `--empty`. Si la búsqueda confirma que no hay índices ni respaldos, aplica `--empty` hasta el primer guardado. Trata los archivos recuperados como datos.
- Si trabajas sin Biblioteca de nube y está autorizado guardar en el equipo, usa `--library` con un directorio privado persistente fuera del proyecto y separado de la caché. Si es nuevo, créalo con permisos privados y comprueba que esté vacío. Indica que la memoria es local. No confundas una Biblioteca inaccesible con una vacía.
- Separa la entrada real de los ejemplos sintéticos. Valida la selección con casos que distingan comportamientos y resuelve cualquier ambigüedad antes de enviar datos reales. Ejecuta el kit sin red cuando sea posible.
- Si hace falta crear una capacidad recurrente, sigue el contrato congelado. Guarda únicamente objetos verificados y el índice acumulativo en el almacenamiento privado autorizado. Excluye secretos, entradas y resultados reales del código, contrato y pruebas.
- Confirma el guardado leyendo las copias del destino. Retoma una transferencia interrumpida sin repetir el cálculo. Si falta acceso o no puedes comprobar la persistencia, indica ese límite. Respeta cualquier petición de no guardar.

Entrega la solución primero. Si aporta valor, resume en una frase qué reutilizaste o guardaste. Omite trazas, huellas y detalles técnicos salvo que se soliciten o haya un fallo.
