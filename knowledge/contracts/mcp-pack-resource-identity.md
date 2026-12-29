---
type: Task Contract
title: Identidad y ámbito de recursos locales
task: mcp-pack-resource-identity
intent: Resolver cada destino en su ámbito sin depender del orden de claves.
target: automation/generated_resources.py
signature: validate_resources(schema, cls, validate_view)
test_command: python3 -B -m unittest -v test_resource_identity
budget:
  lines_max: 200
tests: test_resource_identity.py
tests_sha256: 6030a9b124ce7e0b09c56346f7e099327a88f0732719ea51ea0d2b26b6658fb2
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_resources.py, automation/generated_references.py, automation/generated_numbers.py, automation/generated.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Resolver cada destino en su ámbito sin depender del orden de claves.

## Interface

`validate_resources(schema, cls, validate_view)`

## Invariants

Validar identificadores, anclas y escapes antes de solicitar otra página. Conservar ámbito y dialecto al comprobar la respuesta real. Los datos sin referencia siguen opacos.

## Examples

- Rechazar item y ./item bajo la misma base y permitir la misma ancla en recursos distintos.
- Aplicar la restricción interna de una extensión y resolver dependencias mixtas en ambos órdenes.

## Do / Don't

Usar datos sintéticos y conservar las interfaces existentes. No modificar dependencias ni pruebas anteriores.

## Tests

Ejecutar `python3 -B -m unittest -v test_resource_identity` y contrastar con la copia de control.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o datos de usuarios.
