---
type: Task Contract
title: Elección del padre según la primera respuesta
task: mcp-pack-parent-alternatives
intent: Conservar las propiedades comunes de una alternativa y confirmar la identidad parental con la primera respuesta.
target: automation/record_layout.py
signature: parent_field(writer, sent, *, observed=None)
test_command: python3 -B -m unittest -v test_parent_alternatives
budget:
  lines_max: 225
tests: test_parent_alternatives.py
tests_sha256: 6dba010d6b1a2553fd9d16582ecc755e4944ae48d150aec718afc2a6657a681f
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_layout.py, automation/record_variants.py, automation/record_identity.py, automation/records.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Conservar las propiedades comunes de una alternativa y confirmar la identidad parental con la primera respuesta.

## Interface

Observar cuatro sesiones y los tres argumentos de escritura con claves específicas y genéricas.

## Invariants

Cada alternativa mantiene sus restricciones comunes. La primera respuesta determina la clave que deberán conservar las demás.

## Examples

- Combinar una identidad compartida con el dato de una rama válida sin perder el vínculo.
- Usar id ante un acuse con esa clave y detenerse si desaparece en el siguiente.

## Do / Don't

Conservar el [contrato relacionado](mcp-pack-parent-composition.md). Usar datos sintéticos y comprobar tanto los casos admitidos como los rechazos.

## Tests

Ejecutar `python3 -B -m unittest -v test_parent_alternatives` sobre el control y la versión corregida.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios no autorizados en las pruebas selladas.
