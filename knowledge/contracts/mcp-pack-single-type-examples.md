---
type: Task Contract
title: Ejemplos sucesivos de un mismo tipo
task: mcp-pack-single-type-examples
intent: Usar un ejemplo posterior compatible cuando el primero no satisface la declaración de un campo de tipo único.
target: automation/generated_fields.py
signature: field_value(check, name, rules, sample, budget, max_depth, max_fields)
test_command: python -B -X utf8 -m unittest -v test_single_type_examples
budget:
  lines_max: 160
tests: test_single_type_examples.py
tests_sha256: d47cb1c81ea60e13174fe9b2f2e978607c02838293d327e84a7ecbab195c6015
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_fields.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Usar un ejemplo posterior compatible cuando el primero no satisface la declaración de un campo de tipo único.

## Interface

Comprobar las propiedades de una escritura antes y después de transmitir los argumentos por JSON.

## Invariants

Conservar el orden de los ejemplos, su ámbito y la validación de cada regla. Los intentos comparten las 128 unidades de trabajo.

## Examples

- Si el primer ejemplo no cumple el patrón, un ejemplo posterior válido permite la escritura.
- El ejemplo fuera de presupuesto o incompatible con una constante no permite la llamada.

## Do / Don't

Conservar los contratos [field-alternatives](mcp-pack-field-alternatives.md) y [field-samples](mcp-pack-field-samples.md) y sus pruebas. Usar solo catálogos sintéticos locales.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_single_type_examples` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en las pruebas selladas.
