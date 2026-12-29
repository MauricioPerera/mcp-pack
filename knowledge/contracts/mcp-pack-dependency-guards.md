---
type: Task Contract
title: Activación de dependencias y ciclos en el mismo objeto
task: mcp-pack-dependency-guards
intent: Rechazar antes de escribir los ciclos sin una ruta válida de salida
target: automation/generated_applicators.py
signature: outcomes(node, resolver, kind, mode, visit, descend)
test_command: python3 -B -m unittest -v test_dependency_guards
budget:
  lines_max: 180
tests: test_dependency_guards.py
tests_sha256: da2c726a6557f7f0cedddcae8fdfd70a6fc4358e398b53e430da75634270fd9a
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_applicators.py, automation/generated_guards.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Distinguir la condición que activa una dependencia del descenso a una propiedad hija. Conservarla al evaluar el resto del esquema.

## Interface

Se comprueban el catálogo, el generador y la sonda de persistencia con herramientas sintéticas.

## Invariants

Una dependencia solo se aplica si existe su clave. Conserva la instancia, el modo de validación y el ámbito de las referencias. Las palabras ignoradas por un dialecto carecen de efecto.

## Examples

- Si la presencia de una clave activa una referencia al esquema raíz y su ausencia lleva a la misma referencia, la primera página debe fallar antes de invocar herramientas.
- Una referencia condicionada por una clave ausente puede dejar una ruta sin recursión. Un hijo puede volver al esquema del padre sobre otro dato.

## Do / Don't

Conservar los límites del análisis de [condiciones](mcp-pack-guard-reachability.md) y el orden de evaluación de [alternativas](mcp-pack-reference-modes.md).

## Tests

Ejecutar `python3 -B -m unittest -v test_dependency_guards`. Verificar las llamadas y la validez de entradas de control en tres dialectos.

## Constraints

PARAR y reportar si hay que sustituir pruebas anteriores, ampliar dependencias o consultar servicios reales.
