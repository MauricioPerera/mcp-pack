---
type: Task Contract
title: Declaraciones de una fila a través de varias envolturas
task: mcp-pack-row-conjunctions
intent: Aplicar las restricciones conjuntas de una misma ruta de propiedades o elementos de lista.
target: automation/record_layout.py
signature: parent_field(writer, sent, *, observed=None)
test_command: python3 -B -m unittest -v test_row_conjunctions
budget:
  lines_max: 225
tests: test_row_conjunctions.py
tests_sha256: a31b4c1a711eda71fae2b8adc8d86461c353d92435feba12d4672fc1e1a68563
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_layout.py, automation/record_ids.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reconocer una fila compartida por fragmentos de una conjunción declarada en un objeto superior.

## Interface

Verificar el campo de padre y las cuatro sesiones con varias declaraciones de la misma propiedad.

## Invariants

La ruta determina a qué fila pertenece una declaración. Cada restricción conserva su recurso y dialecto, aunque otro fragmento declare una referencia local del mismo nombre.

## Examples

- Si una rama declara el identificador y otra el dato en la misma fila de una lista, se comprueban las dos relaciones.
- Si otra rama excluye el valor enviado, la primera declaración no basta para identificar una envoltura.

## Do / Don't

Mantener los [fragmentos de fila](mcp-pack-parent-fragments.md) y las reglas de referencias heredadas. Comprobar por separado las alternativas.

## Tests

Ejecutar `python3 -B -m unittest -v test_row_conjunctions` en la copia de control y la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en pruebas selladas.
