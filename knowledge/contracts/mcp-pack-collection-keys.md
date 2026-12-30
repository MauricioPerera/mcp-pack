---
type: Task Contract
title: Identidad de colecciones con varias claves
task: mcp-pack-collection-keys
intent: Distinguir grupos hermanos que comparten un identificador genérico y difieren en una clave de colección.
target: automation/record_links.py
signature: confirmed_links(previous, observed)
test_command: python3 -B -m unittest -v test_collection_keys
budget:
  lines_max: 150
tests: test_collection_keys.py
tests_sha256: aca6c0168b908414836cc72df76617bf767ad0baba2b3843eb2cfc59cbd31b76
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_links.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Distinguir grupos hermanos que comparten un identificador genérico y difieren en una clave de colección.

## Interface

Comprobar `confirmed_links(previous, observed)` mediante catálogos sintéticos y los puntos de entrada del verificador.

## Invariants

La colección de origen debe conservar ambas conexiones en la escritura, el reinicio y la recuperación. Las claves numéricas se comparan sin redondear.

## Examples

- Rechazar una copia tardía en otra colección aunque ambas tengan el mismo id.
- Permitir el cambio de orden de los grupos si se conserva la asociación.

## Do / Don't

Preservar los contratos [link-continuity](mcp-pack-link-continuity.md) y [link-containers](mcp-pack-link-containers.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_collection_keys` con el control, la corrección y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
