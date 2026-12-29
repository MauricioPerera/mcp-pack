---
type: Task Contract
title: Valores literales que también son destinos de referencia
task: mcp-pack-literal-targets
intent: Mantener la identidad de const y enum al indexar un objeto literal como esquema.
target: automation/generated_conditions.py
signature: predicate(rule, scope, field=None)
test_command: python3 -B -m unittest -v test_literal_targets
budget:
  lines_max: 220
tests: test_literal_targets.py
tests_sha256: 02d2a83904bd15416c6eeb52150808ff635f563f9b329f4c09f53170af607431
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_conditions.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Comparar los datos de una condición por su contenido aunque otra referencia use el objeto como esquema.

## Interface

Comprobar las rutas de validación de salida en Draft 7, 2019-09 y 2020-12.

## Invariants

El índice de recursos no altera la igualdad entre datos. Las claves de un literal siempre contribuyen a la comparación.

## Examples

- Dos objetos iguales siguen activando ramas complementarias si solo uno es destino de una referencia.
- Dos objetos con títulos diferentes siguen admitiendo una salida válida aunque ambos sean destinos.

## Do / Don't

Preservar las [condiciones anotadas](mcp-pack-predicate-annotations.md). Distinguir las anotaciones de esquema de las claves de datos.

## Tests

Ejecutar `python3 -B -m unittest -v test_literal_targets` sobre la base y la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en pruebas selladas.
