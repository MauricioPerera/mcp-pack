---
type: Task Contract
title: Condiciones de las anotaciones y tipos del objeto
task: mcp-pack-annotation-paths
intent: Reconocer recursión inevitable antes de invocar herramientas, incluidas las rutas de recopilación de anotaciones.
target: automation/generated_applicators.py
signature: check_cycles(schema, resolver)
test_command: python3 -B -m unittest -v test_annotation_paths
budget:
  lines_max: 180
tests: test_annotation_paths.py
tests_sha256: 1341c5b535405712f9c9fc89a1ae1a8fe116b1f0ac47d1f3be9eae41ce05f3b0
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_applicators.py, automation/generated_guards.py, automation/generated_annotations.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reconocer recursión inevitable antes de invocar herramientas, incluidas las rutas de recopilación de anotaciones.

## Interface

Conservar la interfaz `check_cycles(schema, resolver)` y el contrato de [la prueba relacionada](mcp-pack-dependency-guards.md).

## Invariants

Las ramas conservan las condiciones y los tipos de la misma instancia. Solo las ramas alcanzables contribuyen a las anotaciones. Mantener el presupuesto de caminos.

## Examples

- type con una lista de un solo objeto y type con un texto equivalente imponen el mismo límite, independientemente del orden.
- Una rama válida para texto o un objeto sin la clave que activa una dependencia no se descarta si evita el ciclo.

## Do / Don't

Usar solo entradas sintéticas y mantener los controles positivos y negativos existentes.

## Tests

Ejecutar `python3 -B -m unittest -v test_annotation_paths` tanto en la versión de control como en la entrega.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios de las pruebas selladas.
