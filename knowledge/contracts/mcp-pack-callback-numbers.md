---
type: Task Contract
title: Precisión de los mensajes de una sonda verificada
task: mcp-pack-callback-numbers
intent: Conservar la representación exacta del catálogo y de cada respuesta verificada hasta la entrega al consumidor.
target: automation/verify_native.py
signature: session(proc, protocol, profile, restart, expected, probe)
test_command: python3 -B -m unittest -v test_callback_numbers
budget:
  lines_max: 275
tests: test_callback_numbers.py
tests_sha256: 88c232871a7c2db12ab51aeda820d09ed6aadb2d57300de5473c72b8eaf7c3f0
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/verify_native.py, automation/mcp_results.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar la representación exacta del catálogo y de cada respuesta verificada hasta la entrega al consumidor.

## Interface

Observar los valores recibidos por la sonda en los perfiles de publicación y en el modo genérico.

## Invariants

Los números no se vuelven a interpretar con pérdida de precisión en los perfiles verificados. El modo genérico conserva los tipos JSON nativos. El límite de conversión del intérprete no cambia.

## Examples

- Conservar tanto un recuento de 5001 dígitos como su notación exponencial.
- Entregar fracciones precisas y no convertir un exponente negativo pequeño en cero.

## Do / Don't

Conservar las garantías y las pruebas del [contrato anterior](mcp-pack-generated-binding.md). Usar catálogos y sesiones sintéticos.

## Tests

Ejecutar `python3 -B -m unittest -v test_callback_numbers` sobre la base y el resultado integrado.

## Constraints

PARAR y reportar si hacen falta datos reales o dependencias nuevas.
