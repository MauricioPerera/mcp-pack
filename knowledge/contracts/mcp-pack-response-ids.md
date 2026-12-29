---
type: Task Contract
title: Correspondencia de los identificadores JSON-RPC
task: mcp-pack-response-ids
intent: Separar identificadores numéricos y booleanos en el verificador nativo.
target: automation/verify_native.py
signature: session(proc, protocol, profile, restart, expected, probe)
test_command: python3 -B -m unittest -v test_response_ids
budget:
  lines_max: 275
tests: test_response_ids.py
tests_sha256: 1edfeb7de9a9554044f6226ef62dfc1291115cc36b244b8e99b9accb3e914698
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/verify_native.py, automation/mcp_results.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Separar identificadores numéricos y booleanos en el verificador nativo.

## Interface

Observar la inicialización, las notificaciones y las llamadas ping de una sesión sintética.

## Invariants

El identificador debe tener un tipo válido y coincidir con la petición. Un mensaje sin identificador puede ser una notificación.

## Examples

- Rechazar true en respuesta a la petición 1 antes de listar las herramientas.
- Devolver sin coerción los identificadores de ping de texto y numéricos.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-response.md). Usar datos sintéticos y comprobar tanto los casos admitidos como los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_response_ids` sobre el control y la versión corregida.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
