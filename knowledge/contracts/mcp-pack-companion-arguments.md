---
type: Task Contract
title: Argumentos de consultas vinculadas
task: mcp-pack-companion-arguments
intent: Construir los parámetros acompañantes de ramas activas y limitar a cuarenta campos la consulta final.
target: automation/record_lookups.py
signature: conjunctive_fields(check, budget, max_depth, max_fields, sample, bindings)
test_command: python -B -X utf8 -m unittest -v test_companion_arguments
budget:
  lines_max: 160
tests: test_companion_arguments.py
tests_sha256: 0af3d881582f20c9ee21022cdd1cb171a84714463618e1e21965dcc582b04164
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_lookups.py, automation/record_requirements.py, automation/generated.py, automation/generated_fields.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Construir los parámetros acompañantes de ramas activas y limitar a cuarenta campos la consulta final.

## Interface

Examinar los mensajes enviados tras recibir uno o varios identificadores de registro.

## Invariants

Las declaraciones proceden de la rama activa y de su recurso. El límite de campos, la validación integral y el filtro de datos sensibles se aplican al mensaje que contiene las claves recibidas.

## Examples

- Una condición o dependencia que exige la página 4 permite consultar el registro 101 con ese argumento.
- Con cuarenta claves recibidas y una página adicional obligatoria se descarta la consulta.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-conditional-lookups.md) y sus pruebas. Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_companion_arguments` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
