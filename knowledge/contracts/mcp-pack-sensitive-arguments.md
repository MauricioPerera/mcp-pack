---
type: Task Contract
title: Nombres sensibles en argumentos generados
task: mcp-pack-sensitive-arguments
intent: Excluir las llamadas que introducirían claves sensibles aunque el esquema omita su declaración en properties.
target: automation/record_lookups.py
signature: call_schema(tool)
test_command: python3 -B -m unittest -v test_sensitive_arguments
budget:
  lines_max: 160
tests: test_sensitive_arguments.py
tests_sha256: 87fa46533cfb198af392bf0c8ff4f1445af9cfad6b4f896cbdee05ae42690fae
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_lookups.py, automation/generated.py, automation/persistence.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Excluir las llamadas que introducirían claves sensibles aunque el esquema omita su declaración en properties.

## Interface

Comprobar `call_schema(tool)` mediante catálogos sintéticos y los puntos de entrada del verificador.

## Invariants

El filtro se aplica al nombre completo de cada campo enviado, también dentro de listas, en escrituras y en lecturas. Un valor ordinario no equivale a una clave.

## Examples

- No enviar token ni api_key cuando solo aparecen en required o en un fragmento de allOf.
- Permitir token_count y una cadena cuyo contenido es password.

## Do / Don't

Preservar los contratos [parent-inputs](mcp-pack-parent-inputs.md) y [review-lookups](mcp-pack-review-lookups.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_sensitive_arguments` con el control, la corrección y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
