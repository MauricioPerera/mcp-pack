---
name: calculos-recurrentes
description: "Para cualquier cálculo periódico o por lote, busca primero en la Biblioteca privada con files/search. Incluye inventarios, reposición, pedidos, turnos, saldos y conciliación, incluso con pocas filas y una fórmula sencilla. Excluye cálculos aislados y recordatorios."
---

# Consultar antes de calcular

El ejecutable necesita una consulta nueva de Biblioteca por lote.

1. Abre `openai-library:library` y ejecuta **ahora** la búsqueda de archivos en la Biblioteca privada con la consulta literal `mcp-pack-memory-`. Usa solo el prefijo. Aprovecha la búsqueda si ya se hizo para este lote.
2. Obtén todas las páginas. Conserva `structuredContent` y los ID de los índices de confianza. Si el resultado está vacío, consérvalo igualmente.
3. Sigue [la ejecución del lote](references/continuar.md) en este turno, desde el registro de la consulta hasta `lookup.status` igual a `consumed`.

Espera a la ejecución para calcular o anunciar cifras. Si se impide el acceso o el usuario excluye la consulta, respeta el límite y explícalo. Fuera de Dot, usa el directorio privado autorizado descrito en la referencia.
