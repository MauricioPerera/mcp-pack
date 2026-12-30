---
type: Task Contract
title: Índices de recursos y ámbito recursivo al reintentar
task: mcp-pack-reference-retries
intent: Impedir que una extensión inválida quede disponible y conservar el ámbito recursivo contiguo al volver a un recurso.
target: automation/generated_references.py
signature: Scope.lookup(ref, keyword="$ref")
test_command: python3 -B -m unittest -v test_reference_retries
budget:
  lines_max: 220
tests: test_reference_retries.py
tests_sha256: 488c9845e3d1d4bdb8808ebc5c750cc7cc7ab36c59936e94028fd91e61767de7
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_references.py, automation/generated_resources.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Impedir que una extensión inválida quede disponible y conservar el ámbito recursivo contiguo al volver a un recurso.

## Interface

Comprobar la resolución local, el catálogo, los ejemplos y la validación de respuestas.

## Invariants

Un fallo diferido conserva los recursos válidos y no publica destinos parciales. El historial de anclas dinámicas conserva la primera aparición. El ámbito recursivo de Draft 2019-09 vuelve a empezar tras una interrupción. Ambos estados están acotados.

## Examples

- Rechazar cada intento cuando un recurso anidado de la extensión utiliza un múltiplo nulo.
- Exigir las claves del recurso revisitado tras cruzar un recurso sin ancla recursiva.

## Do / Don't

Mantener los contratos de [ámbito dinámico](mcp-pack-dynamic-scope.md) y [ejemplos opcionales](mcp-pack-review-candidates.md). Usar solo recursos locales.

## Tests

Ejecutar `python3 -B -m unittest -v test_reference_retries` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
