---
type: Task Contract
title: Requisitos heredados de las consultas
task: mcp-pack-inherited-lookups
intent: Reconocer condiciones sencillas por referencia y conjunción y propagar dependencias a cada alternativa.
target: automation/record_requirements.py
signature: mandatory_fields(check)
test_command: python -B -X utf8 -m unittest -v test_inherited_lookups
budget:
  lines_max: 160
tests: test_inherited_lookups.py
tests_sha256: 62a33961282b986be26ab0f455eb18c36a38d98739cdef96b3c4d33ca93e13e0
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_requirements.py, automation/record_lookups.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reconocer condiciones sencillas por referencia y conjunción y propagar dependencias a cada alternativa.

## Interface

Observar las claves exigidas, el orden de las llamadas y la elegibilidad para comprobar la ausencia inicial.

## Invariants

Cada alternativa mantiene su ámbito y sus obligaciones. Solo los campos exigidos en todas las alternativas activas se comparten. Las condiciones opcionales o circulares no prueban por sí solas una obligación.

## Examples

- Una referencia local a una condición verdadera o a la exigencia de un campo presente activa la rama correspondiente.
- Dos ramas que requieren claves distintas y activan la misma dependencia esperan el identificador de la escritura.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-lookup-obligations.md) y sus pruebas. Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_inherited_lookups` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
