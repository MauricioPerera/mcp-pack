---
type: Task Contract
title: Comprobación completa de lecturas equivalentes
task: mcp-pack-shared-record-reads
intent: Exigir que cada lectura de una misma vista conserve todas las filas acreditadas hasta ese momento.
target: automation/records.py
signature: Records.write(invoke, resources=None)
test_command: python -B -X utf8 -m unittest -v test_shared_record_reads
budget:
  lines_max: 220
tests: test_shared_record_reads.py
tests_sha256: a93af66eaecb318a543e48da40cff766ea981e32c29d299710040dacbb5fcce6
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/records.py, automation/persistence.py, automation/record_rows.py, automation/record_identity.py]
forbids: [network, publish, rewrite previous oracles, relax validation]
---

## Intent

Exigir que cada lectura de una misma vista conserve todas las filas acreditadas hasta ese momento.

## Interface

Comprobar `Records.write(invoke, resources=None)` en cuatro sesiones de persistencia con un catálogo sintético local.

## Invariants

La misma herramienta con iguales argumentos, o el mismo recurso, conserva la identidad y contenido iniciales de todas las filas. Los filtros y recursos diferentes conservan sus vistas independientes.

## Examples

- Detener la tercera escritura si desaparece una fila en la lectura previa.
- Rechazar un cambio temporal de la segunda fila antes de conectar y permitir que cambie el orden.

## Do / Don't

Conservar [las lecturas sucesivas](mcp-pack-repeated-observations.md) y sus regresiones previas.

## Tests

Ejecutar `python -B -X utf8 -m unittest -v test_shared_record_reads` en la copia de control y la entrega.

## Constraints

PARAR y reportar si se necesitan datos reales, servicios externos, dependencias adicionales o cambios en pruebas selladas.
