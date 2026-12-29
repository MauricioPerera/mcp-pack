---
type: Task Contract
title: Extremos de relaciones dirigidas
task: mcp-pack-directed-ids
intent: Exigir tres nodos distinguibles y dos enlaces orientados con los identificadores devueltos
target: automation/records.py
signature: Records.write(invoke, resources=None)
test_command: python3 -B -m unittest -v test_directed_ids
budget:
  lines_max: 220
tests: test_directed_ids.py
tests_sha256: 795a194caa9b2b390fdffc7415b3c70e52780265ea4a0d525504e660a773fd5d
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_rows.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Exigir tres nodos distinguibles y dos enlaces orientados con los identificadores devueltos.

## Interface

Ejercitar sourceId y targetId frente a los nodos persistidos y a los acuses sin marcador.

## Invariants

Los extremos de tipo ID reutilizan la identidad de la fila. Una identidad repetida no acredita tres nodos. Las relaciones basadas en valores conservan su comportamiento.

## Examples

- Un escritor que devuelve record_id permite conectar node-1 con node-2 y node-2 con node-3.
- Una única referencia a sí mismo no acredita dos enlaces entre tres nodos distintos.

## Do / Don't

Conservar los [valores numéricos de los vínculos](mcp-pack-record-link-numbers.md) y los identificadores de los registros. No imponer exclusividad a llamadas independientes sin vínculos.

## Tests

Ejecutar `python3 -B -m unittest -v test_directed_ids` y contrastar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar oráculos previos, instalar dependencias adicionales o utilizar servidores reales.
