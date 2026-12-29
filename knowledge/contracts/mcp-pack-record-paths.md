---
type: Task Contract
title: Rutas del marcador e identidad de valores anidados
task: mcp-pack-record-paths
intent: Reconocer el registro que contiene el dato enviado y aislar errores de etiquetas opcionales
target: automation/records.py
signature: Records.verify_records(invoke, resources, phase)
test_command: python3 -B -m unittest -v test_record_paths
budget:
  lines_max: 220
tests: test_record_paths.py
tests_sha256: e549a6715d00c79540904f045a6a186457c4e9adc4f71b7377c00c678a4acc7c
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/persistence.py, automation/record_labels.py, automation/record_rows.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Conservar la identidad del registro cuando el valor escrito contiene un identificador propio o una lista de objetos. No tomar marcadores prestados de una colección vecina.

## Interface

Usar el catálogo sintético y las cuatro sesiones de Records.

## Invariants

Una consulta por ID correcta no subsana la contradicción de una lectura previa. Los campos de una fila pertenecen a ese nodo. Dos nodos distintos con la misma marca no acreditan un enlace único.

## Examples

- El id de un objeto que se envió dentro de data no reemplaza el id de la fila persistida.
- Un tipo o patrón inválido en una rama opcional no impide utilizar otra rama válida.

## Do / Don't

No usar herramientas reales ni ampliar las dependencias.

## Tests

Ejecutar test_record_paths con los controles de reinicio y recuperación.

## Constraints

PARAR y reportar si se necesitan cambios en las pruebas previas o en las dependencias.
