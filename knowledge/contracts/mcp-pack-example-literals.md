---
type: Task Contract
title: Igualdad de ejemplos JSON generados
task: mcp-pack-example-literals
intent: Separar valores booleanos y numéricos al deduplicar las llamadas generadas.
target: automation/generated.py
signature: cases(tool, *, identifiers=None)
test_command: python3 -B -m unittest -v test_example_literals
budget:
  lines_max: 210
tests: test_example_literals.py
tests_sha256: f756367be6af4de9bbe8aecc81acfed31112329038690031c5155bed4a8bb0e7
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Separar valores booleanos y numéricos al deduplicar las llamadas generadas.

## Interface

Observar los argumentos serializados de herramientas sintéticas de lectura.

## Invariants

Las listas y objetos conservan sus valores JSON al compararse. Las representaciones equivalentes del mismo número se deduplican y se respetan los límites de invocaciones.

## Examples

- Ejercitar los dos ejemplos de una enumeración que contenga true y 1.
- Enviar una sola llamada para dos ejemplos iguales con claves en orden diferente.

## Do / Don't

Preservar los contratos [wire-examples](mcp-pack-wire-examples.md) y [literal-targets](mcp-pack-literal-targets.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_example_literals` en el control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
