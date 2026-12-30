---
type: Task Contract
title: Muestras de escritura con argumentos repartidos entre conjunciones
task: mcp-pack-parent-inputs
intent: Generar los campos obligatorios para probar una relación parental aunque el primer fragmento solo declare el campo opcional.
target: automation/generated.py
signature: cases(tool, *, identifiers=None)
test_command: python3 -B -m unittest -v test_parent_inputs
budget:
  lines_max: 210
tests: test_parent_inputs.py
tests_sha256: 23afb10c8964d72254245a3864d2a2da7e3551282cea2923da43cbcaab194981
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/record_lookups.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Generar los campos obligatorios para probar una relación parental aunque el primer fragmento solo declare el campo opcional.

## Interface

Observar la entrada generada y las tres escrituras de la prueba de persistencia.

## Invariants

Las muestras mantienen el ámbito de cada campo. Toda escritura requiere un ejemplo completo que supere la validación, los límites de trabajo y el filtro de efectos.

## Examples

- Si el primer fragmento declara parent_id y el segundo exige data, generar el campo data antes de enlazar los registros.
- Descartar una conjunción contradictoria o un ejemplo que exceda los límites de generación.

## Do / Don't

Conservar los contratos de [relaciones parentales](mcp-pack-parent-conditions.md) y [ejemplos](mcp-pack-generated-schema.md). Usar catálogos sintéticos.

## Tests

Ejecutar `python3 -B -m unittest -v test_parent_inputs` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
