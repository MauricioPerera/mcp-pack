---
type: Task Contract
title: Autoridad de una URI con esquema heredado
task: mcp-pack-relative-authorities
intent: Comprobar el servidor de las referencias y los identificadores relativos cuando heredan HTTP o HTTPS.
target: automation/generated_uris.py
signature: resolve_uri(base, reference)
test_command: python3 -B -m unittest -v test_relative_authorities
budget:
  lines_max: 145
tests: test_relative_authorities.py
tests_sha256: 039ebc01cd1e179f8304ac0144b7b90d94acecbc16a7dc32ef571575be021e65
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_uris.py, automation/generated_resources.py, automation/generated_references.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Comprobar el servidor de las referencias y los identificadores relativos cuando heredan HTTP o HTTPS.

## Interface

Conservar `resolve_uri(base, reference)` y comprobar el comportamiento mediante esquemas locales y sesiones simuladas.

## Invariants

El índice comprueba la autoridad con el esquema efectivo antes de avanzar a otra página, incluso dentro de una extensión referenciada. La combinación de rutas conserva su interfaz.

## Examples

- Rechazar //:80/x bajo una base HTTPS aunque se utilice en una propiedad de entrada opcional.
- Conservar los servidores con puerto, IPv6 y las rutas file sin servidor.

## Do / Don't

Respetar los contratos [uri-authorities](mcp-pack-uri-authorities.md) y [resource-segments](mcp-pack-resource-segments.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_relative_authorities` sobre la copia inicial, la entrega y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en las pruebas selladas.
