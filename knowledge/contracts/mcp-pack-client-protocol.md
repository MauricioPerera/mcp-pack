---
type: Task Contract
title: Coincidencia de respuestas y errores de herramienta
task: mcp-pack-client-protocol
intent: Interpretar los identificadores y el indicador de error con el mismo criterio que el verificador nativo.
target: client.go
signature: session(server, serverArgs, args, output, timeout, grace)
test_command: .work/qa-go.test -test.run TestClientProtocol -test.v -test.timeout 30s
budget:
  lines_max: 450
tests: client_protocol_test.go
tests_sha256: 4ce59eb4dcad800c1248a902f624f9a2f652fd1c4e9684e80b0bc2806cb8676c
deps_allowed: [stdlib, Go, sh]
touch_only: [client.go, client_protocol.go, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/SHA256SUMS, README.md]
forbids: [publish, rewrite previous oracles, change public interfaces, extend deadlines]
---

## Intent

El cliente identifica el error de herramienta aunque haya metadatos de nombre parecido. El identificador de respuesta conserva su tipo y valor numérico exacto.

## Interface

Comprobar el intercambio JSON-RPC desde la sesión real y la lectura de respuestas mediante `client.rpc`.

## Invariants

El campo booleano `isError` distingue mayúsculas y minúsculas. Cuando vale verdadero se conserva el contenido incluso si el servidor termina con 17. La comparación con el número secuencial evita el redondeo y no convierte cadenas ni booleanos a números.

## Examples

- Devolver un error con el cuerpo completo para `isError` verdadero junto a `IsError` falso en cualquier orden.
- Aceptar 1.0 y 100e-2 para la petición 1 y rechazar 1.0000000000000000001.
- Descartar una respuesta con otra identidad aunque incluya un campo adicional llamado `ID`.

## Do / Don't

Conservar los contratos de [identificadores](mcp-pack-response-ids.md) y [cierre](mcp-pack-deadline.md). No modificar la carga útil del resultado.

## Tests

Compilar con `GOOS=linux GOARCH=amd64 CGO_ENABLED=0 go test -buildvcs=false -c -o .work/qa-go.test .` y ejecutar el comando del contrato en Linux en el control y la entrega.

## Constraints

PARAR y reportar si la corrección exige ampliar los plazos o cambiar los oráculos anteriores.
