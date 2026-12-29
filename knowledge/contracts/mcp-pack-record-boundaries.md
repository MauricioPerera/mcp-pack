---
type: Task Contract
title: Colecciones anidadas y límites de cada registro
task: mcp-pack-record-boundaries
intent: Conservar los datos compuestos y rechazar las filas contradictorias en una colección
target: automation/record_rows.py
signature: RecordEvidence.verify(data, parent=None, labels=None)
test_command: python3 -B -m unittest -v test_record_boundaries
budget:
  lines_max: 160
tests: test_record_boundaries.py
tests_sha256: 681aece32acc1654a63b716827bedca6edfddbc1146e9521f1526ad6b6ce39a4
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/records.py, automation/record_labels.py, automation/persistence.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, network]
---

## Intent

Verificar por separado la identidad externa, el contenido enviado y el marcador de cada registro mediante cuatro sesiones locales.

## Interface

La sonda mantiene sus cuatro fases y las entradas de cada herramienta.

## Invariants

El dato compuesto debe conservar su estructura. Una fila con el marcador esperado no puede ocultar a otra con un identificador distinto.

## Examples

- Una colección llamada data admite registros que tengan un campo llamado data.
- Una lista ajena al valor enviado no demuestra su persistencia aunque contenga el marcador.

## Do / Don't

Conservar las colecciones escalares válidas. Comparar los datos de cada escritura y lectura por separado.

## Tests

Ejecutar test_record_boundaries y verificar las nueve consultas, los controles vacíos y la recuperación.

## Constraints

La prueba utiliza datos sintéticos. PARAR y reportar si hay que modificar oráculos anteriores o dependencias.
