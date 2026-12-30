---
type: Task Contract
title: Muestras de campos en conjunciones
task: mcp-pack-field-samples
intent: Combinar declaraciones aplicables de cada campo y preservar el presupuesto de la muestra mínima.
target: automation/generated.py
signature: cases(tool, *, identifiers=None)
test_command: python -B -X utf8 -m unittest -v test_field_samples
budget:
  lines_max: 210
tests: test_field_samples.py
tests_sha256: 6660d8d7ee600d5b6f9377a20336d4823259c76bb509a4cdd10fddf057382ea2
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/record_lookups.py, automation/generated_fields.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Combinar declaraciones aplicables de cada campo y preservar el presupuesto de la muestra mínima.

## Interface

Comparar mensajes completos y planes de persistencia con órdenes distintos de los mismos fragmentos.

## Invariants

Cada campo respeta todas sus declaraciones activas. Se mantienen los límites de trabajo, profundidad y tamaño. Un ejemplo opcional costoso no agota el presupuesto del ejemplo mínimo.

## Examples

- Una propiedad adicional aporta su constante solo si el campo queda fuera de las declaraciones y patrones del fragmento.
- Se ensaya también la primera opción de una enumeración con valor predeterminado incompatible. La intersección de tipos numéricos se usa al probar las cotas.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-conjunctive-examples.md) y sus pruebas. Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_field_samples` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
