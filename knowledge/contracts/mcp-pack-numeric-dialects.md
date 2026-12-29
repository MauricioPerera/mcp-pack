---
type: Task Contract
task: mcp-pack-numeric-dialects
intent: Keep exact numeric checks when nested schema resources declare their dialect
target: automation/generated_numbers.py
signature: validator(schema, *, exact=False)
test_command: python3 -B -m unittest -v test_numeric_dialects
budget:
  lines_max: 210
tests: test_numeric_dialects.py
tests_sha256: 405a11fd1d6302b3255c9ffe4f9b8fc2d7a3e27aa07d5dd3e4449da55aeac809
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_numbers.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Mantener comparaciones y divisibilidad exactas al validar propiedades y referencias en recursos que declaran su propio dialecto.

## Interface

validator(schema, *, exact=False) sigue devolviendo un validador compatible con jsonschema.

## Invariants

Respetar el dialecto declarado y sus referencias locales. Conservar las reglas numéricas exactas en cada nivel y aislar las extensiones del verificador.

## Examples

- Aceptar 1 y rechazar 1e-4098 ante un paso de 1e-4097.
- Aceptar el entero 1e5000 dentro de un recurso con identificador propio y referencia local.
- Aplicar dependencies en Draft 7.

## Do / Don't

Conservar la resolución local y evitar modificaciones globales de los validadores de la biblioteca.

## Tests

Probar la declaración explícita de Draft 7 y 2020-12 con jsonschema 4.23.0 y comprobar el aislamiento.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
