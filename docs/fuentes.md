# Fuentes de datos — "El precio de no construir a tiempo" (2020–2026)

Todas las fuentes son públicas. Verificadas el 8 de diciembre de 2026.

## Datos que se descargan (COES)

| Dato | Ruta en el portal | Cobertura verificada | Formato |
|---|---|---|---|
| Costos marginales de corto plazo por barra (total, energía y congestión) | https://www.coes.org.pe/Portal/mercadomayorista/costosmarginales/revisados → `<año>/<mes>/02_Reportes Costos Marginales CP/Final/RptCostoMarginal_<Mes>.xlsx` | 83 reportes finales, ene-2020 a nov-2026. Dic-2026 solo preliminar diario. | Excel mensual con hojas `Cmg_Barra`, `Cmg_Ener`, `Cmg_Cong`; una columna por barra (≈208–244), un valor cada 30 min, en S/./MWh |
| Demanda por áreas (SEIN, Norte, Centro, Sur) | https://www.coes.org.pe/Portal/PostOperacion/Reportes/Ieod → `<año>/<mes>/<día>/` | Un informe por día desde 2011 hasta el 06-dic-2026 | 2020: `Anexo1_Resumen_DDMM.xlsx`; 2026: `AnexoA_DDMM.xlsx`. Hoja `DEMANDA_AREAS` cada 30 min |
| Registro de congestiones del sistema de transmisión | Mismo IEOD, hoja `CONGESTION_SIST_TRANS` (solo en el formato nuevo) | Depende del año en que aparece la hoja | Tabla: ubicación, empresa, instalación, inicio, final, unidades limitadas |
| Eventos relevantes (fallas) | https://www.coes.org.pe/Portal/Eventos/Relevantes | 2020 a hoy (≈1 500 eventos en 2020; ≈2 700 en 2026) | Tabla HTML paginada (misma extracción del repo `powerbi-project`) |
| Fecha real de integración de obras de transmisión | https://www.coes.org.pe/Portal/Planificacion/NuevosProyectos/IntegracionInstalacion → `INTEGRACIÓN DE INSTALACIONES DE TRANSMISIÓN 2015 - 2026_WEB.xlsx` | 196 obras 2015–2026 (76 desde 2020) | Excel: empresa, proyecto, fecha de integración |
| Operación comercial de centrales de generación | https://www.coes.org.pe/Portal/Planificacion/NuevosProyectos/OperacionComercialUnidades | Por confirmar | Por confirmar |

## Fechas planificadas de obras (contratos y prensa)

| Obra | Contrato | Plazo | Fecha planificada aprox. | Fecha real | Fuente |
|---|---|---|---|---|---|
| Enlace 500 kV Mantaro – Nueva Yanango – Carapongo (COYA) | 29-ene-2018 | 46 meses | ≈ nov-2021 | Integración COES 24-jun-2023; POC 26-jul-2023 | proactivo.com.pe/?p=90457 ; gestion.pe (Coya en operación comercial) |
| LT 500 kV SE Piura Nueva – Frontera (Perú–Ecuador) | 26-oct-2023 | 46 meses | 26-ago-2027 (POC contractual) | En curso | RM N° 018-2026-MINEM/DM |
| Enlaces 500 kV Huánuco–Tocache–Celendín–Trujillo y Celendín–Piura | ver prensa | 66 meses | — | En curso | gestion.pe ; infomercado.pe (aprobado en Plan de Transmisión 2020 para 2026) |

## Contexto de prensa (para interpretar 2026)

- Gestión / mineriaenergia.com (2026): mayores cuellos de botella en Huanza–Carabayllo e Ica–Marcona; horas de congestión en aumento según informes mensuales del COES.
- Gestión (2026): congestión en Carabayllo–Chimbote 500 kV; costo marginal promedio cercano a US$ 100/MWh en julio 2026.
- Gestión (2026): el presidente del COES atribuye la congestión a retrasos en proyectos de transmisión.
- Energía Estratégica / Gestión (2026): rotura del ducto de TGP en 2026 y estrés del sistema en marzo.

## Normativa

- Reglamento del Mercado Mayorista (DS 026-2016-EM): define costos marginales de energía, de congestión y rentas por congestión.
- PR-07 COES (Res. 244-2021-OS/CD): metodología de cálculo de los CMgCP por barra e intervalo de mercado.
