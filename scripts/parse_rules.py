"""Fase 2 — parsers de texto de los eventos del COES (funciones puras, testeadas en tests/test_parse.py).

Todas las búsquedas se hacen sobre texto normalizado (minúsculas, sin tildes) con `norm()`.
"""
from __future__ import annotations

import re
import unicodedata

# --------------------------------------------------------------------------------------------
# utilidades
# --------------------------------------------------------------------------------------------

def norm(texto: str | None) -> str:
    """minúsculas, sin tildes ni ñ (ñ -> n), espacios colapsados."""
    if not texto:
        return ""
    s = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().lower()


def to_float(num: str) -> float:
    """'18,40' -> 18.4 ; '1,234.5' -> 1234.5 ; '0.081' -> 0.081."""
    num = num.strip()
    if "," in num and "." in num:
        num = num.replace(",", "")
    else:
        num = num.replace(",", ".")
    return float(num)


def oraciones(texto_norm: str) -> list[str]:
    """Separa en oraciones sin romper decimales (0.081 MW) ni siglas (s.e., c.h., ss.ee., s.e.e., l.).

    Un '. ' cierra oración salvo que la palabra anterior sea una sigla: contiene un punto interno
    ('c.h', 'ss.ee') o es una abreviatura corta conocida ('l', 'n', 'aprox')."""
    out, ini = [], 0
    for m in re.finditer(r"[.;]\s+", texto_norm):
        if m.group(0)[0] == ".":
            token = texto_norm[:m.start()].rsplit(" ", 1)[-1]
            if "." in token or token in _ABREV or (len(token) == 1 and token.isalpha()):
                continue
        out.append(texto_norm[ini:m.start()])
        ini = m.end()
    out.append(texto_norm[ini:])
    return [s for s in out if s.strip()]


_ABREV = {"aprox", "nro", "no", "sr", "sres", "ing", "av", "jr", "dpto", "prov", "dist", "cia", "s.a", "s.a.c"}


# --------------------------------------------------------------------------------------------
# tensión (kV)
# --------------------------------------------------------------------------------------------
_KV = re.compile(r"(\d+(?:[.,]\d+)?(?:\s*/\s*\d+(?:[.,]\d+)?)*)\s*kv\b")


def parse_kv(*textos: str | None) -> float | None:
    """Mayor tensión mencionada (kV) en el primer texto que la tenga.
    'DE 220 KV' -> 220 ; 'transformador 220/60/10 kV' -> 220 ; '22.9 kV' -> 22.9."""
    for t in textos:
        vals = []
        for m in _KV.finditer(norm(t)):
            for parte in m.group(1).split("/"):
                try:
                    vals.append(to_float(parte))
                except ValueError:
                    pass
        vals = [v for v in vals if 0 < v <= 1000]
        if vals:
            return max(vals)
    return None


# --------------------------------------------------------------------------------------------
# potencia (MW)
# --------------------------------------------------------------------------------------------
_NUM = r"(\d+(?:[.,]\d+)*)"
_MW = re.compile(_NUM + r"\s*mw\b")
# Palabras que indican de qué es un valor de MW; gana la más cercana ANTES del número.
_KW_GEN = re.compile(r"generaba|generacion|centrales?\b|c\.\s?[htes]\.|cc\.\s?(?:hh|tt|ee|ss)\.|generador|grupo|unidad|turbina|aerogenerador"
                     r"|parque|\btg\d|\bg\d\b|circuito|\bc[htes]\b")
_KW_CARGA = re.compile(r"interrump\w*|interrupcion|redu\w+|disminu\w+|rechaz\w*|carga|suministros?|eracmf|usuarios?"
                       r"|clientes?")
# Una oración solo aporta carga si describe una pérdida (no una transferencia, importación o exportación).
_CARGA = re.compile(r"interrump|interrupcion|redujo|redujeron|reduccion|disminuy|rechaz|eracmf|perdida de carga")
_NEGADA = re.compile(r"\bno (hubo|se produjo|se reporto|se registro)\b")


def _ultima(rx: re.Pattern, s: str) -> int:
    pos = -1
    for m in rx.finditer(s):
        pos = m.end()
    return pos


def parse_mw(detalle: str | None) -> dict[str, float | None]:
    """Separa la potencia de generación perdida de la carga interrumpida/reducida.

    Cada valor 'N MW' se asigna a generación o a carga según la palabra clave más cercana que tiene antes
    (desde el inicio de la oración; o la palabra que sigue: '1500 MW interrumpidos'): 'cuando generaba 10 MW', 'la C.H. Potrero con 9.99 MW' -> generación;
    'se interrumpió el suministro ... con un total de 21.43 MW', 'redujeron su carga en 18,40 MW y 22 MW' -> carga
    (solo en oraciones que hablan de interrupción/reducción/rechazo; una transferencia o exportación no cuenta).
    Si en la oración hay 'un total de N MW' para esa categoría, se usa solo el total (evita sumar el desglose y
    el total); un valor >= 50 MW a menos de 5 % de otro ya contado en otra oración se toma
    como el mismo total repetido, y uno que iguala la suma de lo ya contado, como un resumen. mw_afectados = generación + carga (None si no hay ninguno).
    """
    gen, carga = [], []
    for s in oraciones(norm(detalle)):
        hay_carga = bool(_CARGA.search(s)) and not _NEGADA.search(s)
        sent = {"gen": [], "carga": []}
        fin_prev = 0
        for m in _MW.finditer(s):
            ctx = s[: m.start()]
            despues = s[m.end(): m.end() + 25]
            pg, pc = _ultima(_KW_GEN, ctx), _ultima(_KW_CARGA, ctx)
            if re.match(r"\s*(de carga )?(interrumpid|rechazad|reducid)", despues):
                cat = "carga"
            elif re.match(r"\s*(de generacion|generados)", despues):
                cat = "gen"
            elif pg < 0 and pc < 0:
                continue
            else:
                cat = "gen" if pg > pc else "carga"
            if cat == "carga" and not hay_carga:
                continue
            es_total = bool(re.search(r"total (aproximad[oa] )?(de )?$", ctx[-30:].strip() + " "))
            # 'con un total de 15,0 MW y 17,0 MW': el segundo valor también es un total
            if not es_total and sent[cat] and sent[cat][-1][1] and re.fullmatch(r"\s*(,|y|e)\s*", s[fin_prev:m.start()]):
                es_total = True
            sent[cat].append((to_float(m.group(1)), es_total))
            fin_prev = m.end()
        for cat, dest in (("gen", gen), ("carga", carga)):
            vals = sent[cat]
            totales = [v for v, t in vals if t]
            previos = list(dest)  # solo se compara con lo contado en oraciones ANTERIORES
            for v in (totales if totales else [v for v, _ in vals]):
                if totales and previos:
                    # el mismo total repetido en otra oración ('1525.22 MW' ... 'un total aprox. de 1500 MW')
                    if v >= 50 and any(abs(v - w) <= 0.05 * max(v, w) for w in previos):
                        continue
                    # un resumen que repite la suma de lo ya contado ('una pérdida total de 1471.77 MW de generación')
                    if len(previos) > 1 and abs(v - sum(previos)) <= 0.05 * v:
                        continue
                dest.append(v)
    g = round(sum(gen), 3) if gen else None
    c = round(sum(carga), 3) if carga else None
    tot = None if g is None and c is None else round((g or 0) + (c or 0), 3)
    return {"mw_generacion": g, "mw_carga_interrumpida": c, "mw_afectados": tot}


# --------------------------------------------------------------------------------------------
# tipo de evento
# --------------------------------------------------------------------------------------------
_TIPO = [
    ("recierre", re.compile(r"recierre")),
    ("desconexión", re.compile(r"descone|desconec|desconx|desenerg|apertura|abrio|disparo|salida de servicio|rechazo")),
]


def parse_tipo_evento(descripcion: str | None) -> str:
    """situación excepcional > (recierre | desconexión, la que aparezca primero) > otro."""
    t = norm(descripcion)
    if re.search(r"situacion excepcional|estado de (alerta|emergencia)", t):
        return "situación excepcional"
    hits = [(m.start(), nombre) for nombre, rx in _TIPO if (m := rx.search(t))]
    if hits:
        return min(hits)[1]
    return "otro"


# --------------------------------------------------------------------------------------------
# tecnología (según prefijo de Ubicación; Familia como respaldo)
# --------------------------------------------------------------------------------------------
_PREF = [
    (re.compile(r"^c\.?\s?h\b|^central hidro"), "C.H."),
    (re.compile(r"^c\.?\s?t\b|^central termo"), "C.T."),
    (re.compile(r"^c\.?\s?e\b|^central eol"), "C.E."),
    (re.compile(r"^c\.?\s?s\b|^central solar"), "C.S."),
    (re.compile(r"^s\.?\s?e\b|^ss\.?\s?ee\b|^subestacion"), "S.E."),
    (re.compile(r"^l\b|^linea"), "línea"),
]
_FAM = {
    "GH": "C.H.", "CH": "C.H.", "GT": "C.T.", "CT": "C.T.", "CAL": "C.T.", "GE": "C.E.", "CE": "C.E.",
    "GS": "C.S.", "CS": "C.S.", "LINEA": "línea", "MS": "línea",
    "SSEE": "S.E.", "BARRA": "S.E.", "TRAFO": "S.E.", "TRAFO3D": "S.E.", "TRAFO4D": "S.E.", "TRAFO ZZ": "S.E.",
    "SVC": "S.E.", "CAPSERIE": "S.E.", "BANCO": "S.E.", "REACTOR": "S.E.", "CELDA": "S.E.", "INT": "S.E.",
    "STAT": "S.E.", "ACOP": "S.E.",
}


def parse_tecnologia(ubicacion: str | None, familia: str | None = None) -> str:
    u = norm(ubicacion)
    for rx, tec in _PREF:
        if rx.search(u):
            return tec
    return _FAM.get((familia or "").strip().upper(), "otro")


# --------------------------------------------------------------------------------------------
# interrupción de suministro
# --------------------------------------------------------------------------------------------
_NEG = re.compile(r"\b(no|ni|sin)\b[^.;]{0,40}?(interrup|interrumpi|afect\w+ (el|los) suministro)")
_POS = re.compile(
    r"interrumpi(o|eron|endo|da|do|dos|das)\b|interrupcion (total |parcial )?(del?|de los) suministros? (de|del|en) "
    r"|rechazo (automatico )?de carga|eracmf|quedaron? sin suministro|perdida de suministro"
)


def parse_hubo_corte(detalle: str | None) -> bool | None:
    """True si alguna oración afirma interrupción (sin negarla); False si solo hay negaciones
    ('No hubo interrupción de suministros'); None si el texto no lo menciona."""
    pos = neg = False
    for s in oraciones(norm(detalle)):
        n = _NEG.search(s)
        if n:
            neg = True
            s = s[: n.start()] + s[n.end():]  # lo negado no cuenta como afirmación
        if _POS.search(s):
            pos = True
    if pos:
        return True
    if neg:
        return False
    return None


# --------------------------------------------------------------------------------------------
# causa
# --------------------------------------------------------------------------------------------
CAUSAS = [
    ("descarga atmosférica", re.compile(r"descargas? atmosferica|rayo")),
    ("en investigación", re.compile(r"investigaci")),
    ("falla externa", re.compile(r"falla externa|fallas? extern|externa a (la|su|el)|externa al\b")),
    ("mantenimiento", re.compile(r"mantenimiento|trabajos (de|en)|intervencion programada")),
    ("ambiental", re.compile(
        r"\b(aves?|vegetacion|arbol(es)?|ramas?|nidos?|animal(es)?|roedor(es)?|serpientes?|incendios?|quema"
        r"|huaicos?|lluvias?|deslizamientos?|sismo|vientos?|contaminacion|neblina|cana)\b"
        r"|caida de (un |una )?(poste|estructura)")),
    ("falla de equipo", re.compile(
        r"falla (interna|propia)"
        r"|falla[^.;]{0,50}?\b(en|de|del) (el |la |los |las |su |sus |un |una )?(sistema de (control|excitacion|"
        r"regulacion|enfriamiento|bombas|refrigeracion|lubricacion|combustible|agua)|transformador|interruptor|"
        r"cable|equipo|regulador|excitatriz|aislador|aislamiento|tarjeta|modulo|inversor|bomba|valvula|turbina|"
        r"generador|seccionador|celda|terminal|empalme|sensor|senal|control|circuito de|fuente|"
        r"servicios auxiliares|comunicacion|transductor|bateria|cargador|motor|compresor|tablero)"
        r"|falsa senal|falso contacto|bornera|averia|desperfecto|rotura|explosion|baja presion|alta temperatura"
        r"|sobretemperatura|sobrecalentamiento|vibracion|perdida de (comunicacion|excitacion|aislamiento)|presion minima|\bsf6\b"
        r"|sistema de control|scada")),
    ("sobrecarga / operación", re.compile(
        r"sobrecarga|capacidad contractual|limite contractual|superar (su|la|de su) (limite|capacidad)"
        r"|superacion de su limite|region de seguridad|congestion|a fin de (abastecer|atender|mantener)"
        r"|regulacion de tension|control de tension|operacion en sistema aislado|indisponibilidad"
        r"|acoplamiento de barras|deficit de generacion|margen de rsf")),
    ("no especificada", re.compile(r"no (fue|ha sido|habia sido) informad|causas? no (fue |fueron )?informad"
                                   r"|sin informacion de la causa|causas? no (determinad|identificad)")),
    ("protección", re.compile(r"proteccion|rele\b|\b(21|50|51|67|87)[a-z]*\)")),
]
# Último recurso: una falla eléctrica sin causa dicha ('por falla monofásica en la fase R').
_FALLA_SIN_CAUSA = re.compile(r"\bfallas? (monofasica|bifasica|trifasica|a tierra|electrica)|\bpor (una )?falla\b")


def parse_causa(detalle: str | None, descripcion: str | None = None) -> str | None:
    """Causa del evento según palabras clave, en orden de prioridad.

    1. Causas concretas (todas menos 'protección') buscadas primero en la PRIMERA oración del detalle + la
       descripción, que es donde el COES escribe la causa ('...por X, debido a Y, según lo informado por...').
       Así 'quedaron fuera de servicio para mantenimiento correctivo' (consecuencia) no tapa la causa real.
    2. Las mismas, en todo el texto.
    3. 'protección': casi todas las desconexiones mencionan la actuación de una protección; solo si no hay otra.
    4. Una falla eléctrica sin causa dicha ('por falla monofásica en la fase R') -> 'no especificada'.
    5. 'otra'. None si no hay detalle."""
    t = norm(detalle)
    if not t:
        return None
    primera = (oraciones(t) or [""])[0] + " " + norm(descripcion)
    todo = t + " " + norm(descripcion)
    concretas = [(n, rx) for n, rx in CAUSAS if n != "protección"]
    for texto in (primera, todo):
        for nombre, rx in concretas:
            if rx.search(texto):
                return nombre
    if dict(CAUSAS)["protección"].search(todo):
        return "protección"
    if _FALLA_SIN_CAUSA.search(todo):
        return "no especificada"
    return "otra"


# --------------------------------------------------------------------------------------------
# identificador de equipo (para reincidencias)
# --------------------------------------------------------------------------------------------

def norm_nombre(s: str | None) -> str:
    t = norm(s).upper()
    t = re.sub(r"\s*([.\-/])\s*", r"\1", t)          # 'S.E.  PORTILLO' -> 'S.E.PORTILLO'
    t = re.sub(r"\.(?=[A-Z])", ". ", t)               # -> 'S. E. PORTILLO' (no toca decimales)
    t = re.sub(r"^SE\b\.?\s*", "S.E. ", t)
    t = re.sub(r"^S\. E\. ", "S.E. ", t)
    t = re.sub(r"^(C)\.\s?([HTES])\.\s*", r"\1.\2. ", t)
    t = re.sub(r"^S\.\s?E\.\s*", "S.E. ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def equipo_id(ubicacion: str | None, equipo: str | None) -> str:
    return f"{norm_nombre(ubicacion)} | {norm_nombre(equipo)}"
