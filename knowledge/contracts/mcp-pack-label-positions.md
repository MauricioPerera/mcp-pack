---
type: Task Contract
title: Restricciones de campos adicionales durante la selección de etiquetas
task: mcp-pack-label-positions
intent: Recorrer las restricciones adicionales aplicables en cada rama antes de acreditar una agrupación.
target: automation/record_labels.py
signature: tag_field(writer, examples)
test_command: python3 -B -m unittest -v test_label_positions
budget:
  lines_max: 210
tests: test_label_positions.py
tests_sha256: a2e0ddfbf5f2470e30e3a3594e46f741c04e0a21773a1998ba71af6518d14d8e
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_labels.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Recorrer las restricciones adicionales aplicables en cada rama antes de acreditar una agrupación.

## Interface

Conservar la interfaz `tag_field(writer, examples)` y el contrato de [la prueba relacionada](mcp-pack-record-shapes.md).

## Invariants

Solo una variante homogénea puede acreditar los tres grupos. Las propiedades y patrones de una rama excluyen el uso de sus campos adicionales para esa clave.

## Examples

- Si tags está sujeto a un prefijo posicional por additionalProperties, elegir categories cuando esté disponible.
- Una condición inactiva o un patrón que cubre el campo mantiene la agrupación de texto válida.

## Do / Don't

Usar solo entradas sintéticas y mantener los controles positivos y negativos existentes.

## Tests

Ejecutar `python3 -B -m unittest -v test_label_positions` tanto en la versión de control como en la entrega.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios de las pruebas selladas.
