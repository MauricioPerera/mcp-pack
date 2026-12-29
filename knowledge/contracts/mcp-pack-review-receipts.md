---
type: Task Contract
title: Identidad de los acuses y posiciones activas del esquema
task: mcp-pack-review-receipts
intent: Reconocer la identidad de una fila sin atribuirle las claves del dato, de una auditoría ni de una alternativa inactiva.
target: automation/record_layout.py
signature: parent_field(writer, sent, *, observed=None)
test_command: python3 -B -m unittest -v test_review_receipts
budget:
  lines_max: 225
tests: test_review_receipts.py
tests_sha256: bcc0903f2653355d52d9f170c5488c55f98db5d6bf6d3b003c46da80b5380d06
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_layout.py, automation/record_variants.py, automation/record_ids.py, automation/record_identity.py, automation/record_rows.py, automation/record_labels.py, automation/records.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Distinguir la fila devuelta, el valor enviado y la auditoría. Confirmar el padre antes de enlazar registros y aplicar a cada etiqueta las restricciones posicionales de su dialecto.

## Interface

Comprobar `returned_ids(data, sent)`, los argumentos de consulta, las cuatro sesiones de `Records(tools)` y la selección del campo de etiquetas.

## Invariants

Cada alternativa hereda los campos comunes de la misma ruta. Las posiciones de una lista solo aportan las declaraciones aplicables al elemento observado. Una copia ampliada conserva valores, tipos y orden. Un acuse distinto puede conservar metadatos opcionales. Si el acuse omite la identidad prevista sin devolver el valor original, la sonda lo rechaza.

## Examples

- Si una envoltura con ID 47 contiene la fila 101 que conserva toda la lista, la consulta usa 101 aun cuando la auditoría mencione 999.
- Al devolver el objeto original con su ID interno, la sonda conserva los tres registros sin usarlo como padre.
- Cuando una restricción posicional solo cubre propiedades sin evaluar, una etiqueta ya evaluada en una rama válida permanece disponible.

## Do / Don't

Mantener los [límites de los datos](mcp-pack-echo-boundaries.md), las [conjunciones](mcp-pack-row-conjunctions.md), las [posiciones de las etiquetas](mcp-pack-label-positions.md) y las [identidades declaradas](mcp-pack-verifier-context.md). Rechazar dos claves contradictorias de la misma identidad.

## Tests

Ejecutar `python3 -B -m unittest -v test_review_receipts` en la copia de control y en la versión corregida.

## Constraints

PARAR y reportar si se necesitan datos reales, nuevas dependencias o cambios en pruebas selladas.
