---
type: Task Contract
title: Envoltorios y condiciones en la lectura de registros
task: mcp-pack-record-shapes
intent: Conservar la identidad de filas anidadas y las restricciones activas de sus etiquetas
target: automation/records.py
signature: Records.verify_records(invoke, resources, phase)
test_command: python3 -B -m unittest -v test_record_shapes
budget:
  lines_max: 220
tests: test_record_shapes.py
tests_sha256: ba0f94f5bffa623eed7ed75752cdf656aac8ff1e406a8983b60ab09bf44e2e6a
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/persistence.py, automation/record_labels.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

No perder el identificador que el escritor devuelve junto al marcador. Conservar la comprobación al recibir listas de valores y aplicar las condiciones de las etiquetas.

## Interface

Usar el catálogo sintético y las cuatro sesiones de Records.

## Invariants

Exigir una identidad inequívoca por registro. Rechazar la lectura con otro identificador. Examinar únicamente la rama condicional activa de cada dialecto.

## Examples

- Al devolver record con id y data, las consultas posteriores usan ese id en las tres verificaciones positivas.
- Un campo con elementos de texto y prefijo posicional activo en Draft 2020-12 deja paso a otra etiqueta.

## Do / Don't

No usar herramientas reales ni ampliar las dependencias.

## Tests

Ejecutar test_record_shapes con los controles de reinicio y recuperación.

## Constraints

PARAR y reportar si se necesitan cambios en las pruebas previas o en las dependencias.
