---
type: Task Contract
title: Negación en conjunciones equivalentes
task: mcp-pack-predicate-negations
intent: Reconocer la repetición de una negación y la conjunción de condiciones independientes sin perder su polaridad.
target: automation/generated_predicates.py
signature: identity(rule, scope)
test_command: python -B -X utf8 -m unittest -v test_predicate_negations
budget:
  lines_max: 115
tests: test_predicate_negations.py
tests_sha256: 233b88e16a5bb748f5ebce4cafb2370ec8cdf4b2840a1f8cf5c15093a2d3345d
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_predicates.py, automation/generated_conjunctions.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reconocer la repetición de una negación y la conjunción de condiciones independientes sin perder su polaridad.

## Interface

Conservar `identity(rule, scope)` y comprobar el resultado con catálogos sintéticos y referencias locales.

## Invariants

Las referencias conservan sus destinos y los predicados que dependen de palabras vecinas conservan su contexto. La validación sigue el orden original.

## Examples

- Rechazar un ciclo cuando una condición repite la negación mediante allOf.
- Conservar la salida que depende de una condición adicional o de la cobertura de otra palabra.

## Do / Don't

Respetar los contratos [neutral-siblings](mcp-pack-neutral-siblings.md) y [singleton-conjunctions](mcp-pack-singleton-conjunctions.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_predicate_negations` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
