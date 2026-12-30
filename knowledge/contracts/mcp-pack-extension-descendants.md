---
type: Task Contract
title: Destinos independientes bajo extensiones inválidas
task: mcp-pack-extension-descendants
intent: Conservar la firma de un esquema señalado por un puntero aunque su contenedor opcional sea inválido.
target: automation/tool_schemas.py
signature: signature(schema, dialect="")
test_command: python -B -X utf8 -m unittest -v test_extension_descendants
budget:
  lines_max: 450
tests: test_extension_descendants.py
tests_sha256: 5087ca990922fec74d6d2f505ea24cb929d259fbeefc54a397aa8f33fe1c1595
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/tool_schemas.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar la firma de un esquema señalado por un puntero aunque su contenedor opcional sea inválido.

## Interface

Conservar `signature(schema, dialect="")` y comprobar el resultado mediante catálogos locales y sesiones simuladas.

## Invariants

Ambos verificadores comparan las restricciones de cada destino. Solo las posiciones de esquema admiten normalización. Los valores literales conservan su tipo y las listas de datos conservan su orden.

## Examples

- Aceptar el cambio de descripción de un descendiente activo dentro de una extensión de Draft 7.
- Detectar cambios del tipo del descendiente, de una descripción sin referencia o del orden de una lista literal adyacente.

## Do / Don't

Respetar los contratos [inactive-vocabulary](mcp-pack-inactive-vocabulary.md) y [schema-views](mcp-pack-schema-views.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_extension_descendants` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
