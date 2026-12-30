---
type: Task Contract
title: Metadatos del recibo y datos compuestos
task: mcp-pack-compound-receipts
intent: Reconocer el padre de un objeto o lista mediante un acuse tipado que admita metadatos.
target: automation/record_layout.py
signature: parent_field(writer, sent, *, observed=None)
test_command: python3 -B -m unittest -v test_compound_receipts
budget:
  lines_max: 225
tests: test_compound_receipts.py
tests_sha256: 7b45c3df09a10b56e1a41ff2e9baac92016acb18531893518d2b69b04652c013
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_layout.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reconocer el padre de un objeto o lista mediante un acuse tipado que admita metadatos.

## Interface

Verificar las claves de la respuesta de escritura y las referencias al padre en las tres filas observadas.

## Invariants

Los metadatos que admite el esquema conservan la identidad del recibo. Las proyecciones de la entrada y los identificadores en conflicto impiden atribuir una identidad externa.

## Examples

- Conservar la cadena de padres cuando un recibo con id añade una versión permitida.
- Rechazar una clave adicional contradictoria y detectar un padre perdido al reiniciar.

## Do / Don't

Mantener la [selección de recibos](mcp-pack-review-receipts.md) y usar respuestas sintéticas.

## Tests

Ejecutar `python3 -B -m unittest -v test_compound_receipts` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
