---
type: Task Contract
title: Relaciones parentales en esquemas compuestos
task: mcp-pack-parent-conditions
intent: Reconocer campos parentales de la entrada y declaraciones activas del acuse.
target: automation/record_layout.py
signature: parent_field(writer, sent, *, observed=None)
test_command: python3 -B -m unittest -v test_parent_conditions
budget:
  lines_max: 225
tests: test_parent_conditions.py
tests_sha256: 95a4eaf0cae5135b57e075af62790af4a8c5b42de20bdee489d0284b4c692cc0
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_layout.py, automation/record_variants.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reconocer campos parentales de la entrada y declaraciones activas del acuse.

## Interface

Observar los argumentos reales y la lectura de los tres registros en cuatro sesiones.

## Invariants

La clave debe corresponder a una declaración de la misma instancia. Una condición inactiva, una dependencia sin su propiedad o un valor interno no proporcionan la identidad de la fila.

## Examples

- Conservar la cadena al declarar parent_id por referencia o en una conjunción.
- Detectar la pérdida del enlace después de reabrir el almacenamiento.

## Do / Don't

Preservar los contratos [review-receipts](mcp-pack-review-receipts.md) y [parent-alternatives](mcp-pack-parent-alternatives.md). Usar datos sintéticos sin conexiones externas.

## Tests

Ejecutar `python3 -B -m unittest -v test_parent_conditions` en el control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
