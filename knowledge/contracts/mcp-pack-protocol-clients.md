---
type: Task Contract
title: Compatibilidad con los clientes de 143a5fb
task: mcp-pack-protocol-clients
intent: Conservar la identidad de los paquetes creados antes de la actualización del cliente JSON-RPC.
target: authoring/memory.py
signature: shared_file(name, digest, kit_sums)
test_command: python -B -X utf8 -m unittest -v test_protocol_clients
budget:
  lines_max: 310
tests: test_protocol_clients.py
tests_sha256: 5e396b7a10b58158d8484131ae933cd10bb30a328ed5855e15116c5481e6ce51
deps_allowed: [stdlib]
touch_only: [authoring/memory.py, portable/mcp-pack-143a5fb-amd64, portable/mcp-pack-143a5fb-arm64, portable/SHA256SUMS, MEMORY.md, README.md]
forbids: [publish, rewrite previous oracles, rewrite stored packages, relax validation]
---

## Intent

Restaurar paquetes con los clientes de 143a5fb sin modificar su contenido ni sus sumas.

## Interface

La selección en `shared_file` recibe la ruta de destino, la huella del paquete y el manifiesto del kit.

## Invariants

Los clientes se eligen por arquitectura y huella en ubicaciones fijas. Los bytes restaurados conservan el identificador del paquete y se pueden exportar de nuevo.

## Examples

- Restaurar y reexportar las seis generaciones con un índice idéntico.
- Rechazar el binario de la otra arquitectura, una entrada de manifiesto alterada o un cliente modificado.

## Do / Don't

Conservar las pruebas de [las versiones anteriores](mcp-pack-previous-clients.md). No incorporar clientes a los objetos de la memoria.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_protocol_clients` en el control y la entrega.

## Constraints

PARAR y reportar si hay que reescribir un respaldo existente o cambiar el formato de la memoria.
