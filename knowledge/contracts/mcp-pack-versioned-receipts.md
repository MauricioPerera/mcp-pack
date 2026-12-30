---
type: Task Contract
title: Identidad de recibos con versión
task: mcp-pack-versioned-receipts
intent: Usar la clave de un recibo tipado con metadatos cuando comparte nombre con el campo enviado.
target: automation/record_ids.py
signature: returned_ids(data, sent, output_schema=None)
test_command: python -B -X utf8 -m unittest -v test_versioned_receipts
budget:
  lines_max: 135
tests: test_versioned_receipts.py
tests_sha256: 0e5f50d325470708c856d1a0afb692e5364abb08f089da5b3ec671dc32cb4052
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_ids.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Usar la clave de un recibo tipado con metadatos cuando comparte nombre con el campo enviado.

## Interface

Comprobar la identidad seleccionada y los argumentos de la consulta posterior a una escritura.

## Invariants

La declaración de identidad debe estar activa en la ruta observada. Un eco, una alteración del dato enviado y varias filas en conflicto no acreditan una identidad.

## Examples

- Un acuse en data que declara id y version permite consultar por el identificador recibido.
- Una proyección que conserva un identificador interno no aporta una clave externa.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-declared-receipts.md) y sus pruebas. Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_versioned_receipts` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
