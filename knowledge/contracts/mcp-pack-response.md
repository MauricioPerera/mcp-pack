---
type: Task Contract
task: mcp-pack-response
intent: Keep a final response received within the deadline even when decoding finishes later
target: client.go
signature: session(server, serverArgs, args, output, timeout, grace)
test_command: .work/qa-go.test -test.run TestSessionResponse -test.v -test.timeout 75s
budget:
  lines_max: 450
tests: client_response_test.go
tests_sha256: a29303d6a61cfbd29baf6dddae357a76564067c85c25fcd219d61b0e28743ac8
deps_allowed: [stdlib, Go]
touch_only: [client.go, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/SHA256SUMS, README.md]
forbids: [publish, rewrite previous oracles, extend production timeouts]
---

## Intent

Separar la recepción completa de la respuesta del tiempo de procesamiento local.

## Interface

Conservar la salida de la CLI y la negociación MCP. El plazo sigue limitando las operaciones pendientes con el servidor.

## Invariants

Si la respuesta y la terminación espontánea llegan a tiempo, un procesamiento posterior conserva el resultado de la herramienta, el código del servidor o el error de protocolo. Una página que falta sigue agotando el plazo.

## Examples

- El cliente devuelve 17 sin catálogo cuando el servidor falla tras enviar una respuesta válida.
- Una herramienta que informa de un fallo conserva su contenido.
- Un cursor con una segunda página que nunca llega produce un error de tiempo.

## Do / Don't

Mantener los límites de 60 segundos de sesión, un segundo de cierre y 32 MiB por mensaje.

## Tests

Crear .work. Compilar para Linux AMD64 con `GOOS=linux GOARCH=amd64 CGO_ENABLED=0 go test -buildvcs=false -c -o .work/qa-go.test .`. Ejecutar el contrato en Linux antes y después de la corrección. Comprobar también el binario distribuido con el plazo de producción.

## Constraints

PARAR y reportar si hay que cambiar los oráculos anteriores o el formato de las respuestas.
