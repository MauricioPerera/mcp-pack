---
type: Task Contract
task: mcp-pack-schema-pointers
intent: Keep the declaration dialect and JSON Pointer semantics across resource boundaries
target: automation/generated_resources.py
signature: check_references(check, dialect)
test_command: python3 -B -m unittest -v test_schema_pointers
budget:
  lines_max: 200
tests: test_schema_pointers.py
tests_sha256: bbe74fb86209039e523351f84013ac84cd403d635889d7192fe136c5cb3271c6
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_numbers.py, automation/generated_resources.py, automation/generated.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Mantener el dialecto de declaración de un subesquema aunque el puntero proceda de otro recurso.

## Interface

check_references(check, dialect) comprueba las referencias estáticas en el ámbito del validador.

## Invariants

Los índices de lista son decimales sin signo ni ceros iniciales. No añadir palabras clave a los esquemas recibidos. Notificar identificadores mal formados como errores de esquema.

## Examples

- Conservar el mínimo de un destino 2020-12 sin identificador propio desde Draft 7.
- Tratar 01 como clave válida de un objeto y rechazarlo como índice en una lista.
- Rechazar un escape de puntero inválido también en una referencia relativa.

## Do / Don't

Compartir las reglas de punteros con el generador. No abrir conexiones para resolver referencias.

## Tests

Ejecutar test_schema_pointers.py con jsonschema 4.23.0, junto con las pruebas de recursos y referencias de salida.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
