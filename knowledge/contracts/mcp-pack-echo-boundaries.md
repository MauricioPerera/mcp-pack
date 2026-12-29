---
type: Task Contract
title: Identidad de los objetos vacíos y de los datos ampliados
task: mcp-pack-echo-boundaries
intent: Distinguir una envoltura de una copia del dato incluso cuando el esquema exige metadatos de almacenamiento.
target: automation/record_ids.py
signature: returned_ids(data, sent)
test_command: python3 -B -m unittest -v test_echo_boundaries
budget:
  lines_max: 135
tests: test_echo_boundaries.py
tests_sha256: 1476a0453df7f33ddc48ed5bae2fb7ee8f63b4ed560a687a59d295e919ec6ac1
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_ids.py, automation/record_layout.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Verificar a qué registro pertenece un identificador antes de usarlo en una consulta o un enlace de padre.

## Interface

Comprobar la clave devuelta por el selector y las cuatro sesiones de persistencia.

## Invariants

Los campos enviados conservan posiciones, tipos y valores. Un objeto vacío admite metadatos, pero no demuestra por sí solo que el identificador exterior pertenezca al registro. Los campos añadidos por el servidor pueden ser obligatorios en la respuesta.

## Examples

- Si una fila envuelve un objeto vacío y tiene su propio identificador, esa clave se usa para consultar.
- Un campo de versión obligatorio en la copia del dato no convierte un identificador interno en una referencia de padre.

## Do / Don't

Conservar los [límites de los objetos enviados](mcp-pack-parent-payloads.md) y las [consultas de datos ampliados](mcp-pack-enriched-lookups.md). No asumir equivalencia entre un booleano y un entero.

## Tests

Ejecutar `python3 -B -m unittest -v test_echo_boundaries` con la base y con la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en pruebas selladas.
