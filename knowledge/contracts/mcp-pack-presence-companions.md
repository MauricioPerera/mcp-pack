---
type: Task Contract
title: Condiciones equivalentes de presencia
task: mcp-pack-presence-companions
intent: Reevaluar las condiciones de presencia con las claves obligatorias incluso si una rama provisional bloquea su valor.
target: automation/record_companions.py
signature: companion_sets(check, budget, max_depth, max_fields, sample, bindings)
test_command: python -B -X utf8 -m unittest -v test_presence_companions
budget:
  lines_max: 160
tests: test_presence_companions.py
tests_sha256: 20ef24fec54e81869bae1db9fcf36056f68688e54d8484b6426e0be909b782ec
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_companions.py, automation/record_requirements.py, automation/record_presence.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reevaluar las condiciones de presencia con las claves obligatorias incluso si una rama provisional bloquea su valor.

## Interface

Comparar las llamadas y los argumentos finales con dos identificadores reales de prueba y ambas posiciones de cada fragmento.

## Invariants

Conservar el ámbito del recurso. Los predicados que restringen valores requieren validación con los argumentos. Descartar las declaraciones provisionales cuando cambie la rama.

## Examples

- Una propiedad sin restricciones y una alternativa única conservan la condición de presencia.
- Una constante distinta o dos alternativas satisfechas no hacen verdadera una condición exclusiva.

## Do / Don't

Conservar los contratos [provisional-companions](mcp-pack-provisional-companions.md) y [branch-companions](mcp-pack-branch-companions.md) y sus pruebas. Usar solo catálogos sintéticos locales.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_presence_companions` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en las pruebas selladas.
