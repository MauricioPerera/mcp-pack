---
type: Task Contract
title: Identificadores generados y equivalencia de enteros grandes
task: mcp-pack-generated-binding
intent: Aplazar las lecturas por identificador y comparar recuentos extensos sin redondeos ni cambios del límite global.
target: automation/generated.py
signature: exercise(tools, invoke)
test_command: python3 -B -m unittest -v test_generated_binding
budget:
  lines_max: 210
tests: test_generated_binding.py
tests_sha256: 2280d68c6c4a74b864f5aea02a71a393fec4699df7cc83117419eed13888deac
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/tool_schemas.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Aplazar las lecturas por identificador y comparar recuentos extensos sin redondeos ni cambios del límite global.

## Interface

Conservar la interfaz `exercise(tools, invoke)` y el contrato de [la prueba relacionada](mcp-pack-wire-examples.md).

## Invariants

Las tres convenciones de nombre reciben el ID del escritor si es compatible. Los límites del generador y de Python siguen vigentes.

## Examples

- Con el lector delante del escritor, recordId recibe 9007199254740993.0 como entero exacto.
- Un recuento con 5001 dígitos y su notación exponencial conservan el mismo significado.

## Do / Don't

Usar solo entradas sintéticas y mantener los controles positivos y negativos existentes.

## Tests

Ejecutar `python3 -B -m unittest -v test_generated_binding` tanto en la versión de control como en la entrega.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios de las pruebas selladas.
