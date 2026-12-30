---
type: Task Contract
title: Control negativo de herramientas inexistentes
task: mcp-pack-negative-results
intent: Validar el rechazo de la llamada de control con las reglas de su tipo de respuesta.
target: automation/mcp_results.py
signature: response(reply, seq, method, negative)
test_command: python3 -B -m unittest -v test_negative_results
budget:
  lines_max: 125
tests: test_negative_results.py
tests_sha256: 6d888f734a88f6fd0e25c97850eee932aaf53f544762213444979d9a180c004b
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/mcp_results.py, automation/verify_native.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Validar el rechazo de la llamada de control con las reglas de su tipo de respuesta.

## Interface

Simular intercambios de JSON-RPC completos hasta la llamada a la herramienta ausente.

## Invariants

El rechazo mediante un resultado MCP exige un indicador verdadero y bloques válidos. Un error JSON-RPC exige un código esperado y un mensaje de texto. Un mismo mensaje no puede incluir ambos formatos.

## Examples

- Rechazar contenido numérico aunque isError sea verdadero.
- Aceptar un error de parámetros con mensaje o una respuesta de herramienta con un bloque de texto válido.

## Do / Don't

Preservar los contratos [mcp-results](mcp-pack-mcp-results.md) y [response-ids](mcp-pack-response-ids.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_negative_results` en el control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
