---
type: Task Contract
title: Recursión y destinos dinámicos de salida
task: mcp-pack-output-cycles
intent: Impedir que la primera escritura preceda a un fallo de resolución previsible.
target: automation/generated_resources.py
signature: output_validator(schema, *, exact=False)
test_command: python3 -B -m unittest -v test_output_cycles
budget:
  lines_max: 200
tests: test_output_cycles.py
tests_sha256: 39b64419f2cd78fbd61814bf1143f7cf1c316189d325566ec7d43e9952dcc453
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_resources.py, automation/generated_references.py, automation/generated_numbers.py, automation/generated.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Impedir que la primera escritura preceda a un fallo de resolución previsible.

## Interface

`output_validator(schema, *, exact=False)`

## Invariants

Detectar ciclos de evaluación sobre la misma instancia y comprobar el destino inicial de las referencias dinámicas activas. Preservar el descenso a otras instancias y los ámbitos dinámicos.

## Examples

- Detener la primera página y no invocar al escritor con allOf que apunta a la raíz.
- Admitir un árbol recursivo y aplicar las restricciones del ancla dinámica del llamador.

## Do / Don't

Usar datos sintéticos y conservar las interfaces existentes. No modificar dependencias ni pruebas anteriores.

## Tests

Ejecutar `python3 -B -m unittest -v test_output_cycles` y contrastar con la copia de control.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o datos de usuarios.
