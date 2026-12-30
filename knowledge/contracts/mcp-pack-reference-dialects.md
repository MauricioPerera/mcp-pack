---
type: Task Contract
title: Anclas activas y destinos booleanos por dialecto
task: mcp-pack-reference-dialects
intent: Aplicar el dialecto del recurso que declara el ancla o contiene el destino de la referencia.
target: automation/generated_references.py
signature: lookup(self, ref, keyword="$ref")
test_command: python3 -B -m unittest -v test_reference_dialects
budget:
  lines_max: 220
tests: test_reference_dialects.py
tests_sha256: a0d4df61f390026b9a61010960153b8df9f93a494c981133e7da9cc09d140593
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_references.py, automation/generated_resources.py, automation/generated_applicators.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Aplicar el dialecto del recurso que declara el ancla o contiene el destino de la referencia.

## Interface

Conservar `lookup(self, ref, keyword="$ref")` y comprobar el comportamiento mediante esquemas locales y sesiones simuladas.

## Invariants

Un ancla inactiva interrumpe la cadena recursiva. Un nombre estático mantiene su destino aunque coincida con una declaración dinámica inactiva. Los datos sin referencia siguen siendo literales.

## Examples

- Una referencia recursiva en un árbol de 2019 conserva sus requisitos al pasar por un recurso de Draft 7.
- Detener la primera página ante un destino booleano de Draft 4 y admitirlo a partir de Draft 6.

## Do / Don't

Respetar los contratos [reference-retries](mcp-pack-reference-retries.md) y [reference-targets](mcp-pack-reference-targets.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_reference_dialects` sobre la copia inicial, la entrega y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
