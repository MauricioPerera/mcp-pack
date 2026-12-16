# Despliegue del publicador

Cloudflare Pages ejecuta `worker.mjs` en modo avanzado como `_worker.js`.
No despliegues solo el directorio estático. Para preparar el árbol de salida
desde la raíz del repositorio con Node.js 24, ejecuta el siguiente comando.

```sh
node marketplace/pages.mjs
node --test marketplace/*.test.mjs
```

El primer comando imprime el directorio nuevo con los archivos de `site/`
y los módulos del Worker en `_worker.js/`. Despliega esa carpeta entera.
El endpoint público `POST /mcp` sirve el selector de archivos del plugin.
Solo acepta una referencia temporal de consulta al invocar la herramienta.
El navegador valida el lote y entrega todos los adjuntos al hilo de ChatGPT
en un único `ui/message`, conservando el orden y la misma referencia.
El selector no requiere D1, cookies, claves ni acceso a la Biblioteca.

En producción, enlaza una base D1 como `MARKET`, aplica `schema.sql` y configura
`MARKET_KEY` como secreto de Pages con 32 bytes aleatorios en Base64. No cambies
esta clave sin migrar primero los datos cifrados. Despliega el directorio preparado
con Pages. Usa una base distinta para pruebas. El Worker restringe la API al
origen de producción y al ID de administrador configurado en el archivo.

Solo para el primer registro, el propietario confirma la creación pública en
`/api/register`. El callback comprueba el propietario y guarda el secreto OAuth
cifrado. El publicador no usa la clave privada de la app ni guarda tokens de
renovación. La sesión se invalida al cerrarla o después de 30 minutos. Al iniciar
sesión se purgan las filas caducadas. Las solicitudes de publicación se conservan
para permitir reintentos y moderación.

Comprueba `/api/me` y `/api/approved` después de cada despliegue.
Ejecuta `node --test marketplace/worker.test.mjs` para probar con SQLite en
memoria y respuestas simuladas de GitHub. Las pruebas no crean repositorios.

