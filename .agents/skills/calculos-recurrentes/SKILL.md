---
name: calculos-recurrentes
description: "Abre cualquier lote protegido LP1-… y devuelve su comprobante RC1-… aunque falten las filas. Consulta la Biblioteca antes de cada cálculo periódico, inventario, reposición, pedido, turno, saldo o conciliación por lote, incluso con una fórmula sencilla. Excluye cálculos aislados y recordatorios."
---

# Consultar antes de calcular

1. En Dot abre `openai-library:library` y busca ahora `mcp-pack-memory-` en la Biblioteca privada. Conserva todas las páginas de `files/search` y los ID de los índices de confianza. Aprovecha la consulta si ya se hizo para este lote.
2. Sigue [la ejecución del lote](references/continuar.md). Con «Lote protegido LP1-…» registra la búsqueda mediante `sh scripts/prepare.sh --lookup LP1-…` usando la referencia completa. Recupera los índices. Devuelve únicamente el `lookup.receipt` real de `learn` y espera los datos.
3. Al recibir las filas reutiliza directorio, HOME y consulta de este hilo. Verifica la operación y úsala hasta `consumed` antes de dar cifras.

Si falta acceso, detente. Nunca anticipes las filas ni las busques en otros hilos. Respeta los límites del usuario.
