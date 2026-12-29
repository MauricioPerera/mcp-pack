---
type: Task Contract
task: mcp-pack-builder-exit
intent: Preserve the portable builder streams and exit code after cleanup
target: builder.go
signature: builder(args)
test_command: python3 -B -m unittest -v test_builder_exit
budget:
  lines_max: 85
tests: test_builder_exit.py
tests_sha256: 9d8cb194af16729306c39438d69050d2c6ec38ed12a854e76ce9088f85d193e7
deps_allowed: [stdlib, Go]
touch_only: [builder.go, client.go, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/SHA256SUMS, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Conservar el contrato del proceso Python cuando el ejecutable actúa como constructor.

## Interface

builder(args) conserva la interfaz actual del proyecto.

## Invariants

El constructor entrega la entrada, la salida y los diagnósticos sin añadir texto al fallo del hijo. Se limpian los temporales antes de salir. Se mantienen los errores de arranque.

## Examples

- Un hijo que sale con 17 conserva el código y su diagnóstico.
- SIGTERM sobre el hijo devuelve 255.
- Un runtime adulterado produce el error del constructor.

## Do / Don't

No confundir una sesión única con la delegación de los flujos. Mantener la comprobación del runtime y los adaptadores.

## Tests

Usar el ejecutable distribuido y un runtime sintético en Linux AMD64 y ARM64.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
