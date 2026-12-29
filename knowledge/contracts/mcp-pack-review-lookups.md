---
type: Task Contract
title: Consultas diferidas y comparación de contratos
task: mcp-pack-review-lookups
intent: Coordinar las consultas por identificador con la identidad observada de cada registro
target: automation/records.py
signature: Records.check_live(tools)
test_command: python3 -B -m unittest -v test_review_lookups
budget:
  lines_max: 220
tests: test_review_lookups.py
tests_sha256: 405d2b03548155f6d8506495d949a57719622c56d4a42f32e30c4e03e336a275
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/record_lookups.py, automation/records.py, automation/record_rows.py, automation/persistence.py, automation/tool_schemas.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Coordinar las consultas por identificador con la identidad observada de cada registro.

## Interface

Ejercitar el perfil generado y las cuatro sesiones de persistencia con referencias, conjunciones y patrones.

## Invariants

Una consulta obligatoria por ID nunca prueba la ausencia inicial. Se prefiere su propia clave incluso si aparece con la primera lectura. Las descripciones y el orden de required no alteran la firma. Las restricciones reales y los tipos de las anotaciones se conservan.

## Examples

- Un ID con el formato rec-101 se prueba aunque el generador no invente una cadena compatible.
- Si la escritura devuelve id igual a 1 y la lectura añade recordId igual a 101, la consulta por recordId recibe 101.
- La consulta con efectos no permitidos sigue excluida.

## Do / Don't

Conservar los límites de la generación de argumentos y las comprobaciones de [relation-bindings](mcp-pack-relation-bindings.md). Usar únicamente catálogos sintéticos sin acceso a la red.

## Tests

Ejecutar `python3 -B -m unittest -v test_review_lookups` en el control y en la entrega.

## Constraints

PARAR y reportar si se requieren nuevas dependencias, acceso a servicios reales o cambios en los oráculos previos.
