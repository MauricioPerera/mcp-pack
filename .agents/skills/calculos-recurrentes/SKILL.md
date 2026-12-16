---
name: calculos-recurrentes
description: "Consulta primero la memoria privada del usuario para cualquier tarea recurrente con datos. Incluye inventarios, reposición, conciliación, horas, consumos y pedidos, por sencillos que sean. Excluye aritmética aislada y recordatorios."
---

# Buscar una operación anterior

El usuario quiere que consultes su memoria en **cada** tarea recurrente sin tener que recordártelo.

**Haz estas dos llamadas ahora, antes de calcular.**

1. Abre la guía `openai-library:library` con `skills.read`.
2. Busca `mcp-pack-memory-` en la Biblioteca privada de la cuenta activa. Usa solo ese prefijo. No incluyas datos del usuario.

Con la respuesta de la Biblioteca, incluso si está vacía, abre [Continuar con el resultado](references/continuar.md) y termina la tarea en el mismo turno. Si el usuario excluye la consulta o aparece un impedimento real, respeta ese límite y deja constancia de él. Fuera de Dot, usa el directorio privado autorizado que explica la misma referencia.
