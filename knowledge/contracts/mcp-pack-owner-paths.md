---
type: Task Contract
title: Identidad del registro y ruta del dato persistido
task: mcp-pack-owner-paths
intent: Evitar que una clave del valor enviado sustituya al identificador de la fila
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None)
test_command: python3 -B -m unittest -v test_owner_paths
budget:
  lines_max: 160
tests: test_owner_paths.py
tests_sha256: 359cb3abb3e6aa3f6d5985fbbee911617aa31fab0a4b1955f875cc749238fd70
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/records.py, automation/record_labels.py, automation/persistence.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, network]
---

## Intent

Verificar por separado la identidad externa, el contenido enviado y el marcador de cada registro mediante cuatro sesiones locales.

## Interface

La sonda mantiene sus cuatro fases y las entradas de cada herramienta.

## Invariants

Una clave interna no habilita ni cancela una consulta por identificador del registro. Si se conserva el campo de entrada, el marcador debe aparecer en la ruta esperada.

## Examples

- Los campos record_id y recordId identifican una fila cuyo dato incluye su propio id.
- Una lista ajena al valor enviado no demuestra su persistencia aunque contenga el marcador.

## Do / Don't

Preservar las colecciones escalares. No atribuir etiquetas por palabras que el dialecto ignora.

## Tests

Ejecutar test_owner_paths y verificar las nueve consultas, los controles vacíos y la recuperación.

## Constraints

La prueba utiliza datos sintéticos. PARAR y reportar si hay que modificar oráculos anteriores o dependencias.
