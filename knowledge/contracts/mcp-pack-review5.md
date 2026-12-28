---
type: Task Contract
task: mcp-pack-review5
intent: Stop the server before closing inherited pipes and validate exact tools/list fields before aggregation
target: client.go
signature: session(server, serverArgs, args, output, timeout, grace)
test_command: python3 -B -m unittest -v test_review5
budget:
  lines_max: 450
tests: test_review5.py
tests_sha256: c85de8761dc285519ffb869a7c710dedf02aa1186e633a4f70e2f1e9e82dbddb
deps_allowed: [stdlib, Go]
touch_only: [client.go, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/SHA256SUMS, README.md]
forbids: [publish, change previous oracles, weaken shutdown deadlines, rewrite existing packages]
---

## Intent

Corregir los dos hallazgos de la quinta revisión independiente.

## Interface

La CLI de sesión única conserva el estado del servidor. El catálogo distribuido y la verificación nativa interpretan igual los campos de cada página.

## Invariants

El cliente no provoca SIGPIPE al imponer el cierre. Se mantienen los plazos y la señal de salida original cuando el servidor termina por su cuenta. Cada página contiene una lista bajo la clave exacta tools. Si nextCursor está presente debe ser una cadena.

## Examples

- Un servidor que sigue enviando notificaciones después de EOF termina por el límite de cierre.
- Tools no sustituye a tools. Un cursor nulo se rechaza. Una lista vacía con cursor válido permite continuar.

## Do / Don't

Usar servidores sintéticos y conservar las huellas de los clientes históricos.

## Tests

Probar antes y después en Linux con los binarios distribuidos. Repetir los cinco contratos anteriores y las pruebas de integración sin red.

## Constraints

PARAR y reportar si hiciera falta alterar los oráculos previos o la identidad de paquetes guardados.
