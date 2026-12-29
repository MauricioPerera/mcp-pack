---
type: Task Contract
title: Identidad de consulta y relación de padre
task: mcp-pack-parent-identities
intent: Mantener todas las claves de una fila al enlazarla con el registro siguiente
target: automation/records.py
signature: Records.write(invoke, resources=None)
test_command: python3 -B -m unittest -v test_parent_identities
budget:
  lines_max: 220
tests: test_parent_identities.py
tests_sha256: e60aeaca6f54f9d83598b4b59f5328b68ee57e186cf9a0016602961829b7e2de
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_rows.py, automation/record_layout.py, README.md]
forbids: [publish, network, rewrite previous oracles, relax validation]
---

## Intent

Mantener todas las claves de una fila al enlazarla con el registro siguiente.

## Interface

Contrastar acuses completos y acuses con solo los identificadores en las cuatro sesiones.

## Invariants

La clave específica del antecesor tiene prioridad sobre id independientemente del orden del catálogo. La consulta prefiere su propia clave y la lectura conserva todos los identificadores.

## Examples

- Si la fila tiene id igual a 1 y recordId igual a 101, parent_id puede usar 1 y get puede necesitar 101.
- Si cambia recordId y se conserva id, la lista no prueba la identidad original. Tampoco sirve una cadena de nodos con una sola clave de padre.

## Do / Don't

Respetar las [claves de la fila](mcp-pack-record-aliases.md) y las comparaciones por tipo JSON. No mezclar la selección de padres con la de consultas.

## Tests

Ejecutar `python3 -B -m unittest -v test_parent_identities` y contrastar con la copia de control.

## Constraints

PARAR y reportar si hay que modificar oráculos previos, instalar dependencias adicionales o utilizar servidores reales.
