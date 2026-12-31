---
type: Task Contract
title: Claves de consulta observadas en la colección
task: mcp-pack-observed-lookup-keys
intent: Vincular cada consulta a la clave de la fila acreditada, aun cuando aparece después de la primera lectura.
target: automation/records.py
signature: Records.verify_records(self, invoke, resources, phase)
test_command: python -B -X utf8 -m unittest -v test_observed_lookup_keys
budget:
  lines_max: 220
tests: test_observed_lookup_keys.py
tests_sha256: 4885436fdf4a486c05d8b29c4ffe96ef46041711b7fa17505139c1f05e3d13f7
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_rows.py, automation/record_identity.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Vincular cada consulta a la clave de la fila acreditada, aun cuando aparece después de la primera lectura.

## Interface

Comprobar `Records.verify_records(self, invoke, resources, phase)` en cuatro sesiones de persistencia con un catálogo sintético local.

## Invariants

Un acuse sin clave permite consultar el ID genérico inequívoco de la fila. La clave específica observada prevalece en cuanto aparece. Cada consulta conserva sus acompañantes y la clave de la conexión sigue siendo independiente.

## Examples

- Comprobar tres consultas por sesión con datos, sin consultas de ausencia por ID.
- Detenerse si falla la consulta de cualquier fila al reiniciar o recuperar.

## Do / Don't

Conservar [las llamadas con argumentos adicionales](mcp-pack-persistence-bindings.md) y sus regresiones previas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_observed_lookup_keys` en la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, servicios externos, dependencias adicionales o cambios en pruebas selladas.
