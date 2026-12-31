---
type: Task Contract
title: Ámbito de la firma tras descartar una extensión inválida
task: mcp-pack-catalog-scopes
intent: Comparar los literales de un mapa al que se llega por un puntero independiente bajo el último antecesor válido.
target: automation/tool_schemas.py
signature: signature(schema, dialect="")
test_command: python -B -X utf8 -m unittest -v test_catalog_scopes
budget:
  lines_max: 450
tests: test_catalog_scopes.py
tests_sha256: c6cf2f6a0317135fb14ecdeb5e97ff4915c885317412d13039e5100a2bdf6f13
deps_allowed: [stdlib]
touch_only: [automation/tool_schemas.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Comparar los literales de un mapa al que se llega por un puntero independiente bajo el último antecesor válido.

## Interface

Conservar `signature(schema, dialect="")` y comprobar el resultado con catálogos sintéticos y referencias locales.

## Invariants

El lector local usa la biblioteca estándar. Ambos verificadores distinguen las anotaciones de los datos y usan el identificador de cada recurso válido una sola vez.

## Examples

- Detectar el cambio de una descripción dentro de un valor constante cuando se descarta el recurso intermedio.
- Admitir la descripción de un esquema exterior que deja de ser literal al activarse un recurso interior válido.

## Do / Don't

Respetar los contratos [extension-descendants](mcp-pack-extension-descendants.md) y [final-scopes](mcp-pack-final-scopes.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_catalog_scopes` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
