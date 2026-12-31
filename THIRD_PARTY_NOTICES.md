# Licencias y avisos de terceros

El archivo [LICENSE](LICENSE) del repositorio declara MIT para el código propio de MCP Pack. No clasifica ni reemplaza los términos de los runtimes, servidores o dependencias upstream.

Los paquetes nuevos de skill y plugin incluyen una copia byte por byte de ese `LICENSE`. Los paquetes construidos desde un proyecto MCP incluyen el aviso propio como `licenses/MCP-Pack-LICENSE`. Los avisos del servidor, las dependencias y los componentes Go/Python se mantienen en sus ubicaciones de paquete separadas. El empaquetado local de proyectos Python incluye además, bajo `licenses/python-build-standalone-20260602/`, solo los archivos de avisos de esa distribución enumerados y verificados por `portable/SHA256SUMS`.

Cuando se construye un paquete con el runtime Python fijado por el constructor, el directorio `licenses/python-build-standalone-20260602/` incluye los 20 textos de aviso de terceros proporcionados para esa distribución y arquitectura, además de `sources.json`. El manifiesto describe metadata y procedencia de las distribuciones upstream; no es una clasificación legal ni afirma que una licencia concreta cubra por sí sola la composición final. Los avisos se conservan como archivos separados; no se superponen sobre las licencias propias de servidores o dependencias.

La lista y los archivos incluidos son información de procedencia para el paquete indicado. No se afirma exhaustividad legal. La composición de componentes y las obligaciones aplicables a una distribución concreta requieren revisión humana; este documento no es asesoría ni dictamen jurídico.
