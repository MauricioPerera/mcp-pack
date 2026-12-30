---
type: Task Contract
title: Ruta de los extremos y continuidad de un grafo
task: mcp-pack-graph-continuity
intent: Escribir y confirmar los extremos seleccionados y exigir ambos enlaces en el grupo original.
target: automation/record_links.py
signature: confirmed_links(previous, observed)
test_command: python3 -B -m unittest -v test_graph_continuity
budget:
  lines_max: 150
tests: test_graph_continuity.py
tests_sha256: 8ed6a5db72d34ca818ca5ab905c9d9055b02f52e115615418f4f074c2256e32e
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_links.py, automation/record_rows.py, automation/records.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Escribir y confirmar los extremos seleccionados y exigir ambos enlaces en el grupo original.

## Interface

Observar las dos llamadas a connect y sus lecturas antes de enlazar, al reabrir y al recuperar.

## Invariants

La ruta de cada par incluye los índices del mensaje. El orden de las filas de la colección puede variar. Un segundo grupo sin identidad distinguible no puede completar una cadena que falta en el primero.

## Examples

- Conservar los identificadores de audit cuando edge contiene los extremos de la conexión.
- Rechazar un grupo añadido que copia el primer vínculo y aporta el único segundo vínculo. Admitir una copia redundante aunque cambie de posición.

## Do / Don't

Mantener los controles de [continuidad](mcp-pack-link-continuity.md) y [colecciones](mcp-pack-link-containers.md). Usar respuestas sintéticas.

## Tests

Ejecutar `python3 -B -m unittest -v test_graph_continuity` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
