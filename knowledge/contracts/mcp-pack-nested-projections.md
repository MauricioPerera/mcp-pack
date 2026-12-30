---
type: Task Contract
title: Proyecciones de claves internas anidadas
task: mcp-pack-nested-projections
intent: Separar la identidad del registro de las claves internas del valor original.
target: automation/record_ids.py
signature: returned_ids(data, sent, output_schema=None)
test_command: python -B -X utf8 -m unittest -v test_nested_projections
budget:
  lines_max: 135
tests: test_nested_projections.py
tests_sha256: 444f89423e4a2b030a31f7e43f2c86c70e4bfe3bb6e9c652102552151167b570
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_ids.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Separar la identidad del registro de las claves internas del valor original.

## Interface

Observar las claves de recibos sintéticos y los argumentos enviados a la consulta posterior.

## Invariants

Un recibo en el campo enviado no puede reutilizar la misma clave con el mismo valor JSON de un objeto interior o de un elemento de lista. Se mantienen las claves externas distintas y los tipos originales.

## Examples

- Si se envía un elemento con id 47, un recibo con id 47 y versión 2 en el mismo campo no aporta una clave externa.
- La clave externa 101 sigue siendo utilizable. El booleano verdadero no equivale al entero 1.

## Do / Don't

Mantener el [contrato anterior](mcp-pack-versioned-receipts.md) y sus pruebas. Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_nested_projections` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
