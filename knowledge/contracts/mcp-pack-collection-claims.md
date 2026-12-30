---
type: Task Contract
title: Marcadores únicos en colecciones homónimas
task: mcp-pack-collection-claims
intent: Probar un único propietario del marcador entre filas anónimas, escalares y colecciones con el nombre de un argumento vacío.
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None, *, initial=False, lookup=False)
test_command: python -B -X utf8 -m unittest -v test_collection_claims
budget:
  lines_max: 160
tests: test_collection_claims.py
tests_sha256: 4aa2725517b48332e2accbc256f633af82868538adf3f52057cc7f6efc13822b
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py, automation/record_links.py, automation/record_layout.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Probar un único propietario del marcador entre filas anónimas, escalares y colecciones con el nombre de un argumento vacío.

## Interface

Comprobar `RecordEvidence.verify(data, parent=None, labels=None, *, initial=False, lookup=False)` durante las cuatro sesiones de persistencia.

## Invariants

La copia exacta en metadatos de una segunda fila es una reclamación. Una clave o un prefijo carecen de ese valor. Las colecciones escalares y las agrupadas deben conservar cada fila completa.

## Examples

- Aceptar un grupo con identificador que devuelve filas completas bajo el nombre del argumento vacío.
- Rechazar tanto un escalar repetido como una copia en otra fila sin identificador cuando se enviaron dos campos marcados.

## Do / Don't

Conservar la [identificación de colecciones homónimas](mcp-pack-unmarked-collections.md) y utilizar datos sintéticos.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_collection_claims` sobre la base y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, dependencias adicionales o cambios en las pruebas selladas.
