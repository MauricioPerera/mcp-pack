---
type: Task Contract
task: mcp-pack-regressions
intent: Detect failed exits and schema drift, allow automatic discovery and preserve prior private objects
target: pack.py
signature: verify_bundle(root, pin)
test_command: python3 -B -m unittest -v test_regressions
budget:
  lines_max: 450
tests: test_regressions.py
tests_sha256: 3c95188678565378e0259b1199a91a34ba34e463366ba16c37c7447971106085
deps_allowed: [stdlib, Go, Node, jsonschema==4.23.0]
touch_only: [pack.py, client.go, client_test.go, authoring/memory.py, automation/tool_schemas.py, automation/verify_native.py, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/mcp-pack-legacy-amd64, portable/mcp-pack-legacy-arm64, portable/SHA256SUMS, test_time.py, .github/workflows/tests.yml, README.md, MEMORY.md]
forbids: [publish, rewrite stored package identities, weaken acceptance checks]
---

## Intent

Detectar errores de cierre y cambios de interfaz antes de informar éxito. Hacer ejecutable el descubrimiento estándar y conservar los paquetes privados originales.

## Interface

El cliente de sesión única comunica el estado por el código de salida y los resultados por stdout. La verificación local usa las reglas de firmas del verificador nativo. La importación del ensayo de hora no requiere un paquete.

## Invariants

Los errores MCP conservan su diagnóstico. Un contrato declarado conserva sus pruebas estrictas. La memoria usa la huella exacta del cliente y su arquitectura. No se incorporan ejecutables al ZIP privado.

## Examples

- Una respuesta válida seguida de una salida 17 devuelve 17 y no imprime éxito.
- Cambiar un tipo anidado o un esquema de salida invalida el catálogo. Reordenar campos obligatorios conserva la firma.
- Dos herramientas con nombres diferentes pueden generar accesos distintos aunque sus nombres normalizados coincidan.

## Do / Don't

Probar primero en Linux sin red con datos sintéticos. Conservar las comprobaciones de integridad y los ensayos que requieren paquetes externos.

## Tests

Ejecutar el comando sellado antes y después. Complementarlo con descubrimiento completo de Python, pruebas Go y Node, validación de distribución e integraciones sin red.

## Constraints

PARAR y reportar si la corrección requiere cambiar el formato de la memoria privada o debilitar las expectativas selladas.
