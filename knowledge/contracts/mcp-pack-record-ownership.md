---
type: Task Contract
title: Evidencia completa de una fila e identidad del padre
task: mcp-pack-record-ownership
intent: Impedir que datos internos, textos parciales y campos incompletos acrediten un registro
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None)
test_command: python3 -B -m unittest -v test_record_ownership
budget:
  lines_max: 160
tests: test_record_ownership.py
tests_sha256: ece587e77200a211cb483223cee8473a1ce0cfbb9c9aeee79ee58db5264ff80a
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/records.py, automation/persistence.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Reconocer la identidad externa de la fila y el valor enviado completo, también dentro de colecciones y respuestas de texto.

## Interface

Conservar las sesiones de Probe y Records, la selección de relaciones y los identificadores enviados a las consultas.

## Invariants

Todos los campos marcados pertenecen a la misma fila. El marcador es un valor exacto y una fila añadida al dato no puede duplicarlo con otra identidad. Solo un identificador externo puede habilitar la relación con el padre.

## Examples

- Un objeto que tiene su propio id y un campo de texto no proporciona por sí solo el id del registro padre.
- Si se enviaron data y title con el marcador, que solo se conserve title impide acreditar la escritura.
- Una colección de textos exactos es válida. Una clave de objeto o una subcadena no acredita persistencia.

## Do / Don't

Mantener los [límites de cada fila](mcp-pack-record-boundaries.md) y sus [rutas de identidad](mcp-pack-owner-paths.md). Admitir metadatos independientes y confirmaciones de escritura con solo el identificador.

## Tests

Ejecutar `python3 -B -m unittest -v test_record_ownership`. Contrastar las cuatro sesiones, las nueve consultas de control y el acceso mediante recursos locales.

## Constraints

PARAR y reportar si hay que sustituir los oráculos anteriores, usar datos particulares o ampliar dependencias.
