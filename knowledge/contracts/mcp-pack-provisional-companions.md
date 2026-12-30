---
type: Task Contract
title: Presencia de argumentos obligatorios en consultas
task: mcp-pack-provisional-companions
intent: Elegir la rama de presencia con las claves obligatorias aunque falte un valor provisional compatible.
target: automation/record_companions.py
signature: companion_sets(check, budget, max_depth, max_fields, sample, bindings)
test_command: python -B -X utf8 -m unittest -v test_provisional_companions
budget:
  lines_max: 160
tests: test_provisional_companions.py
tests_sha256: e287f5f026c09993f8d90adbeeef63d3c08dde65d356da14c1165215ce4e2c8e
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_companions.py, automation/record_requirements.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Elegir la rama de presencia con las claves obligatorias aunque falte un valor provisional compatible.

## Interface

Examinar los argumentos que el generador envía junto con la clave devuelta por la escritura.

## Invariants

Conservar los identificadores y el presupuesto compartido. Las condiciones de valor se evalúan con los datos, las de presencia con las claves exigidas. Validar la llamada completa antes de enviarla.

## Examples

- Si el registro 101 exige flag, se envía la página 4 aunque una rama provisional prohíba flag. Para el registro 102 se conserva la página 9.
- Una contradicción permanente impide la llamada.

## Do / Don't

Conservar los contratos [branch-companions](mcp-pack-branch-companions.md) y [guarded-obligations](mcp-pack-guarded-obligations.md) y sus pruebas. Usar solo catálogos sintéticos locales.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_provisional_companions` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en pruebas selladas.
