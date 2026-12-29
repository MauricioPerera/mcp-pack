---
type: Task Contract
title: Caminos efectivos de las referencias de salida
task: mcp-pack-reference-paths
intent: Distinguir los ciclos inevitables de las rutas no evaluadas y de los destinos dinámicos válidos
target: automation/generated_resources.py
signature: validate_resources(schema, cls, validate_view)
test_command: python3 -B -m unittest -v test_reference_paths
budget:
  lines_max: 200
tests: test_reference_paths.py
tests_sha256: 6d1bcc56802bbdfdd2c26bf1f1120125645fd4a56cce8630bf31588699171337
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_resources.py, automation/generated_references.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Identificar los ciclos que no avanzan en los datos antes de escribir, respetar el ámbito dinámico y evitar anclas residuales en extensiones.

## Interface

Se conserva el contrato de cada página y de Probe.

## Invariants

El destino dinámico puede crear o resolver un ciclo. El orden de dos punteros válidos no modifica los recursos presentes en el índice.

## Examples

- Una condición siempre cierta activa la rama then. Una alternativa imposible obliga a continuar.
- Un ancla bajo un identificador relativo sigue en ese recurso al añadir un puntero directo a su contenedor.

## Do / Don't

Usar únicamente herramientas locales sintéticas. Mantener el cortocircuito de alternativas válidas.

## Tests

Ejecutar test_reference_paths y verificar el número de llamadas realizadas antes del error.

## Constraints

El módulo de referencias que consume el índice tiene un límite de 220 líneas. PARAR y reportar si se necesitan cambios en las pruebas previas o en las dependencias.
