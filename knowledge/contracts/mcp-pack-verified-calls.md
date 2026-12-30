---
type: Task Contract
title: Respuestas y efectos de los perfiles verificados
task: mcp-pack-verified-calls
intent: Aplicar los efectos explícitos y la validación de salida a las consultas de referencia y a las sondas.
target: automation/verify_native.py
signature: session(proc, protocol, profile, restart, expected, probe)
test_command: python3 -B -m unittest -v test_verified_calls
budget:
  lines_max: 275
tests: test_verified_calls.py
tests_sha256: fca9ad10f9184e1155a4d955d836629f39639c4700b3f57e3e5e9a3561b5a323
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/verify_native.py, automation/mcp_results.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Aplicar los efectos explícitos y la validación de salida a las consultas de referencia y a las sondas.

## Interface

Ejercitar sesiones de varias páginas con un servidor sintético y observar las llamadas y los resultados entregados.

## Invariants

Un efecto prohibido o inválido detiene la llamada. Una salida declarada requiere datos estructurados compatibles. Los perfiles de referencia pueden usar el catálogo histórico sin anotaciones. Solo la sesión directa sin catálogo esperado admite el bloque de texto implícito.

## Examples

- Rechazar una operación destructiva antes de enviar la petición.
- Exigir los campos declarados aunque el primer texto de la respuesta sea válido.

## Do / Don't

Conservar las garantías y las pruebas del [contrato anterior](mcp-pack-publication-frames.md). Usar catálogos y sesiones sintéticos.

## Tests

Ejecutar `python3 -B -m unittest -v test_verified_calls` sobre la base y el resultado integrado.

## Constraints

PARAR y reportar si hacen falta datos reales o dependencias nuevas.
