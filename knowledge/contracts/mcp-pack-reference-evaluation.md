---
type: Task Contract
title: Evaluación de referencias por dialecto y tipo de instancia
task: mcp-pack-reference-evaluation
intent: Detectar ciclos al seguir referencias recursivas, guardas universales y anotaciones activas
target: automation/generated_resources.py
signature: validate_resources(schema, cls, validate_view)
test_command: python3 -B -m unittest -v test_reference_evaluation
budget:
  lines_max: 200
tests: test_reference_evaluation.py
tests_sha256: 083c1a6a12751469f4b0acefe62161e01d67fa402fc63e197ecc5d6ea55d9cee
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_resources.py, automation/generated_references.py, automation/generated_applicators.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Prevenir escrituras si el validador inevitablemente vuelve a la misma instancia al evaluar una guarda, una referencia recursiva o las ramas necesarias para reunir anotaciones.

## Interface

Se conserva el contrato de cada página y de Probe.

## Invariants

La salida estructurada tiene raíz de tipo objeto. Las referencias recursivas de Draft 2019-09 deben respetar el ámbito del llamador y el descenso por propiedades.

## Examples

- Una lista vacía de propiedades obligatorias no puede descartar un objeto.
- Una rama posterior a true puede evaluarse para determinar qué propiedades o índices se visitaron.

## Do / Don't

Usar únicamente herramientas locales sintéticas. Mantener el cortocircuito de alternativas válidas.

## Tests

Ejecutar test_reference_evaluation y verificar el número de llamadas realizadas antes del error.

## Constraints

El módulo de referencias que consume el índice tiene un límite de 220 líneas. PARAR y reportar si se necesitan cambios en las pruebas previas o en las dependencias.
