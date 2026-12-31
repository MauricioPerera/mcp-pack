# Procedencia de fuentes de la distribución portable

Este inventario complementa [los avisos de terceros](THIRD_PARTY_NOTICES.md). Identifica fuentes de versiones fijadas y permite verificar los archivos por SHA-256. No reemplaza los términos de licencia ni declara una revisión legal completa. El código propio de MCP Pack está en este repositorio; los componentes incluidos conservan sus términos originales.

## Fuentes verificables

| Componente | Archivo fuente | SHA-256 verificado |
|---|---|---|
| CPython 3.12.13 | [Python-3.12.13.tar.xz](https://www.python.org/ftp/python/3.12.13/Python-3.12.13.tar.xz) | `c08bc65a81971c1dd5783182826503369466c7e67374d1646519adf05207b684` |
| Go 1.26.4 | [go1.26.4.src.tar.gz](https://go.dev/dl/go1.26.4.src.tar.gz) | `4f668a32fbfc1132e6a881fb968c2f1dada631492a339211735fbb255a42602d` |
| Berkeley DB 6.0.19, solo runtimes históricos | [db-6.0.19.tar.gz](https://ftp.osuosl.org/pub/blfs/conglomeration/db/db-6.0.19.tar.gz) | `2917c28f60903908c2ca4587ded1363b812c4e830a5326aaa77c9879d13ae18e` |

Los tres archivos se obtuvieron y verificaron contra las sumas de sus respectivos proveedores el 31 de diciembre de 2026. Las fuentes de CPython y Berkeley DB están fijadas en el [inventario de dependencias de Python Build Standalone 20260602](https://github.com/astral-sh/python-build-standalone/blob/20260602/pythonbuild/downloads.py), que también enumera las otras fuentes, sus versiones y sumas. Las recetas y posibles parches del constructor están en [el código de esa versión](https://github.com/astral-sh/python-build-standalone/tree/20260602) y los binarios upstream en [su publicación](https://github.com/astral-sh/python-build-standalone/releases/tag/20260602). La suma de Go está en [el índice oficial de distribuciones Go](https://go.dev/dl/). La disponibilidad de un enlace en la fecha comprobada no garantiza disponibilidad futura.

## Composición y modificaciones

- `portable/licenses/python-build-standalone-20260602/sources.json` vincula los avisos a los metadatos upstream y sus dos arquitecturas. `portable/sources-v2.json` fija la identidad de los runtimes, el parche y los archivos de origen. El constructor v2 elimina `_dbm` y aplica únicamente la modificación documentada del dispatcher genérico de `dbm`; véase [el aviso de modificación](portable/licenses/python-profile-v2-NOTICE.md).
- El paquete exclusivo `no-berkeley-db-v2` con bootstrap `v2-r19` incluye los dos runtimes v2; no distribuye los runtimes históricos que contienen Berkeley DB. Los archivos históricos que conservan esa biblioteca no cambian por este documento. Para su redistribución, revisar además las condiciones específicas de [Sleepycat](https://spdx.org/licenses/Sleepycat.html), incluyendo el acceso al código correspondiente, las recetas y posibles modificaciones. La disponibilidad del tarball fuente y esta lista son hechos verificados, no una determinación de suficiencia ni un reemplazo de esa revisión.
- Los 18 ejecutables Go del árbol de integración `72e352e4` informan `go1.26.4`, Linux, `CGO_ENABLED=0` y módulo `mcp-pack` mediante metadatos de compilación (`go version -m`, sin ejecutar los binarios). El archivo [Go-LICENSE](portable/licenses/Go-LICENSE) coincide byte por byte con `go/LICENSE` del archivo fuente verificado. El [aviso de patentes](https://github.com/golang/go/blob/go1.26.4/PATENTS) y otros avisos de Go permanecen accesibles en ese archivo fuente. Esto no pretende ser una auditoría exhaustiva de cada dependencia transitiva o de toda revisión histórica de los clientes.
- Los dos runtimes v2 conservan `python/lib/python3.12/LICENSE.txt` idéntico al `LICENSE` del código fuente CPython 3.12.13. También conservan el wheel `pip-25.0.1` de `ensurepip`, idéntico al del original, con sus avisos internos `LICENSE.txt` y `AUTHORS.txt`. Se retienen los textos recopilados por Python Build Standalone como avisos separados, sin reemplazar las licencias originales.

## Límites

Este documento describe procedencia técnica. No certifica que un usuario pueda redistribuir todos los componentes sin otras obligaciones; en particular, no declara que el checkout completo o su historial esté libre de Berkeley DB. Una distribución diferente debe comprobar su propio contenido, fuentes correspondientes y avisos.
