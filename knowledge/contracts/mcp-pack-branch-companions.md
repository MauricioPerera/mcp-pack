---
type: Task Contract
title: Argumentos de consulta en condiciones y alternativas
task: mcp-pack-branch-companions
intent: Reevaluar las condiciones al incorporar argumentos y construir las dependencias de cada alternativa por separado.
target: automation/record_lookups.py
signature: conjunctive_fields(check, budget, max_depth, max_fields, sample, bindings)
test_command: python -B -X utf8 -m unittest -v test_branch_companions
budget:
  lines_max: 160
tests: test_branch_companions.py
tests_sha256: fd005be36f16b1e35f40df23e398275b4cbafb08d46c9babfdaeaec9fd38d935
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_lookups.py, automation/record_companions.py, automation/generated_fields.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reevaluar las condiciones al incorporar argumentos y construir las dependencias de cada alternativa por separado.

## Interface

Comparar las llamadas que usan el identificador recibido con la validación íntegra de sus argumentos.

## Invariants

El orden de las conjunciones conserva los requisitos activos. Cada alternativa mantiene su ámbito y comparte el presupuesto de la muestra. El límite de cuarenta campos incluye las claves recibidas.

## Examples

- Una condición que añade flag activa la página 4 aunque su regla se encuentre antes en la conjunción.
- Si se excluye una alternativa, la otra puede enviar su propia página sin heredar argumentos de la primera.

## Do / Don't

Conservar los contratos [companion-arguments](mcp-pack-companion-arguments.md) y [lookup-alternatives](mcp-pack-lookup-alternatives.md) y sus pruebas anteriores. Usar catálogos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_branch_companions` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en pruebas selladas.
