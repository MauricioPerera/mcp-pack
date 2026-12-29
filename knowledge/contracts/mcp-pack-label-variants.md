---
type: Task Contract
task: mcp-pack-label-variants
intent: Resolve optional label variants in their original scope without interrupting persistence
target: automation/records.py
signature: Records(tools)
test_command: python3 -B -m unittest -v test_label_variants
budget:
  lines_max: 220
tests: test_label_variants.py
tests_sha256: a7b9a47150fb3715d57adb553973cbaefd1d408f8fce95a75a31b9712955e173
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, README.md]
forbids: [publish, rewrite previous oracles, relax required inputs, fetch remote references]
---

## Intent

Evaluar la rama candidata con su referencia local y descartar únicamente las agrupaciones opcionales que no se puedan comprobar.

## Interface

Records(tools) conserva sus cuatro sesiones y sus modos de verificación.

## Invariants

Conservar el ámbito del campo, validar los argumentos completos antes de enviarlos y no modificar la definición del servidor.

## Examples

- Una referencia local a la definición del campo prevalece sobre la definición homónima de la raíz.
- Un campo opcional sin referencia resoluble permite usar otro campo válido de categorías.

## Do / Don't

Evitar accesos externos. No silenciar errores de llamadas reales ni de los campos obligatorios.

## Tests

Ejecutar las cuatro fases con Draft 7 y 2020-12, con y sin una definición de etiqueta válida.

## Constraints

PARAR y reportar si es necesario consultar referencias remotas o modificar un oráculo anterior.
