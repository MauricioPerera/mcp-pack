---
type: Task Contract
title: Condiciones de ausencia y referencias cíclicas
task: mcp-pack-property-conditions
intent: Mantener las condiciones que prohíben una propiedad al analizar referencias sobre el mismo objeto
target: automation/generated_applicators.py
signature: outcomes(node, resolver, kind, mode, visit, descend)
test_command: python3 -B -m unittest -v test_property_conditions
budget:
  lines_max: 180
tests: test_property_conditions.py
tests_sha256: 128442ee8486b5c62ac03f88d0bc7f1c5e64e62841f38a00622288c00fac5bed
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_applicators.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Mantener las condiciones que prohíben una propiedad al analizar referencias sobre el mismo objeto.

## Interface

El catálogo, la generación y las sondas validan el esquema antes de consultar la siguiente página o invocar una herramienta.

## Invariants

Los tres dialectos conservan la condición de ausencia cuando el subesquema es siempre falso. Las condiciones de un valor hijo solo se aplican a ese valor.

## Examples

- Si la presencia de x activa una referencia a la raíz y su ausencia activa la misma referencia, el catálogo debe fallar en la primera página.
- Cuando el hijo puede satisfacer la condición de salida, la recursión al descender en los datos sigue siendo válida.

## Do / Don't

Conservar los modos de evaluación y los límites de las [dependencias](mcp-pack-dependency-guards.md).

## Tests

Ejecutar `python3 -B -m unittest -v test_property_conditions` y comparar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar los oráculos existentes, ampliar dependencias o usar servicios reales.
