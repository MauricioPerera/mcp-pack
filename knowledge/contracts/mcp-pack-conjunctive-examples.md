---
type: Task Contract
title: Ejemplos compatibles con conjunciones y recursos opcionales
task: mcp-pack-conjunctive-examples
intent: Ensayar declaraciones compatibles de cada campo y aislar los recursos opcionales que no suministran ejemplos válidos.
target: automation/generated.py
signature: cases(tool, *, identifiers=None)
test_command: python3 -B -m unittest -v test_conjunctive_examples
budget:
  lines_max: 210
tests: test_conjunctive_examples.py
tests_sha256: 62fa991f1f32356acbc335ff6eb0317491432fb53f613e9c3196298c58476cd8
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/record_lookups.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Ensayar declaraciones compatibles de cada campo y aislar los recursos opcionales que no suministran ejemplos válidos.

## Interface

Comprobar argumentos enviados, planes de persistencia y orden de llamadas al servidor simulado.

## Invariants

Conservar los límites de profundidad, campos y trabajo. Cada campo mantiene el ámbito de su recurso. La validación del catálogo y del mensaje completo sigue siendo obligatoria.

## Examples

- Una declaración vacía y una constante de valor 42 para el mismo campo permiten enviar 42 en ambos órdenes.
- Un destino opcional con identificador numérico de Draft 7 deja disponible el objeto vacío. Un identificador inválido en el esquema detiene el catálogo.

## Do / Don't

Preservar el [contrato anterior](mcp-pack-parent-inputs.md) y sus pruebas. Usar catálogos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_conjunctive_examples` sobre el control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
