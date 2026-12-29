---
type: Task Contract
title: Rutas condicionales y descenso alcanzable
task: mcp-pack-condition-paths
intent: Detener ciclos inevitables sin recorrer propiedades que una condición excluye
target: automation/generated_applicators.py
signature: check_cycles(schema, resolver)
test_command: python3 -B -m unittest -v test_condition_paths
budget:
  lines_max: 180
tests: test_condition_paths.py
tests_sha256: d6fff638f81a2be0fb3881cf8fd11a6f703f68e05b5dfafca8888f491dffdd37
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_applicators.py, automation/generated_guards.py, automation/generated_conditions.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Detener ciclos inevitables sin recorrer propiedades que una condición excluye.

## Interface

Revisar el catálogo, las llamadas generadas y la sonda de persistencia en Draft 7, 2019-09 y 2020-12.

## Invariants

Una condición de valor y su complemento cubren el mismo objeto. Un hijo excluido por la ruta no se evalúa. El modo exhaustivo puede alcanzar un hijo después de un error.

## Examples

- Si una rama recurre cuando x es texto y otra recurre en caso contrario, la primera página debe detenerse antes de escribir.
- Si la condición impide que exista x, una referencia bajo x en la rama elegida es inalcanzable. La misma referencia opcional sin esa condición se rechaza.

## Do / Don't

Conservar los ámbitos de las referencias, el [modo de evaluación](mcp-pack-reference-modes.md) y los límites del análisis. No ejecutar ejemplos del servidor para decidir la ruta.

## Tests

Ejecutar `python3 -B -m unittest -v test_condition_paths` y contrastar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar oráculos previos, instalar dependencias adicionales o utilizar servidores reales.
