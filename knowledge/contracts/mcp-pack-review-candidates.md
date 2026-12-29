---
type: Task Contract
title: Aislamiento de muestras y comprobación previa de URI
task: mcp-pack-review-candidates
intent: Separar errores de datos opcionales de los errores que invalidan el catálogo
target: automation/generated.py
signature: cases(tool)
test_command: python3 -B -m unittest -v test_review_candidates
budget:
  lines_max: 210
tests: test_review_candidates.py
tests_sha256: 7885e58cb0c7246632e3fd5cad083df448a18fdba2063789743d03ef65eb2bdb
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/generated_resources.py, automation/record_lookups.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Separar errores de datos opcionales de los errores que invalidan el catálogo.

## Interface

Observar el orden de paginación y las llamadas generadas mediante un servidor simulado.

## Invariants

Un identificador malformado en una ruta activa detiene la primera página. Si un candidato opcional no puede evaluarse, se conserva la llamada mínima válida. Los errores de la respuesta real interrumpen la sesión.

## Examples

- Una referencia cíclica en una alternativa opcional no impide llamar con el objeto vacío.
- Un identificador de recurso con un corchete sin cerrar impide ejecutar la escritura.
- Un valor de const no activa sus campos como esquemas.

## Do / Don't

Conservar la validación exacta del mensaje y las comprobaciones de [nested-schema-inputs](mcp-pack-nested-schema-inputs.md). Usar únicamente catálogos sintéticos sin acceso a la red.

## Tests

Ejecutar `python3 -B -m unittest -v test_review_candidates` en el control y en la entrega.

## Constraints

PARAR y reportar si se requieren nuevas dependencias, acceso a servicios reales o cambios en los oráculos previos.
