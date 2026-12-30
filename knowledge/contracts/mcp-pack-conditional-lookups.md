---
type: Task Contract
title: Consultas obligatorias por condiciones y dependencias
task: mcp-pack-conditional-lookups
intent: Diferir las consultas que exigen un identificador de registro en todas sus rutas activas.
target: automation/record_lookups.py
signature: required_fields(tool)
test_command: python3 -B -m unittest -v test_conditional_lookups
budget:
  lines_max: 160
tests: test_conditional_lookups.py
tests_sha256: 917aba6dd09cafcf3203c8dadd10c7cd4d601763005c4c368e802b6bc8b34679
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_lookups.py, automation/record_requirements.py, automation/generated.py, automation/persistence.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Diferir las consultas que exigen un identificador de registro en todas sus rutas activas.

## Interface

Comprobar `required_fields(tool)` mediante catálogos sintéticos y los puntos de entrada del verificador.

## Invariants

La consulta usa el identificador disponible después de escribir y queda fuera del control de ausencia. Las dependencias solo se activan con su clave y en el dialecto aplicable.

## Examples

- Compartir recordId entre las dos ramas de una condición y usar el ID real durante las cuatro sesiones.
- No inferir una obligación desde una rama opcional, una palabra inactiva o un ciclo sin prueba.

## Do / Don't

Preservar los contratos [lookup-alternatives](mcp-pack-lookup-alternatives.md) y [review-lookups](mcp-pack-review-lookups.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_conditional_lookups` con el control, la corrección y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
