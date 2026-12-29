---
type: Task Contract
title: Consultas generadas con identificadores de registro
task: mcp-pack-generated-lookups
intent: Ejecutar la escritura antes de una consulta que requiere un identificador y vincular el valor devuelto
target: automation/generated.py
signature: exercise(tools, invoke)
test_command: python3 -B -m unittest -v test_generated_lookups
budget:
  lines_max: 210
tests: test_generated_lookups.py
tests_sha256: 1d87964374a9b202280fb67d9028e00b1b982e7e774a4a8955b213e42c829135
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/persistence.py, automation/records.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Ejecutar la escritura antes de una consulta que requiere un identificador y vincular el valor devuelto.

## Interface

Conservar el resultado de cobertura y el orden relativo de las herramientas que no son consultas por identidad.

## Invariants

La lectura distingue id, los sufijos _id e Id y los valores devueltos con el nombre exacto. El uso de un id genérico requiere una sola clave candidata y argumentos válidos.

## Examples

- Una consulta get(recordId) anunciada antes de put usa el 37 devuelto por la escritura.
- Una consulta con sourceId y targetId no toma un único id genérico para ambos extremos.

## Do / Don't

Conservar la [precisión de los mensajes](mcp-pack-wire-examples.md) y los límites de las muestras. Evitar asociaciones ambiguas.

## Tests

Ejecutar `python3 -B -m unittest -v test_generated_lookups` y comparar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar los oráculos existentes, ampliar dependencias o usar servicios reales.
