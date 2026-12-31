---
type: Task Contract
title: Particiones de patrones y miembros adicionales
task: mcp-pack-pattern-partitions
intent: Cruzar por tipo cada patrón y su complemento para decidir qué valores pueden alcanzar una referencia circular.
target: automation/generated_coverage.py
signature: field_kinds(terms, name)
test_command: python -B -X utf8 -m unittest -v test_pattern_partitions
budget:
  lines_max: 130
tests: test_pattern_partitions.py
tests_sha256: 831ceea0b9b56ccf03bc1297b756f2635c25413f62de573dd9afdcd31d2dc092
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_coverage.py, automation/generated_conditions.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Cruzar por tipo cada patrón y su complemento para decidir qué valores pueden alcanzar una referencia circular.

## Interface

Conservar `field_kinds(terms, name)` y comprobar el resultado con catálogos sintéticos y referencias locales.

## Invariants

Las excepciones nominales mantienen sus restricciones y su capacidad. Cada ruta conserva todas las regiones compatibles. Las expresiones distintas pueden coincidir entre sí.

## Examples

- Detener la primera página y las escrituras cuando dos particiones incompatibles solo admiten el objeto vacío.
- Aceptar una propiedad sin evaluar cuya referencia exige un tipo descartado en todas las regiones.

## Do / Don't

Respetar los contratos [remaining-fields](mcp-pack-remaining-fields.md) y [field-exceptions](mcp-pack-field-exceptions.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_pattern_partitions` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
