---
name: calculos-recurrentes
description: "Usa esta entrada de MCP Pack en cuanto se describa una rutina de cálculo con datos. Incluye controles periódicos de inventario y reposición, pedidos, horas, consumos y conciliación de lotes, aunque sean operaciones sencillas y el usuario solo pida el resultado de hoy. Excluye preguntas sobre fechas, recordatorios y cálculos aislados."
---

# Cálculos recurrentes

1. Identifica la regla que se repetirá. Si se trata de una transformación determinista, clasifícala como `kind: local` y `usage: recurring` incluso con un solo registro. Respeta las restricciones del usuario, en especial las de almacenamiento.
2. Abre `procesar-datos` del mismo plugin. En el repositorio está en `.agents/skills/procesar-datos/SKILL.md`. Empieza ejecutando `sh scripts/prepare.sh --learn` en Linux o continúa en la sesión ya verificada. Si el ordenador de nube figura desconectado, intenta conectarlo con el gestor de entornos dentro de los permisos existentes.
3. Completa el flujo `learn` antes de responder. Busca una coincidencia comprobada. Si falta, crea, verifica y usa la herramienta y confirma el guardado en la Biblioteca privada autorizada. Deja los datos reales fuera de los archivos persistentes. Una fórmula o un cálculo mental pueden servir para contrastar el resultado.
4. Comprueba que recibiste `used` y que el guardado llegó a `verified` o la reutilización a `unchanged`. Si hay un bloqueo concreto o el usuario excluyó el guardado, entrega lo que puedas resolver y explica el límite. Respeta los permisos. No programes ejecuciones ni realices acciones externas por inferir una rutina.
