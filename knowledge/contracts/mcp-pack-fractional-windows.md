---
type: Task Contract
title: Intervalos numéricos sin múltiplo explícito
task: mcp-pack-fractional-windows
intent: Generar una muestra exacta de un intervalo fraccionario sin imponer un paso entero a los números.
target: automation/generated_numbers.py
signature: sample_number(schema, kind, full)
test_command: python -B -X utf8 -m unittest -v test_fractional_windows
budget:
  lines_max: 210
tests: test_fractional_windows.py
tests_sha256: 6ffd6418bb1608d8512abdbf1fcfd572a364744d3b976f039fb4f0bb5c2ec4a5
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_numbers.py, automation/generated_bounds.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Generar una muestra exacta de un intervalo fraccionario sin imponer un paso entero a los números.

## Interface

Contrastar los argumentos enviados por JSON con los límites declarados y comprobar la disponibilidad del escritor.

## Invariants

Mantener las exclusiones de cada dialecto, las restricciones de enteros, los múltiplos declarados y los límites de tamaño y precisión. No redondear los extremos para hacer válida una muestra.

## Examples

- El intervalo cerrado que solo admite 0.5 produce ese valor, incluso si sus cotas están repartidas entre varias declaraciones.
- El mismo intervalo para un entero o un múltiplo de 0.3 carece de muestra válida.

## Do / Don't

Conservar los contratos [exclusive-samples](mcp-pack-exclusive-samples.md) y [joint-field-values](mcp-pack-joint-field-values.md) y sus pruebas. Usar solo catálogos sintéticos locales.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_fractional_windows` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en pruebas selladas.
