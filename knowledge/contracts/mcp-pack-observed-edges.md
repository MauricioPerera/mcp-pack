---
type: Task Contract
title: Identidad observada de los enlaces dirigidos
task: mcp-pack-observed-edges
intent: Usar las claves de los nodos observados tras un acuse sin identificador.
target: automation/records.py
signature: Records.write(invoke, resources=None)
test_command: python3 -B -m unittest -v test_observed_edges
budget:
  lines_max: 220
tests: test_observed_edges.py
tests_sha256: e027a3189347a84fe8d4b8cfeb0bab7a9b404fef68e0e36a9d87781afb94056e
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_rows.py, automation/record_identity.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Usar las claves de los nodos observados tras un acuse sin identificador.

## Interface

Seguir las cuatro sesiones y comparar cada extremo de connect con la fila que conserva el marcador.

## Invariants

Solo una fila identificada puede proporcionar el extremo de tipo ID. La consulta puede usar otra clave. Las identidades deben ser distintas y estables.

## Examples

- Si put devuelve ok y list devuelve tres claves, conectar las filas primera y segunda, y segunda y tercera.
- Si falta una identidad o se repite, detenerse antes de conectar. Los enlaces por nombre mantienen el marcador.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-directed-ids.md) y sus pruebas. Usar datos sintéticos y comprobar los casos válidos y los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_observed_edges` en la copia de control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en pruebas selladas.
