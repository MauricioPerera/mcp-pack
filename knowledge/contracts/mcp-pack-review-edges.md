---
type: Task Contract
title: Evidencia independiente de los enlaces dirigidos
task: mcp-pack-review-edges
intent: Acreditar cada vínculo nuevo con sus atributos y detectar propietarios contradictorios dentro de las aristas.
target: automation/records.py
signature: Records.write(invoke, resources=None)
test_command: python3 -B -m unittest -v test_review_edges
budget:
  lines_max: 220
tests: test_review_edges.py
tests_sha256: 7113ff7e0c9401e72bca82209498d9a877ee446ea7d53c0fccab85af2eec9302
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/record_rows.py, automation/record_links.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Exigir dos enlaces dirigidos nuevos entre tres registros distintos y comprobar cada mensaje completo.

## Interface

Ejercitar las cuatro sesiones de Records con un interlocutor JSON-RPC sintético y el lector de persistencia.

## Invariants

Los datos que el escritor recibió para crear un nodo y los enlaces ya visibles antes de cada conexión no acreditan esa operación. La lectura conserva la dirección, los contenedores, los tipos y los números exactos del mensaje. El control vacío no contiene los vínculos. Una fila añadida a una arista no puede apropiarse de un marcador.

## Examples

- Aceptar dos conexiones independientes aunque cada nodo incluya una plantilla de la misma cadena.
- Rechazar una arista anidada si desaparece su peso externo o cambia de 0.1 a 0.1000000000000000001.
- Rechazar otra fila identificada con el marcador dentro de un campo añadido y admitir metadatos ajenos.

## Do / Don't

Conservar los [extremos observados](mcp-pack-observed-edges.md), los [valores transmitidos](mcp-pack-record-link-numbers.md) y el [propietario único](mcp-pack-record-consistency.md). Mantener los límites de 220 líneas para records.py y 160 para record_rows.py.

## Tests

Comparar `python3 -B -m unittest -v test_review_edges` en la base y en el candidato, junto con los oráculos relacionados.

## Constraints

PARAR y reportar si se necesitan datos reales, servicios externos, cambios de dependencias o modificaciones de oráculos sellados.
