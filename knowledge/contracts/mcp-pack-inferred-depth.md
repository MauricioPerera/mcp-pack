---
type: Task Contract
title: Profundidad de requisitos implícitos
task: mcp-pack-inferred-depth
intent: Conservar la profundidad de las claves inferidas al generar argumentos sin declaración de propiedad.
target: automation/record_companions.py
signature: companion_sets(check, budget, max_depth, max_fields, sample, bindings)
test_command: python -B -X utf8 -m unittest -v test_inferred_depth
budget:
  lines_max: 160
tests: test_inferred_depth.py
tests_sha256: fac68a10d34c1e9e1860cd78859d3ca602e07dbed1e7a223e03d0a4b397ec88a
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_companions.py, automation/record_requirements.py, automation/record_presence.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar la profundidad de las claves inferidas al generar argumentos sin declaración de propiedad.

## Interface

Comparar consultas con y sin declaración explícita de la misma propiedad y comprobar el identificador empleado.

## Invariants

La búsqueda mantiene los límites de siete niveles, cuarenta campos y 128 unidades de trabajo. Cada referencia o descenso de rama cuenta en la posición del requisito.

## Examples

- Un campo sin propiedades declarado en el séptimo nivel admite la muestra.
- En el octavo nivel se omite tanto la muestra del campo implícito como la del explícito.

## Do / Don't

Conservar los contratos [provisional-companions](mcp-pack-provisional-companions.md) y [branch-companions](mcp-pack-branch-companions.md) y sus pruebas. Usar solo catálogos sintéticos locales.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_inferred_depth` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en las pruebas selladas.
