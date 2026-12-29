---
type: Task Contract
task: mcp-pack-reference-targets
intent: Check that static output references end at evaluable schemas before a call
target: automation/generated_resources.py
signature: check_references(check, dialect)
test_command: python3 -B -m unittest -v test_reference_targets
budget:
  lines_max: 200
tests: test_reference_targets.py
tests_sha256: 254018d111ac800e90f2899818ffe4cdc9d15e2293115018d7906310d4a5dc6c
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_numbers.py, automation/generated_resources.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Comprobar los destinos explícitos antes de que una escritura dependa de una salida imposible de evaluar.

## Interface

check_references(check, dialect) revisa los destinos de las referencias de salida en el documento local.

## Invariants

Una referencia directa debe llegar a un esquema evaluable. Los esquemas reutilizados y las propiedades recursivas se mantienen válidos. La resolución local conserva los identificadores de recursos de Draft 7 aunque se combinen tipos de dependencia.

## Examples

- Rechazar un ciclo directo entre dos referencias y aceptar una propiedad opcional recursiva.
- Comprobar un tipo inválido al que apunta un puntero dentro de una extensión. Conservar los demás datos de la extensión.
- Resolver el identificador local con dependencias mixtas en cualquier orden.

## Do / Don't

Conservar la comprobación de la respuesta real. No acceder a la red ni recorrer como esquemas los datos sin referencia.

## Tests

Ejecutar test_reference_targets.py con jsonschema 4.23.0. Contar las llamadas en los casos inválidos.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
