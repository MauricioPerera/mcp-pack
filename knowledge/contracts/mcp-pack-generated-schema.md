---
type: Task Contract
task: mcp-pack-generated-schema
intent: Exercise accepted tool schemas without rounding data or confusing tuple positions
target: automation/generated.py
signature: exercise(tools, invoke)
test_command: python3 -B -m unittest -v test_generated_schema
budget:
  lines_max: 210
tests: test_generated_schema.py
tests_sha256: 53c078ceb8152935080405b73cde7e52f72bd65965c5bf5291643702ea666f67
deps_allowed: [stdlib, jsonschema, referencing]
touch_only: [automation/generated.py, automation/generated_numbers.py, automation/verify_native.py, README.md]
forbids: [publish, modify previous oracles, relax schema checks, dereference remote URLs]
---

## Intent

Generar llamadas compatibles con el catálogo exacto y contrastar el resultado con el esquema declarado.

## Interface

Mantener la sesión de publicación por stdio, la sonda genérica y los valores JSON ordinarios para las llamadas.

## Invariants

Una restricción decimal no pierde precisión al validar la entrada o la salida. Las tuplas respetan el orden y el esquema de los elementos restantes. Las referencias locales distinguen las claves de objeto de los índices de lista. Los ejemplos conservan sus límites de tamaño, profundidad y trabajo.

## Examples

- Si el mínimo es 1.0000000000000001, una respuesta de 1 se rechaza.
- Una longitud mínima de 1.0 se trata como un entero. Un múltiplo diminuto no se confunde con cero.
- Una tupla con dos posiciones y un tercer elemento permitido usa el esquema de cada posición y el del elemento adicional.
- Una referencia a `#/$defs/choice/oneOf/1` selecciona la segunda alternativa.

## Do / Don't

Validar los mensajes enviados y recibidos usando datos sintéticos. Omitir los ejemplos imposibles sin invocar la herramienta ni relajar el contrato.

## Tests

Ejecutar la prueba con jsonschema 4.23.0 antes y después de los cambios. Repetir las pruebas de generación, paginación y publicación existentes.

## Constraints

PARAR y reportar si la corrección requiere modificar pruebas previas, introducir llamadas externas o cambiar la interfaz pública.
