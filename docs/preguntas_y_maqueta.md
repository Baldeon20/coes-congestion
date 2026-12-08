# El precio de no construir a tiempo — preguntas del negocio y maqueta

**Mensaje central (borrador):** la energía barata y renovable queda atrapada porque las líneas de transmisión no se construyen a tiempo, y eso encarece la electricidad para todos.

**Acción propuesta (borrador):** priorizar y acelerar las obras de transmisión en los corredores más congestionados (Huanza–Carabayllo, Ica–Marcona, Carabayllo–Chimbote).

## Preguntas del negocio

| # | Pregunta | Visual previsto | Datos |
|---|---|---|---|
| 1 | ¿Cuánto ha crecido la congestión en la red entre 2020 y 2026? | Línea mensual: % de intervalos con congestión y horas equivalentes | CMg (hoja Cmg_Cong), resumen por intervalo |
| 2 | ¿En qué zonas y barras se concentra la congestión? | Mapa o barras horizontales por barra / zona | CMg mensual por barra |
| 3 | ¿Cuánto encarece la congestión la energía? | KPI y columnas: componente de congestión promedio y sobrecosto estimado (S/) | CMg + demanda por zona |
| 4 | ¿Cómo se relaciona la congestión con las fallas en líneas troncales? | Comparación de congestión en intervalos con y sin línea fuera de servicio | Eventos + CMg por intervalo |
| 5 | ¿Qué pasó cuando entraron las obras de transmisión? | Línea de tiempo con anotaciones de obras (planificado vs real) y congestión antes/después | Integración de instalaciones + contratos + CMg |
| 6 | ¿En qué meses y horas aparece la congestión? | Mapa de calor mes × hora | CMg por intervalo |

## Dashboard exploratorio (plantilla del curso)

- Columna izquierda: KPIs (CMg promedio, % intervalos con congestión, componente de congestión promedio, horas de congestión) con variación vs año anterior.
- Centro y derecha: preguntas 1, 2, 3 y 6.
- Página de detalle: tabla por barra y mes al hacer clic.
- Filtros: año, zona, barra.

## Dashboard de storytelling

- Título con la acción, palabras clave en negrita.
- Un solo gráfico: evolución mensual de la congestión 2020–2026, en gris salvo los tramos críticos, con anotaciones de la entrada de COYA (jul-2023) y del retraso de la línea Huánuco–Tocache–Celendín–Piura (prevista para 2026).
- Texto lateral con 2 o 3 cifras clave.
