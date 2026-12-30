---
type: Task Contract
title: Consultas de persistencia con argumentos adicionales
task: mcp-pack-persistence-bindings
intent: Vincular la consulta a la clave observada y obtener junto a ella los parámetros obligatorios de cada llamada.
target: automation/persistence.py
signature: lookup_call(tool, key, value, invoke)
test_command: python -B -X utf8 -m unittest -v test_persistence_bindings
budget:
  lines_max: 265
tests: test_persistence_bindings.py
tests_sha256: a5dbb1b71736d2e3337419fab3348e78e3951357c7aa0bc0e3f5acf96698634b
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/persistence.py, automation/records.py, automation/record_lookups.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Vincular la consulta a la clave observada y obtener junto a ella los parámetros obligatorios de cada llamada.

## Interface

Observar todos los mensajes de consulta al completar cuatro sesiones sobre una colección con tres identificadores distintos.

## Invariants

Para una única clave de identidad obligatoria, comprobar la llamada completa y el valor JSON exacto de la clave antes de enviarla. Se mantienen los límites de generación, las comprobaciones de efectos y el control con almacenamiento vacío sin consultas por ID.

## Examples

- Poder consultar los tres registros por su clave real con páginas obligatorias o condicionales que dependen del ID.
- Aceptar hasta cuarenta campos en total y rechazar el exceso sin llamar al servidor.
- Si solo es válida una muestra con otra clave, rechazar esa consulta aunque la muestra difiera únicamente por el tipo booleano.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-companion-arguments.md) y sus pruebas. Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_persistence_bindings` en la base y en la entrega integrada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
