---
type: Task Contract
title: Identidad de la fila en cada lectura y restricciones por grupo
task: mcp-pack-record-evidence
intent: Comprobar cada observación antes de consultar por ID y cada variante de etiqueta por separado
target: automation/records.py
signature: Records.verify_records(invoke, resources, phase)
test_command: python3 -B -m unittest -v test_record_evidence
budget:
  lines_max: 220
tests: test_record_evidence.py
tests_sha256: f11e00119cf441234341d5754581dc0690fd6e9128e282955013a15474873406
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/persistence.py, automation/record_labels.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Verificar las pruebas de identidad ante lecturas contradictorias. Evitar el recuento duplicado de nodos anidados. Revisar los grupos de una y dos etiquetas.

## Interface

Usar el catálogo sintético y las cuatro sesiones de Records.

## Invariants

Una consulta por ID correcta no subsana la contradicción de una lectura previa. Los campos de una fila pertenecen a ese nodo. Dos nodos distintos con la misma marca no acreditan un enlace único.

## Examples

- Si list reparte el ID y el marcador entre dos filas, la sesión falla antes de sustituir esa evidencia con get.
- Bajo Draft 2020-12 se omite la agrupación posicional aunque solo esté activa para el registro central.

## Do / Don't

No usar herramientas reales ni ampliar las dependencias.

## Tests

Ejecutar test_record_evidence con los controles de reinicio y recuperación.

## Constraints

PARAR y reportar si se necesitan cambios en las pruebas previas o en las dependencias.
