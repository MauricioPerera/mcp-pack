---
type: Task Contract
title: Validación de las sesiones de publicación antes de avanzar por el catálogo
task: mcp-pack-publication-frames
intent: Validar cada página publicada, el contenido de las respuestas y los mensajes del servidor antes de continuar la sesión.
target: automation/verify_native.py
signature: session(proc, protocol, profile, restart, expected, probe)
test_command: python3 -B -m unittest -v test_publication_frames
budget:
  lines_max: 275
tests: test_publication_frames.py
tests_sha256: 999cfaf89c8c1baea34d9dc9ef2c2c173c704b7905878e9ef70ac2823ac8e66f
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/verify_native.py, automation/mcp_results.py, README.md]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Validar cada página publicada, el contenido de las respuestas y los mensajes del servidor antes de continuar la sesión.

## Interface

Simular sesiones JSON-RPC por stdio con catálogos paginados, pruebas de persistencia y perfiles de referencia.

## Invariants

En publicación, un esquema inválido interrumpe la paginación antes de cualquier llamada. Los perfiles de referencia validan todos los bloques antes de leer el JSON del primero. Un mensaje con método no puede incluir un resultado ni un error. El modo genérico local conserva la verificación estructural sin dependencias externas.

## Examples

- Rechazar una segunda página con un mínimo de propiedades negativo aunque no se vaya a llamar a la herramienta.
- Admitir texto seguido de un enlace completo y rechazar un enlace sin nombre.
- Responder a un ping válido y rechazar un mensaje que se presente a la vez como ping y respuesta.

## Do / Don't

Mantener los contratos de [publicación](mcp-pack-publication.md), [identificadores](mcp-pack-response-ids.md) y [controles negativos](mcp-pack-negative-results.md). Usar únicamente mensajes sintéticos.

## Tests

Ejecutar `python3 -B -m unittest -v test_publication_frames` en la base y en la entrega.

## Constraints

PARAR y reportar si hacen falta datos reales, dependencias nuevas o cambios en pruebas anteriores.
