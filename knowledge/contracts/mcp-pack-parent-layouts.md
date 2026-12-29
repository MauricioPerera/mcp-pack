---
type: Task Contract
title: Estructura del valor y relación externa
task: mcp-pack-parent-layouts
intent: Distinguir una envoltura real del valor enviado aunque ambos repitan nombres de campos
target: automation/records.py
signature: parent_field(writer, sent)
test_command: python3 -B -m unittest -v test_parent_layouts
budget:
  lines_max: 220
tests: test_parent_layouts.py
tests_sha256: 5552367482c1bdc310b1ad25cee6349211b33245f6fe358e24dae66fcd521e14
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_layout.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Distinguir una envoltura real del valor enviado aunque ambos repitan nombres de campos.

## Interface

Comprobar el modo de las cuatro sesiones, la presencia de referencias de padre y la pérdida de un enlace.

## Invariants

Las referencias locales, las composiciones y los metadatos opcionales no convierten un identificador interno en un padre. Un objeto declarado de forma genérica puede contener el valor completo.

## Examples

- Si el campo data interno es texto pero el nuevo data es un objeto, el identificador que acompaña al objeto puede ser externo.
- Si la entrada referencia un valor con id y data, devolverlo en línea no crea una relación de padre.

## Do / Don't

Preservar las [anotaciones del valor](mcp-pack-parent-boundaries.md) y la comprobación local de referencias. No consultar servicios externos.

## Tests

Ejecutar `python3 -B -m unittest -v test_parent_layouts` y contrastar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar oráculos previos, instalar dependencias adicionales o utilizar servidores reales.
