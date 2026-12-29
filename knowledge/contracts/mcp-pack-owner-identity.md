---
type: Task Contract
title: Identidad externa y filas parciales en las cuatro sesiones
task: mcp-pack-owner-identity
intent: Identificar al propietario de cada marcador, incluso sin consulta por ID, y distinguir las confirmaciones de escritura del contenido enviado.
target: automation/records.py
signature: Records(tools)
test_command: python3 -B -m unittest -v test_owner_identity
budget:
  lines_max: 220
tests: test_owner_identity.py
tests_sha256: babc41a1d85233a3dd10f4a32531d32fddc975b97f041310502c5dd025281e42
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_rows.py, automation/record_identity.py, automation/persistence.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Identificar al propietario de cada marcador, incluso sin consulta por ID, y distinguir las confirmaciones de escritura del contenido enviado.

## Interface

Conservar la interfaz `Records(tools)` y el contrato de [la prueba relacionada](mcp-pack-record-ownership.md).

## Invariants

Una segunda identidad no puede reclamar parte de un marcador. Un envoltorio de confirmación no oculta una identidad externa. Las descripciones y el orden de las propiedades no cambian la selección del padre.

## Examples

- Cambiar record_id en list sin lector get, o dividir la identidad entre propietarios, invalida la lectura.
- Un envoltorio data que contiene una confirmación con ID permite las nueve consultas y los dos enlaces cuando el dato enviado era texto.

## Do / Don't

Usar solo entradas sintéticas y mantener los controles positivos y negativos existentes.

## Tests

Ejecutar `python3 -B -m unittest -v test_owner_identity` tanto en la versión de control como en la entrega.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios de las pruebas selladas.
