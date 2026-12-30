---
type: Task Contract
title: Elementos de etiqueta sin evaluar
task: mcp-pack-remaining-labels
intent: Reconocer una declaración homogénea de cadenas en las posiciones que alcance unevaluatedItems.
target: automation/record_labels.py
signature: tag_field(writer, examples, *, markers=())
test_command: python3 -B -m unittest -v test_remaining_labels
budget:
  lines_max: 210
tests: test_remaining_labels.py
tests_sha256: 0553b5884217f5501f1644149e04a34423ec8223a650833005886e2f5a62cf0d
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_labels.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reconocer una declaración homogénea de cadenas en las posiciones que alcance unevaluatedItems.

## Interface

Observar el campo seleccionado y las tres agrupaciones de etiquetas en los dialectos activos.

## Invariants

Una misma regla de cadenas debe cubrir todas las posiciones de los tres grupos. Las tuplas y las posiciones que ya evaluó otra rama no aportan esa prueba.

## Examples

- Aceptar tipos de cadena declarados directamente o mediante referencias y conjunciones en 2019-09 y 2020-12.
- Descartar la regla en Draft 7 y cuando items o contains consuman posiciones sin probar el tipo uniforme.

## Do / Don't

Mantener la [selección de posiciones activas](mcp-pack-label-positions.md) y usar respuestas sintéticas.

## Tests

Ejecutar `python3 -B -m unittest -v test_remaining_labels` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
