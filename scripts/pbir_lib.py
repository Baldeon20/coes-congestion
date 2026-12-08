"""Genera el reporte PBIR (powerbi/EventosCOES.Report) a partir del spec (docs/report-spec.md).

Dos páginas que cuentan una historia, con los mismos filtros sincronizados (año en botones, tipo, tecnología, causa):
  1. "Visión general" (¿qué está pasando?): 4 KPIs con variación frente al año anterior y 4 gráficos que se
     filtran entre sí. Aquí aparecen las pistas.
  2. "Descubre" (¿dónde y por qué?): diagnóstico interactivo para seguir una pista: equipos críticos, combinación
     causa x tensión, empresas, meses, horas y tipo de evento por tecnología. Los títulos son preguntas y los
     subtítulos guían hacia el hallazgo; todo responde a los filtros.

Es determinista: los ids de páginas y visuales salen de un hash de su nombre lógico, y el sufijo del tema de un
hash de su contenido (si el tema cambia, cambia el nombre de archivo y Desktop no usa una copia en caché).

Uso:  uv run python -m src.build_report
Después: powerbi-report-author validate powerbi/EventosCOES.Report
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import estilo

RAIZ = Path(__file__).resolve().parents[1]
REPORTE = RAIZ / "powerbi" / "EventosCOES.Report"
DEF = REPORTE / "definition"
RR = REPORTE / "StaticResources" / "RegisteredResources"
BASE_TEMA = "Fluent2-CY26SU10"

SCH = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
SCH_VISUAL = f"{SCH}/visualContainer/2.9.0/schema.json"
SCH_PAGE = f"{SCH}/page/2.1.0/schema.json"
SCH_PAGES = f"{SCH}/pagesMetadata/1.1.0/schema.json"
SCH_REPORT = f"{SCH}/report/3.3.0/schema.json"
W, H = 1920, 1080

# ---------------------------------------------------------------- colores (mismos que el notebook)
TXT1, TXT2, BORDE, PANEL = "#191919", "#666666", "#E6E6E6", "#F7F8FA"
PIZARRA = estilo.SERIE_MEDIDA.upper()        # medida sola (N Eventos, MW, ...)
FOCO, CONTEXTO = "#2F3E4E", "#C8CDD2"        # pizarra oscura (fallas) y gris de contexto
NOMBRE_TEC = {"línea": "Línea de transmisión", "C.H.": "Central hidroeléctrica", "S.E.": "Subestación",
              "C.T.": "Central térmica", "C.E.": "Central eólica", "C.S.": "Central solar", "otro": "Otro"}
NOMBRE_TIPO = {"desconexión": "Desconexión", "situación excepcional": "Situación excepcional",
               "recierre": "Recierre", "otro": "Otro"}
COLOR_TEC = {NOMBRE_TEC[k]: v.upper() for k, v in estilo.TECNOLOGIA.items()}
COLOR_TIPO = {NOMBRE_TIPO[k]: v.upper() for k, v in estilo.TIPO_EVENTO.items()}
COLOR_TEMPORADA = {k: v.upper() for k, v in estilo.TEMPORADA.items()}


def hid(*partes: str, n: int = 20) -> str:
    return hashlib.sha1("|".join(partes).encode("utf-8")).hexdigest()[:n]


# ---------------------------------------------------------------- expresiones PBIR
def lit(v) -> dict:
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def literal_valor(v) -> dict:
    """Literal para comparar con el valor de un campo (texto, entero o None = vacío)."""
    if v is None:
        return {"Literal": {"Value": "null"}}
    if isinstance(v, bool):
        return {"Literal": {"Value": "true" if v else "false"}}
    return {"Literal": {"Value": f"{v}L" if isinstance(v, int) else "'" + v.replace("'", "''") + "'"}}


def color(hex_: str) -> dict:
    return {"solid": {"color": lit(hex_)}}


def col(tabla: str, campo: str, fuente: str | None = None) -> dict:
    ref = {"Source": fuente} if fuente else {"Entity": tabla}
    return {"Column": {"Expression": {"SourceRef": ref}, "Property": campo}}


def med(tabla: str, campo: str, fuente: str | None = None) -> dict:
    ref = {"Source": fuente} if fuente else {"Entity": tabla}
    return {"Measure": {"Expression": {"SourceRef": ref}, "Property": campo}}


class F:
    """Campo del modelo. tipo: col (columna), med (medida) o agg (columna agregada con `funcion`).
    `nombre` es el texto que ve el usuario (displayName de la proyección)."""

    def __init__(self, tabla: str, campo: str, tipo: str = "col", nombre: str | None = None, funcion: int = 0):
        self.tabla, self.campo, self.tipo, self.nombre, self.funcion = tabla, campo, tipo, nombre, funcion

    def expr(self, fuente: str | None = None) -> dict:
        if self.tipo == "agg":
            return {"Aggregation": {"Expression": col(self.tabla, self.campo, fuente), "Function": self.funcion}}
        return (col if self.tipo == "col" else med)(self.tabla, self.campo, fuente)

    @property
    def ref(self) -> str:
        return f"{self.tabla}.{self.campo}"

    def como(self, nombre: str) -> "F":
        return F(self.tabla, self.campo, self.tipo, nombre, self.funcion)

    def proy(self) -> dict:
        p = {"field": self.expr(), "queryRef": self.ref, "nativeQueryRef": self.campo}
        if self.nombre and self.nombre != self.campo:
            p["displayName"] = self.nombre
        return p


def m(campo: str, nombre: str | None = None) -> F:
    return F("Metricas", campo, "med", nombre)


# ---------------------------------------------------------------- piezas comunes de formato
def props(**kw) -> dict:
    return {"properties": kw}


def contenedor(titulo: str | None, subtitulo: "str | F | None", alt: str, *, borde: bool = True, padding: int = 12,
               fondo: str | None = "#FFFFFF", tam_titulo: int = 12) -> dict:
    """VCO completos (título, subtítulo, fondo, borde, padding, encabezado oculto, alt text)."""
    vco = {
        "background": ([props(show=lit(True), color=color(fondo), transparency=lit(0))] if fondo
                       else [props(show=lit(False))]),
        "border": [props(show=lit(borde), color=color(BORDE), width=lit(1), radius=lit(4))],
        "padding": [props(top=lit(padding), bottom=lit(padding), left=lit(padding), right=lit(padding))],
        "visualHeader": [props(show=lit(False))],
        "dropShadow": [props(show=lit(False))],
        "general": [props(altText=lit(alt))],
        "title": [props(show=lit(False))],
        "subTitle": [props(show=lit(False))],
    }
    if titulo:
        vco["title"] = [props(show=lit(True), text=lit(titulo), fontSize=lit(tam_titulo), fontColor=color(TXT1),
                              fontFamily=lit("Segoe UI Semibold"), titleWrap=lit(True))]
    if subtitulo:
        txt = {"expr": subtitulo.expr()} if isinstance(subtitulo, F) else lit(subtitulo)  # F = texto de una medida
        vco["subTitle"] = [props(show=lit(True), text=txt, fontSize=lit(10), fontColor=color(TXT2),
                                 titleWrap=lit(True))]
    return vco


def visual(nombre: str, pos: tuple[int, int, int, int], orden: int, vis: dict) -> dict:
    x, y, w, h = pos
    vis = dict(vis)
    filtros = vis.pop("filterConfig", None)  # los filtros del visual van en la raíz de visual.json
    out = {"$schema": SCH_VISUAL, "name": nombre,
           "position": {"x": x, "y": y, "z": orden * 1000, "height": h, "width": w, "tabOrder": orden * 1000},
           "visual": vis}
    if filtros:
        for f in filtros["filters"]:  # nombre único en todo el reporte: depende también del visual
            f["name"] = "Filter" + hid(nombre, f["name"], n=24)
        out["filterConfig"] = filtros
    return out


def scope(campo: F, valor) -> dict:
    return {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": campo.expr(),
                                                  "Right": literal_valor(valor)}}}]}


def colores_por_valor(campo: F, mapa: dict) -> list[dict]:
    return [{"properties": {"fill": color(c)}, "selector": scope(campo, v)} for v, c in mapa.items()]


def orden_por(campo: F, desc: bool = True) -> dict:
    return {"sort": [{"field": campo.expr(), "direction": "Descending" if desc else "Ascending"}],
            "isDefaultSort": False}


def filtro_topn(campo: F, por: F, n: int) -> dict:
    """Top N del visual: `campo` limitado a los n mayores por `por` (una agregación, no una medida: Desktop falla
    al reescribir un Top N ordenado por medida)."""
    sub_from = [{"Name": "c", "Entity": campo.tabla, "Type": 0}]
    alias = "c"
    if por.tabla != campo.tabla:
        sub_from.append({"Name": "p", "Entity": por.tabla, "Type": 0})
        alias = "p"
    return {
        "name": "Filter" + hid("topn", campo.ref, por.ref, str(n), n=24),
        "field": campo.expr(), "type": "TopN",
        "filter": {"Version": 2,
                   "From": [{"Name": "subquery", "Type": 2, "Expression": {"Subquery": {"Query": {
                       "Version": 2, "From": sub_from,
                       "Select": [{**campo.expr("c"), "Name": "field"}],
                       "OrderBy": [{"Direction": 2, "Expression": por.expr(alias)}],
                       "Top": n}}}},
                            {"Name": "t", "Entity": campo.tabla, "Type": 0}],
                   "Where": [{"Condition": {"In": {"Expressions": [campo.expr("t")],
                                                   "Table": {"SourceRef": {"Source": "subquery"}}}}}]},
        "howCreated": "User",
    }


def filtro_valores(campo: F, valores: list, excluir: bool = False) -> dict:
    """Filtro del visual: campo en (valores), o fuera de ellos si excluir=True."""
    cond = {"In": {"Expressions": [campo.expr("t")], "Values": [[literal_valor(v)] for v in valores]}}
    if excluir:
        cond = {"Not": {"Expression": cond}}
    return {
        "name": "Filter" + hid("valores", campo.ref, str(valores), str(excluir), n=24),
        "field": campo.expr(), "type": "Categorical",
        "filter": {"Version": 2, "From": [{"Name": "t", "Entity": campo.tabla, "Type": 0}],
                   "Where": [{"Condition": cond}]},
        "howCreated": "User",
    }


# ---------------------------------------------------------------- constructores de visuales
def texto(parrafos: list[tuple[str, str]], alt: str, *, panel: bool = False) -> dict:
    """Textbox. parrafos = [(estilo, texto)], estilo en {titulo, subtitulo, h, p, nota}."""
    estilos = {"titulo": ("Segoe UI Semibold", "20pt", TXT1), "subtitulo": ("Segoe UI", "11pt", TXT2),
               "h": ("Segoe UI Semibold", "12pt", TXT1), "p": ("Segoe UI", "10.5pt", TXT1),
               "nota": ("Segoe UI", "9pt", TXT2)}
    ps = []
    for est, txt in parrafos:
        fam, tam, c = estilos[est]
        ps.append({"textRuns": [{"value": txt, "textStyle": {"fontFamily": fam, "fontSize": tam, "color": c}}],
                   "horizontalTextAlignment": "left"})
    vco = contenedor(None, None, alt, borde=panel, padding=16 if panel else 0, fondo=PANEL if panel else None)
    return {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": ps}}]},
            "visualContainerObjects": vco}


def slicer(campo: F, encabezado: str, modo: str, busqueda: bool = False, grupo: str | None = None) -> dict:
    objetos = {
        "data": [props(mode=lit(modo))],
        "header": [props(show=lit(True), text=lit(encabezado), fontColor=color(TXT1), textSize=lit(10),
                         fontFamily=lit("Segoe UI Semibold"))],
    }
    if modo == "Dropdown":
        objetos["selection"] = [props(selectAllCheckboxEnabled=lit(True), singleSelect=lit(False))]
    if busqueda:
        objetos["general"] = [props(selfFilterEnabled=lit(True))]
    vco = contenedor(None, None, f"Filtro de {encabezado.lower()}.", borde=False, padding=8, fondo=None)
    v = {"visualType": "slicer", "query": {"queryState": {"Values": {"projections": [campo.proy()]}}},
         "objects": objetos, "visualContainerObjects": vco}
    if grupo:  # mismo grupo en las 2 páginas = la selección se mantiene al cambiar de página
        v["syncGroup"] = {"groupName": grupo, "fieldChanges": True, "filterChanges": True}
    return v


def grafico(tipo: str, categoria: F, valor: F, *, titulo: str, alt: str, subtitulo: str | None = None,
            serie: F | None = None, colores_serie: dict | None = None, colores_categoria: dict | None = None,
            color_unico: str | None = None, tooltips: list[F] | None = None, orden: dict | None = None,
            filtros: list[dict] | None = None, con_etiquetas: bool = True, eje_valor: bool = False,
            eje_categorico: bool = False, tam_titulo: int = 12) -> dict:
    qs = {"Category": {"projections": [categoria.proy()]}, "Y": {"projections": [valor.proy()]}}
    if serie:
        qs["Series"] = {"projections": [serie.proy()]}
    if tooltips:
        qs["Tooltips"] = {"projections": [t.proy() for t in tooltips]}
    puntos = []
    if color_unico:  # color base; los resaltados (colores_categoria) lo pisan por valor
        puntos.append(props(defaultColor=color(color_unico)))
    if colores_serie:
        puntos += colores_por_valor(serie, colores_serie)
    if colores_categoria:
        puntos += colores_por_valor(categoria, colores_categoria)
    objetos: dict = {"dataPoint": puntos} if puntos else {}
    eje_cat = props(show=lit(True), fontSize=lit(10), labelColor=color(TXT2), showAxisTitle=lit(False),
                    gridlineShow=lit(False))
    if eje_categorico:
        eje_cat["properties"]["axisType"] = lit("Categorical")
    objetos["categoryAxis"] = [eje_cat]
    objetos["valueAxis"] = [props(show=lit(eje_valor), fontSize=lit(10), labelColor=color(TXT2),
                                  showAxisTitle=lit(False), gridlineShow=lit(eje_valor),
                                  gridlineColor=color(BORDE), gridlineStyle=lit("solid"))]
    objetos["legend"] = ([props(show=lit(True), position=lit("Top"), fontSize=lit(10), labelColor=color(TXT2),
                                showTitle=lit(False))] if serie else [props(show=lit(False))])
    objetos["labels"] = ([props(show=lit(True), fontSize=lit(10), color=color(TXT1))] if con_etiquetas
                         else [props(show=lit(False))])
    query = {"queryState": qs}
    if orden:
        query["sortDefinition"] = orden
    vco = contenedor(titulo, subtitulo, alt, tam_titulo=tam_titulo)
    if tooltips:
        vco["visualTooltip"] = [props(show=lit(True))]
    v = {"visualType": tipo, "query": query, "objects": objetos, "visualContainerObjects": vco}
    if filtros:
        v["filterConfig"] = {"filters": filtros}
    return v


def tarjeta(medida: F, etiqueta: str, detalle: "str | F", acento: str, alt: str) -> dict:
    """KPI: título = etiqueta, subtítulo = detalle (texto fijo o medida de texto) y el valor grande."""
    sel = {"id": "default"}
    objetos = {
        "value": [{"properties": {"fontSize": lit(28), "fontColor": color(TXT1), "bold": lit(True),
                                  "labelDisplayUnits": lit(1), "horizontalAlignment": lit("left")},
                   "selector": sel}],
        "label": [{"properties": {"show": lit(False)}, "selector": sel}],
        "padding": [{"properties": {"paddingUniform": lit(4)}, "selector": sel}],
        "layout": [{"properties": {"paddingUniform": lit(0)}, "selector": sel}],
        "outline": [{"properties": {"show": lit(False)}, "selector": sel}],
        "accentBar": [{"properties": {"show": lit(False)}, "selector": sel}],
    }
    vco = contenedor(etiqueta, detalle, alt, padding=12, tam_titulo=11)
    vco["border"] = [props(show=lit(True), color=color(acento), width=lit(1), radius=lit(4))]
    return {"visualType": "cardVisual", "query": {"queryState": {"Data": {"projections": [medida.proy()]}}},
            "objects": objetos, "visualContainerObjects": vco}


MATRIZ_MIN, MATRIZ_MAX = "#F1F3F5", "#7A8B9B"


def gradiente(valor: F) -> dict:
    """Color de fondo de celda de claro a pizarra según `valor` (formato condicional de tablas y matrices)."""
    regla = {"FillRule": {
        "Input": valor.expr(),
        "FillRule": {"linearGradient2": {
            "min": {"color": {"Literal": {"Value": f"'{MATRIZ_MIN}'"}}},
            "max": {"color": {"Literal": {"Value": f"'{MATRIZ_MAX}'"}}},
            "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}
    return {"properties": {"backColor": {"solid": {"color": {"expr": regla}}}},
            "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": valor.ref}}


def formato_tabla() -> dict:
    return {"columnHeaders": [props(autoSizeColumnWidth=lit(True), columnAdjustment=lit("growToFit"),
                                    fontColor=color(TXT1), backColor=color("#F1F3F5"), bold=lit(True),
                                    fontSize=lit(10), wordWrap=lit(True))],
            "values": [props(fontSize=lit(10), fontColorPrimary=color(TXT1), backColorPrimary=color("#FFFFFF"),
                             backColorSecondary=color("#FFFFFF"))]}


def matriz(filas: F, columnas: F, valor: F, *, titulo: str, subtitulo: str, alt: str,
           filtros: list[dict] | None = None) -> dict:
    objetos = formato_tabla()
    objetos["rowHeaders"] = [props(fontSize=lit(10), fontColor=color(TXT1))]
    # sin totales: la matriz compara celdas; el total de cada causa ya está en "¿Por qué ocurren?"
    objetos["subTotals"] = [props(rowSubtotals=lit(False), columnSubtotals=lit(False))]
    objetos["columnHeaders"][0]["properties"]["autoSizeColumnWidth"] = lit(False)
    objetos["columnHeaders"][0]["properties"]["defaultColumnWidth"] = lit(64)
    objetos["values"].append(gradiente(valor))
    v = {"visualType": "pivotTable",
         "query": {"queryState": {"Rows": {"projections": [filas.proy()]},
                                  "Columns": {"projections": [columnas.proy()]},
                                  "Values": {"projections": [valor.proy()]}}},
         "objects": objetos, "visualContainerObjects": contenedor(titulo, subtitulo, alt)}
    if filtros:
        v["filterConfig"] = {"filters": filtros}
    return v


def tabla(campos: list[F], *, color_por: F, titulo: str, subtitulo: str, alt: str, orden: dict) -> dict:
    objetos = formato_tabla()
    objetos["values"].append(gradiente(color_por))
    objetos["total"] = [props(totals=lit(False))]
    return {"visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": [f.proy() for f in campos]}}, "sortDefinition": orden},
            "objects": objetos, "visualContainerObjects": contenedor(titulo, subtitulo, alt)}


def filtro_medida_min(medida: F, minimo: int) -> dict:
    """Filtro del visual: medida >= minimo."""
    return {
        "name": "Filter" + hid("min", medida.ref, str(minimo), n=24),
        "field": medida.expr(), "type": "Advanced",
        "filter": {"Version": 2, "From": [{"Name": "m", "Entity": medida.tabla, "Type": 0}],
                   "Where": [{"Condition": {"Comparison": {"ComparisonKind": 2, "Left": medida.expr("m"),
                                                           "Right": {"Literal": {"Value": f"{minimo}L"}}}}}]},
        "howCreated": "User",
    }




def tema() -> dict:
    def plano(c: str) -> dict:  # el tema usa JSON plano, no expresiones PBIR
        return {"solid": {"color": c}}

    ejes_tema = {"fontSize": 10, "labelColor": plano(TXT2), "showAxisTitle": False,
                 "gridlineStyle": "solid", "gridlineColor": plano(BORDE)}
    tabla_tema = {"*": {
        "columnHeaders": [{"autoSizeColumnWidth": True, "columnAdjustment": "growToFit",
                           "backColor": plano("#F1F3F5"), "fontColor": plano(TXT1), "bold": True}],
        "values": [{"backColorPrimary": plano("#FFFFFF"), "backColorSecondary": plano("#F9FAFB"),
                    "fontColorPrimary": plano(TXT1), "fontColorSecondary": plano(TXT1)}]}}
    barras = {"*": {"labels": [{"show": True, "fontSize": 10}],
                    "valueAxis": [{"show": False, "gridlineShow": False, "showAxisTitle": False}],
                    "categoryAxis": [{**ejes_tema, "show": True, "innerPadding": 20, "gridlineShow": False}],
                    "dataPoint": [{"borderShow": False}],
                    "legend": [{"show": True, "fontSize": 10, "labelColor": plano(TXT2)}]}}
    return {
        "$schema": "https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/"
                   "Report%20Theme%20JSON%20Schema/reportThemeSchema-2.153.json",
        "name": "",  # se completa con el nombre de archivo
        "dataColors": ["#257DE0", "#F47230", "#00B894", "#F2A600", "#EE7FAC", "#008A17", "#6A4CE2", "#EC4647"],
        "foreground": TXT1, "foregroundNeutralSecondary": TXT2, "background": "#FFFFFF",
        "backgroundLight": "#F9FAFB", "backgroundNeutral": "#F1F3F5", "tableAccent": "#2F3E4E",
        "good": "#008A17", "neutral": "#F2A600", "bad": "#EC4647",
        "maximum": "#2F3E4E", "center": "#8A99A8", "minimum": "#F1F3F5", "null": "#C8C8C8",
        "textClasses": {
            "callout": {"fontSize": 28, "fontFace": "Segoe UI Semibold", "color": TXT1},
            "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": TXT1},
            "header": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": TXT1},
            "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": TXT2},
        },
        "visualStyles": {
            "*": {"*": {
                "border": [{"show": True, "color": plano(BORDE), "width": 1, "radius": 4}],
                "dropShadow": [{"show": False}],
                "padding": [{"top": 12, "bottom": 12, "left": 12, "right": 12}],
                "visualHeader": [{"show": False}],
                "title": [{"fontSize": 12, "fontColor": plano(TXT1), "fontFamily": "Segoe UI Semibold"}],
                "subTitle": [{"fontSize": 10, "fontColor": plano(TXT2)}],
                "categoryAxis": [ejes_tema], "valueAxis": [ejes_tema],
                "legend": [{"fontSize": 10, "labelColor": plano(TXT2), "showTitle": False}],
            }},
            "page": {"*": {"background": [{"color": plano("#FFFFFF"), "transparency": 0}],
                           "outspace": [{"color": plano("#FFFFFF"), "transparency": 0}]}},
            "tableEx": tabla_tema, "pivotTable": tabla_tema,
            "cardVisual": {"*": {"value": [{"bold": True, "$id": "default"}],
                                 "label": [{"show": True, "$id": "default"}]}},
            "textbox": {"*": {"padding": [{"top": 0, "bottom": 0, "left": 0, "right": 0}],
                              "background": [{"show": False}], "border": [{"show": False}]}},
            "barChart": barras, "clusteredBarChart": barras, "columnChart": barras,
            "clusteredColumnChart": barras,
            "lineChart": {"*": {"lineStyles": [{"strokeWidth": 2, "lineChartType": "linear", "areaShow": False}],
                                "categoryAxis": [{**ejes_tema, "show": True, "gridlineShow": False}],
                                "valueAxis": [{**ejes_tema, "show": True}]}},
            "slicer": {"*": {
                "header": [{"fontFamily": "Segoe UI Semibold", "textSize": 10, "fontColor": plano(TXT1),
                            "outlineStyle": 0}],
                "items": [{"fontFamily": "Segoe UI", "textSize": 10, "fontColor": plano(TXT1),
                           "outlineStyle": 0, "padding": 2}],
                "date": [{"fontFamily": "Segoe UI", "textSize": 10, "fontColor": plano(TXT1)}]}},
        },
    }


def escribir_json(ruta: Path, datos: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


