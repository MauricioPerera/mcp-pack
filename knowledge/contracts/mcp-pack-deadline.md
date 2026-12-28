---
type: Task Contract
task: mcp-pack-deadline
intent: Preserve a completed session when only inherited pipes reach the overall timeout
target: client.go
signature: session(server, serverArgs, args, output, timeout, grace)
test_command: .work/qa-go.test -test.run TestSessionDeadline -test.v -test.timeout 30s
budget:
  lines_max: 450
tests: client_deadline_test.go
tests_sha256: bd5d70d65b6eaedae269b19cc3f2e8c28243611cbc57c5d3585f3a90fe3af80d
deps_allowed: [stdlib, Go, sh]
touch_only: [client.go, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/SHA256SUMS, README.md]
forbids: [publish, change previous oracles, weaken shutdown deadlines, rewrite existing packages]
---

## Intent

Conservar el resultado del servidor que respondió y terminó dentro del plazo aunque un descendiente aún tenga abiertas las tuberías.

## Interface

La sesión entrega la salida únicamente si terminan bien el intercambio y el servidor. El error de herramienta conserva su contenido.

## Invariants

Un plazo que vence durante la espera de los descriptores heredados limita la espera. El cliente conserva el estado de salida del servidor. Un servidor que sigue activo o una respuesta que nunca llegó sí producen un error de tiempo.

## Examples

- Si el servidor terminó con 17 o SIGTERM tras responder se conserva el código o la señal.
- Si terminó correctamente se publica el resultado incluso cuando un descendiente conserva stdout.

## Do / Don't

Usar un plazo corto anterior al límite de cierre para cubrir el último tramo de la sesión. Conservar los plazos de producción.

## Tests

Crear .work y compilar con `GOOS=linux GOARCH=amd64 CGO_ENABLED=0 go test -buildvcs=false -c -o .work/qa-go.test .` para Linux AMD64. Ejecutar el comando del contrato en Linux antes y después de la corrección. Repetir la suite completa de Go y la prueba de cierre del cliente distribuido.

## Constraints

PARAR y reportar si fuera necesario modificar los oráculos anteriores o los paquetes guardados.
