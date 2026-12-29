---
type: Task Contract
title: Ámbito de anclas dinámicas en recursos relativos
task: mcp-pack-dynamic-scope
intent: Resolver los punteros en el documento seleccionado por el ancla
target: automation/generated_resources.py
signature: validate_resources(schema, cls, validate_view)
test_command: python3 -B -m unittest -v test_dynamic_scope
budget:
  lines_max: 200
tests: test_dynamic_scope.py
tests_sha256: 27a6a45a1284c7ac0d26e52c28eba99711db1a713ce5998814a2dac7cc3cd5aa
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_resources.py, automation/generated_references.py, README.md]
forbids: [rewrite previous oracles, fetch remote references, publish]
---

## Intent

Resolver anclas locales y mantener el ámbito elegido al validar punteros internos en el resultado.

## Interface

Usar la comprobación del catálogo y de structuredContent.

## Invariants

Cada identificador relativo se aplica una sola vez. Se conserva el contexto del llamador al cambiar el destino de una referencia dinámica.

## Examples

- Una referencia a child/tree#node conserva los requisitos del documento child/tree.
- Un hijo bajo la regla del llamador debe cumplir los mismos requisitos que la raíz.

## Do / Don't

Probar documentos locales con identificadores relativos, absolutos y sin identificador raíz.

## Tests

Ejecutar test_dynamic_scope con jsonschema 4.23.0 y comprobar instancias aceptadas y rechazadas.

## Constraints

PARAR y reportar si se necesitan cambios en las pruebas previas o en las dependencias.
