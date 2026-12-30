---
type: Task Contract
title: Orden de las colecciones paralelas
task: mcp-pack-parallel-collections
intent: Permitir el reordenamiento independiente de cada colección que contiene registros acreditados.
target: automation/records.py
signature: Records.verify_records(invoke, resources, phase)
test_command: python -B -X utf8 -m unittest -v test_parallel_collections
budget:
  lines_max: 220
tests: test_parallel_collections.py
tests_sha256: 1ec033ce1f9fe00d0c9ca3fb42594aabdf7aa903a7da07b22f6e0fea59427ea5
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_identity.py, automation/record_rows.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Permitir el reordenamiento independiente de cada colección que contiene registros acreditados.

## Interface

Comprobar `Records.verify_records(invoke, resources, phase)` durante las cuatro sesiones de persistencia.

## Invariants

Las huellas admiten cambios de orden de las filas y sus grupos en cualquier colección acreditada. Mantienen la identidad, la posición de las listas internas y el orden de los datos auxiliares, incluso bajo claves homónimas.

## Examples

- Aceptar que se inviertan dos filas de la colección izquierda al consultar un registro de la derecha.
- Detectar el cambio de orden de una lista auxiliar bajo otra clave o en un grupo distinto.

## Do / Don't

Conservar las [garantías anteriores](mcp-pack-collection-order.md) y usar solo datos sintéticos.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_parallel_collections` sobre el control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, dependencias adicionales o cambios en las pruebas selladas.
