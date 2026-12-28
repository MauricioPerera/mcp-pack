---
type: Task Contract
task: mcp-pack-review3
intent: Compare exact JSON numbers and preserve session status and diagnostics with slow or closed readers
target: pack.py
signature: verify_bundle(root, pin)
test_command: python3 -B -m unittest -v test_review3
budget:
  lines_max: 450
tests: test_review3.py
tests_sha256: c2fe8e95d52325a8035b60e7fdfb0cae69a80f36742b4db12c5747b8e47073de
deps_allowed: [stdlib, Go]
touch_only: [pack.py, client.go, automation/tool_schemas.py, automation/verify_native.py, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/SHA256SUMS, README.md]
forbids: [publish, modify previous regression tests, weaken acceptance, change stored package identities]
---

## Intent

Resolver los cuatro hallazgos de la tercera revisión independiente.

## Interface

El catálogo descubierto se guarda como JSON y sus firmas se comparan sin redondear las fracciones ni los exponentes. Las sesiones de la CLI devuelven el estado incluso sin lector de diagnósticos.

## Invariants

Los números equivalentes conservan su igualdad. Los diagnósticos se reenvían si el consumidor lee. Los mensajes parciales de una sonda agotada siguen disponibles.

## Examples

- El literal 9.007199254740993e15 equivale a 9007199254740993 y no a 9007199254740992.
- Un servidor que sale con 17 conserva su estado con la tubería de error cerrada o saturada.

## Do / Don't

Usar procesos temporales y datos sintéticos sin publicar. Conservar los clientes históricos.

## Tests

Ejecutar el comando sellado en Linux antes y después, los tres contratos previos y las pruebas de integración sin red.

## Constraints

PARAR y reportar si resulta necesario modificar los oráculos anteriores o el formato de memoria.
