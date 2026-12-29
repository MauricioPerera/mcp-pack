---
type: Task Contract
title: Claves de los enlaces y de los recibos
task: mcp-pack-relation-bindings
intent: Separar los extremos numéricos de una relación de las claves usadas en las consultas
target: automation/records.py
signature: Records.write(invoke, resources=None)
test_command: python3 -B -m unittest -v test_relation_bindings
budget:
  lines_max: 220
tests: test_relation_bindings.py
tests_sha256: ea540fd3183f663175ac597b786ad9f19f775a8d836bed540fbd6b48654a0262
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_ids.py, automation/record_rows.py, automation/generated.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Separar los extremos numéricos de una relación de las claves usadas en las consultas.

## Interface

Ejercitar respuestas anidadas, consultas y enlaces con identificadores enteros.

## Invariants

El identificador de consulta puede diferir del que identifica los nodos. Un recibo con una sola clave específica se distingue de una envoltura con un identificador genérico.

## Examples

- Si una fila tiene id igual a 1 y recordId igual a 101, se conecta el nodo 1 y se consulta el registro 101.
- Si el registro reproduce el dato sin identificador, la clave de su envoltura no se presenta como clave del registro.

## Do / Don't

Mantener la [identidad de los registros](mcp-pack-nested-lookups.md) y validar los extremos como argumentos reales. Rechazar extremos repetidos aunque las claves de consulta sean distintas.

## Tests

Ejecutar `python3 -B -m unittest -v test_relation_bindings` y contrastar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar oráculos previos, instalar dependencias adicionales o utilizar servidores reales.
