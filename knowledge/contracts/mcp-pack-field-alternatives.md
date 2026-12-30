---
type: Task Contract
title: Alternativas compatibles para un campo de entrada
task: mcp-pack-field-alternatives
intent: Recuperar una muestra válida de otra alternativa cuando falle el primer valor de un campo obligatorio.
target: automation/generated_fields.py
signature: field_value(check, name, rules, sample, budget, max_depth, max_fields)
test_command: python -B -X utf8 -m unittest -v test_field_alternatives
budget:
  lines_max: 160
tests: test_field_alternatives.py
tests_sha256: 64ee38f9002bd204906052249eecb9fc53a3954b9b898b784daa333d63b58733
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_fields.py, automation/generated_choices.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Recuperar una muestra válida de otra alternativa cuando falle el primer valor de un campo obligatorio.

## Interface

Comprobar los ejemplos del escritor y su disponibilidad en el plan de persistencia.

## Invariants

Compartir las 128 unidades de trabajo y respetar la profundidad de siete niveles y el límite de cuarenta campos. Los valores conservan el ámbito original y satisfacen todas las reglas tras su conversión a JSON.

## Examples

- Si una cota descarta la rama entera, probar la cadena compatible incluso cuando el ejemplo o valor predeterminado sea inválido.
- El solapamiento de dos ramas de oneOf invalida la muestra.

## Do / Don't

Conservar los contratos [joint-field-values](mcp-pack-joint-field-values.md) y [scoped-samples](mcp-pack-scoped-samples.md) y sus pruebas. Usar solo catálogos sintéticos locales.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_field_alternatives` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en pruebas selladas.
