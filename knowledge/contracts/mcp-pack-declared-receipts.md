---
type: Task Contract
title: Identificadores de recibos de escritura declarados
task: mcp-pack-declared-receipts
intent: Usar la clave declarada en la ruta efectiva del recibo para las consultas generadas.
target: automation/record_ids.py
signature: returned_ids(data, sent)
test_command: python3 -B -m unittest -v test_declared_receipts
budget:
  lines_max: 135
tests: test_declared_receipts.py
tests_sha256: 91645e5cfabea580b8cccddf9bbda6edf5da934f9e5bad7e14c8eb995af76136
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_ids.py, automation/generated.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Usar la clave declarada en la ruta efectiva del recibo para las consultas generadas.

## Interface

Observar los parámetros de la consulta posterior a una escritura sintética.

## Invariants

Las declaraciones activas distinguen el recibo y los metadatos. Las filas con datos modificados o varios candidatos incompatibles no acreditan una identidad.

## Examples

- Si se declara id en la raíz, conservar ese valor frente a un recordId incidental dentro de audit.
- Una declaración anidada o una fila que reproduce el dato enviado puede identificar el registro.

## Do / Don't

Preservar el [contrato anterior](mcp-pack-enriched-lookups.md) y sus pruebas. Usar catálogos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_declared_receipts` sobre el control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
