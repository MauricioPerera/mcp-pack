---
type: Task Contract
title: Referencias activas y enteros de Python en estructuras anidadas
task: mcp-pack-nested-schema-inputs
intent: Mantener la validación de las referencias activas del catálogo y de los valores anidados que se reciben directamente en Python.
target: automation/generated_numbers.py
signature: validator(schema, *, exact=False)
test_command: python3 -B -m unittest -v test_nested_schema_inputs
budget:
  lines_max: 210
tests: test_nested_schema_inputs.py
tests_sha256: a1b6c79c7c6a68bb0114bbb5e9956b3e5cef45608d8164ffd80c05e184e765ab
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_numbers.py, automation/generated_resources.py, automation/generated_references.py, automation/tool_schemas.py, automation/generated.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Mantener la validación de las referencias activas del catálogo y de los valores anidados que se reciben directamente en Python.

## Interface

Conservar la interfaz `validator(schema, *, exact=False)` y el contrato de [la prueba relacionada](mcp-pack-integration-boundaries.md).

## Invariants

Una declaración inválida en un hijo no oculta las URI alcanzables. Las dos rutas de validación conservan el entero original, el límite del intérprete y las otras alternativas del esquema.

## Examples

- Una referencia con un escape inválido tras un hijo con identificador no textual detiene la paginación. La misma referencia en una extensión sin uso permite continuar.
- Un entero de 5001 cifras puede satisfacer la segunda rama de anyOf sin que falle el diagnóstico de la primera. Un valor próximo a la constante debe rechazarse.

## Do / Don't

Usar solo entradas sintéticas y mantener los controles positivos y negativos existentes.

## Tests

Ejecutar `python3 -B -m unittest -v test_nested_schema_inputs` tanto en la versión de control como en la entrega.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios de las pruebas selladas.
