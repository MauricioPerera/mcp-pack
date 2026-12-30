---
type: Task Contract
title: Descubrimiento de etiquetas por patrones y referencias dinámicas
task: mcp-pack-label-discovery
intent: Detectar un campo de etiquetas verificable aunque solo se declare mediante un patrón o una referencia dinámica activa.
target: automation/record_labels.py
signature: tag_field(writer, examples)
test_command: python3 -B -m unittest -v test_label_discovery
budget:
  lines_max: 210
tests: test_label_discovery.py
tests_sha256: 1e09af4df60fabba89bf4e152141406a1678a9ffb8ef90538bc4d5aba1522478
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_labels.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Detectar un campo de etiquetas verificable aunque solo se declare mediante un patrón o una referencia dinámica activa.

## Interface

Comprobar `tag_field(writer, examples)` mediante catálogos sintéticos y los puntos de entrada del verificador.

## Invariants

Una única variante debe acreditar cadenas para los tres grupos. La selección respeta el dialecto y las rutas activas y vuelve a comprobar la lectura de cada registro.

## Examples

- Detectar las dos etiquetas del registro intermedio y rechazar que se pierdan en el reinicio.
- Omitir patrones ajenos, referencias ignoradas y variantes incompatibles entre grupos.

## Do / Don't

Preservar los contratos [label-alternatives](mcp-pack-label-alternatives.md) y [effective-labels](mcp-pack-effective-labels.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_label_discovery` con el control, la corrección y la reversión aislada.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
