---
type: Task Contract
title: Orden de las colecciones observadas
task: mcp-pack-collection-order
intent: Aceptar reordenaciones de filas y grupos sin perder datos en las huellas de persistencia.
target: automation/records.py
signature: Records.verify_records(invoke, resources, phase)
test_command: python3 -B -m unittest -v test_collection_order
budget:
  lines_max: 220
tests: test_collection_order.py
tests_sha256: 97ee12c0b3a502dd9d3b7e8f17b86a61d334bffd2f9a87abe9c14b6dd53fe8da
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_identity.py, automation/record_rows.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Aceptar reordenaciones de filas y grupos sin perder datos en las huellas de persistencia.

## Interface

Comparar las huellas de tres registros en las cuatro sesiones con y sin consulta individual.

## Invariants

El orden de las listas internas y los valores auxiliares permanece significativo. Solo las colecciones que conducen a filas pueden cambiar de orden.

## Examples

- Aceptar grupos anidados y filas en orden inverso al recuperar el almacén.
- Detectar un id cambiado, una secuencia interna invertida o una alteración de los totales.

## Do / Don't

Mantener la [comparación de números exactos](mcp-pack-persistence-dialects.md) y usar respuestas sintéticas.

## Tests

Ejecutar `python3 -B -m unittest -v test_collection_order` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
