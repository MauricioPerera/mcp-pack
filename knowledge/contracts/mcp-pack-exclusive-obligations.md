---
type: Task Contract
title: Obligaciones de alternativas exclusivas
task: mcp-pack-exclusive-obligations
intent: Deducir las claves comunes solo entre rutas compatibles de la entrada.
target: automation/record_requirements.py
signature: mandatory_fields(check)
test_command: python -B -X utf8 -m unittest -v test_exclusive_obligations
budget:
  lines_max: 160
tests: test_exclusive_obligations.py
tests_sha256: 37cac67070d2536ccdee389951cefafb33f5147b44dea5b2c7d21d9ee7538e25
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_requirements.py, automation/record_presence.py, automation/record_companions.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Deducir las claves comunes solo entre rutas compatibles de la entrada.

## Interface

Contrastar la inferencia con las combinaciones de claves válidas y comprobar la consulta tras la escritura.

## Invariants

Mantener cada recurso y su dialecto. La presencia de una clave no demuestra una condición sobre su valor. Una rama no explorada no se puede descartar.

## Examples

- Si una condición obliga a incluir las dos claves de una alternativa exclusiva, se conserva la otra ruta y su identificador.
- Una alternativa inclusiva o una restricción de valor puede conservar una ruta sin identificador.

## Do / Don't

Conservar los contratos [crossed-obligations](mcp-pack-crossed-obligations.md) y [guarded-obligations](mcp-pack-guarded-obligations.md) y sus pruebas. Usar solo catálogos sintéticos locales.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_exclusive_obligations` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en las pruebas selladas.
