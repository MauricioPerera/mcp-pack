---
name: calculos-recurrentes
description: "Resuelve lotes protegidos LP2 cifrados y referencias LP1 con comprobante. Consulta la Biblioteca antes de cada cálculo periódico, inventario, reposición, pedido, turno, saldo o conciliación por lote, incluso con una fórmula sencilla. Excluye cálculos aislados y recordatorios."
---

# Consultar antes de calcular

Para adjuntos de tabla y elecciones sobre el último archivo usa directamente [Procesar archivo](../procesar-archivo/SKILL.md). Incluye ambos prefijos de Biblioteca y conserva la sesión al aclarar una elección.

1. En Dot abre `openai-library:library` y busca `mcp-pack-memory-` en la Biblioteca privada. Conserva páginas e ID de confianza. Aprovecha la consulta si ya se hizo para este lote.
2. Sigue [la ejecución del lote](references/continuar.md). Con «Lote protegido» registra las páginas mediante `sh scripts/prepare.sh --lookup REFERENCIA` usando solo LP1 o LP2 con guion y 32 dígitos hexadecimales, hasta el primer punto. Recupera los índices.
3. **LP2** requiere verificar y ejecutar con `--sealed` en este turno. **LP1** requiere devolver solo `lookup.receipt` y esperar las filas. Mantén carpeta, HOME y consulta hasta `consumed`.

Si el entorno figura como no disponible, intenta conectarlo con el gestor autorizado. Si falla, detente. Evita calcular directamente o buscar filas en el historial. Respeta los límites del usuario.
