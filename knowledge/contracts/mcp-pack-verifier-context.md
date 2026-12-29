---
type: Task Contract
title: Contexto de evaluación y recibos ambiguos del verificador
task: mcp-pack-verifier-context
intent: Detectar referencias circulares antes de escribir y distinguir los recibos por el contenido observado.
target: automation/records.py
signature: Records(tools)
test_command: python3 -B -m unittest -v test_verifier_context
budget:
  lines_max: 220
tests: test_verifier_context.py
tests_sha256: ce22083e6cd63d95144b6f90ae823605ccdf9d5a0cbebd16d13310888fa215c7
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_identity.py, automation/record_rows.py, automation/record_layout.py, automation/generated_applicators.py, automation/generated_conditions.py, automation/generated_guards.py, automation/generated_annotations.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Detectar referencias circulares antes de escribir y distinguir los recibos por el contenido observado.

## Interface

Conservar la interfaz `Records(tools)` y el contrato de [la prueba relacionada](mcp-pack-integration-boundaries.md).

## Invariants

Cada descenso requiere una ruta alcanzable. El modo de validación conserva el orden del esquema. Los identificadores de auditoría no sustituyen el identificador declarado.

## Examples

- Si todas las posiciones posibles de una lista ya están evaluadas, no se visita el esquema de las posiciones restantes.
- Una respuesta que repite el objeto de entrada no debe dar lugar a un enlace. Un recibo distinto con un ID externo sí permite comprobar el padre.

## Do / Don't

Usar solo entradas sintéticas y mantener los controles positivos y negativos existentes.

## Tests

Ejecutar `python3 -B -m unittest -v test_verifier_context` tanto en la versión de control como en la entrega.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios de las pruebas selladas.
