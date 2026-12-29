---
type: Task Contract
title: Ámbito de las condiciones y orden de evaluación
task: mcp-pack-condition-context
intent: Reconocer predicados equivalentes entre referencias locales y conservar la ausencia de claves al pasar de una regla a otra
target: automation/generated_guards.py
signature: combine(results, *, stop=False, exhaustive=False, excluded=None)
test_command: python3 -B -m unittest -v test_condition_context
budget:
  lines_max: 190
tests: test_condition_context.py
tests_sha256: 2896e9d5a9b3f981b0b41115eaf28bb1b1ef72b93d0fefd626fea492a9bd0713
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_guards.py, automation/generated_applicators.py, automation/generated_conditions.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Reconocer predicados equivalentes entre referencias locales y conservar la ausencia de claves al pasar de una regla a otra.

## Interface

Validar condiciones en línea, mediante referencias locales y con restricciones del tamaño de los objetos.

## Invariants

La presencia de una clave impide que el objeto esté vacío. La búsqueda del primer error y la recopilación de todos los errores no recorren necesariamente las mismas ramas.

## Examples

- Se detiene el catálogo si una condición en línea y el complemento de su referencia local conducen al mismo ciclo.
- Una referencia bajo una propiedad de un objeto vacío no puede ejecutarse. Cambiar el orden de las reglas puede hacerla alcanzable.

## Do / Don't

Conservar el [ámbito de las condiciones](mcp-pack-condition-paths.md), los límites del análisis y el dialecto del destino. No utilizar peticiones de red.

## Tests

Ejecutar `python3 -B -m unittest -v test_condition_context` y contrastar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar oráculos previos, instalar dependencias adicionales o utilizar servidores reales.
