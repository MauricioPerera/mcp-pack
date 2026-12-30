---
type: Task Contract
title: Autoridad de los recursos tras validar los destinos
task: mcp-pack-final-scopes
intent: Usar la base definitiva de cada referencia y de cada identificador al comprobar la autoridad de las URI locales.
target: automation/generated_references.py
signature: _resolve_all(resolver, schema, dialect, *, inputs=False)
test_command: python -B -X utf8 -m unittest -v test_final_scopes
budget:
  lines_max: 220
tests: test_final_scopes.py
tests_sha256: 5de540cb684b05f844fe6d48f381c715f73318e5f41b71ecd90174f1d01a0709
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_references.py, automation/generated_resources.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Usar la base definitiva de cada referencia y de cada identificador al comprobar la autoridad de las URI locales.

## Interface

Conservar `_resolve_all(resolver, schema, dialect, *, inputs=False)` y comprobar el resultado mediante catálogos locales y sesiones simuladas.

## Invariants

Los punteros permiten descubrir el recurso padre antes de decidir la validez de una autoridad heredada. Un destino opcional inválido no sustituye al recurso de un descendiente activo. La sintaxis de las URI activas sigue siendo obligatoria.

## Examples

- Rechazar en la primera página una referencia que queda sin servidor al recuperar su base HTTPS.
- Aceptar un identificador relativo al descubrir por una referencia absoluta que su recurso padre usa file.

## Do / Don't

Respetar los contratos [scope-authorities](mcp-pack-scope-authorities.md) y [reference-retries](mcp-pack-reference-retries.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_final_scopes` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
