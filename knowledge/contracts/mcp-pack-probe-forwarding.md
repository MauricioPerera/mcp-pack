---
type: Task Contract
title: Reenvío de decimales por las sondas verificadas
task: mcp-pack-probe-forwarding
intent: Conservar el valor de los números exactos reutilizados en los argumentos de una sonda.
target: automation/verify_native.py
signature: session(proc, protocol, profile, restart, expected, probe)
test_command: python -B -X utf8 -m unittest -v test_probe_forwarding
budget:
  lines_max: 275
tests: test_probe_forwarding.py
tests_sha256: 05c8029019802b5a4620c6a927d4dc67589adfd6967f99f1e5222020f15f9df8
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/verify_native.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar el valor de los números exactos reutilizados en los argumentos de una sonda.

## Interface

Observar las tramas de un servidor sintético en los cinco perfiles verificados y en el genérico.

## Invariants

Una sonda verificada puede reutilizar un número del catálogo o de la respuesta anterior sin modificar los datos recibidos. Si su valor no se puede conservar o excede el espacio disponible, la llamada se detiene antes del envío.

## Examples

- Conservar 0.125 dentro de una lista y el entero expresado como 9007199254740993.0.
- Rechazar 0.10000000000000001 si se redondearía. Conservar los controles de efectos y el modo genérico.

## Do / Don't

Mantener el [contrato anterior](mcp-pack-callback-numbers.md) y sus pruebas. Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_probe_forwarding` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
