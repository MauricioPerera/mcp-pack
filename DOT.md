# Dot · Crear un MCP desde cero

Trabaja en un directorio temporal de tu nube Linux AMD64 o ARM64. Usa solo datos ficticios. Después de clonar el kit corta la red si tu entorno lo permite. No instales paquetes, no compiles, no uses FUSE y no registres el MCP. No publiques datos ni repositorios. Anota el commit, la arquitectura y si pudiste aislar la red.

## 1. Prepara el proyecto

Desde el directorio que contiene el clon llamado `mcp-pack`, ejecuta lo siguiente.

```sh
git -C mcp-pack rev-parse HEAD
uname -sm
(cd mcp-pack/portable && sha256sum --strict -c SHA256SUMS)
sh mcp-pack/mcp-pack init csv-diff --language python
```

Lee `csv-diff/AGENTS.md` y [el formato del contrato](AUTHORING.md). La plantilla trae un ejemplo `echo` para que veas el formato. Reemplázalo.

## 2. Define el contrato antes de implementar

Crea una sola herramienta `csv_diff`. Recibe dos cadenas CSV, `before` y `after`, con encabezados y una columna `id` de texto. Compara filas por ID, independientemente de su posición. Usa CSV con comas y respeta las comillas. Cuenta altas, bajas y cambios en los valores de las demás columnas para IDs presentes en ambas tablas. Devuelve un objeto con tres enteros no negativos llamados `added`, `removed` y `modified`. Rechaza campos de entrada adicionales.

Escribe primero solo `csv-diff/capabilities.json`. Declara los esquemas y al menos seis pruebas con datos que inventes. Incluye filas reordenadas, una mezcla de altas, bajas y cambios, un valor con coma entre comillas, ausencia de la columna `id` y un ID duplicado. Para esos dos errores de dominio fija mensajes concretos. Incluye también una entrada sin `after`, que debe fallar por esquema.

```sh
sh mcp-pack/mcp-pack validate csv-diff --digest > contrato.sha256
HASH=$(cat contrato.sha256)
sh mcp-pack/mcp-pack test csv-diff --contract-sha256 "$HASH"
```

Comprueba que esta primera ejecución falla porque la plantilla todavía implementa `echo`. Conserva la huella original fuera del proyecto. Si el contrato ya está fijado, no edites sus pruebas ni regeneres la huella para corregir fallos.

## 3. Implementa y verifica

Escribe tu propia función `call(tool, args)` en `csv-diff/implementation.py` usando la biblioteca estándar de Python 3.12. Usa `csv` e `io` para analizar el contenido. No leas las pruebas desde la implementación ni codifiques las respuestas. Devuelve un diccionario o lanza `ValueError` para los errores de dominio.

```sh
HASH=$(cat contrato.sha256)
sh mcp-pack/mcp-pack test csv-diff --contract-sha256 "$HASH"
```

Si falla, corrige solo `implementation.py` y repite `test` con la misma huella. Si los requisitos se contradicen o el entorno no admite la prueba, explica la causa y detente. Con todas las pruebas en verde, ejecuta cada paso y comprueba el código de salida.

```sh
sh mcp-pack/mcp-pack build csv-diff -o csv-diff-dot --contract-sha256 "$HASH"
sh mcp-pack/mcp-pack verify csv-diff-dot --contract-sha256 "$HASH"
cd csv-diff-dot
sha256sum --strict -c SHA256SUMS
sh mcp test
sh mcp list
sh mcp describe csv_diff
sh mcp accept
```

## 4. Usa la herramienta terminada

Reserva estos datos para una llamada nueva. No los incluyas en las pruebas declaradas. Ejecuta desde el paquete final.

```sh
sh mcp call csv_diff '{"before":"id,plan\nu1,Basic\nu2,Pro\nu4,Plus","after":"id,plan\nu3,Plus\nu1,Pro\nu2,Pro\nu5,Basic"}'
```

Indica la ruta del paquete, la huella, el fallo inicial, las pruebas superadas y el resultado real de esta llamada. Comprueba por separado los IDs de cada grupo. Distingue qué arquitecturas ejecutaste de las que solo empaquetaste. Conserva el código fuente, el contrato, la huella y el paquete para poder recuperarlos.
