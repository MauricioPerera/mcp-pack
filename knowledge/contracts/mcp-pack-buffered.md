---
type: Task Contract
task: mcp-pack-buffered
intent: Preserve responses read with an earlier notification before the deadline
target: client.go
signature: session(server, serverArgs, args, output, timeout, grace)
test_command: .work/qa-go.test -test.run TestBufferedResponse -test.v -test.timeout 30s
budget:
  lines_max: 450
tests: client_buffered_test.go
tests_sha256: f34427c748864e7e875a01c7fe06a0120dd699f3a6c9dcbe09f9668bb613290c
deps_allowed: [stdlib, Go]
touch_only: [client.go, client_reader.go, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/SHA256SUMS, README.md]
forbids: [publish, rewrite previous oracles, relax validation, change public interfaces]
---

## Intent

Separar la llegada de bytes de su tratamiento local, incluso cuando una sola lectura entrega varios mensajes.

## Interface

session(server, serverArgs, args, output, timeout, grace) conserva la interfaz actual del proyecto.

## Invariants

El plazo limita las lecturas y escrituras pendientes. Una respuesta completa ya almacenada conserva éxito, salida espontánea y errores. Otra página requiere una sesión viva.

## Examples

- Una notificación grande seguida de una respuesta en la misma lectura conserva el catálogo.
- Una trama incompleta al vencer el plazo produce un error de tiempo.

## Do / Don't

Mantener los límites de 32 MiB por mensaje, 60 segundos de sesión y un segundo de cierre.

## Tests

Compilar con GOOS=linux GOARCH=amd64 CGO_ENABLED=0 go test -buildvcs=false -c -o .work/qa-go.test . y ejecutar en Linux. Verificar además el binario distribuido con el plazo real.

## Constraints

PARAR y reportar si se necesitan cambios en los oráculos existentes o en los datos de usuarios.
