---
type: Task Contract
task: mcp-pack-review6
intent: Reject invalid tools before requesting another native catalog page
target: automation/verify_native.py
signature: session(proc, protocol, profile, restart, expected, probe)
test_command: python3 -B -m unittest -v test_review6
budget:
  lines_max: 275
tests: test_review6.py
tests_sha256: ede29f613334f5762d8b05c778abdbffc0f1b2811410c76a984764372ff54310
deps_allowed: [stdlib]
touch_only: [automation/verify_native.py, README.md]
forbids: [publish, change previous oracles, skip invalid tools, weaken exact numeric comparison]
---

## Intent

Detectar herramientas inválidas antes de agregar la página o pedir otra respuesta al servidor.

## Interface

El verificador nativo rechaza páginas mal formadas con ValueError y devuelve las firmas de los catálogos válidos.

## Invariants

Los nombres son únicos dentro de cada página y entre páginas. Las firmas conservan la precisión numérica. Las llamadas generadas emplean tipos JSON ordinarios.

## Examples

- Un elemento nulo junto a un cursor exige rechazar la primera página tras una sola petición.
- Una página vacía con cursor permite continuar. Un catálogo totalmente vacío se rechaza.

## Do / Don't

Comprobar las solicitudes enviadas y reutilizar el validador de esquemas. Mantener el límite de páginas y la detección de cursores repetidos.

## Tests

Ejecutar el contrato antes y después del cambio. Repetir los contratos anteriores y las pruebas del cliente distribuido.

## Constraints

PARAR y reportar si hiciera falta cambiar la interfaz pública o los oráculos anteriores.
