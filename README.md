# El precio de no construir a tiempo

**Congestión de la transmisión eléctrica en el Perú, 2020–2026.** Análisis con datos públicos del COES y dashboards
en Power BI (uno exploratorio y uno de *data storytelling*).

> En 2026 la congestión de la red le costó a la demanda del norte unos **S/ 298 millones** (estimado), 8,5 veces más
> que en 2025; S/ 224 millones solo en mayo y junio, cuando se saturó el enlace Carabayllo–Chimbote 500 kV.
> Ver [findings.md](findings.md).

![Sobrecosto del norte](findings/img/02_sobrecosto_norte.png)

## Contexto

El COES (Comité de Operación Económica del Sistema Interconectado Nacional) coordina la red eléctrica del Perú y
calcula cada 30 minutos el **costo marginal** de la energía en cada barra. Ese precio tiene dos partes: energía y
**congestión**. Cuando una línea de transmisión no da abasto, la componente de congestión separa los precios: la
energía barata queda atrapada en una zona y otra paga más. Este proyecto mide cuánto, dónde y cuándo, y lo relaciona
con la generación nueva y las obras de transmisión que llegaron tarde.

## Preguntas del negocio

1. ¿Cuánto ha crecido la congestión entre 2020 y 2026?
2. ¿En qué barras y corredores se concentra?
3. ¿Cuánto encarece la energía para cada zona?
4. ¿Cómo se relaciona con las fallas en líneas troncales? *(pendiente)*
5. ¿Qué pasó cuando entraron (o no) las obras de transmisión?
6. ¿En qué meses y horas aparece?

## Datos (todos públicos, COES)

| Dato | Cobertura | Volumen |
|---|---|---|
| Costos marginales revisados por barra (total, energía, congestión) | ene-2020 a nov-2026 | 83 meses · 121 248 medias horas · 266 barras |
| Demanda por áreas (SEIN, Norte, Centro, Sur), informe diario IEOD | 01-01-2020 a 06-12-2026 | 2 531 días · 120 728 medias horas |
| Registro de congestiones del sistema de transmisión (IEOD) | nov-2024 a dic-2026 | 573 registros |
| Eventos relevantes (fallas) | 2020 a dic-2026 | 14 817 eventos |
| Integración de obras de transmisión y operación comercial de centrales | 2015–2026 / 2001–2026 | 163 obras · 268 unidades |

Rutas exactas y fuentes de las fechas planificadas: [docs/fuentes.md](docs/fuentes.md).

## Estructura

```
extraccion/      extractores del portal COES (JavaScript para la consola del navegador) y su guía
data/raw/        datos tal como se extrajeron (cmg, ieod, eventos, obras)
data/processed/  datos limpios; pbi_*.csv son las tablas que lee Power BI
scripts/         limpieza (clean_*.py), tablas del modelo (build_model_data.py) y generador del Power BI (build_pbip.py)
powerbi/         proyecto Power BI en formato PBIP (modelo TMDL + reporte PBIR, versionable en Git)
findings.md      hallazgos con sus limitaciones · findings/img/ gráficos
docs/            fuentes, preguntas del negocio y maqueta
tests/           chequeos de integridad de los datos limpios
```

## Cómo reproducir

```bash
uv sync                                   # o: pip install pandas openpyxl matplotlib pytest

# 1. Extracción (opcional: data/raw/ ya trae lo extraído). Ver extraccion/README.md
#    Los CSV descargados van a data/raw/<fuente>/; luego: python scripts/agregar_horario.py

# 2. Limpieza y tablas del modelo
python scripts/clean_cmg.py
python scripts/clean_eventos.py
python scripts/clean_obras.py
python scripts/clean_ieod.py
python scripts/build_model_data.py
python -m pytest -q                       # chequeos de integridad

# 3. Power BI
python scripts/build_pbip.py --ruta "C:\ruta\al\repo\data\processed\\"
```

Abre `powerbi/CongestionCOES.pbip` con Power BI Desktop y pulsa **Actualizar**. El parámetro `RutaDatos` debe apuntar
a `data\processed\` de tu copia del repositorio (Transformar datos > Editar parámetros, o el comando de arriba).

## Dashboards

1. **Exploración** — KPIs (horas con congestión, brecha de precios, costo marginal en Lima, fallas en la red troncal,
   sobrecosto del norte), congestión por mes, barras clave más congestionadas, mapa de calor por hora y MW de centrales
   nuevas. Filtros de año y corredor.
2. **Detalle por barra** — precio y componentes mes a mes de la barra elegida.
3. **Storytelling** — un mensaje con acción ("Acelerar la transmisión hacia el norte"), un solo gráfico con 2026 en
   rojo y una anotación del pico de mayo–junio.

## Metodología del sobrecosto

Por zona: componente de congestión promedio por mes y hora en una barra representativa (Trujillo 220, Santa Rosa 220,
Socabaya 220) × energía demandada por la zona en ese mes y hora. Es una **estimación** para dimensionar el problema,
no una cifra oficial del COES. Negativo = la zona pagó menos que sin congestión.

## Limitaciones

- Se usan los costos marginales **revisados finales**; diciembre de 2026 aún no tiene reporte final.
- La causa de los eventos se clasificó con la descripción corta (sin el detalle libre): la mayoría queda como "otra".
- Faltan en el COES los resúmenes diarios del 04-11-2020 y del 25-12-2020; 760 días tienen 47 de 48 medias horas de
  demanda.
- Las fechas planificadas de obras solo están para proyectos clave (contratos y prensa).

## Fuentes

COES (portal de costos marginales, IEOD, eventos relevantes y nuevos proyectos); Reglamento del Mercado Mayorista
(DS 026-2016-EM) y PR-07 del COES (Res. 244-2021-OS/CD) para la definición de costos marginales de energía y de
congestión; contratos de concesión MINEM y prensa especializada para fechas de obras. Detalle en
[docs/fuentes.md](docs/fuentes.md).
