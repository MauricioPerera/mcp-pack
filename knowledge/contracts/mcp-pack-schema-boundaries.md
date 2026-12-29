---
type: Task Contract
title: Tipo de la instancia y alcance de los campos de salida
task: mcp-pack-schema-boundaries
intent: Distinguir dependencias de objetos, campos repetidos y respuestas de escritura parciales
target: automation/records.py
signature: Records(tools)
test_command: python3 -B -m unittest -v test_schema_boundaries
budget:
  lines_max: 220
tests: test_schema_boundaries.py
tests_sha256: 0e76d71185e319f8d3b20cc0828a4c5722bb8b5f4444a4f6509e4b6dcb20452a
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_applicators.py, automation/generated_guards.py, automation/records.py, automation/record_rows.py, automation/persistence.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Cubrir los límites de [las dependencias](mcp-pack-dependency-guards.md) y de [la evidencia de una fila](mcp-pack-record-ownership.md) al verificar una respuesta.

## Interface

Mantener las llamadas públicas del generador y de las cuatro sesiones de registros.

## Invariants

Solo un objeto puede activar una dependencia. Repetir el nombre de un campo dentro del valor enviado conserva la identidad interna. Una respuesta parcial que incluye el marcador alterado en el campo enviado contradice la escritura.

## Examples

- Si una propiedad admite texto y objetos, que el caso de objeto sea recursivo deja disponible el texto. Si solo admite objetos y todos conducen al ciclo, se detiene la página.
- El id de un valor data que contiene a su vez un campo data sigue siendo interno.
- Se admite una confirmación con solo el id, pero se rechaza que el campo devuelto añada un sufijo al marcador.

## Do / Don't

Utilizar únicamente el catálogo local sintético. Mantener los casos de control y las comprobaciones de identidad.

## Tests

Ejecutar `python3 -B -m unittest -v test_schema_boundaries` y las pruebas de las dos familias enlazadas.

## Constraints

PARAR y reportar si hacen falta cambios en los oráculos previos, nuevas dependencias o servicios externos.
