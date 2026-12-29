---
type: Task Contract
title: Identificadores y horas en las llamadas
task: mcp-pack-wire-examples
intent: Conservar identificadores enteros y validar la hora completa en ambas direcciones.
target: automation/generated.py
signature: exercise(tools, invoke), check_result(tool, reply)
test_command: python3 -B -m unittest -v test_wire_examples
budget:
  lines_max: 210
tests: test_wire_examples.py
tests_sha256: f780266601bea99e417041f755fe76c1a450c59fe43636285cf0dad290d595f2
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/generated_numbers.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Conservar identificadores enteros y validar la hora completa en ambas direcciones.

## Interface

`exercise(tools, invoke), check_result(tool, reply)`

## Invariants

Las notaciones decimales equivalentes producen la misma consulta. Ninguna hora con un salto de línea final pasa como válida por instalar un comprobador opcional.

## Examples

- Consultar el entero 9007199254740993 cuando el servidor lo devuelve con .0.
- Rechazar una hora con datos adicionales y aceptar una hora UTC completa.

## Do / Don't

Usar datos sintéticos y conservar las interfaces existentes. No modificar dependencias ni pruebas anteriores.

## Tests

Ejecutar `python3 -B -m unittest -v test_wire_examples` y contrastar con la copia de control.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o datos de usuarios.
