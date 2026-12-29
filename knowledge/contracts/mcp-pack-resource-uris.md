---
type: Task Contract
title: Sintaxis de referencias URI activas
task: mcp-pack-resource-uris
intent: Descartar las referencias URI mal formadas antes de avanzar en el catálogo.
target: automation/generated_resources.py
signature: references(node, *, validate=True, dialect=None)
test_command: python3 -B -m unittest -v test_resource_uris
budget:
  lines_max: 200
tests: test_resource_uris.py
tests_sha256: 648946578e9e78938a21496d8846501bbcaabfbf9c4d465a07d0841a0d88a882
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_resources.py, automation/generated_uris.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Descartar las referencias URI mal formadas antes de avanzar en el catálogo.

## Interface

Comprobar las llamadas de una sesión generada con dos páginas simuladas.

## Invariants

La ruta activa exige una autoridad y caracteres válidos. Las referencias relativas y literales permanecen disponibles. Ningún identificador desencadena solicitudes de red.

## Examples

- Rechazar un puerto alfabético, incluso en una propiedad opcional.
- Aceptar un puerto decimal, una dirección IPv6 y rutas relativas con escapes válidos.

## Do / Don't

Preservar los contratos [review-candidates](mcp-pack-review-candidates.md) y [schema-resources](mcp-pack-schema-resources.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_resource_uris` en el control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
