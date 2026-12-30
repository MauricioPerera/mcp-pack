---
type: Task Contract
title: Obligaciones de consulta bajo condiciones y dependencias
task: mcp-pack-lookup-obligations
intent: Aplazar las lecturas cuya clave es obligatoria por condiciones o dependencias del objeto en su dialecto.
target: automation/record_lookups.py
signature: required_fields(tool)
test_command: python3 -B -m unittest -v test_lookup_obligations
budget:
  lines_max: 160
tests: test_lookup_obligations.py
tests_sha256: aadd4facbeb9e6ffb113be03649a839004b754cb418a88b0cdcf1bd560bf0262
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_lookups.py, automation/record_requirements.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Aplazar las lecturas cuya clave es obligatoria por condiciones o dependencias del objeto en su dialecto.

## Interface

Comparar las claves deducidas, el orden de las llamadas y la selección de la lectura inicial.

## Invariants

Cada referencia conserva su ámbito. Una dependencia se activa solo cuando su disparador es obligatorio. Una rama indeterminada aporta las claves comunes a ambas salidas.

## Examples

- Si page es obligatoria y activa una regla que exige recordId, la lectura utiliza el identificador de la escritura.
- Una condición incierta sin alternativa y una dependencia de otro dialecto no obligan a consultar por clave.

## Do / Don't

Preservar el [contrato anterior](mcp-pack-lookup-alternatives.md) y sus pruebas. Usar catálogos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_lookup_obligations` sobre el control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
