---
type: Task Contract
task: mcp-pack-persistence-dialects
intent: Keep resource dialects, numeric identities and evidence of label compatibility across probes
target: automation/records.py
signature: Records(tools)
test_command: python3 -B -m unittest -v test_persistence_dialects
budget:
  lines_max: 220
tests: test_persistence_dialects.py
tests_sha256: b6b0781c96e58481ac44298889ddda3caa09517a8b3e58a597e14b7e7ddacbe5
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/generated_numbers.py, automation/generated_resources.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Comprobar cada recurso con su dialecto, detectar cambios reales en registros numéricos y atribuir agrupaciones solo cuando una variante de cadenas admite las tres escrituras.

## Interface

Conservar Records(tools), validator(schema, *, exact=False) y las cuatro fases de la sonda.

## Invariants

Validar entradas y salidas antes de escribir. Preservar las referencias locales y los tipos JSON. No expandir exponentes arbitrarios ni aceptar relaciones solo por una alternativa permisiva.

## Examples

- Una tupla Draft 7 dentro de 2020-12 admite sus dos posiciones. Un minContains negativo de 2020-12 bajo Draft 7 impide la llamada.
- La huella de 1e4096 coincide con la de su expansión entera y difiere de la del entero siguiente.
- Si solo la alternativa booleana permite dos etiquetas, la sonda comprueba la persistencia sin atribuir una agrupación.

## Do / Don't

Conservar la validación completa del escritor y los límites de transporte. Evitar cambios en las clases globales de jsonschema y en los esquemas recibidos.

## Tests

Ejecutar test_persistence_dialects con jsonschema 4.23.0, catálogos sintéticos y controles positivos y negativos.

## Constraints

PARAR y reportar si la corrección exige cambiar una interfaz pública, modificar pruebas selladas o usar datos de usuarios.
