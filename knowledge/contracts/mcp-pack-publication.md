---
type: Task Contract
task: mcp-pack-publication
intent: Check every input and output schema before continuing publication pagination
target: automation/verify_native.py
signature: session(proc, protocol, profile, restart, expected, probe)
test_command: python3 -B -m unittest -v test_review7.PublicationSchemas
budget:
  lines_max: 275
tests: test_review7.py
tests_sha256: 09a861f1e3309aa9f5978bf376c08e7db76df8a94b71da9cebd09e1f6ce56151
deps_allowed: [stdlib, jsonschema]
touch_only: [automation/verify_native.py, automation/generated.py, README.md]
forbids: [publish, call unapproved tools, add builder dependencies, modify previous oracles]
---

## Intent

Comprobar los esquemas por dialecto incluso cuando las llamadas funcionales deban omitirse.

## Interface

La sesión de publicación usa el validador existente de jsonschema. El kit local conserva la comparación estructural sin dependencias adicionales.

## Invariants

Un esquema inválido detiene la sesión antes de solicitar otra página. Ninguna herramienta excluida se ejecuta para realizar esta comprobación.

## Examples

- Un mínimo no numérico y un número mínimo de propiedades negativo se rechazan.
- Una herramienta válida con esquema Draft 4 sin indicaciones de efectos pasa la validación sin invocarse.

## Do / Don't

Validar también las salidas y las herramientas posteriores al límite de llamadas positivas. Conservar la precisión de las firmas.

## Tests

Ejecutar el comando del contrato con jsonschema 4.23.0 antes y después. Comprobar las peticiones de catálogo y las llamadas realmente enviadas.

## Constraints

PARAR y reportar si fuera necesario ampliar los permisos de las herramientas o cambiar los contratos anteriores.
