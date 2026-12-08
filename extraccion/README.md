# Extracción (portal del COES)

El portal del COES (https://www.coes.org.pe/Portal/) publica los archivos en un explorador web que se consulta con
pedidos internos (`browser/vistadatos` para listar y `browser/download` para bajar). Los extractores de esta carpeta
corren en la **consola del navegador** (F12 > Consola) estando en una página del portal, porque así usan la misma
sesión que la web y no hace falta instalar nada.

| Paso | Página donde pegarlo | Qué baja | Tiempo aprox. |
|---|---|---|---|
| `comun.js` | cualquiera del portal | utilidades (pegar primero, en cada página) | — |
| `01_costos_marginales.js` | Mercado Mayorista > Costos Marginales Revisados | 83 reportes mensuales → 3 CSV resumidos | 5 min |
| `02_demanda_ieod.js` | Post Operación > IEOD | ~2 500 informes diarios → demanda cada 30 min y congestiones | 1 h |
| `03_eventos.js` | Post Operación > Eventos Relevantes | eventos 2020 a hoy + familia de equipo | 10 min |
| (manual) | Planificación > Nuevos Proyectos | 2 Excel: integración de transmisión y operación comercial | 1 min |

Reglas de uso respetuoso: al menos 1,1 s entre pedidos, reintentos con espera creciente y un solo proceso a la vez.
Los archivos descargados van a `data/raw/<fuente>/`.

Nota: en la recopilación original los extractores corrieron en el navegador integrado de la app de Claude y los
resultados se transfirieron comprimidos al entorno de procesamiento (`scripts/ingest_chunk.py` y
`scripts/assemble.py`). La lógica de extracción es la misma que la de estos archivos.
