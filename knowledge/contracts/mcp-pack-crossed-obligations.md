---
type: Task Contract
title: Obligaciones comunes de condiciones y alternativas hermanas
task: mcp-pack-crossed-obligations
intent: Reconocer la clave exigida en todas las combinaciones de ramas del mismo objeto de entrada.
target: automation/record_requirements.py
signature: mandatory_fields(check)
test_command: python -B -X utf8 -m unittest -v test_crossed_obligations
budget:
  lines_max: 160
tests: test_crossed_obligations.py
tests_sha256: f2ee90b5d26a045acabbb26833b1fd4cd7b9b78cb86d4a93f7e72cef21906bbf
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/record_requirements.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Reconocer la clave exigida en todas las combinaciones de ramas del mismo objeto de entrada.

## Interface

Comprobar las claves inferidas, el orden de las llamadas y la elegibilidad para el control de ausencia.

## Invariants

Cada alternativa mantiene su recurso y su dialecto. El análisis acotado solo aporta obligaciones comunes a todas las rutas. Una exploración parcial no basta para imponer un identificador.

## Examples

- Si la consulta exige a o b y ambas rutas requieren recordId por reglas distintas, la lectura espera al identificador recibido.
- Una ruta válida con b y sin recordId conserva la lectura sin clave.

## Do / Don't

Conservar los contratos [guarded-obligations](mcp-pack-guarded-obligations.md) y [inherited-lookups](mcp-pack-inherited-lookups.md) y sus pruebas. Usar solo catálogos sintéticos locales.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_crossed_obligations` sobre la copia de control y la entrega.

## Constraints

PARAR y reportar si se requieren datos reales, nuevas dependencias o cambios en pruebas selladas.
