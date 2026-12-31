---
type: Task Contract
title: Marcadores repetidos en filas sin identificador
task: mcp-pack-anonymous-duplicates
intent: Detectar otra reclamación del marcador exacto en campos alterados y metadatos de una fila anónima.
target: automation/record_rows.py
signature: RecordEvidence._records(data, *, rename=True, claimed=False)
test_command: python -B -X utf8 -m unittest -v test_anonymous_duplicates
budget:
  lines_max: 160
tests: test_anonymous_duplicates.py
tests_sha256: 4df56651eb56dc86dbc69527b8f905ac35107c41c1fc05b3a1d724309b233e8b
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Detectar otra reclamación del marcador exacto en campos alterados y metadatos de una fila anónima.

## Interface

Comprobar `RecordEvidence._records(data, *, rename=True, claimed=False)` en cuatro sesiones de persistencia con un catálogo sintético local.

## Invariants

Una fila que conserva los nombres de los campos y cambia sus valores no puede esconder una copia del marcador escalar entre objetos o listas. Las coincidencias parciales y las proyecciones incompletas de secuencias no prueban una copia completa.

## Examples

- Rechazar una segunda fila que copia el texto en un alias anidado aunque otro campo sea una lista.
- Permitir valores que solo comparten el prefijo en escritura, lectura y consulta.

## Do / Don't

Conservar [la propiedad única de los marcadores](mcp-pack-collection-claims.md) y sus regresiones previas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_anonymous_duplicates` en la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, servicios externos, dependencias adicionales o cambios en pruebas selladas.
