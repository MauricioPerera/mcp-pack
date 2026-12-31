---
type: Task Contract
title: Dialecto efectivo al reintentar un puntero
task: mcp-pack-pointer-owners
intent: Heredar el dialecto del antecesor válido más cercano al reintentar un puntero sin introducir un recurso nuevo.
target: automation/generated_references.py
signature: Scope.lookup(self, ref, keyword="$ref")
test_command: python -B -X utf8 -m unittest -v test_pointer_owners
budget:
  lines_max: 220
tests: test_pointer_owners.py
tests_sha256: 22aa32724adadf22653845c416dc7cf37269698605e63e912de3330007911a5b
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_resources.py, automation/generated_references.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Heredar el dialecto del antecesor válido más cercano al reintentar un puntero sin introducir un recurso nuevo.

## Interface

Conservar `Scope.lookup(self, ref, keyword="$ref")` y comprobar el resultado con catálogos sintéticos y referencias locales.

## Invariants

Un subesquema sin identificador puede declarar un dialecto distinto del de la raíz. Un intento inválido deja intacto el índice.

## Examples

- Omitir la entrada inválida bajo un antecesor sin identificador en todos los intentos.
- Conservar el ejemplo válido y la base de su recurso bajo el mismo antecesor.

## Do / Don't

Respetar los contratos [reference-retries](mcp-pack-reference-retries.md) y [reference-dialects](mcp-pack-reference-dialects.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_pointer_owners` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
