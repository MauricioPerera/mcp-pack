---
type: Task Contract
title: Ramas independientes del eco de escritura
task: mcp-pack-independent-receipts
intent: Separar las identidades de auditoría de la ruta de la fila marcada al reconocer un acuse sin clave.
target: automation/record_layout.py
signature: marked_receipt(item, sent, identifiers, available, owner)
test_command: python -B -X utf8 -m unittest -v test_independent_receipts
budget:
  lines_max: 225
tests: test_independent_receipts.py
tests_sha256: a850e35bb293b8783caa19f6a755966fb910b9cb94398928e7f504ba9e4ef7c1
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_layout.py, automation/record_rows.py, automation/record_variants.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Separar las identidades de auditoría de la ruta de la fila marcada al reconocer un acuse sin clave.

## Interface

Comprobar `marked_receipt(item, sent, identifiers, available, owner)` en cuatro sesiones de persistencia con un catálogo sintético local.

## Invariants

Una rama hermana declarada puede tener su propia identidad. La fila sin clave no toma prestado ese identificador y la primera lectura debe probar la clave utilizada. Los identificadores del antecesor siguen sujetos a contraste.

## Examples

- Aceptar un eco sin clave y una colección independiente de eventos.
- Rechazar una identidad contradictoria en el envoltorio que contiene al registro.

## Do / Don't

Conservar [el contraste de los antecesores](mcp-pack-path-receipts.md) y sus regresiones previas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_independent_receipts` en la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, servicios externos, dependencias adicionales o cambios en pruebas selladas.
