"""Estilo común de los gráficos (notebook y, como referencia, tema de Power BI).

Paleta categórica validada (skill dataviz, modo claro): pasa banda de luminosidad, croma, separación CVD y
visión normal; 4 colores quedan bajo 3:1 de contraste con el fondo blanco -> los gráficos llevan etiquetas
directas o tabla. Regla del proyecto: mismo dato -> mismo color en todo el notebook y el dashboard.
"""
import matplotlib as mpl

FONDO = "#ffffff"
TXT1 = "#191919"   # texto principal
TXT2 = "#666666"   # texto secundario, ejes
GRID = "#e6e6e6"
NEUTRO = "#b3b3b3"  # "resto" cuando se destaca una categoría
SERIE = "#257de0"   # una sola serie
ACENTO = "#f47230"  # la categoría que se destaca

TECNOLOGIA = {  # orden fijo por frecuencia; nunca se re-asigna al filtrar
    "línea": "#257de0", "C.H.": "#f47230", "S.E.": "#00b894", "C.T.": "#f2a600",
    "C.E.": "#ee7fac", "C.S.": "#008a17", "otro": "#8c8c8c",
}
# Tipo de evento y temporada NO reutilizan los tonos de tecnología (se ven juntos en el dashboard):
# foco + contexto. Las fallas "normales" en pizarra; la situación excepcional (la historia del hallazgo 1) en rojo.
TIPO_EVENTO = {
    "desconexión": "#2f3e4e", "situación excepcional": "#ec4647", "recierre": "#8a99a8", "otro": "#c8c8c8",
}
TEMPORADA = {"Lluvias": "#6a4ce2", "Estiaje": "#b3b3b3"}
SERIE_MEDIDA = "#4d5b6a"  # gráficos de una sola medida sin categoría con color propio (pizarra)
ORDEN_DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
ORDEN_MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre",
               "Octubre", "Noviembre", "Diciembre"]


def aplicar() -> None:
    """Estilo neutro: fondo blanco, grilla tenue solo en y, sin bordes superior/derecho."""
    mpl.rcParams.update({
        "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
        "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 9,
        "axes.edgecolor": GRID, "axes.labelcolor": TXT2, "axes.titlecolor": TXT1, "axes.titlesize": 11,
        "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True, "xtick.color": TXT2, "ytick.color": TXT2, "legend.frameon": False,
        "figure.dpi": 110, "savefig.dpi": 150, "savefig.bbox": "tight",
    })
