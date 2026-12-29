---
type: Task Contract
title: Identidad de fila bajo composición de esquemas
task: mcp-pack-parent-composition
intent: Preservar las relaciones de una envoltura al combinar declaraciones de un registro.
target: automation/record_layout.py
signature: parent_field(writer, sent, *, observed=None)
test_command: python3 -B -m unittest -v test_parent_composition
budget:
  lines_max: 225
tests: test_parent_composition.py
tests_sha256: 5164d59be29f6688ea6905a8b293c2c29d3a865a05fc3b8f55b1b6246331dbc3
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_layout.py, automation/records.py, automation/record_ids.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Preservar las relaciones de una envoltura al combinar declaraciones de un registro.

## Interface

Revisar la escritura, reapertura, control vacío y recuperación con fragmentos tipados, referencias y listas.

## Invariants

Las propiedades declaradas en una conjunción se aplican a la misma fila. No mezclar declaraciones de ramas alternativas.

## Examples

- El orden de las declaraciones de id y data en allOf no cambia el padre.
- Al retirar parent_id de la observación la sonda rechaza la cadena.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-parent-identities.md) y sus pruebas. Usar datos sintéticos y comprobar los casos válidos y los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_parent_composition` en la copia de control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en pruebas selladas.
