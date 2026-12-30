---
type: Task Contract
title: Copias completas en campos sin marcador
task: mcp-pack-unmarked-copies
intent: Detectar una segunda fila que oculta el marcador bajo una clave enviada sin él.
target: automation/record_rows.py
signature: RecordEvidence._records(data, *, rename=True, claimed=False)
test_command: python3 -B -m unittest -v test_unmarked_copies
budget:
  lines_max: 160
tests: test_unmarked_copies.py
tests_sha256: 68f84f3771f02a1656509d5ec78e87b4988f636bf82edfaf80f202b4d24c9e78
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Detectar una segunda fila que oculta el marcador bajo una clave enviada sin él.

## Interface

Observar las respuestas de escritura, listado y consulta con registros adicionales identificados.

## Invariants

La copia completa sigue siendo una reclamación dentro de objetos y listas. Una proyección incompleta, una clave JSON o una subcadena carecen de esa evidencia.

## Examples

- Rechazar una copia dentro de meta.alias aunque el argumento meta se enviara vacío.
- Aceptar una posición de una secuencia de dos elementos y un texto que solo comparte el prefijo.

## Do / Don't

Mantener la [identificación de filas añadidas](mcp-pack-marker-descendants.md) y usar respuestas sintéticas.

## Tests

Ejecutar `python3 -B -m unittest -v test_unmarked_copies` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
