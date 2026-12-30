---
type: Task Contract
title: Marcadores duplicados en filas identificadas
task: mcp-pack-nested-claims
intent: Rechazar una copia exacta de un marcador oculto bajo otra clave de un segundo registro.
target: automation/record_rows.py
signature: verify(self, data, parent=None, labels=None, *, initial=False)
test_command: python3 -B -m unittest -v test_nested_claims
budget:
  lines_max: 160
tests: test_nested_claims.py
tests_sha256: 7d8c165936ecd7d7107c6315c85efd2956659e897c3c367fe2263c09e0d7e0ff
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_rows.py, automation/record_identity.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Rechazar una copia exacta de un marcador oculto bajo otra clave de un segundo registro.

## Interface

Comprobar `verify(self, data, parent=None, labels=None, *, initial=False)` mediante catálogos sintéticos y los puntos de entrada del verificador.

## Invariants

El acuse y cada lectura deben atribuir el marcador a una sola fila. Una envoltura puede contener a su propietario sin crear otra identidad.

## Examples

- Rechazar otra fila con recordId diferente y el mismo marcador en una lista de metadatos.
- Aceptar un envoltorio que confirma la identidad y un registro con texto ajeno.

## Do / Don't

Preservar los contratos [record-claims](mcp-pack-record-claims.md) y [marker-descendants](mcp-pack-marker-descendants.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_nested_claims` con el control, la corrección y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
