---
type: Task Contract
title: Estructura de los resultados de herramientas MCP
task: mcp-pack-mcp-results
intent: Comprobar el objeto de salida y los bloques de contenido antes de acreditar una llamada generada.
target: automation/generated.py
signature: check_result(tool, reply)
test_command: python3 -B -m unittest -v test_mcp_results
budget:
  lines_max: 210
tests: test_mcp_results.py
tests_sha256: 332678687d738ce6ec98ec263e9fab8b0aeb00e390003b622991760487b89761
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/mcp_results.py, automation/verify_native.py, automation/persistence.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Comprobar el objeto de salida y los bloques de contenido antes de acreditar una llamada generada.

## Interface

Ejecutar el lector JSON-RPC con resultados correctos y mal formados con y sin esquema de salida.

## Invariants

La presencia de structuredContent exige un objeto. Cada bloque del protocolo tiene un tipo reconocido y sus campos obligatorios.

## Examples

- Rechazar una lista como resultado estructurado aunque haya un bloque de texto válido.
- Aceptar las cinco clases de contenido con los campos propios de cada una.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-generated-schema.md). Usar datos sintéticos y comprobar tanto los casos admitidos como los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_mcp_results` sobre el control y la versión corregida.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
