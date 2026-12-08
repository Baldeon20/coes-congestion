"""Prepara las tablas finales que lee Power BI (data/processed/pbi_*.csv)."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data/processed"
UMBRAL = 1.0  # S/./MWh: una media hora tiene "congestión significativa" si alguna barra supera este valor absoluto

# Corredor de las barras clave (para leer los gráficos por zona del país)
CORREDOR = {
    "Lima y centro": ["SANTA ROSA 220", "CARABAYLLO 220", "CARAPONGO 220", "PLANICIE 220", "CHILCA 500",
                      "CHILCA REP 220", "SAN JUAN 220", "HUANZA 220", "POMACOCHA 220", "HUAYUCACHI 220",
                      "CAMPO ARMIÑO 220", "OROYA NUEVA 220"],
    "Costa Ica–Marcona": ["INDEPENDENCIA 220", "ICA 220", "NAZCA NUEVA 220", "MARCONA 220", "PUNTA LOMITAS I",
                          "SAN NICOLAS 13.8"],
    "Sur": ["SOCABAYA 220", "MONTALVO 220", "MOQUEGUA 220", "PUNO 220", "MACHUPICCHU 138", "COTARUSE 220",
            "SAN GABAN 138"],
    "Norte": ["TRUJILLO 220", "CHICLAYO 220", "TALARA 220", "CAJAMARCA 220"],
    "Oriente": ["AGUAYTIA 220"],
}
B2C = {b: c for c, bs in CORREDOR.items() for b in bs}

# 1. barras
m = pd.read_csv(P / "cmg_mensual_barra.csv")
m["horas_congestion"] = m["pct_int_cong"] / 100 * m["n"] / 2
dim = (m.groupby("barra").agg(tension_kv=("tension_kv", "first"), meses_con_dato=("anio_mes", "nunique"))
       .reset_index())
dim["corredor"] = dim["barra"].map(B2C).fillna("Otras barras")
dim["es_clave"] = dim["barra"].isin(B2C)
dim.to_csv(P / "pbi_dim_barra.csv", index=False)
m[["anio_mes", "fecha_mes", "barra", "cmg_prom", "ener_prom", "cong_prom", "cong_abs_prom", "pct_int_cong",
   "horas_congestion", "cmg_min", "cmg_p95", "cmg_max", "n"]].to_csv(P / "pbi_cmg_mes_barra.csv", index=False)

# 2. sistema por mes
s = pd.read_csv(P / "cmg_intervalo_sistema.csv")
s["cong_sig"] = s[["cong_min", "cong_max"]].abs().max(axis=1) >= UMBRAL
s["spread"] = s["cmg_max"] - s["cmg_min"]
g = s.groupby("anio_mes").agg(
    intervalos=("fila", "size"), intervalos_cong=("cong_sig", "sum"),
    cmg_santa_rosa=("cmg_ref_santa_rosa", "mean"), cmg_prom_barras=("cmg_prom", "mean"),
    diferencia_max_min=("spread", "mean"), diferencia_mediana=("spread", "median"),
    barras_cong_prom=("n_barras_cong", "mean")).reset_index()
g["horas_congestion"] = g["intervalos_cong"] / 2
g["pct_tiempo_congestion"] = g["intervalos_cong"] / g["intervalos"] * 100
g["fecha_mes"] = pd.to_datetime(g["anio_mes"] + "-01")
g["anio"] = g["fecha_mes"].dt.year
g["periodo"] = g["anio"].map(lambda a: "2025–2026" if a >= 2025 else "2020–2024")
g.to_csv(P / "pbi_cmg_mes_sistema.csv", index=False)

# 3. perfil horario de barras clave
h = pd.read_csv(P / "cmg_horario_barras_clave.csv")
h.to_csv(P / "pbi_cmg_hora_barra.csv", index=False)

# 4. eventos: solo columnas útiles
e = pd.read_csv(P / "eventos_2020_2026.csv", parse_dates=["inicio", "final"])
e["fecha"] = e["inicio"].dt.normalize()
e["hora"] = e["inicio"].dt.hour
e["red_troncal"] = e["kv"] >= 220
e[["id", "inicio", "final", "fecha", "hora", "empresa", "ubicacion", "equipo", "equipo_id", "familia", "tecnologia",
   "tipo_evento", "es_falla", "kv", "red_troncal", "duracion_min", "descripcion"]].to_csv(
    P / "pbi_eventos.csv", index=False)

# 5. obras (hitos): transmisión integrada y centrales nuevas desde 2018, más fechas planificadas de obras clave
t = pd.read_csv(P / "obras_integracion_transmision.csv", parse_dates=["fecha_integracion"])
t = t[t["fecha_integracion"] >= "2020-01-01"]
o1 = pd.DataFrame({"fecha": t["fecha_integracion"], "tipo": "Transmisión integrada", "nombre": t["proyecto"],
                   "empresa": t["empresa"], "tension_kv": t["tension_kv_max"], "potencia_mw": None})
gn = pd.read_csv(P / "obras_operacion_comercial_generacion.csv", parse_dates=["fecha_oc"])
gn = gn[(gn["fecha_oc"] >= "2020-01-01") & ~gn["es_retiro"]]
gn = gn.groupby(["central", "tipo_generacion", "empresa"], as_index=False).agg(
    fecha=("fecha_oc", "min"), potencia_mw=("potencia_mw", "sum"))
o2 = pd.DataFrame({"fecha": gn["fecha"], "tipo": "Central nueva: " + gn["tipo_generacion"].str.capitalize(),
                   "nombre": gn["central"], "empresa": gn["empresa"], "tension_kv": None,
                   "potencia_mw": gn["potencia_mw"]})
plan = pd.DataFrame([
    {"fecha": "2021-11-29", "tipo": "Obra planificada", "nombre": "Enlace 500 kV Mantaro–Nueva Yanango–Carapongo (COYA): fecha prevista (contrato 29-ene-2018 + 46 meses)", "empresa": "Consorcio Transmantaro", "tension_kv": 500},
    {"fecha": "2023-07-26", "tipo": "Obra con retraso", "nombre": "COYA entra en operación comercial (~20 meses tarde)", "empresa": "Consorcio Transmantaro", "tension_kv": 500},
    {"fecha": "2026-06-30", "tipo": "Obra planificada", "nombre": "Enlaces 500 kV Huánuco–Tocache–Celendín–Trujillo y Celendín–Piura: previstos para 2026 en el Plan de Transmisión 2020; siguen en construcción", "empresa": "Consorcio Eléctrico Yapay", "tension_kv": 500},
    {"fecha": "2027-08-26", "tipo": "Obra planificada", "nombre": "LT 500 kV Piura Nueva–Frontera (Perú–Ecuador): POC contractual", "empresa": "Celeo Redes", "tension_kv": 500},
])
plan["fecha"] = pd.to_datetime(plan["fecha"])
hitos = pd.concat([o1, o2, plan], ignore_index=True).sort_values("fecha")
hitos["fecha_mes"] = hitos["fecha"].dt.to_period("M").dt.to_timestamp()
hitos.to_csv(P / "pbi_obras_hitos.csv", index=False)

print("barras", dim.shape, "| sistema", g.shape, "| hora", h.shape, "| eventos", e.shape, "| hitos", hitos.shape)
y = g.assign(anio=g["anio_mes"].str[:4]).groupby("anio").agg(horas=("horas_congestion", "sum"),
                                                             dif=("diferencia_max_min", "mean"))
print(y.round(1).to_string())

# 6. costo por zona: periodo para la historia
cz = pd.read_csv(P / "pbi_costo_congestion_zona.csv")
cz["periodo"] = cz["anio_mes"].str[:4].map(lambda a: "2026" if a == "2026" else "2020–2025")
cz.to_csv(P / "pbi_costo_congestion_zona.csv", index=False)
