---
type: Task Contract
title: Autoridad de referencias en recursos descubiertos por pasos
task: mcp-pack-scope-authorities
intent: Comprobar las referencias relativas con la base definitiva del recurso antes de seguir el cursor.
target: automation/generated_references.py
signature: _resolve_all(resolver, schema, dialect, *, inputs=False)
test_command: python -B -X utf8 -m unittest -v test_scope_authorities
budget:
  lines_max: 220
tests: test_scope_authorities.py
tests_sha256: 9cbd08db43c58c056446d8904077f186804a5f2b5c9c6b06764e048c4c91911f
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_references.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Comprobar las referencias relativas con la base definitiva del recurso antes de seguir el cursor.

## Interface

Conservar `_resolve_all(resolver, schema, dialect, *, inputs=False)` y comprobar el comportamiento mediante esquemas locales y sesiones simuladas.

## Invariants

La llegada indirecta al contenedor no cambia la base efectiva. Se conservan las comprobaciones de sintaxis y la exigencia de un servidor HTTP o HTTPS en el índice estable.

## Examples

- Aceptar la ruta de un recurso file aunque el documento exterior use HTTPS y el puntero al padre sea indirecto.
- Rechazar la misma ruta bajo HTTPS o una secuencia porcentual inválida en un destino activo.

## Do / Don't

Respetar los contratos [relative-authorities](mcp-pack-relative-authorities.md) y [reference-retries](mcp-pack-reference-retries.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_scope_authorities` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
