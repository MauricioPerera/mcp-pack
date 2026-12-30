---
type: Task Contract
title: Identidad de los destinos de referencia en la firma del catálogo
task: mcp-pack-schema-views
intent: Comparar cada uso activo de un destino local sin confundir anotaciones y datos literales.
target: automation/tool_schemas.py
signature: signature(schema, dialect)
test_command: python3 -B -m unittest -v test_schema_views
budget:
  lines_max: 450
tests: test_schema_views.py
tests_sha256: b84a3a4e6a17002005a38ddd539dee8090f6aa36ee19526bbc56f4611102ccd7
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/tool_schemas.py, automation/schema_paths.py, automation/generated_uris.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Comparar cada uso activo de un destino local sin confundir anotaciones y datos literales.

## Interface

Comparar un paquete temporal y la sesión nativa antes de llamar a una herramienta.

## Invariants

Un mapa de esquemas puede ser también el destino de una referencia. Cada uso conserva sus datos literales. Una extensión solo se interpreta como esquema cuando se la referencia. La comparación funciona sin dependencias de terceros ni acceso a la red.

## Examples

- Rechazar el cambio de una descripción usada como valor literal de const al apuntar al mapa de definiciones.
- Aceptar cambios de descripción y orden de required en una extensión activa y conservar las restricciones reales.

## Do / Don't

Conservar las garantías y las pruebas del [contrato anterior](mcp-pack-review.md). Usar catálogos y sesiones sintéticos.

## Tests

Ejecutar `python3 -B -m unittest -v test_schema_views` sobre la base y el resultado integrado.

## Constraints

PARAR y reportar si hacen falta datos reales o dependencias nuevas.
