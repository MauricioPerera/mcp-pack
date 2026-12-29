---
type: Task Contract
title: Predicados de tipo y cobertura de las composiciones
task: mcp-pack-schema-predicates
intent: Comparar tipos equivalentes y detener solamente los descensos que pueden alcanzar un ciclo.
target: automation/generated_applicators.py
signature: check_cycles(schema, resolver)
test_command: python3 -B -m unittest -v test_schema_predicates
budget:
  lines_max: 180
tests: test_schema_predicates.py
tests_sha256: 35aed2d9cbdb131abc6f512d69e2441072a1d1a7beb6498b5c5bc8121f27cfc6
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_applicators.py, automation/generated_predicates.py, automation/generated_conditions.py, automation/generated_annotations.py, automation/generated_guards.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Comparar tipos equivalentes y detener solamente los descensos que pueden alcanzar un ciclo.

## Interface

Contrastar la primera página, las invocaciones y la validación de datos en los dialectos compatibles.

## Invariants

Una lista de un único tipo equivale al tipo simple. Los literales mantienen su estructura. Una alternativa exitosa puede cubrir todas las posiciones.

## Examples

- Detener la primera página ante condiciones complementarias sobre la misma cadena.
- Aceptar un contenedor cubierto mediante una referencia de allOf y rechazar el mismo ciclo al retirar la cobertura.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-review-predicates.md). Usar datos sintéticos y comprobar tanto los casos admitidos como los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_schema_predicates` sobre el control y la versión corregida.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
