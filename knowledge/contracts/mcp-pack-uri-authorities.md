---
type: Task Contract
title: Autoridades HTTP y direcciones literales
task: mcp-pack-uri-authorities
intent: Detectar autoridades HTTP vacías y literales IP mal formados antes de continuar el catálogo.
target: automation/generated_uris.py
signature: uri_reference(value)
test_command: python3 -B -m unittest -v test_uri_authorities
budget:
  lines_max: 145
tests: test_uri_authorities.py
tests_sha256: 975d168ee2e81266042fcffff8d8ae84d92fd58ea06e5bdd0b5db6cf28207286
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_uris.py, automation/generated_resources.py, automation/generated_references.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Detectar autoridades HTTP vacías y literales IP mal formados antes de continuar el catálogo.

## Interface

Comprobar `uri_reference(value)` mediante catálogos sintéticos y los puntos de entrada del verificador.

## Invariants

Las URI HTTP y HTTPS requieren un servidor. La gramática de IPvFuture acepta ambas mayúsculas del indicador de versión. Las URI relativas, opacas y los datos inertes conservan su función.

## Examples

- Detener la primera página ante un servidor vacío con puerto o una dirección IPvFuture con escape porcentual.
- Aceptar IPv6, una ruta file sin servidor y una referencia a una dirección IPvFuture válida.

## Do / Don't

Preservar los contratos [resource-uris](mcp-pack-resource-uris.md) y [review-candidates](mcp-pack-review-candidates.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_uri_authorities` con el control, la corrección y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
