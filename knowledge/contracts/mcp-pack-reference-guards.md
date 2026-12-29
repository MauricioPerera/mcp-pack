---
type: Task Contract
title: Alternativas y referencias de entrada
task: mcp-pack-reference-guards
intent: Comprobar las alternativas alcanzables y las referencias activas de entrada
target: automation/generated_resources.py
signature: validate_resources(schema, cls, validate_view)
test_command: python3 -B -m unittest -v test_reference_guards
budget:
  lines_max: 200
tests: test_reference_guards.py
tests_sha256: 8374799fc3c3e33483644003b36f9715051890d63f1e4d3ea8b9300a3ce0c745
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_resources.py, automation/generated_references.py, README.md]
forbids: [rewrite previous oracles, fetch remote references, publish]
---

## Intent

Impedir una llamada cuando la evaluación sobre la misma instancia entra en un ciclo inevitable o se declara un escape porcentual incompleto.

## Interface

El validador y la sesión conservan la misma interfaz de entrada y salida.

## Invariants

Una alternativa opcional que no se ejecuta no cierra un ciclo por sí sola. Solo se revisan las palabras activas del dialecto.

## Examples

- Detener la página con una referencia a la raíz en la segunda rama de oneOf.
- Conservar una alternativa válida antes de una referencia en anyOf y rechazar un escape porcentual inválido en una referencia de entrada activa.

## Do / Don't

Usar únicamente una sesión sintética y conservar los datos literales.

## Tests

Ejecutar test_reference_guards con jsonschema 4.23.0 y revisar la secuencia de llamadas.

## Constraints

PARAR y reportar si se necesitan cambios en las pruebas previas o en las dependencias.
