---
type: Task Contract
title: Consultas ante respuestas de escritura contradictorias
task: mcp-pack-envelope-fallback
intent: Impedir que un identificador exterior reemplace a los de filas anidadas con datos alterados.
target: automation/record_ids.py
signature: returned_ids(data, sent)
test_command: python3 -B -m unittest -v test_envelope_fallback
budget:
  lines_max: 135
tests: test_envelope_fallback.py
tests_sha256: 1e4c6e0fe59b85c2efb0b6a2b4f816242ce736fc9e86d1f443f7dc9fe84018db
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_ids.py, automation/generated.py, automation/record_lookups.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Impedir que un identificador exterior reemplace a los de filas anidadas con datos alterados.

## Interface

Observar las llamadas generadas a get después de put con valores simples y compuestos.

## Invariants

Una fila incompleta impide usar la envoltura como recibo independiente. El identificador de la única fila coincidente sigue siendo válido.

## Examples

- Ante una fila incompleta con recordId 101 y una envoltura con id 73, conservar los ejemplos originales.
- Ante un recibo único con id 73, consultar el registro 73.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-enriched-lookups.md). Usar datos sintéticos y comprobar tanto los casos admitidos como los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_envelope_fallback` sobre el control y la versión corregida.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
