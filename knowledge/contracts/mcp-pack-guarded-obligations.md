---
type: Task Contract
title: Obligaciones de la condición verdadera
task: mcp-pack-guarded-obligations
intent: Incluir los requisitos de la condición satisfecha antes de inferir las claves comunes de cada lectura.
target: automation/record_requirements.py
signature: mandatory_fields(check)
test_command: python -B -X utf8 -m unittest -v test_guarded_obligations
budget:
  lines_max: 160
tests: test_guarded_obligations.py
tests_sha256: 64fdea91a6f5afb08b3316f98b74b40684278c77e14720a7be36ed43fee7f671
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_requirements.py, automation/record_lookups.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Incluir los requisitos de la condición satisfecha antes de inferir las claves comunes de cada lectura.

## Interface

Observar los campos obligatorios, la elegibilidad de la lectura inicial y el orden de las llamadas.

## Invariants

Las dependencias se aplican en su dialecto y ámbito. Solo las claves probadas en todas las ramas activas se propagan a la lectura.

## Examples

- Si la condición exige flag y su presencia exige recordId, una alternativa que también exige recordId aplaza la consulta.
- Sin la dependencia, flag puede satisfacer la condición sin aportar un identificador.

## Do / Don't

Conservar los contratos [inherited-lookups](mcp-pack-inherited-lookups.md) y [lookup-obligations](mcp-pack-lookup-obligations.md) y sus pruebas anteriores. Usar catálogos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_guarded_obligations` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en pruebas selladas.
