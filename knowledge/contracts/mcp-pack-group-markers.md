---
type: Task Contract
title: Agrupación compatible con el marcador y las referencias dinámicas
task: mcp-pack-group-markers
intent: Conservar el marcador imprescindible y reconocer etiquetas declaradas por una referencia dinámica activa en la raíz.
target: automation/record_labels.py
signature: tag_field(writer, examples)
test_command: python3 -B -m unittest -v test_group_markers
budget:
  lines_max: 210
tests: test_group_markers.py
tests_sha256: 049c585d7292a44a332ae9f74d30ebdda4b647062b48d87fd012f3c21382ea9d
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_labels.py, automation/records.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar el marcador imprescindible y reconocer etiquetas declaradas por una referencia dinámica activa en la raíz.

## Interface

Verificar la selección de etiquetas y los argumentos de los tres registros en las cuatro sesiones.

## Invariants

Cada escritura conserva el marcador independiente que permite comprobarla. Solo una declaración efectiva en el dialecto activo acredita etiquetas para los tres grupos.

## Examples

- Cuando tags es el único argumento marcado, usar categories si está disponible. En su ausencia probar la persistencia sin agrupación.
- Usar la declaración de tags que aporta $dynamicRef en Draft 2020-12 e ignorar esa palabra en Draft 7.

## Do / Don't

Conservar las [alternativas de etiquetas](mcp-pack-label-alternatives.md) y los [dialectos](mcp-pack-effective-labels.md). Probar ejemplos locales.

## Tests

Ejecutar `python3 -B -m unittest -v test_group_markers` sobre la copia inicial y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
