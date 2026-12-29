---
type: Task Contract
title: Fragmentos de una misma fila sin tipo repetido
task: mcp-pack-parent-fragments
intent: Conservar la relación cuando solo la envoltura declara el tipo de objeto.
target: automation/record_layout.py
signature: parent_field(writer, sent, *, observed=None)
test_command: python3 -B -m unittest -v test_parent_fragments
budget:
  lines_max: 225
tests: test_parent_fragments.py
tests_sha256: 94a1c8cacc0f1cb1a97d33a9a9691d127fc7df5b981cc4337f1b49f9f9e962bc
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_layout.py, automation/records.py, automation/record_ids.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar la relación cuando solo la envoltura declara el tipo de objeto.

## Interface

Combinar propiedades separadas en la raíz, allOf y referencias locales manteniendo sus ámbitos.

## Invariants

Un fragmento no necesita repetir el tipo del registro. Todas las restricciones del campo deben admitir el valor original.

## Examples

- Si id y data pertenecen a fragmentos diferentes de la misma fila, las escrituras segunda y tercera llevan al padre correcto.
- Una restricción adicional incompatible impide usar el ID interno como padre.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-parent-composition.md) y sus pruebas. Usar datos sintéticos y comprobar los casos válidos y los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_parent_fragments` en la copia de control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en pruebas selladas.
