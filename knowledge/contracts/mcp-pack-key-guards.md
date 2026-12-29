---
type: Task Contract
title: Condiciones de claves y ámbitos de las referencias indirectas
task: mcp-pack-key-guards
intent: Comprobar implicaciones entre claves y mantener el recurso de cada destino indirecto
target: automation/generated_guards.py
signature: alternatives(key, rules, child, mode)
test_command: python3 -B -m unittest -v test_key_guards
budget:
  lines_max: 190
tests: test_key_guards.py
tests_sha256: 83354d16bcdfe7ee3ef9dad9cb824518e3a609382c64a6f6eef85c792bd50cad
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_guards.py, automation/generated_applicators.py, automation/generated_references.py, automation/generated_resources.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Distinguir una alternativa garantizada de una que depende de los datos. Conservar la resolución estática al apuntar a un ancla dinámica.

## Interface

Se conservan los puntos de entrada del generador y de la sonda de persistencia.

## Invariants

Los requisitos complementarios coinciden exactamente una vez. Exigir dos claves implica la presencia de cada una. Resolver un contenedor indirecto no debe exponer sus anclas en otro ámbito.

## Examples

- Una rama que exige x y otra que exige su ausencia garantizan un único acierto.
- Un ancla de un recurso incluido mediante varios punteros sigue siendo local a ese recurso.

## Do / Don't

Usar solo datos sintéticos. Mantener independientes la recogida exhaustiva de errores y el cortocircuito ante el primer error.

## Tests

Ejecutar test_key_guards, incluida la cuenta de llamadas antes de una escritura.

## Constraints

Acotar las combinaciones de claves. PARAR y reportar si hay que modificar oráculos anteriores o dependencias.
