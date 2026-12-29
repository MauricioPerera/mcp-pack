---
type: Task Contract
title: Ubicación de enlaces y selección de etiquetas compatibles
task: mcp-pack-review-collections
intent: Comprobar las relaciones en el grupo de los nodos y conservar una alternativa común ya probada
target: automation/record_links.py
signature: confirmed_links(previous, observed)
test_command: python3 -B -m unittest -v test_review_collections
budget:
  lines_max: 150
tests: test_review_collections.py
tests_sha256: efe6230f6ec23545c030dd39df755de213b346a52970c7c81f3173ff381a39ca
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_links.py, automation/record_labels.py, README.md]
forbids: [network, publish, weaken assertions, change earlier oracles]
---

## Intent

Exigir que ambos vínculos permanezcan juntos y que las etiquetas tengan una alternativa común.

## Interface

Comprobar la sesión con tres registros, dos conexiones y cuatro procesos sintéticos, además de la selección de etiquetas en los dialectos admitidos.

## Invariants

Un diario secundario no puede sustituir relaciones invertidas, incompletas o movidas a otro grupo. El orden de los elementos en una colección puede cambiar. Las alternativas redundantes de una elección ya acreditada no deben agotar el presupuesto de la siguiente condición obligatoria.

## Examples

- Rechazar una cadena repartida entre el grafo y una copia anidada.
- Aceptar cambios de orden aunque desaparezca un historial accesorio.
- Mantener la verificación del tipo de los elementos de etiquetas después de una alternativa válida.

## Do / Don't

Conservar las pruebas de [ubicación](mcp-pack-edge-collections.md) y de [alternativas](mcp-pack-label-alternatives.md). Verificar íntegramente los argumentos de cada grupo.

## Tests

Ejecutar `python3 -B -m unittest -v test_review_collections` y las suites relacionadas antes y después.

## Constraints

PARAR y reportar si se requieren dependencias nuevas, modificaciones de pruebas protegidas o datos reales.
