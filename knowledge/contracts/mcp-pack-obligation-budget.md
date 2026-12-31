---
type: Task Contract
title: Trabajo compartido al inferir argumentos
task: mcp-pack-obligation-budget
intent: Limitar las ramas y referencias recorridas antes de construir una muestra.
target: automation/record_requirements.py
signature: mandatory_fields(check)
test_command: python -B -X utf8 -m unittest -v test_obligation_budget
budget:
  lines_max: 160
tests: test_obligation_budget.py
tests_sha256: c75f0b0d211e4011aa9aedbf22bbcc039744a16d2bf93e2c923c02c4c6059a6f
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_requirements.py, automation/record_presence.py, automation/record_companions.py, automation/record_lookups.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Limitar las ramas y referencias recorridas antes de construir una muestra.

## Interface

Observar las resoluciones locales de referencias durante la clasificación y la búsqueda de argumentos.

## Invariants

La precarga y las muestras posteriores comparten el presupuesto restante de 128 unidades. Una exploración parcial no añade obligaciones de alternativas aún indeterminadas.

## Examples

- Sin trabajo disponible no se resuelve ninguna referencia para precargar argumentos.
- Una referencia compartida sencilla sigue aportando su clave obligatoria.

## Do / Don't

Conservar los contratos [crossed-obligations](mcp-pack-crossed-obligations.md) y [inherited-lookups](mcp-pack-inherited-lookups.md) y sus pruebas. Usar solo catálogos sintéticos locales.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_obligation_budget` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en las pruebas selladas.
