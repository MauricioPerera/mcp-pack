# Crear herramientas con mcp-pack

El modo `init` incluye CPython 3.12 y el cliente MCP para Linux AMD64 y ARM64. Necesitas glibc 2.28 o posterior, `sh`, `dirname`, `uname` y espacio temporal con permiso de ejecución. Git sirve para obtener el kit y `sha256sum` permite comprobar los archivos. Puedes desconectar la red tras el clon. [Ejercicio para Dot](DOT.md).

## Recorrido mínimo

```sh
git clone --depth 1 https://github.com/MauricioPerera/mcp-pack.git
(cd mcp-pack/portable && sha256sum --strict -c SHA256SUMS)
sh mcp-pack/mcp-pack init mi-mcp --language python
sh mcp-pack/mcp-pack validate mi-mcp --digest > contrato.sha256
HASH=$(cat contrato.sha256)
sh mcp-pack/mcp-pack test mi-mcp --contract-sha256 "$HASH"
sh mcp-pack/mcp-pack build mi-mcp -o mi-paquete --contract-sha256 "$HASH"
sh mcp-pack/mcp-pack verify mi-paquete --contract-sha256 "$HASH"
cd mi-paquete
sh mcp test
sh mcp accept
sh mcp call echo '{"text":"Hola, Dot"}'
```

`init` crea un ejemplo funcional en una carpeta nueva o vacía. Edita primero `capabilities.json` para tu tarea, antes de guardar la huella. A continuación cambia `implementation.py` y ejecuta `test` hasta que pase. Puedes usar `--name` para elegir el nombre del servidor si la ruta contiene espacios.

## Contrato v1

```json
{
  "format": "mcp-pack/v1",
  "name": "medidas",
  "version": "1.0.0",
  "purpose": "Medir la longitud de cadenas no vacías.",
  "tools": [{
    "name": "longitud",
    "description": "Cuenta puntos de código Unicode.",
    "inputSchema": {
      "type": "object",
      "properties": {"texto": {"type": "string"}},
      "required": ["texto"],
      "additionalProperties": false
    },
    "outputSchema": {
      "type": "object",
      "properties": {"total": {"type": "integer", "minimum": 0}},
      "required": ["total"],
      "additionalProperties": false
    }
  }],
  "acceptance_tests": [
    {"id":"acentos","tool":"longitud","input":{"texto":"café"},"expected":{"total":4}},
    {"id":"ausente","tool":"longitud","input":{},"expected_error":{"code":"invalid_input"}},
    {"id":"vacio","tool":"longitud","input":{"texto":""},"expected_error":{"code":"tool_error","message":"texto vacío"}}
  ]
}
```

Cada herramienta necesita al menos una prueba positiva. `expected` compara el objeto completo, incluido el orden de los arrays. Los booleanos se distinguen de los números. `invalid_input` exige que el esquema rechace la entrada. `tool_error` exige que la implementación lance `ValueError` con el mensaje exacto. Un error de salida, una excepción inesperada, un tiempo agotado o una desconexión hacen fallar la prueba.

El formato acepta un subconjunto de JSON Schema. Los dos esquemas raíz son de tipo `object`. Se admiten `properties`, `required` y `additionalProperties` booleano, `array` con `items`, `minItems` y `maxItems`, `string` con `minLength` y `maxLength`, `number` e `integer` con `minimum` y `maximum`, `boolean` y `null`. También admite `enum` y `description`. Especifica siempre `type`. El validador rechaza palabras clave desconocidas y claves JSON duplicadas. Cada archivo de entrada tiene un límite de 2 MiB.

```python
def call(tool, args):
    if tool != "longitud":
        raise ValueError("herramienta desconocida")
    if not args["texto"]:
        raise ValueError("texto vacío")
    return {"total": len(args["texto"])}
```

La implementación ocupa un único archivo y solo usa la biblioteca estándar. El servidor carga `call(tool, args)`, valida los argumentos y el resultado, y gestiona MCP por stdio. Devuelve un diccionario JSON y reserva los mensajes de diagnóstico para stderr. Ningún paso requiere modelos o embeddings.

## Qué verifica cada paso

- `validate` lee solo el contrato. `--digest` devuelve el SHA-256 de sus bytes, incluidos los saltos de línea. Guarda esa huella fuera del proyecto antes de implementar. Con `--contract-sha256`, cualquier cambio posterior exige revisar y aprobar de nuevo el contrato. La huella permite detectar cambios frente a una referencia conservada, sin acreditar autoría ni demostrar que las expectativas sean correctas.
- `test` inicia un servidor en otro proceso y negocia MCP por stdio. Compara identidad y catálogo, ejecuta en orden las llamadas declaradas en una sesión, valida las respuestas y exige un cierre limpio. La sesión tiene un límite de 60 segundos.
- `build` reconoce el contrato local o en una fuente de GitHub. Copia el contrato y la implementación a `bin/` junto al servidor, el verificador y los runtimes. Crea el destino únicamente si el paquete ejecutado supera las pruebas en la arquitectura local. Elige un destino nuevo. Por defecto incluye ambas arquitecturas.
- `verify` comprueba SHA-256, manifiesto, catálogo y aceptación del paquete. `sh mcp test` comprueba el protocolo y el descubrimiento. `sh mcp accept` repite las pruebas desde el paquete autónomo. Las publicaciones con el flujo de validación nativa ejecutan también `accept` en cada arquitectura si existe contrato.

El kit y los paquetes ejecutan código local con los permisos del usuario. Usa proyectos de confianza, datos ficticios y un entorno aislado. El directorio temporal y el entorno reducido del verificador no bloquean el acceso a la red ni al disco. El contrato viaja en el paquete y sus ejemplos son visibles. No escribas secretos en él. Revisa licencias antes de redistribuir.

## Para mantener el kit

`python prepare_portable.py` regenera los clientes Go y las dos imágenes del intérprete con las descargas fijadas en `adapters.py`. Consulta `portable/sources.json` y `portable/licenses/`. `--clients-only` reutiliza los intérpretes. Mantén los dos archivos `portable/mcp-pack-*` como ejecutables. `python -m unittest test_authoring` prueba los contratos. En Linux, `unshare -Urn bash automation/authoring.sh` comprueba el recorrido sin red cuando el sistema permite crear namespaces. El workflow manual **Test offline MCP authoring** lo ejecuta en dos runners nativos.
