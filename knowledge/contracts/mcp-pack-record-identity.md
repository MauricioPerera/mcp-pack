---
type: Task Contract
title: Identidad de registros entre sesiones
task: mcp-pack-record-identity
intent: Verificar permisos y relaciones de una misma fila con tipos JSON exactos.
target: automation/records.py
signature: Records.check_live(tools), Records.verify_records(invoke, resources, phase)
test_command: python3 -B -m unittest -v test_record_identity
budget:
  lines_max: 220
tests: test_record_identity.py
tests_sha256: 77d8ac066225d2d416a934af5f3e62f54686f7171c3b35953e14cc9f60833a63
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/persistence.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Verificar permisos y relaciones de una misma fila con tipos JSON exactos.

## Interface

`Records.check_live(tools), Records.verify_records(invoke, resources, phase)`

## Invariants

Las anotaciones deben seguir habilitando la llamada antes de escribir. El marcador, la clave y el antecesor tienen que corresponder al registro solicitado. Las identidades numéricas equivalentes se conservan.

## Examples

- Bloquear cambios entre false y 0 o entre true y 1 en escritores y lectores.
- Rechazar un identificador en una fila y su marcador en otra, o el padre en una clave ajena.

## Do / Don't

Usar datos sintéticos y conservar las interfaces existentes. No modificar dependencias ni pruebas anteriores.

## Tests

Ejecutar `python3 -B -m unittest -v test_record_identity` y contrastar con la copia de control.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o datos de usuarios.
