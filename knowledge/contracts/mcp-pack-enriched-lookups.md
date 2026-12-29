---
type: Task Contract
title: Consultas de registros con metadatos añadidos
task: mcp-pack-enriched-lookups
intent: Vincular la consulta con la fila anidada que conserva el dato original y añade metadatos.
target: automation/record_ids.py
signature: returned_ids(data, sent)
test_command: python3 -B -m unittest -v test_enriched_lookups
budget:
  lines_max: 135
tests: test_enriched_lookups.py
tests_sha256: 043d80da88a4e9d95c8af1401d79f7cda9e8da46140306a7f1a9e92d42015a39
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_ids.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Vincular la consulta con la fila anidada que conserva el dato original y añade metadatos.

## Interface

Observar los argumentos de get ante respuestas con objetos, listas y envolturas que comparten el nombre del campo enviado.

## Invariants

La comparación conserva los valores originales y el orden de los elementos. Una fila sin clave o varias filas candidatas no autorizan usar el ID de la envoltura.

## Examples

- Una respuesta con id 47 y una fila con recordId 101 y versión añadida proporciona 101.
- Una clave de auditoría dentro de un dato enviado no sirve de identidad externa.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-nested-lookups.md) y sus pruebas. Usar datos sintéticos y comprobar los casos válidos y los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_enriched_lookups` en la copia de control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en pruebas selladas.
