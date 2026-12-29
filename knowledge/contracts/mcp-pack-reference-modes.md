---
type: Task Contract
title: Modos de evaluación de las referencias de salida
task: mcp-pack-reference-modes
intent: Distinguir la evaluación exhaustiva del primer error y conservar guardas complementarias
target: automation/generated_resources.py
signature: validate_resources(schema, cls, validate_view)
test_command: python3 -B -m unittest -v test_reference_modes
budget:
  lines_max: 200
tests: test_reference_modes.py
tests_sha256: f9e8b1364a5cb70bb5c860a74c02ef4342b399218ccb3b545bee340d15ad4b2d
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_resources.py, automation/generated_references.py, automation/generated_applicators.py, automation/generated_guards.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Comprobar los ciclos que surgen al recopilar todos los errores de una alternativa y conservar el cortocircuito del primer error cuando corresponde.

## Interface

Se conserva el contrato de cada página y de Probe.

## Invariants

La misma referencia puede ser segura al detenerse en el primer error e insegura al recopilar todos los errores. Cada modo tiene su propio resultado.

## Examples

- Una alternativa con un allOf que empieza por false puede seguir evaluándose al recopilar errores.
- Exigir x cuando ya se ha comprobado que x existe no añade restricciones.

## Do / Don't

Usar únicamente herramientas locales sintéticas. Mantener el cortocircuito de alternativas válidas.

## Tests

Ejecutar test_reference_modes y verificar el número de llamadas realizadas antes del error.

## Constraints

El módulo de referencias que consume el índice tiene un límite de 220 líneas. PARAR y reportar si se necesitan cambios en las pruebas previas o en las dependencias.
