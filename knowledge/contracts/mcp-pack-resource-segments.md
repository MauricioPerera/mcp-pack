---
type: Task Contract
title: Resolución de rutas de recursos con segmentos vacíos
task: mcp-pack-resource-segments
intent: Conservar los segmentos vacíos significativos al registrar recursos y resolver referencias locales.
target: automation/generated_references.py
signature: lookup(self, ref, keyword="$ref")
test_command: python3 -B -m unittest -v test_resource_segments
budget:
  lines_max: 230
tests: test_resource_segments.py
tests_sha256: 1873410f8be63b75a3fd3c0bdf8ef949ab5e859495a6760dd5194be675340549
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_references.py, automation/generated_uris.py, automation/generated_resources.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar los segmentos vacíos significativos al registrar recursos y resolver referencias locales.

## Interface

Comprobar `lookup(self, ref, keyword="$ref")` mediante catálogos sintéticos y los puntos de entrada del verificador.

## Invariants

Resolver un nombre relativo y su forma absoluta debe seleccionar el mismo esquema dentro del documento, también con esquemas URI jerárquicos propios.

## Examples

- Exigir la propiedad del recurso a//b aunque exista otro recurso a/b.
- Seguir detectando identificadores equivalentes tras eliminar los segmentos de punto.

## Do / Don't

Preservar los contratos [resource-identity](mcp-pack-resource-identity.md) y [reference-paths](mcp-pack-reference-paths.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_resource_segments` con el control, la corrección y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
