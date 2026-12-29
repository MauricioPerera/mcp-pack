---
type: Task Contract
title: Procedencia de las relaciones y de sus marcadores
task: mcp-pack-edge-collections
intent: Comprobar que los enlaces persisten en la colección observada y ningún extremo oculta un segundo propietario.
target: automation/records.py
signature: Records.verify_records(invoke, resources, phase)
test_command: python3 -B -m unittest -v test_edge_collections
budget:
  lines_max: 220
tests: test_edge_collections.py
tests_sha256: a036e048bd03bbe0b68f821f19ee1bdd38d0aaa1331c98dab8c7b610d0fe1fb9
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_links.py, automation/record_rows.py, automation/record_identity.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Comprobar que los enlaces persisten en la colección observada y ningún extremo oculta un segundo propietario.

## Interface

Ejercitar nodos, conexiones y lecturas en cuatro sesiones con identificadores y con nombres.

## Invariants

Una copia del mensaje dentro de la auditoría no demuestra la persistencia del enlace. Los extremos legítimos pueden repetir el marcador de su nodo.

## Examples

- Rechazar la fila duplicada aunque tenga las dos claves de una conexión.
- Permitir que las filas cambien de orden en su colección y detectar conexiones eliminadas o invertidas tras un reinicio.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-review-edges.md). Usar datos sintéticos y comprobar tanto los casos admitidos como los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_edge_collections` sobre el control y la versión corregida.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
