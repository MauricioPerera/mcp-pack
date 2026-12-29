---
type: Task Contract
task: mcp-pack-generated-dialects
intent: Match input sample construction to the dialect and reference scope of each embedded resource
target: automation/generated.py
signature: sample(schema, root, name="", full=False, depth=0, budget=None)
test_command: python3 -B -m unittest -v test_generated_dialects
budget:
  lines_max: 210
tests: test_generated_dialects.py
tests_sha256: e1088198c6a9ab4ba842ebb61f4d9ecc6939c578cf23aebb342b0e2156a48dd9
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/generated_resources.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Generar ejemplos de entrada con las mismas reglas y referencias locales que utiliza el validador para un recurso anidado.

## Interface

Conservar sample y el transporte JSON de la sesión generada.

## Invariants

Respetar el dialecto heredado por cada tupla. Cambiar el ámbito del puntero solo al entrar en un recurso identificado. Conservar el presupuesto compartido y los límites de recursión.

## Examples

- Una tupla de un recurso 2020-12 dentro de Draft 7 aplica prefixItems.
- Un puntero que entra en un recurso con identificador resuelve la segunda referencia en ese recurso.
- Una declaración de dialecto sin identificador conserva la raíz de las referencias locales.

## Do / Don't

Reutilizar el recorrido de punteros y los metadatos del validador. No resolver documentos externos ni cambiar el catálogo de origen.

## Tests

Ejecutar test_generated_dialects y las pruebas de secuencias y punteros sobre mensajes sintéticos.

## Constraints

PARAR y reportar si hacen falta cambios en oráculos anteriores, acceso a la red o cambios de interfaz.
