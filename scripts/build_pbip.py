"""Genera el proyecto Power BI (PBIP: modelo TMDL + reporte PBIR) de "El precio de no construir a tiempo".

Páginas:
  1. Exploración        (¿dónde y cuándo se congestiona la red?) — KPIs a la izquierda, 4 gráficos, filtros.
  2. Detalle por barra  (tabla mes a mes de una barra elegida).
  3. Storytelling       (un mensaje, una acción, un gráfico con anotaciones).

Uso:  python scripts/build_pbip.py [--ruta C:\\carpeta\\data\\processed\\]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import uuid
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import pbir_lib as L  # noqa: E402
from pbir_lib import F, lit, color, props  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = ROOT / "powerbi"
NOMBRE = "CongestionCOES"
SM = OUT / f"{NOMBRE}.SemanticModel"
RP = OUT / f"{NOMBRE}.Report"
BASE_THEME_SRC = ROOT / "scripts" / "Fluent2-CY26SU10.json"
RUTA_DEFECTO = "C:\\ruta\\a\\coes-congestion\\data\\processed\\"

GRIS, FOCO, ROJO = "#C8CDD2", "#2F3E4E", "#C0392B"
CORREDOR_COLOR = {"Lima y centro": "#2F3E4E", "Costa Ica–Marcona": "#C0392B", "Sur": "#7A8B9B",
                  "Norte": "#A9B4BF", "Oriente": "#D5DBE0", "Otras barras": "#E6E6E6"}


def tag(*p: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "coes-congestion/" + "/".join(p)))


# ============================================================== MODELO (TMDL)
# (columna csv, tipo TMDL, formato, oculta, descripción)
TABLAS = {
    "cmg_mes_sistema": ("pbi_cmg_mes_sistema.csv", "Resumen mensual del sistema: congestión y precios (COES, costos marginales revisados).", [
        ("anio_mes", "string", None, True, "Año y mes (AAAA-MM)."),
        ("fecha_mes", "dateTime", "mmm yyyy", True, "Primer día del mes; clave hacia dim_fecha."),
        ("intervalos", "int64", "#,0", True, "Intervalos de 30 min del mes."),
        ("intervalos_cong", "int64", "#,0", True, "Intervalos con congestión significativa (alguna barra con |componente de congestión| >= 1 S/./MWh)."),
        ("horas_congestion", "double", "#,0", True, "Horas con congestión significativa."),
        ("pct_tiempo_congestion", "double", "0.0", True, "% del tiempo con congestión."),
        ("cmg_santa_rosa", "double", "#,0.0", True, "Costo marginal promedio en Santa Rosa 220 kV (barra de referencia, Lima), S/./MWh."),
        ("cmg_prom_barras", "double", "#,0.0", True, "Costo marginal promedio de todas las barras, S/./MWh."),
        ("diferencia_max_min", "double", "#,0.0", True, "Promedio de la diferencia, en cada media hora, entre la barra más cara y la más barata del país (S/./MWh)."),
        ("diferencia_mediana", "double", "#,0.0", True, "Mediana de esa diferencia."),
        ("barras_cong_prom", "double", "#,0.0", True, "Barras con congestión por intervalo, promedio."),
        ("anio", "int64", "0", True, "Año."),
        ("periodo", "string", None, False, "Periodo de la historia: 2020–2024 o 2025–2026."),
    ]),
    "cmg_mes_barra": ("pbi_cmg_mes_barra.csv", "Costos marginales por barra y mes (S/./MWh).", [
        ("anio_mes", "string", None, True, "Año y mes."),
        ("fecha_mes", "dateTime", "mmm yyyy", True, "Primer día del mes; clave hacia dim_fecha."),
        ("barra", "string", None, True, "Barra de transferencia; clave hacia dim_barra."),
        ("cmg_prom", "double", "#,0.0", True, "Costo marginal promedio del mes."),
        ("ener_prom", "double", "#,0.0", True, "Componente de energía promedio."),
        ("cong_prom", "double", "#,0.0", True, "Componente de congestión promedio (negativo = energía atrapada; positivo = zona que paga más)."),
        ("cong_abs_prom", "double", "#,0.0", True, "Promedio del valor absoluto de la congestión."),
        ("pct_int_cong", "double", "0.0", True, "% de intervalos con congestión en la barra."),
        ("horas_congestion", "double", "#,0", True, "Horas con congestión en la barra."),
        ("cmg_min", "double", "#,0.0", True, "Mínimo del mes."),
        ("cmg_p95", "double", "#,0.0", True, "Percentil 95 del mes."),
        ("cmg_max", "double", "#,0.0", True, "Máximo del mes."),
        ("n", "int64", "#,0", True, "Intervalos con dato."),
    ]),
    "cmg_hora_barra": ("pbi_cmg_hora_barra.csv", "Perfil por hora del día de las barras clave (promedio de cada mes).", [
        ("anio_mes", "string", None, True, "Año y mes."),
        ("fecha_mes", "dateTime", "mmm yyyy", True, "Primer día del mes; clave hacia dim_fecha."),
        ("hora", "int64", "0", False, "Hora del día (0-23)."),
        ("barra", "string", None, True, "Barra clave; clave hacia dim_barra."),
        ("cmg_prom", "double", "#,0.0", True, "Costo marginal promedio."),
        ("cong_prom", "double", "#,0.0", True, "Congestión promedio."),
        ("cong_abs_prom", "double", "#,0.0", True, "Congestión absoluta promedio."),
        ("pct_int_cong", "double", "0.0", True, "% de intervalos con congestión."),
        ("cmg_max", "double", "#,0.0", True, "Máximo."),
        ("n", "int64", "#,0", True, "Intervalos."),
    ]),
    "eventos": ("pbi_eventos.csv", "Eventos relevantes del SEIN 2020-2026 (COES).", [
        ("id", "int64", "0", True, "Id del evento en el portal."),
        ("inicio", "dateTime", "dd/mm/yyyy hh:nn", False, "Inicio."),
        ("final", "dateTime", "dd/mm/yyyy hh:nn", False, "Fin."),
        ("fecha", "dateTime", "dd/mm/yyyy", True, "Fecha de inicio; clave hacia dim_fecha."),
        ("hora", "int64", "0", False, "Hora de inicio."),
        ("empresa", "string", None, False, "Empresa titular."),
        ("ubicacion", "string", None, False, "Instalación."),
        ("equipo", "string", None, False, "Equipo."),
        ("equipo_id", "string", None, False, "Ubicación | equipo."),
        ("familia", "string", None, True, "Familia de equipo (export COES)."),
        ("tecnologia", "string", None, False, "Línea, subestación o tipo de central."),
        ("tipo_evento", "string", None, False, "Desconexión, recierre, situación excepcional u otro."),
        ("es_falla", "boolean", None, True, "Desconexión o recierre."),
        ("kv", "double", "#,0", True, "Tensión mencionada (kV)."),
        ("red_troncal", "boolean", None, True, "Tensión >= 220 kV."),
        ("duracion_min", "double", "#,0", True, "Duración en minutos."),
        ("descripcion", "string", None, False, "Descripción del COES."),
    ]),
    "obras": ("pbi_obras_hitos.csv", "Obras de transmisión integradas, centrales nuevas y fechas planificadas de obras clave.", [
        ("fecha", "dateTime", "dd/mm/yyyy", False, "Fecha del hito."),
        ("tipo", "string", None, False, "Transmisión integrada, Central nueva (tipo), Obra planificada u Obra con retraso."),
        ("nombre", "string", None, False, "Proyecto o central."),
        ("empresa", "string", None, False, "Empresa."),
        ("tension_kv", "double", "#,0", True, "Tensión máxima del proyecto."),
        ("potencia_mw", "double", "#,0.0", True, "Potencia efectiva (centrales)."),
        ("fecha_mes", "dateTime", "mmm yyyy", True, "Mes del hito; clave hacia dim_fecha."),
    ]),
    "costo_zona": ("pbi_costo_congestion_zona.csv", "Costo estimado de la congestión para la demanda de cada zona (S/), por mes. Aproximación: congestión promedio por mes y hora en una barra representativa × energía de la zona.", [
        ("anio_mes", "string", None, True, "Año y mes."),
        ("zona", "string", None, False, "Norte, Centro o Sur (áreas operativas del COES)."),
        ("barra_ref", "string", None, False, "Barra representativa de la zona."),
        ("energia_mwh", "double", "#,0", True, "Energía demandada por la zona (MWh)."),
        ("costo_cong_soles", "double", "#,0", True, "Costo estimado de la congestión (S/); negativo = la zona pagó menos."),
        ("costo_energia_soles", "double", "#,0", True, "Energía valorizada al costo marginal (S/)."),
        ("fecha_mes", "dateTime", "mmm yyyy", True, "Primer día del mes; clave hacia dim_fecha."),
        ("periodo", "string", None, False, "2026 o 2020–2025 (para resaltar en la historia)."),
    ]),
    "dim_barra": ("pbi_dim_barra.csv", "Barras de transferencia del SEIN.", [
        ("barra", "string", None, False, "Barra (nombre COES y tensión)."),
        ("tension_kv", "double", "#,0", False, "Tensión de la barra (kV)."),
        ("meses_con_dato", "int64", "0", True, "Meses con dato."),
        ("corredor", "string", None, False, "Corredor (solo barras clave)."),
        ("es_clave", "boolean", None, True, "Barra clave para la historia."),
    ]),
}
M_TIPO = {"string": "type text", "int64": "Int64.Type", "double": "type number", "dateTime": "type datetime",
          "boolean": "type logical"}

MEDIDAS = [
    ("Horas con Congestión", "SUM ( 'cmg_mes_sistema'[horas_congestion] )", "#,0", "Horas con congestión significativa en el sistema."),
    ("% Tiempo con Congestión", "DIVIDE ( SUM ( 'cmg_mes_sistema'[intervalos_cong] ), SUM ( 'cmg_mes_sistema'[intervalos] ) )", "0.0%", "Parte del tiempo con congestión significativa."),
    ("Diferencia de Precio Max-Min", "AVERAGE ( 'cmg_mes_sistema'[diferencia_max_min] )", "#,0", "Diferencia promedio entre la barra más cara y la más barata en la misma media hora (S/./MWh)."),
    ("CMg Lima", "AVERAGE ( 'cmg_mes_sistema'[cmg_santa_rosa] )", "#,0", "Costo marginal promedio en Santa Rosa 220 kV (S/./MWh)."),
    ("Intensidad Congestión Barra", "AVERAGE ( 'cmg_mes_barra'[cong_abs_prom] )", "#,0.0", "Congestión promedio en valor absoluto (S/./MWh): cuánto separa la congestión el precio de la barra del resto."),
    ("Horas Congestión Barra", "SUM ( 'cmg_mes_barra'[horas_congestion] )", "#,0", "Horas con congestión en las barras del contexto."),
    ("CMg Barra", "AVERAGE ( 'cmg_mes_barra'[cmg_prom] )", "#,0.0", "Costo marginal promedio de la barra (S/./MWh)."),
    ("Congestión Barra", "AVERAGE ( 'cmg_mes_barra'[cong_prom] )", "#,0.0", "Componente de congestión promedio (S/./MWh)."),
    ("Energía Barra", "AVERAGE ( 'cmg_mes_barra'[ener_prom] )", "#,0.0", "Componente de energía promedio (S/./MWh)."),
    ("% Tiempo Congestión Barra", "DIVIDE ( AVERAGE ( 'cmg_mes_barra'[pct_int_cong] ), 100 )", "0.0%", "Parte del tiempo con congestión en la barra."),
    ("Congestión por Hora", "AVERAGE ( 'cmg_hora_barra'[cong_abs_prom] )", "#,0.0", "Congestión absoluta promedio por hora del día (S/./MWh)."),
    ("Fallas Red Troncal", "CALCULATE ( COUNTROWS ( 'eventos' ), 'eventos'[es_falla] = TRUE (), 'eventos'[red_troncal] = TRUE () )", "#,0", "Desconexiones y recierres en equipos de 220 kV o más."),
    ("Fallas", "CALCULATE ( COUNTROWS ( 'eventos' ), 'eventos'[es_falla] = TRUE () )", "#,0", "Desconexiones y recierres."),
    ("Sobrecosto Congestión (M S/)", "DIVIDE ( SUM ( 'costo_zona'[costo_cong_soles] ), 1000000 )", "#,0.0", "Costo estimado de la congestión para la demanda, en millones de soles."),
    ("Sobrecosto Norte (M S/)", "CALCULATE ( [Sobrecosto Congestión (M S/)], 'costo_zona'[zona] = \"Norte\" )", "#,0.0", "Sobrecosto estimado para la demanda del norte, en millones de soles."),
    ("MW Nuevos", "SUM ( 'obras'[potencia_mw] )", "#,0", "Potencia de centrales nuevas (MW)."),
    ("Obras de Transmisión", "CALCULATE ( COUNTROWS ( 'obras' ), 'obras'[tipo] = \"Transmisión integrada\" )", "#,0", "Obras de transmisión integradas al SEIN."),
]


def tmdl_tabla(nombre: str, archivo: str, desc: str, cols: list) -> str:
    out = [f"/// {desc}", f"table {nombre}", f"\tlineageTag: {tag('t', nombre)}", ""]
    for c, dt, fmt, oculta, d in cols:
        out += [f"\t/// {d}", f"\tcolumn {c}", f"\t\tdataType: {dt}"]
        if oculta:
            out.append("\t\tisHidden")
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out += [f"\t\tlineageTag: {tag('c', nombre, c)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {c}", ""]
    nombres = ", ".join(f'"{c[0]}"' for c in cols)
    no_texto = ", ".join(f'"{c[0]}"' for c in cols if c[1] != "string")
    tipos = ", ".join(f'{{"{c[0]}", {M_TIPO[c[1]]}}}' for c in cols)
    out += [f"\tpartition {nombre} = m", "\t\tmode: import", "\t\tsource =",
            "\t\t\t\tlet",
            f'\t\t\t\t    Origen = Csv.Document(File.Contents(RutaDatos & "{archivo}"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
            "\t\t\t\t    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),",
            f"\t\t\t\t    Columnas = Table.SelectColumns(Encabezados, {{{nombres}}}),",
            f'\t\t\t\t    VaciosANulo = Table.ReplaceValue(Columnas, "", null, Replacer.ReplaceValue, {{{no_texto}}}),',
            f'\t\t\t\t    Tipos = Table.TransformColumnTypes(VaciosANulo, {{{tipos}}}, "en-US")',
            "\t\t\t\tin", "\t\t\t\t    Tipos", ""]
    return "\n".join(out)


def tmdl_fecha() -> str:
    cols = [
        ("Año", "YEAR ( 'dim_fecha'[Fecha] )", "int64", "0", False, None, "Año calendario."),
        ("Mes", "MONTH ( 'dim_fecha'[Fecha] )", "int64", "0", True, None, "Número de mes."),
        ("Mes Corto", "SWITCH ( MONTH ( 'dim_fecha'[Fecha] ), 1, \"Ene\", 2, \"Feb\", 3, \"Mar\", 4, \"Abr\", 5, \"May\", 6, \"Jun\", 7, \"Jul\", 8, \"Ago\", 9, \"Sep\", 10, \"Oct\", 11, \"Nov\", 12, \"Dic\" )", "string", None, False, "Mes", "Mes abreviado."),
        ("Inicio de Mes", "DATE ( YEAR ( 'dim_fecha'[Fecha] ), MONTH ( 'dim_fecha'[Fecha] ), 1 )", "dateTime", "mmm yyyy", False, None, "Primer día del mes."),
        ("Temporada", "IF ( MONTH ( 'dim_fecha'[Fecha] ) IN { 12, 1, 2, 3, 4 }, \"Lluvias\", \"Estiaje\" )", "string", None, False, None, "Lluvias (dic-abr) o estiaje (may-nov)."),
    ]
    out = ["/// Calendario diario 2020-2027.", "table dim_fecha", f"\tlineageTag: {tag('t', 'dim_fecha')}",
           "\tdataCategory: Time", "", "\t/// Día calendario.", "\tcolumn Fecha", "\t\tisUnique", "\t\tisKey",
           "\t\tformatString: dd/mm/yyyy", f"\t\tlineageTag: {tag('c', 'dim_fecha', 'Fecha')}",
           "\t\tsummarizeBy: none", "\t\tisNameInferred", "\t\tsourceColumn: [Fecha]", ""]
    for n, expr, dt, fmt, oculta, orden, d in cols:
        q = f"'{n}'" if " " in n else n
        out += [f"\t/// {d}", f"\tcolumn {q} = {expr}", f"\t\tdataType: {dt}"]
        if oculta:
            out.append("\t\tisHidden")
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out += [f"\t\tlineageTag: {tag('c', 'dim_fecha', n)}", "\t\tsummarizeBy: none"]
        if orden:
            out.append(f"\t\tsortByColumn: {orden}")
        out.append("")
    out += ["\tpartition dim_fecha = calculated", "\t\tmode: import",
            "\t\tsource = SELECTCOLUMNS ( CALENDAR ( DATE ( 2020, 1, 1 ), DATE ( 2027, 12, 31 ) ), \"Fecha\", [Date] )", ""]
    return "\n".join(out)


def tmdl_metricas() -> str:
    out = ["/// Medidas del reporte.", "table Metricas", f"\tlineageTag: {tag('t', 'Metricas')}", ""]
    for n, expr, fmt, d in MEDIDAS:
        out += [f"\t/// {d}", f"\tmeasure '{n}' = {expr}", f"\t\tformatString: {fmt}",
                f"\t\tlineageTag: {tag('m', n)}", ""]
    out += ["\tpartition Metricas = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet",
            "\t\t\t\t    Tabla = #table(type table [Columna = text], {})", "\t\t\t\tin", "\t\t\t\t    Tabla", ""]
    return "\n".join(out)


RELACIONES = [("cmg_mes_sistema", "fecha_mes", "dim_fecha", "Fecha"),
              ("cmg_mes_barra", "fecha_mes", "dim_fecha", "Fecha"),
              ("cmg_hora_barra", "fecha_mes", "dim_fecha", "Fecha"),
              ("eventos", "fecha", "dim_fecha", "Fecha"),
              ("obras", "fecha_mes", "dim_fecha", "Fecha"),
              ("costo_zona", "fecha_mes", "dim_fecha", "Fecha"),
              ("cmg_mes_barra", "barra", "dim_barra", "barra"),
              ("cmg_hora_barra", "barra", "dim_barra", "barra")]


def escribir(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


def modelo(ruta_datos: str) -> None:
    if SM.exists():
        shutil.rmtree(SM)
    d = SM / "definition"
    L.escribir_json(SM / "definition.pbism", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.2", "settings": {"qnaEnabled": False}})
    escribir(d / "database.tmdl", "database\n\tcompatibilityLevel: 1606\n\n")
    refs = "\n".join(f"ref table {t}" for t in [*TABLAS, "dim_fecha", "Metricas"])
    escribir(d / "model.tmdl", "model Model\n\tculture: es-PE\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
             "\tdiscourageImplicitMeasures\n\tsourceQueryCulture: es-PE\n\n" + refs + "\n\n")
    escribir(d / "expressions.tmdl",
             "/// Carpeta que contiene los CSV pbi_*.csv, terminada en \\. Si mueves el proyecto, edita este parámetro "
             "(Transformar datos > Editar parámetros) o ejecuta python scripts/build_pbip.py --ruta <carpeta>.\n"
             f'expression RutaDatos = "{ruta_datos}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
             f"\tlineageTag: {tag('e', 'RutaDatos')}\n\n")
    for n, (archivo, desc, cols) in TABLAS.items():
        escribir(d / "tables" / f"{n}.tmdl", tmdl_tabla(n, archivo, desc, cols))
    escribir(d / "tables" / "dim_fecha.tmdl", tmdl_fecha())
    escribir(d / "tables" / "Metricas.tmdl", tmdl_metricas())
    rel = []
    for a, ca, b, cb in RELACIONES:
        rel += [f"relationship {a}_{ca}_{b}", f"\tfromColumn: {a}.{ca}", f"\ttoColumn: {b}.{cb}", ""]
    escribir(d / "relationships.tmdl", "\n".join(rel) + "\n")


# ============================================================== REPORTE (PBIR)
ANIO = F("dim_fecha", "Año")
INICIO_MES = F("dim_fecha", "Inicio de Mes", nombre="Mes")
CORREDOR = F("dim_barra", "corredor", nombre="Corredor")
BARRA = F("dim_barra", "barra", nombre="Barra")
HORA = F("cmg_hora_barra", "hora", nombre="Hora del día")
TIPO_OBRA = F("obras", "tipo", nombre="Tipo")
PERIODO = F("cmg_mes_sistema", "periodo", nombre="Periodo")
FECHA_MES_SIS = F("cmg_mes_sistema", "fecha_mes", nombre="Mes")
ES_CLAVE = F("dim_barra", "es_clave")
ZONA = F("costo_zona", "zona", nombre="Zona")
PERIODO_COSTO = F("costo_zona", "periodo", nombre="Periodo")
FECHA_MES_COSTO = F("costo_zona", "fecha_mes", nombre="Mes")
COLOR_OBRA = {"Transmisión integrada": "#2F3E4E", "Central nueva: Eolica": "#1D9E75", "Central nueva: Solar": "#F2A600",
              "Central nueva: Hidroelectrica": "#378ADD", "Central nueva: Termoelectrica": "#A9B4BF",
              "Obra planificada": "#C8CDD2", "Obra con retraso": "#C0392B"}
HORAS_BARRA_AGG = F("cmg_mes_barra", "cong_abs_prom", "agg", funcion=1)
m = L.m


def slicer_anio() -> dict:
    estados = {"default": ("#FFFFFF", GRIS, 1), "hover": ("#F1F3F5", "#8A99A8", 1), "selected": ("#DDE2E7", FOCO, 2)}
    objetos = {
        "layout": [props(columnCount=lit(7), rowCount=lit(1))],
        "value": [props(show=lit(True), fontSize=lit(11), fontColor=color(L.TXT1), horizontalAlignment=lit("center"))],
        "label": [{"properties": {"show": lit(False)}, "selector": {"id": "default"}}],
        "selection": [props(singleSelect=lit(False), selectAllCheckboxEnabled=lit(False))],
        "shapeCustomRectangle": [props(tileShape=lit("rectangleRounded"), rectangleRoundedCurve=lit(14))],
        "fillCustom": [{"properties": {"show": lit(True), "fillColor": color(f), "transparency": lit(0)},
                        "selector": {"id": e}} for e, (f, _, _) in estados.items()],
        "outline": [{"properties": {"show": lit(True), "lineColor": color(o), "weight": lit(w)},
                     "selector": {"id": e}} for e, (_, o, w) in estados.items()],
    }
    vco = L.contenedor("Año", None, "Selector de año en botones, 2020 a 2026; sin selección se ven todos.",
                       borde=False, padding=4, fondo=None, tam_titulo=10)
    return {"visualType": "advancedSlicerVisual",
            "syncGroup": {"groupName": "sg_anio", "fieldChanges": True, "filterChanges": True},
            "query": {"queryState": {"Values": {"projections": [ANIO.proy()]}}},
            "objects": objetos, "visualContainerObjects": vco,
            "filterConfig": {"filters": [L.filtro_valores(ANIO, list(range(2020, 2027)))]}}


def texto_rico(parrafos: list[list[tuple[str, str]]], alt: str) -> dict:
    """Textbox con varios estilos dentro de un mismo párrafo. Estilos: t (título), tb (título resaltado),
    s (subtítulo), p, pb (párrafo resaltado), n (nota), cifra."""
    est = {"t": ("Segoe UI Semibold", "20pt", L.TXT2), "tb": ("Segoe UI Bold", "20pt", L.TXT1),
           "tr": ("Segoe UI Bold", "20pt", ROJO), "s": ("Segoe UI", "11pt", L.TXT2),
           "p": ("Segoe UI", "12pt", L.TXT2), "pb": ("Segoe UI Semibold", "12pt", L.TXT1),
           "cifra": ("Segoe UI Bold", "26pt", ROJO), "n": ("Segoe UI", "9pt", L.TXT2)}
    ps = []
    for runs in parrafos:
        ps.append({"textRuns": [{"value": txt, "textStyle": {"fontFamily": est[e][0], "fontSize": est[e][1],
                                                             "color": est[e][2]}} for e, txt in runs],
                   "horizontalTextAlignment": "left"})
    return {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": ps}}]},
            "visualContainerObjects": L.contenedor(None, None, alt, borde=False, padding=0, fondo=None)}


def pagina_exploracion(cifras: dict) -> tuple[str, str, list]:
    v = [("titulo", (32, 24, 1000, 88), L.texto([
            ("titulo", "¿Dónde y cuándo se congestiona la red de transmisión?"),
            ("subtitulo", "Costos marginales del COES cada 30 minutos, 2020–2026. Cuando una línea no da abasto, "
                          "la energía barata queda atrapada y otras zonas pagan más.")], "Título de la página")),
         ("anio", (1056, 24, 560, 88), slicer_anio()),
         ("corredor", (1640, 24, 248, 88), L.slicer(CORREDOR, "Corredor", "Dropdown", grupo="sg_corredor"))]
    kpis = [
        (m("Horas con Congestión"), "Horas con congestión", "Medias horas en que alguna barra tuvo congestión ≥ 1 S/./MWh, sumadas", ROJO),
        (m("Diferencia de Precio Max-Min"), "Brecha de precios (S/./MWh)", "Diferencia promedio entre la barra más cara y la más barata, en el mismo instante", FOCO),
        (m("CMg Lima"), "Costo marginal en Lima (S/./MWh)", "Promedio en Santa Rosa 220 kV, barra de referencia", FOCO),
        (m("Fallas Red Troncal"), "Fallas en la red troncal", "Desconexiones y recierres de equipos de 220 kV o más", FOCO),
        (m("Sobrecosto Norte (M S/)"), "Pagado de más por el norte (millones S/)", "Estimado: congestión en Trujillo 220 kV × energía del área norte", ROJO),
    ]
    for i, (med, et, det, ac) in enumerate(kpis):
        v.append((f"kpi{i}", (32, 136 + i * 184, 360, 168), L.tarjeta(med, et, det, ac, f"KPI: {et}.")))
    x0, wl, wr = 416, 880, 600
    v += [
        ("tendencia", (x0, 136, wl, 440), L.grafico(
            "columnChart", INICIO_MES, m("Horas con Congestión"), color_unico=FOCO, con_etiquetas=False,
            eje_valor=True, orden=L.orden_por(INICIO_MES, desc=False),
            tooltips=[m("Diferencia de Precio Max-Min"), m("CMg Lima")],
            titulo="¿Está creciendo la congestión?",
            subtitulo="Horas con congestión significativa por mes. Bajó en 2022–2023 y desde 2024 vuelve a subir.",
            alt="Columnas de horas con congestión por mes de 2020 a 2026.")),
        ("barras", (x0 + wl + 24, 136, wr, 440), L.grafico(
            "barChart", BARRA, m("Intensidad Congestión Barra", "Congestión (S/./MWh)"), serie=CORREDOR,
            colores_serie=CORREDOR_COLOR, orden=L.orden_por(m("Intensidad Congestión Barra")),
            filtros=[L.filtro_topn(BARRA, HORAS_BARRA_AGG, 12), L.filtro_valores(ES_CLAVE, [True])],
            titulo="¿Qué barras clave se congestionan más?",
            subtitulo="Cuánto mueve la congestión el precio de cada barra clave (promedio, S/./MWh, en valor absoluto). Color = corredor.",
            alt="Barras horizontales de horas con congestión por barra.")),
        ("calor", (x0, 600, wl, 448), L.matriz(
            BARRA, HORA, m("Congestión por Hora"),
            titulo="¿A qué hora del día aparece?",
            subtitulo="Congestión promedio (S/./MWh, valor absoluto) por barra clave y hora. Más oscuro = más congestión.",
            alt="Matriz de calor de congestión por barra clave y hora del día.")),
        ("obras", (x0 + wl + 24, 600, wr, 448), L.grafico(
            "columnChart", ANIO, m("MW Nuevos"), serie=TIPO_OBRA, colores_serie=COLOR_OBRA, con_etiquetas=False, eje_valor=True,
            orden=L.orden_por(ANIO, desc=False), eje_categorico=True,
            titulo="¿Cuánta generación nueva entró a la red?",
            subtitulo="MW de centrales que entraron en operación comercial, por año y tipo. Más eólica y solar "
                      "que evacuar exige más transmisión.",
            alt="Columnas apiladas de MW nuevos por año y tipo de central.")),
    ]
    return "exploracion", "1. Exploración", v


def pagina_detalle() -> tuple[str, str, list]:
    cols = [F("dim_fecha", "Inicio de Mes", nombre="Mes"), m("CMg Barra", "Costo marginal"),
            m("Energía Barra", "Componente energía"), m("Congestión Barra", "Componente congestión"),
            m("% Tiempo Congestión Barra", "% del tiempo congestionado"), m("Horas Congestión Barra", "Horas")]
    v = [("titulo", (32, 24, 1300, 88), L.texto([
            ("titulo", "Detalle por barra"),
            ("subtitulo", "Elige una barra para ver su precio mes a mes y cuánto de ese precio se debe a la congestión. "
                          "Componente negativo = energía atrapada (precio más bajo); positivo = la zona paga más.")],
            "Título de la página de detalle")),
         ("anio", (1352, 24, 536, 88), slicer_anio()),
         ("barra", (32, 136, 360, 912), L.slicer(BARRA, "Barra", "Basic", busqueda=True)),
         ("linea", (416, 136, 1472, 400), L.grafico(
             "lineChart", INICIO_MES, m("Congestión Barra", "Componente congestión"), color_unico=ROJO,
             con_etiquetas=False, eje_valor=True, orden=L.orden_por(INICIO_MES, desc=False),
             tooltips=[m("CMg Barra"), m("Horas Congestión Barra")],
             titulo="Componente de congestión por mes (S/./MWh)",
             subtitulo="Con varias barras elegidas se promedian.",
             alt="Línea del componente de congestión por mes de la barra elegida.")),
         ("tabla", (416, 560, 1472, 488), L.tabla(
             cols, color_por=m("Horas Congestión Barra"), orden=L.orden_por(F("dim_fecha", "Inicio de Mes"), desc=True),
             titulo="Mes a mes", subtitulo="S/./MWh salvo horas y porcentaje.",
             alt="Tabla mensual de la barra elegida."))]
    return "detalle", "2. Detalle por barra", v


def pagina_historia(c: dict) -> tuple[str, str, list]:
    titulo = texto_rico([[("tb", "Acelerar la transmisión hacia el norte: "),
                          ("t", "en 2026 la congestión le costó a la demanda del norte "),
                          ("tr", f"S/ {c['norte_2026']:.0f} millones"),
                          ("t", ", " + f"{c['veces_norte']:.1f}".replace(".", ",") + " veces más que en 2025")]],
                        "Título con el mensaje y la acción.")
    lado = texto_rico([
        [("p", "Sobrecosto estimado para la demanda del norte por la congestión:")],
        [("cifra", f"S/ {c['norte_2026']:.0f} M "), ("p", f"en 2026, frente a S/ {c['norte_2025']:.0f} M en 2025.")],
        [("p", " ")],
        [("p", "Solo en mayo y junio de 2026, cuando se saturó el enlace Carabayllo–Chimbote 500 kV:")],
        [("cifra", f"S/ {c['norte_mayjun']:.0f} M")],
        [("p", " ")],
        [("pb", "La red no siguió el ritmo: "), ("p", "por episodios extremos de congestión, la brecha promedio de precios entre zonas fue " +
            f"{c['veces']:.1f}".replace(".", ",") + " veces la de 2021–2024. Las líneas de 500 kV hacia el norte, previstas para 2026 en el Plan de "
            "Transmisión, siguen en obra; el enlace COYA 500 kV llegó unos 20 meses tarde.")],
        [("p", " ")],
        [("n", "Estimado: componente de congestión en Trujillo 220 kV × energía del área norte (COES). "
               "No es una cifra oficial.")],
    ], "Panel lateral con las cifras clave.")
    chart = L.grafico("columnChart", FECHA_MES_COSTO, m("Sobrecosto Congestión (M S/)", "Sobrecosto (millones S/)"),
                      serie=PERIODO_COSTO, colores_serie={"2020–2025": GRIS, "2026": ROJO}, con_etiquetas=False,
                      eje_valor=True, orden=L.orden_por(FECHA_MES_COSTO, desc=False),
                      filtros=[L.filtro_valores(ZONA, ["Norte"])],
                      titulo="Sobrecosto mensual por congestión para la demanda del norte (millones S/)",
                      subtitulo=None, alt="Columnas por mes del sobrecosto estimado de la congestión para el norte, "
                                          "2020-2026; en rojo 2026, con un pico en mayo y junio.")
    chart["objects"]["legend"] = [props(show=lit(False))]
    nota = texto_rico([[("pb", "May–jun 2026: "), ("p", "se satura Carabayllo–Chimbote 500 kV; el MINEM dicta medidas de emergencia")]],
                      "Anotación del pico de mayo y junio de 2026")
    v = [("titulo", (48, 40, 1824, 120), titulo),
         ("lado", (48, 200, 520, 820), lado),
         ("grafico", (616, 200, 1256, 820), chart),
         ("nota1", (1180, 270, 420, 70), nota),
         ("nota2", (0, 0, 10, 10), texto_rico([[("n", " ")]], "Vacío"))]
    return "historia", "3. Storytelling", v


def cifras() -> dict:
    s = pd.read_csv(PROC / "pbi_cmg_mes_sistema.csv")
    a = s.groupby("anio").agg(dif=("diferencia_max_min", "mean"), horas=("horas_congestion", "sum"))
    base = a.loc[2021:2024, "dif"].mean()
    z = pd.read_csv(PROC / "pbi_costo_congestion_zona.csv")
    nz = z[z["zona"] == "Norte"]
    norte_2026 = nz[nz["anio_mes"].str.startswith("2026")]["costo_cong_soles"].sum() / 1e6
    norte_mayjun = nz[nz["anio_mes"].isin(["2026-05", "2026-06"])]["costo_cong_soles"].sum() / 1e6
    norte_2025 = nz[nz["anio_mes"].str.startswith("2025")]["costo_cong_soles"].sum() / 1e6
    return {"norte_2025": norte_2025, "veces_norte": norte_2026 / norte_2025, "norte_2026": norte_2026, "norte_mayjun": norte_mayjun, "dif_2026": a.loc[2026, "dif"], "dif_base": base, "veces": a.loc[2026, "dif"] / base,
            "horas_2026": a.loc[2026, "horas"], "horas_2023": a.loc[2023, "horas"]}


def reporte(c: dict) -> None:
    if RP.exists():
        shutil.rmtree(RP)
    d = RP / "definition"
    L.escribir_json(RP / "definition.pbir", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NOMBRE}.SemanticModel"}}})
    L.escribir_json(d / "version.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"})
    shared = RP / "StaticResources" / "SharedResources" / "BaseThemes"
    shared.mkdir(parents=True, exist_ok=True)
    shutil.copy(BASE_THEME_SRC, shared / BASE_THEME_SRC.name)
    t = L.tema()
    nombre_tema = f"COESCongestion-{L.hid(json.dumps(t, sort_keys=True, ensure_ascii=False), n=8)}.json"
    t["name"] = nombre_tema
    L.escribir_json(RP / "StaticResources" / "RegisteredResources" / nombre_tema, t)
    version = {"visual": "2.11.0", "report": "3.4.0", "page": "2.3.1"}
    L.escribir_json(d / "report.json", {
        "$schema": L.SCH_REPORT,
        "themeCollection": {
            "baseTheme": {"name": L.BASE_TEMA, "reportVersionAtImport": version, "type": "SharedResources"},
            "customTheme": {"name": nombre_tema, "reportVersionAtImport": version, "type": "RegisteredResources"}},
        "settings": {"useEnhancedTooltips": False},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": L.BASE_TEMA, "path": f"BaseThemes/{L.BASE_TEMA}.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": nombre_tema, "path": nombre_tema, "type": "CustomTheme"}]}]})
    orden = []
    for clave, nombre, visuales in (pagina_exploracion(c), pagina_detalle(), pagina_historia(c)):
        pid = L.hid("page", clave)
        orden.append(pid)
        L.escribir_json(d / "pages" / pid / "page.json", {
            "$schema": L.SCH_PAGE, "name": pid, "displayName": nombre, "displayOption": "FitToPage",
            "height": L.H, "width": L.W,
            "objects": {"background": [props(color=color("#FFFFFF"), transparency=lit(0))],
                        "outspace": [props(color=color("#FFFFFF"), transparency=lit(0))]}})
        for i, (vid, pos, vis) in enumerate(visuales, start=1):
            nv = L.hid("visual", clave, vid)
            vj = L.visual(nv, pos, i, vis)
            if vid == "nota2":
                vj["isHidden"] = True
            L.escribir_json(d / "pages" / pid / "visuals" / nv / "visual.json", vj)
    L.escribir_json(d / "pages" / "pages.json", {"$schema": L.SCH_PAGES, "pageOrder": orden,
                                                 "activePageName": orden[0]})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ruta", default=RUTA_DEFECTO, help="carpeta de los CSV pbi_*.csv, terminada en \\")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    L.escribir_json(OUT / f"{NOMBRE}.pbip", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": f"{NOMBRE}.Report"}}],
        "settings": {"enableAutoRecovery": True}})
    modelo(a.ruta)
    c = cifras()
    reporte(c)
    print("cifras:", {k: round(v, 1) for k, v in c.items()})
    print("listo:", OUT / f"{NOMBRE}.pbip")


if __name__ == "__main__":
    main()
