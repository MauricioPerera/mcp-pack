---
type: Task Contract
title: Alcance de las ramas recursivas anidadas
task: mcp-pack-guard-reachability
intent: Detectar un ciclo inevitable incluso cuando las ramas que lo causan dependen de claves
target: automation/generated_guards.py
signature: combine(results, *, stop=False, exhaustive=False)
test_command: python3 -B -m unittest -v test_guard_reachability
budget:
  lines_max: 190
tests: test_guard_reachability.py
tests_sha256: 1b6eb4eb80605db207f0d95c122db81865fabb2c4b1b49b8c2ff7fc20860d34b
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_guards.py, automation/generated_applicators.py, automation/generated_references.py, automation/generated_resources.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Conservar los caminos que llegan a cada rama incluso cuando la condición y la recursión pertenecen a niveles distintos.

## Interface

Se conservan los puntos de entrada del generador y de la sonda de persistencia.

## Invariants

Un error impide alcanzar una referencia en el modo de primer error. En la recopilación exhaustiva se siguen comprobando las ramas posteriores.

## Examples

- Si una condición y su complemento llaman al mismo esquema en una conjunción, toda entrada alcanza un ciclo.
- Una condición interna que contradice un requisito externo impide llegar a una referencia en el modo de primer error.

## Do / Don't

Usar solo datos sintéticos. Mantener independientes la recogida exhaustiva de errores y el cortocircuito ante el primer error.

## Tests

Ejecutar test_guard_reachability, incluida la cuenta de llamadas antes de una escritura.

## Constraints

Acotar las combinaciones de claves. PARAR y reportar si hay que modificar oráculos anteriores o dependencias.
