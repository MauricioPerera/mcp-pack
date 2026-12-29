---
type: Task Contract
title: Consultas con identificadores comunes a varias alternativas
task: mcp-pack-lookup-alternatives
intent: Usar claves obligatorias en todas las ramas de una elección al planificar las consultas.
target: automation/record_lookups.py
signature: required_fields(tool)
test_command: python3 -B -m unittest -v test_lookup_alternatives
budget:
  lines_max: 160
tests: test_lookup_alternatives.py
tests_sha256: 3d506d9320485fe65b47c5a3dbb8fc855ae5732acbd395e6ecc46df8425adcfd
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_lookups.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Usar claves obligatorias en todas las ramas de una elección al planificar las consultas.

## Interface

Comprobar el generador y las cuatro sesiones con claves y alternativas sintéticas.

## Invariants

Las conjunciones acumulan requisitos. Las alternativas solo comparten los campos exigidos en cada rama. Las referencias conservan su ámbito y la exploración de ciclos termina.

## Examples

- Usar el ID de la escritura para ambas alternativas de una consulta numérica o de texto.
- Excluir una consulta obligatoria por ID de la comprobación de ausencia inicial.

## Do / Don't

Preservar los contratos [review-lookups](mcp-pack-review-lookups.md) y [relation-bindings](mcp-pack-relation-bindings.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_lookup_alternatives` en el control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
