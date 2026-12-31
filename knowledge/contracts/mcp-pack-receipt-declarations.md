---
type: Task Contract
title: Rutas efectivas de los acuses
task: mcp-pack-receipt-declarations
intent: Contrastar las identidades declaradas en cada antecesor aplicable a la fila devuelta.
target: automation/record_layout.py
signature: marked_receipt(item, sent, identifiers, available, owner)
test_command: python -B -X utf8 -m unittest -v test_receipt_declarations
budget:
  lines_max: 225
tests: test_receipt_declarations.py
tests_sha256: 91115c014009c043f9905fd10126979605847fa3402eb914255b9ce5b80929c2
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_layout.py, automation/record_variants.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Contrastar las identidades declaradas en cada antecesor aplicable a la fila devuelta.

## Interface

Comprobar `marked_receipt(item, sent, identifiers, available, owner)` en cuatro sesiones de persistencia con un catálogo sintético local.

## Invariants

Cada patrón aplicable, campo adicional o posición pendiente usa el ámbito de su esquema. Una propiedad obligatoria también puede declarar la clave. Solo cuentan las reglas activas en el dialecto de esa instancia.

## Examples

- Rechazar un identificador contradictorio declarado por patrón o en una posición sin evaluar.
- Admitir los metadatos de una posición ya evaluada o de una palabra inactiva.

## Do / Don't

Conservar [los acuses de la misma ruta](mcp-pack-path-receipts.md) y sus regresiones previas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_receipt_declarations` en la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, servicios externos, dependencias adicionales o cambios en pruebas selladas.
