---
type: Task Contract
task: mcp-pack-generated-numbers
intent: Validate generated calls and structured results with exact JSON numbers
target: automation/generated.py
signature: exercise(tools, invoke)
test_command: python3 -B -m unittest -v test_generated_numbers
budget:
  lines_max: 210
tests: test_generated_numbers.py
tests_sha256: 7a81d1fdcb7ebd2b448517453ce29b636d91b721ba102fe118c997c7b6142c23
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/verify_native.py, automation/generated.py, automation/generated_numbers.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Usar las mismas restricciones numéricas al verificar páginas, construir ejemplos y comprobar las respuestas.

## Interface

exercise(tools, invoke) conserva la interfaz actual del proyecto.

## Invariants

Los argumentos son valores JSON ordinarios. Las muestras irrepresentables se omiten sin invocar la herramienta. La validación no redondea restricciones ni respuestas.

## Examples

- Conservar el entero 9007199254740993.0 y distinguirlo de su vecino.
- Los recuentos 2 y 2.0 son equivalentes.
- Un paso diminuto positivo no es cero.

## Do / Don't

Limitar el tamaño y coste de los ejemplos. Evitar la expansión ilimitada de exponentes. No cambiar las sondas genéricas ni ejecutar herramientas excluidas.

## Tests

Usar jsonschema 4.23.0. Probar los mensajes de entrada y salida, recuentos, pasos decimales, valores anidados y cobertura de llamadas omitidas.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
