---
type: Task Contract
title: Efectos y claves sensibles de los argumentos efectivos
task: mcp-pack-effective-arguments
intent: Filtrar las anotaciones de efectos y los nombres de claves del mensaje JSON antes de invocar cada herramienta.
target: automation/generated.py
signature: cases(tool, *, identifiers=None)
test_command: python3 -B -m unittest -v test_effective_arguments
budget:
  lines_max: 210
tests: test_effective_arguments.py
tests_sha256: 1418c66b98cc15b94ad28a93a481b9856c062e60c5cf96cc681f5c5b3310b828
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/record_lookups.py, automation/persistence.py, automation/records.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Filtrar las anotaciones de efectos y los nombres de claves del mensaje JSON antes de invocar cada herramienta.

## Interface

Ejercitar el generador, las consultas vinculadas a recibos y la comprobación de persistencia.

## Invariants

Toda anotación de efectos presente debe ser booleana. Conservar el filtro previo del esquema y comprobar recursivamente las claves de cada mensaje efectivo.

## Examples

- Descartar password aunque la clave se genere a partir de required o de un patrón.
- Conservar el argumento mínimo seguro si solo la variante opcional incorpora una clave sensible.

## Do / Don't

Preservar el [contrato anterior](mcp-pack-review-lookups.md) y sus pruebas. Usar catálogos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_effective_arguments` sobre el control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
