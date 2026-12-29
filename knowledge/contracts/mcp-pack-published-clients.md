---
type: Task Contract
task: mcp-pack-published-clients
intent: Preserve private packages created with the clients shipped in 5e80bb2
target: authoring/memory.py
signature: shared_file(name, digest, kit_sums)
test_command: python3 -B -m unittest -v test_review7.PublishedClients
budget:
  lines_max: 310
tests: test_review7.py
tests_sha256: 09a861f1e3309aa9f5978bf376c08e7db76df8a94b71da9cebd09e1f6ce56151
deps_allowed: [stdlib]
touch_only: [authoring/memory.py, portable/mcp-pack-5e80bb2-amd64, portable/mcp-pack-5e80bb2-arm64, portable/SHA256SUMS, MEMORY.md, README.md]
forbids: [publish, rewrite stored packages, relax digest or architecture checks, modify previous oracles]
---

## Intent

Conservar la restauración de paquetes creados con la versión de main que ya contiene la primera corrección.

## Interface

El guardado y la restauración usan las sumas originales y mantienen el formato de los objetos y el índice.

## Invariants

La ruta del cliente pertenece a una lista fija de la arquitectura correcta. Su contenido debe coincidir con la huella del paquete y con la entrada exacta del kit.

## Examples

- Los clientes de 2554d44, 5e80bb2 y la compilación actual siguen disponibles.
- Un ejecutable sustituido o ausente del manifiesto del kit se rechaza.

## Do / Don't

Conservar los ejecutables históricos sin recompilarlos. Mantener la identidad de cada respaldo al reexportar.

## Tests

Comprobar ambas arquitecturas con las huellas de 5e80bb2, el guardado, la restauración y los errores de integridad. Probar objetos reales de las tres generaciones en Linux.

## Constraints

PARAR y reportar si es necesario modificar datos de los usuarios o relajar la verificación de archivos.
