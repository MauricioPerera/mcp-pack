---
type: Task Contract
title: Avisos sobre licencias con el lector de diagnóstico cerrado
task: mcp-pack-notice-recovery
intent: Preservar los avisos sobre licencias sin perder la construcción del paquete ni la recuperación controlada de dependencias.
target: pack.py
signature: notices(root, target, name)
test_command: python3 -B -m unittest -v test_notice_recovery
budget:
  lines_max: 450
tests: test_notice_recovery.py
tests_sha256: bc87ab74fac8566f899c30b3a4c57a36a8c841ccd3d05d0d34f04e83b59e72b0
deps_allowed: [stdlib]
touch_only: [pack.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Preservar los avisos sobre licencias sin perder la construcción del paquete ni la recuperación controlada de dependencias.

## Interface

Conservar la interfaz `notices(root, target, name)` y el contrato de [la prueba relacionada](mcp-pack-retry-diagnostics.md).

## Invariants

No bloquear la compilación por el lector de errores. Mantener los ficheros de licencia, los diagnósticos y la semántica del reintento.

## Examples

- Un proyecto Node sin aviso llega al resolutor y se recupera aunque el lector de stderr esté cerrado.
- Si se ofrece licencia se copia. Si falta en un ELF se entrega el aviso por el canal acotado.

## Do / Don't

Usar solo entradas sintéticas y mantener los controles positivos y negativos existentes.

## Tests

Ejecutar `python3 -B -m unittest -v test_notice_recovery` tanto en la versión de control como en la entrega.

## Constraints

PARAR y reportar si hacen falta datos reales, nuevas dependencias o cambios de las pruebas selladas.
