---
type: Task Contract
title: Muestras numéricas con exclusión booleana
task: mcp-pack-exclusive-samples
intent: Usar el primer múltiplo admisible de cada lado del intervalo de Draft 4 al generar ejemplos.
target: automation/generated_numbers.py
signature: sample_number(schema, kind, full)
test_command: python3 -B -m unittest -v test_exclusive_samples
budget:
  lines_max: 210
tests: test_exclusive_samples.py
tests_sha256: 8c6eace6b430af2c5cc8d6adfb311689e30af726d16967db8db16e879590f442
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_numbers.py, automation/generated.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Usar el primer múltiplo admisible de cada lado del intervalo de Draft 4 al generar ejemplos.

## Interface

Comprobar `sample_number(schema, kind, full)` mediante catálogos sintéticos y los puntos de entrada del verificador.

## Invariants

Los indicadores booleanos de Draft 4 se aplican al límite correspondiente sin convertirlo a coma flotante. No se envían ejemplos fuera del intervalo.

## Examples

- Generar seis para un mínimo entero de cinco con exclusión verdadera.
- Conservar pasos decimales, máximos negativos y límites numéricos en otros dialectos.

## Do / Don't

Preservar los contratos [condition-equivalence](mcp-pack-condition-equivalence.md) y [numeric-dialects](mcp-pack-numeric-dialects.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_exclusive_samples` con el control, la corrección y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
