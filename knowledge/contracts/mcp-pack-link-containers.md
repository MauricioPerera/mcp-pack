---
type: Task Contract
title: Colecciones de enlaces e identidad de los extremos
task: mcp-pack-link-containers
intent: Exigir dos enlaces en una sola colección y detectar marcadores anidados en sus extremos.
target: automation/record_links.py
signature: confirmed_links(previous, observed)
test_command: python3 -B -m unittest -v test_link_containers
budget:
  lines_max: 150
tests: test_link_containers.py
tests_sha256: 8e00813266e3b340bfd7b9b63aa18a219fbd70944e288522a02a9abc068c979c
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_links.py, automation/record_rows.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Exigir dos enlaces en una sola colección y detectar marcadores anidados en sus extremos.

## Interface

Ejercitar las cuatro sesiones de persistencia con conexiones numéricas y de texto.

## Invariants

Un cambio de orden no modifica la pertenencia de una fila. Dos grupos distintos pueden tener las mismas claves y la misma distancia a los nodos. Solo un extremo escalar puede repetir legítimamente su marcador.

## Examples

- Rechazar enlaces divididos entre grupos hermanos al escribir, reabrir o recuperar.
- Permitir que grupos y enlaces cambien de orden sin cambiar de propietario.

## Do / Don't

Preservar los contratos [review-collections](mcp-pack-review-collections.md) y [edge-collections](mcp-pack-edge-collections.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_link_containers` en el control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
