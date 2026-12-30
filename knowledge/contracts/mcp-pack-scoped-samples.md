---
type: Task Contract
title: Muestreo en recursos y anclas locales
task: mcp-pack-scoped-samples
intent: Resolver referencias locales al generar ejemplos en la raíz, en campos y en fragmentos de una conjunción.
target: automation/generated.py
signature: cases(tool, *, identifiers=None)
test_command: python -B -X utf8 -m unittest -v test_scoped_samples
budget:
  lines_max: 210
tests: test_scoped_samples.py
tests_sha256: 2431b247648864dc8bc375340797e2f287920e24fcdaabef837f56d43d6bb128
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/record_lookups.py, automation/generated_fields.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Resolver referencias locales al generar ejemplos en la raíz, en campos y en fragmentos de una conjunción.

## Interface

Comparar los argumentos generados y la selección de la escritura y de sus etiquetas.

## Invariants

La muestra mantiene el dialecto del recurso, la base de cada referencia y las anclas de los llamadores. La validación final usa el esquema completo y no hay acceso remoto.

## Examples

- Un recurso local llamado body puede proporcionar los argumentos de una escritura.
- Una referencia dinámica selecciona el ancla exterior y una referencia estática conserva el destino local.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-conjunctive-examples.md) y sus pruebas. Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_scoped_samples` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
