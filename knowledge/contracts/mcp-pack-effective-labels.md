---
type: Task Contract
title: Etiquetas bajo el dialecto efectivo
task: mcp-pack-effective-labels
intent: Acreditar etiquetas solo con un esquema efectivo que admita los tres grupos.
target: automation/records.py
signature: Records(tools)
test_command: python3 -B -m unittest -v test_effective_labels
budget:
  lines_max: 220
tests: test_effective_labels.py
tests_sha256: c995dc8de3d044afc3719c85eef8cab796bb40e33011e97fef48206dd1aa0bae
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_labels.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Acreditar etiquetas solo con un esquema efectivo que admita los tres grupos.

## Interface

`Records(tools)`

## Invariants

Las restricciones inactivas no demuestran ni impiden etiquetas. Una alternativa opcional irresoluble no puede ocultar otro campo que sí permita los tres registros.

## Examples

- En Draft 7 ignorar items al lado de una referencia a true y respetar una referencia a una lista de cadenas.
- Conservar categories si la alternativa de tags es circular.

## Do / Don't

Usar datos sintéticos y conservar las interfaces existentes. No modificar dependencias ni pruebas anteriores.

## Tests

Ejecutar `python3 -B -m unittest -v test_effective_labels` y contrastar con la copia de control.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o datos de usuarios.
