---
type: Task Contract
title: Vocabulario inactivo en la firma del catálogo
task: mcp-pack-inactive-vocabulary
intent: Conservar los datos de una extensión inactiva por dialecto y normalizar solo sus destinos de referencia.
target: automation/tool_schemas.py
signature: signature(schema, dialect="")
test_command: python -B -X utf8 -m unittest -v test_inactive_vocabulary
budget:
  lines_max: 450
tests: test_inactive_vocabulary.py
tests_sha256: d64a29ca03d74da78bcf94c47c453196a607d23a305fc57b0805487fd89046e0
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/tool_schemas.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar los datos de una extensión inactiva por dialecto y normalizar solo sus destinos de referencia.

## Interface

Conservar `signature(schema, dialect="")` y comprobar el comportamiento mediante esquemas locales y sesiones simuladas.

## Invariants

El lector local y el verificador nativo coinciden. Cada recurso elige su dialecto. La posición de los datos literales y las restricciones de los esquemas activos conservan su significado.

## Examples

- Detectar el cambio literal de una descripción de prefixItems en Draft 7 cuando el miembro carece de referencia.
- Aceptar un cambio de descripción en el destino de un puntero y rechazar una lista inválida de prefixItems en 2020-12.

## Do / Don't

Respetar los contratos [schema-views](mcp-pack-schema-views.md) y [reference-dialects](mcp-pack-reference-dialects.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_inactive_vocabulary` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
