---
type: Task Contract
title: Candidatos numéricos en alternativas exclusivas
task: mcp-pack-numeric-alternatives
intent: Probar otros números del mismo campo cuando el primer valor satisface varias alternativas exclusivas.
target: automation/generated_fields.py
signature: field_value(check, name, rules, sample, budget, max_depth, max_fields)
test_command: python -B -X utf8 -m unittest -v test_numeric_alternatives
budget:
  lines_max: 160
tests: test_numeric_alternatives.py
tests_sha256: 398d9e00980e2602fb8e832fbacb276dff1d29f0af7d477301438a5432d502e1
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_fields.py, automation/generated_bounds.py, automation/generated_numbers.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Probar otros números del mismo campo cuando el primer valor satisface varias alternativas exclusivas.

## Interface

Contrastar la exclusividad y la validez del valor recibido por JSON en ambas ordenaciones de las ramas.

## Invariants

Cada intento usa el presupuesto compartido. Respetar tipos, múltiplos, intervalos y la declaración completa al validar.

## Examples

- Cuando coinciden las ramas de enteros y números, una fracción compatible puede servir.
- Una restricción a enteros o dos ramas numéricas idénticas impiden esa muestra.

## Do / Don't

Conservar los contratos [field-alternatives](mcp-pack-field-alternatives.md) y [fractional-windows](mcp-pack-fractional-windows.md) y sus pruebas. Usar solo catálogos sintéticos locales.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_numeric_alternatives` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en las pruebas selladas.
