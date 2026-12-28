---
type: Task Contract
task: mcp-pack-review4
intent: Bound probe diagnostics, report real termination signals, verify archive bytes and validate catalog names and pages
target: pack.py
signature: probe(bundle, *args)
test_command: python3 -B -m unittest -v test_review4
budget:
  lines_max: 450
tests: test_review4.py
tests_sha256: 784461bab745d793d5deae144dd01fc2459c6dda46946854427bba19d6126ee5
deps_allowed: [stdlib, Go]
touch_only: [pack.py, client.go, authoring/memory.py, automation/tool_schemas.py, automation/verify_native.py, portable/mcp-pack-amd64, portable/mcp-pack-arm64, portable/SHA256SUMS, README.md, MEMORY.md]
forbids: [publish, change prior oracles, rewrite existing backups, change distribution format]
---

## Intent

Resolver los cinco hallazgos de la cuarta revisión independiente.

## Interface

La sonda conserva su resultado aunque fallen los diagnósticos. El cliente distingue las señales espontáneas del cierre forzado. La memoria conserva los archivos identificados. Los catálogos admiten una herramienta por línea y una lista por página.

## Invariants

La escritura de errores está acotada. Un descendiente no cambia el diagnóstico del proceso principal. El objeto guardado reproduce los bytes identificados. Ninguna página malformada queda oculta al agregar otras páginas.

## Examples

- Una señal TERM seguida de una tubería abierta se informa como señal.
- Una página con tools vacío de tipo lista puede preceder a otra válida. Un mapa vacío no es una lista.
- Una implementación alterada después de restaurar se rechaza antes de escribir en otro almacén.

## Do / Don't

Usar datos sintéticos. Mantener las huellas históricas y la identidad de memorias válidas.

## Tests

Probar en Linux antes y después de reconstruir. Repetir los cuatro contratos anteriores y la suite del proyecto.

## Constraints

PARAR y reportar si se requiere cambiar los oráculos previos o el formato de memoria.
