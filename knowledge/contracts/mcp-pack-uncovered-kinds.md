---
type: Task Contract
title: Tipos de los campos sin evaluar
task: mcp-pack-uncovered-kinds
intent: Conservar las restricciones de los campos restantes al comprobar si un ciclo es alcanzable.
target: automation/generated_applicators.py
signature: check_cycles(schema, resolver)
test_command: python3 -B -m unittest -v test_uncovered_kinds
budget:
  lines_max: 180
tests: test_uncovered_kinds.py
tests_sha256: 2f66830f3d76b9cd03801550da7579cd8eb5b63e0983c7a874a11f79ca7c2049
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_applicators.py, automation/generated_annotations.py, automation/generated_coverage.py, automation/generated_guards.py, automation/generated_conditions.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar las restricciones de los campos restantes al comprobar si un ciclo es alcanzable.

## Interface

Conservar `check_cycles(schema, resolver)` y comprobar el comportamiento mediante esquemas locales y sesiones simuladas.

## Invariants

Cada ruta de anotaciones restringe únicamente sus propias claves restantes. El análisis conserva el modo exhaustivo de las propiedades sin evaluar y el límite de condiciones.

## Examples

- Si todos los campos son texto, ninguna propiedad anidada puede activar la referencia circular.
- Una rama que permite valores de tipo objeto mantiene la comprobación del ciclo.

## Do / Don't

Respetar los contratos [review-reachability](mcp-pack-review-reachability.md) y [annotation-paths](mcp-pack-annotation-paths.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_uncovered_kinds` sobre la copia inicial, la entrega y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
