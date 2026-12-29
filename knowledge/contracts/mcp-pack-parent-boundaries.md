---
type: Task Contract
title: Identidad del padre y anotaciones de los valores
task: mcp-pack-parent-boundaries
intent: Distinguir la identidad externa de las claves internas de un dato cuyo esquema contiene anotaciones
target: automation/records.py
signature: parent_field(writer, sent)
test_command: python3 -B -m unittest -v test_parent_boundaries
budget:
  lines_max: 220
tests: test_parent_boundaries.py
tests_sha256: ab818ada6d19b8282cc7fc28465b3cb9af249a1b7f85b065fb7315dd3976740b
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Distinguir la identidad externa de las claves internas de un dato cuyo esquema contiene anotaciones.

## Interface

La selección del modo de prueba debe concordar con los argumentos enviados y los identificadores observados durante las cuatro sesiones.

## Invariants

Un título, una descripción o el orden de required no cambian la pertenencia de un identificador. Una envoltura con nombre repetido puede contener registros externos.

## Examples

- Si data contiene su propio id y otro campo data, una descripción de salida no convierte ese id en el padre.
- Un id externo junto a data dentro de una colección data permite enlazar los tres registros con los identificadores 1 y 2.

## Do / Don't

Mantener los [límites de los valores enviados](mcp-pack-schema-boundaries.md) y el reconocimiento de envolturas.

## Tests

Ejecutar `python3 -B -m unittest -v test_parent_boundaries` y comparar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar los oráculos existentes, ampliar dependencias o usar servicios reales.
