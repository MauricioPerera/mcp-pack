---
type: Task Contract
title: Alternativas compartidas para las etiquetas
task: mcp-pack-label-alternatives
intent: Exigir una variante común para todos los grupos de etiquetas y sus elementos.
target: automation/record_labels.py
signature: tag_field(writer, examples)
test_command: python3 -B -m unittest -v test_label_alternatives
budget:
  lines_max: 210
tests: test_label_alternatives.py
tests_sha256: cce879067e2b8ca176105a0d10e9cd9e29968066c9cce45b45078de39b0963fc
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_labels.py, automation/records.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Exigir una variante común para todos los grupos de etiquetas y sus elementos.

## Interface

Seleccionar el primer campo que permite la secuencia completa de escrituras.

## Invariants

Un tipo de cadena compartido no vuelve compatibles alternativas disjuntas. Cada esquema activo conserva el ámbito de sus propias ramas.

## Examples

- Elegir categories si tags admite una o dos etiquetas en ramas diferentes.
- Elegir tags si una alternativa posterior admite ambas longitudes y demuestra el tipo de cadena.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-record-evidence.md). Usar datos sintéticos y comprobar tanto los casos admitidos como los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_label_alternatives` sobre el control y la versión corregida.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
