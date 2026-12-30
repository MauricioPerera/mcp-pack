---
type: Task Contract
title: Muestras conjuntas para campos obligatorios
task: mcp-pack-joint-field-values
intent: Probar los tipos compatibles, reconstruir objetos anidados y combinar las restricciones numéricas del mismo campo.
target: automation/generated_fields.py
signature: field_value(check, name, rules, sample, budget, max_depth, max_fields)
test_command: python -B -X utf8 -m unittest -v test_joint_field_values
budget:
  lines_max: 160
tests: test_joint_field_values.py
tests_sha256: e6ab64286bdc3dd40a0807d907cfd5bf5a85455c15f4069bad82e419cc9c7031
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_fields.py, automation/generated_bounds.py, automation/generated_numbers.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Probar los tipos compatibles, reconstruir objetos anidados y combinar las restricciones numéricas del mismo campo.

## Interface

Comprobar los argumentos generados y la disponibilidad de la escritura en la prueba de persistencia.

## Invariants

Cada ejemplo cumple todas sus reglas tras la conversión exacta a JSON. Se respetan los límites de 128 unidades de trabajo, siete niveles y cuarenta campos.

## Examples

- Una unión admite texto cuando sus restricciones excluyen todos los enteros. Un objeto puede requerir una constante declarada en un segundo fragmento de su hijo.
- Un entero de mínimo cinco y múltiplo de tres admite seis en cualquier orden. Una cota superior de cinco lo impide.

## Do / Don't

Conservar los contratos [field-samples](mcp-pack-field-samples.md) y [exclusive-samples](mcp-pack-exclusive-samples.md) y sus pruebas anteriores. Usar catálogos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_joint_field_values` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en pruebas selladas.
