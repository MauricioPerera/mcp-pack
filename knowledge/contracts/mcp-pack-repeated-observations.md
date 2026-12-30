---
type: Task Contract
title: Lecturas sucesivas de la misma colección
task: mcp-pack-repeated-observations
intent: Comprobar los registros ya conocidos y ambas conexiones cada vez que se repite la lectura que los acredita.
target: automation/records.py
signature: Records.verify_records(self, invoke, resources, phase)
test_command: python -B -X utf8 -m unittest -v test_repeated_observations
budget:
  lines_max: 220
tests: test_repeated_observations.py
tests_sha256: 34c9cba6c17ca027c2c7dd6d7790d2296be124105aee565cabf0a358cdafc7b7
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/persistence.py, automation/record_identity.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Comprobar los registros ya conocidos y ambas conexiones cada vez que se repite la lectura que los acredita.

## Interface

Recorrer las cuatro sesiones reales de Records con tres marcadores y respuestas locales de herramientas o recursos.

## Invariants

La misma herramienta con los mismos argumentos o la misma URI conserva la evidencia ya adquirida. En listados intermedios se vuelven a comprobar las filas previas visibles antes de la siguiente escritura. Cada observación equivalente tras las dos conexiones identifica la colección original y sus dos enlaces dirigidos.

## Examples

- Rechazar la pérdida o inversión de una conexión en la segunda o tercera lectura de escritura, reinicio o recuperación.
- Permitir otro orden y respetar las proyecciones de otros filtros, lectores y recursos.
- Detectar el cambio temporal de grupo raíz o anidado al observar dos filas antes de escribir la tercera.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-graph-continuity.md) y sus pruebas. Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_repeated_observations` en la base y en la entrega integrada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
