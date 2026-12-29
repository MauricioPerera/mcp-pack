---
type: Task Contract
title: Condiciones equivalentes sobre un mismo campo
task: mcp-pack-predicate-annotations
intent: Rechazar ciclos inevitables cuando las condiciones solo difieren en anotaciones o niegan el mismo valor.
target: automation/generated_conditions.py
signature: predicate(rule, scope, field=None)
test_command: python3 -B -m unittest -v test_predicate_annotations
budget:
  lines_max: 220
tests: test_predicate_annotations.py
tests_sha256: 1afc5fe1fe5c6c696584640af5453d9a8bc6224a75c5bffbb66eb89a635120dd
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_conditions.py, automation/generated_guards.py, automation/generated_applicators.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Rechazar ciclos inevitables cuando las condiciones solo difieren en anotaciones o niegan el mismo valor.

## Interface

Comprobar la primera página, la generación de ejemplos y la sonda en Draft 7, 2019-09 y 2020-12.

## Invariants

Correlacionar cada valor solo dentro del mismo ámbito y campo. Los nombres de propiedades y los objetos literales conservan sus claves.

## Examples

- Añadir un título a la segunda condición complementaria no permite ejecutar put.
- Una negación acompañada por otra restricción puede dejar una salida válida.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-condition-context.md) y sus pruebas. Usar datos sintéticos y comprobar los casos válidos y los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_predicate_annotations` en la copia de control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en pruebas selladas.
