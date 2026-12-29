---
type: Task Contract
title: Anotaciones dinámicas y sintaxis de referencias de entrada
task: mcp-pack-reference-semantics
intent: Conservar el alcance de cada referencia al calcular las posiciones evaluadas. Comprobar los destinos de entrada y la sintaxis de las URI antes del cursor.
target: automation/generated_resources.py
signature: validator(schema, *, exact=False)
test_command: python3 -B -m unittest -v test_reference_semantics
budget:
  lines_max: 200
tests: test_reference_semantics.py
tests_sha256: 677f3c6fee1237ae82bf9b291750aeff794af1af60adbbc08983d7acf731e1c4
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_resources.py, automation/generated_references.py, automation/generated_numbers.py, automation/generated_evaluated.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar el alcance de cada referencia al calcular las posiciones evaluadas. Comprobar los destinos de entrada y la sintaxis de las URI antes del cursor.

## Interface

Conservar la interfaz `validator(schema, *, exact=False)` y el contrato de [la prueba relacionada](mcp-pack-resource-identity.md).

## Invariants

El validador es local, no modifica objetos de terceros y respeta el dialecto de cada recurso. Los datos literales y las palabras inactivas no introducen referencias.

## Examples

- Un ancla dinámica puede seleccionar x donde el destino estático selecciona y. En arrays los índices evaluados dependen del mismo ámbito.
- Rechazar espacios y controles literales y un escape %GG de una extensión referenciada, incluso si la herramienta carece de anotaciones.

## Do / Don't

Usar solo entradas sintéticas y mantener los controles positivos y negativos existentes.

## Tests

Ejecutar `python3 -B -m unittest -v test_reference_semantics` tanto en la versión de control como en la entrega.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios de las pruebas selladas.
