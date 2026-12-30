---
type: Task Contract
title: Continuidad de la colección entre las dos conexiones
task: mcp-pack-link-continuity
intent: Exigir la segunda conexión en la colección original de la primera.
target: automation/record_links.py
signature: confirmed_links(previous, observed)
test_command: python3 -B -m unittest -v test_link_continuity
budget:
  lines_max: 150
tests: test_link_continuity.py
tests_sha256: b292ade375139232d8ec6483e314bda7d003b26bd977005eeb3d79db00677426
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_links.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Exigir la segunda conexión en la colección original de la primera.

## Interface

Comparar la lectura previa a la segunda conexión con las observaciones posteriores en cuatro sesiones sintéticas.

## Invariants

El primer vínculo fija las colecciones candidatas antes de escribir el segundo. Solo se conserva la evidencia compartida por ambos vínculos en la colección original.

## Examples

- Si después de la segunda conexión aparece un grupo con copias de ambas, el grupo original aún debe contener el vínculo nuevo.
- Permitir que desaparezca el grupo añadido cuando los dos vínculos originales persisten.

## Do / Don't

Mantener las comprobaciones de [colecciones](mcp-pack-link-containers.md) y [enlaces](mcp-pack-review-edges.md). Probar mensajes planos y anidados.

## Tests

Ejecutar `python3 -B -m unittest -v test_link_continuity` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
