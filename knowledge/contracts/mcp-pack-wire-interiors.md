---
type: Task Contract
title: Números JSON dentro de intervalos estrechos
task: mcp-pack-wire-interiors
intent: Probar números interiores representables aunque el punto medio convertido coincida con un extremo excluido.
target: automation/generated_bounds.py
signature: interval_candidates(low, high, lower, upper, full)
test_command: python -B -X utf8 -m unittest -v test_wire_interiors
budget:
  lines_max: 160
tests: test_wire_interiors.py
tests_sha256: 2918746e763de9fb4e37fac767ce5b024d6aada41a2a2fd4c7a0beb163378044
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated_bounds.py, automation/generated_numbers.py, automation/generated_fields.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Probar números interiores representables aunque el punto medio convertido coincida con un extremo excluido.

## Interface

Leer el JSON enviado con decimales exactos y comprobar la disponibilidad de la escritura para cada dialecto admitido.

## Invariants

Respetar las cotas exactas, los múltiplos declarados y los 4096 caracteres del mensaje de argumentos. Mantener las exclusiones booleanas en Draft 4.

## Examples

- Si el punto medio redondea a un extremo, su vecino representable puede satisfacer el intervalo.
- Dos extremos consecutivos excluidos no autorizan enviar uno de ellos.

## Do / Don't

Conservar los contratos [fractional-windows](mcp-pack-fractional-windows.md) y [exclusive-samples](mcp-pack-exclusive-samples.md) y sus pruebas. Usar solo catálogos sintéticos locales.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_wire_interiors` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en las pruebas selladas.
