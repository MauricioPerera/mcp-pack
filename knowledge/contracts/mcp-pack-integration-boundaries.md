---
type: Task Contract
title: Validación integrada de referencias, identidades y enteros exactos
task: mcp-pack-integration-boundaries
intent: Comprobar las garantías del catálogo y las cuatro sesiones de persistencia al combinar los cambios del verificador.
target: automation/generated.py
signature: exercise(tools, invoke)
test_command: python3 -B -m unittest -v test_integration_boundaries
budget:
  lines_max: 210
tests: test_integration_boundaries.py
tests_sha256: 98877d5a9ec414b8195582214844853160040e46733027b2d0289f7df9430b47
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/generated_numbers.py, automation/generated_applicators.py, automation/generated_guards.py, automation/generated_annotations.py, automation/generated_resources.py, automation/generated_references.py, automation/generated_evaluated.py, automation/tool_schemas.py, automation/records.py, automation/record_identity.py, automation/record_rows.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Comprobar las garantías del catálogo y las cuatro sesiones de persistencia al combinar los cambios del verificador.

## Interface

Conservar la interfaz `exercise(tools, invoke)` y el contrato de [la prueba relacionada](mcp-pack-annotation-paths.md).

## Invariants

Las rutas activas conservan sus condiciones, ámbitos y dialectos. Las confirmaciones distinguen la identidad del registro. Un identificador que excede el límite local de conversión no invalida un ejemplo transmisible.

## Examples

- Una referencia inválida en el destino activo detiene la página. Una condición complementaria que conduce siempre a recursión impide la escritura.
- Un ID declarado con un tipo distinto del ID interno permite consultar y enlazar el registro. Un entero que excede el límite local se mantiene exacto durante la validación.

## Do / Don't

Usar solo entradas sintéticas y mantener los controles positivos y negativos existentes.

## Tests

Ejecutar `python3 -B -m unittest -v test_integration_boundaries` tanto en la versión de control como en la entrega.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios de las pruebas selladas.
