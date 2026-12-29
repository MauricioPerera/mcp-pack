---
type: Task Contract
title: Recuperación de dependencias con diagnósticos bloqueados
task: mcp-pack-retry-diagnostics
intent: Conservar la recuperación de dependencias cuando el lector de stderr falla o se bloquea.
target: compat.py
signature: resolve(opt, src, tmp, meta, kind, build_packages, discover)
test_command: python3 -B -m unittest -v test_retry_diagnostics
budget:
  lines_max: 210
tests: test_retry_diagnostics.py
tests_sha256: f9704e9c98bda0338ea747bdc24fb2162e9caae10f634105ef98b7dc5ef138bc
deps_allowed: [stdlib]
touch_only: [pack.py, compat.py, README.md]
forbids: [publish, rewrite previous oracles, relax validation, fetch remote references]
---

## Intent

Conservar la recuperación de dependencias cuando el lector de stderr falla o se bloquea.

## Interface

`resolve(opt, src, tmp, meta, kind, build_packages, discover)`

## Invariants

No cambiar los límites de reintentos ni las versiones permitidas. Compartir el emisor acotado con la sonda. Mantener el catálogo y el estado del proceso.

## Examples

- Con una dependencia incompatible, recuperar la versión bloqueada tras el primer intento aunque el lector esté cerrado.
- Enviar el aviso si el lector está activo y continuar sin esperarlo indefinidamente si se bloquea.

## Do / Don't

Usar datos sintéticos y conservar las interfaces existentes. No modificar dependencias ni pruebas anteriores.

## Tests

Ejecutar `python3 -B -m unittest -v test_retry_diagnostics` y contrastar con la copia de control.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o datos de usuarios.
