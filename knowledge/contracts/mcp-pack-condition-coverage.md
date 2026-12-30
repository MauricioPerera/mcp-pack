---
type: Task Contract
title: Cobertura de claves y tipos en condiciones de objeto
task: mcp-pack-condition-coverage
intent: Determinar qué ramas de una condición sobre un objeto pueden alcanzar un ciclo según las claves y tipos permitidos.
target: automation/generated_applicators.py
signature: check_cycles(schema, resolver)
test_command: python3 -B -m unittest -v test_condition_coverage
budget:
  lines_max: 180
tests: test_condition_coverage.py
tests_sha256: d45619603adc87301a0b5a8c2363d784224cfb512918830ed1c605c89ad63fba
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_applicators.py, automation/generated_annotations.py, automation/generated_conditions.py, automation/generated_guards.py, automation/generated_coverage.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Determinar qué ramas de una condición sobre un objeto pueden alcanzar un ciclo según las claves y tipos permitidos.

## Interface

Observar la validación del catálogo antes de paginar y la validación de respuestas en cada dialecto.

## Invariants

Combinar anotaciones solo en la misma ruta de éxito. Una propiedad imposible no puede ocupar una plaza en un objeto cerrado. Aplicar cada patrón y cada regla adicional únicamente a las claves que selecciona.

## Examples

- Si dos ramas de allOf cubren dos claves obligatorias y el máximo es dos, ninguna clave queda sin evaluar.
- Si el patrón de la condición solo permite texto en x, las propiedades anidadas de x son inalcanzables en la rama afirmativa.

## Do / Don't

Respetar los contratos de [alcanzabilidad](mcp-pack-review-reachability.md) y [predicados](mcp-pack-review-predicates.md). Conservar el orden y los límites de evaluación.

## Tests

Ejecutar `python3 -B -m unittest -v test_condition_coverage` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
