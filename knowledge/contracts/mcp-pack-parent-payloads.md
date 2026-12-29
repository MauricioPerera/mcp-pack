---
type: Task Contract
title: Límite de los objetos permisivos en relaciones parentales
task: mcp-pack-parent-payloads
intent: Distinguir el identificador interno de un valor enviado del identificador de su registro.
target: automation/record_layout.py
signature: parent_field(writer, sent, *, observed=None)
test_command: python3 -B -m unittest -v test_parent_payloads
budget:
  lines_max: 225
tests: test_parent_payloads.py
tests_sha256: 6a9c6e94f9858daf92f27bca28e0010bc51f369a5153e023d26c1a3a194bb835
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_layout.py, automation/records.py, automation/record_ids.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Distinguir el identificador interno de un valor enviado del identificador de su registro.

## Interface

Revisar las referencias de padre en cuatro sesiones con objetos, listas y referencias locales.

## Invariants

Que el campo interno admita el objeto completo no demuestra que sea una envoltura. La respuesta puede acreditar una fila exterior real.

## Examples

- Un valor con id 47 y un campo data sin restricciones no activa por sí solo parent_id.
- Una envoltura que identifica tres registros externos produce dos referencias verificables.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-parent-layouts.md) y sus pruebas. Usar datos sintéticos y comprobar los casos válidos y los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_parent_payloads` en la copia de control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en pruebas selladas.
