---
type: Task Contract
title: Identificadores antiguos con fragmento
task: mcp-pack-legacy-fragments
intent: Resolver los identificadores y las anclas de Draft 4, 6 y 7 por la misma dirección local y descartar las colisiones.
target: automation/generated_resources.py
signature: Document.add(self, schema, cls, base, *, lexical=False, strict=False)
test_command: python -B -X utf8 -m unittest -v test_legacy_fragments
budget:
  lines_max: 200
tests: test_legacy_fragments.py
tests_sha256: 2ab42a6410ffa383bb2c7fa67e819ebcd010c0db9846299fe52a5a2492a8ad29
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_resources.py, automation/generated_references.py, automation/generated.py, automation/generated_identifiers.py, automation/tool_schemas.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Resolver los identificadores y las anclas de Draft 4, 6 y 7 por la misma dirección local y descartar las colisiones.

## Interface

Conservar `Document.add(self, schema, cls, base, *, lexical=False, strict=False)` y comprobar el resultado con catálogos sintéticos y referencias locales.

## Invariants

Dos declaraciones activas distintas para la misma dirección detienen el catálogo. Dos recursos pueden compartir el nombre de un ancla. Se mantienen las palabras inactivas de cada dialecto.

## Examples

- Rechazar dos declaraciones para la misma URI en cualquier orden antes de pedir otra página.
- Aplicar la restricción de un único destino mediante su fragmento y por su URI completa.

## Do / Don't

Respetar los contratos [resource-identity](mcp-pack-resource-identity.md) y [reference-dialects](mcp-pack-reference-dialects.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_legacy_fragments` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
