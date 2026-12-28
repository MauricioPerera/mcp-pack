---
type: Task Contract
task: mcp-pack-adapter-exit
intent: Keep persistent adapter diagnostics and signal exit status unchanged
target: client.go
signature: run(args)
test_command: python3 -B -m unittest -v test_adapter_exit
budget:
  lines_max: 450
tests: test_adapter_exit.py
tests_sha256: 9909e6f6de174b94371da18397b04f32bcf55cfc2c0f090767ab693d6b06b13d
deps_allowed: [stdlib, Go]
touch_only: [client.go, client_reader.go, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/SHA256SUMS, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Mantener el contrato histórico de los adaptadores al ejecutar serve y accept.

## Interface

run(args) conserva la interfaz actual del proyecto.

## Invariants

Devolver el estado del adaptador sin añadir diagnósticos del cliente. Limpiar el directorio temporal antes de salir.

## Examples

- El código 17 no añade texto a stderr.
- La señal SIGTERM del adaptador produce el código histórico 255 en Linux.

## Do / Don't

Mantener los diagnósticos propios de las sesiones individuales y la ejecución directa de serve sin adaptador.

## Tests

Ejecutar en Linux con adaptadores sintéticos, las rutas de Python y Node, salida normal, error y terminación por señal.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
