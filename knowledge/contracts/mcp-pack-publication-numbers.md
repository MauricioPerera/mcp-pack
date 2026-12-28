---
type: Task Contract
task: mcp-pack-publication-numbers
intent: Validate numeric schema constraints before rounding to the numbers used for calls
target: automation/generated.py
signature: check_schemas(tools)
test_command: python3 -B -m unittest -v test_publication_numbers
budget:
  lines_max: 210
tests: test_publication_numbers.py
tests_sha256: 7b3400e6c8337121133401e84b864f6be9e702676012508841426cd3594b3bc6
deps_allowed: [stdlib, jsonschema]
touch_only: [automation/verify_native.py, automation/generated.py, README.md]
forbids: [publish, modify previous oracles, change generated argument types]
---

## Intent

Validar las restricciones numéricas de cada página sin permitir que una fracción redondeada se convierta en un recuento entero válido.

## Interface

Mantener la firma exacta y los tipos JSON ordinarios para las llamadas generadas.

## Invariants

Comprobar la validez del esquema antes de seguir el cursor aunque la herramienta no deba ejecutarse.

## Examples

- Un valor de minProperties ligeramente mayor que uno y menor que dos es inválido.
- Un recuento entero como 1.0 o 1e2 es válido. Un múltiplo positivo muy pequeño sigue siendo positivo.

## Do / Don't

Usar los números decimales ya leídos. Evitar la expansión ilimitada de exponentes.

## Tests

Ejecutar el comando con jsonschema 4.23.0 antes y después. Repetir las pruebas de contratos vigentes.

## Constraints

PARAR y reportar si hace falta modificar los oráculos existentes o la interfaz de las herramientas.
