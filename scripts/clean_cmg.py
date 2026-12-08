"""Limpia los costos marginales recopilados del COES (2020-2026).

Entradas (data/raw/cmg/):
  cmg_mensual_barra.csv        estadísticas por mes y barra (S/./MWh)
  cmg_intervalo_sistema_v2.csv resumen del sistema por intervalo de 30 min
  cmg_horario_barras_clave.csv promedio por mes, hora del día y barra clave
Salidas (data/processed/):
  cmg_mensual_barra.csv, cmg_intervalo_sistema.csv, cmg_horario_barras_clave.csv, cmg_mensual_sistema.csv
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data/raw/cmg", ROOT / "data/processed"
OUT.mkdir(parents=True, exist_ok=True)

# Mensual por barra: se elimina la columna de fecha que el Excel trae como pseudo-barra "S/./MWh".
m = pd.read_csv(RAW / "cmg_mensual_barra.csv")
m = m[~m["barra"].str.contains("MWh", case=False, na=False)].copy()
m["fecha_mes"] = pd.to_datetime(m["anio_mes"] + "-01")
m["tension_kv"] = pd.to_numeric(m["barra"].str.extract(r"(\d+(?:\.\d+)?)\s*$")[0], errors="coerce")
m.to_csv(OUT / "cmg_mensual_barra.csv", index=False)

# Por intervalo: fecha_hora es el FIN del intervalo de 30 min ("23:59" = 24:00).
s = pd.read_csv(RAW / "cmg_intervalo_sistema_v2.csv")
base = pd.to_datetime(s["anio_mes"] + "-01")
s["fin_intervalo"] = base + pd.to_timedelta(s["fila"] * 30, unit="min")
txt = pd.to_datetime(s["fecha_hora"].astype(str).str.replace(" 23:59", " 23:30"), errors="coerce")
chk = txt.notna() & ~s["fecha_hora"].astype(str).str.endswith("23:59")
mismatch = (txt[chk] != s.loc[chk, "fin_intervalo"]).sum()
s["inicio_intervalo"] = s["fin_intervalo"] - pd.Timedelta(minutes=30)
s["fecha"] = s["inicio_intervalo"].dt.date
s["hora"] = s["inicio_intervalo"].dt.hour
s["hay_congestion"] = s["n_barras_cong"] > 0
s["pct_barras_cong"] = s["n_barras_cong"] / s["n_barras"] * 100
s.drop(columns=["fecha_hora"]).to_csv(OUT / "cmg_intervalo_sistema.csv", index=False)

# Mensual del sistema (para KPIs y la historia).
g = s.groupby("anio_mes").agg(
    intervalos=("fila", "size"),
    intervalos_con_congestion=("hay_congestion", "sum"),
    cmg_ref_prom=("cmg_ref_santa_rosa", "mean"),
    cmg_prom_barras=("cmg_prom", "mean"),
    cong_abs_prom=("cong_abs_prom", "mean"),
    pct_barras_cong_prom=("pct_barras_cong", "mean"),
).reset_index()
g["pct_intervalos_congestion"] = g["intervalos_con_congestion"] / g["intervalos"] * 100
g["horas_con_congestion"] = g["intervalos_con_congestion"] / 2
g["fecha_mes"] = pd.to_datetime(g["anio_mes"] + "-01")
g.to_csv(OUT / "cmg_mensual_sistema.csv", index=False)

h = pd.read_csv(RAW / "cmg_horario_barras_clave.csv")
h["fecha_mes"] = pd.to_datetime(h["anio_mes"] + "-01")
h.to_csv(OUT / "cmg_horario_barras_clave.csv", index=False)

print("mensual barra:", m.shape, "| barras:", m["barra"].nunique(), "| meses:", m["anio_mes"].nunique())
print("intervalos:", s.shape, "| desfase fecha texto vs fila:", mismatch)
print("horario clave:", h.shape, "| barras clave:", h["barra"].nunique())
print(g[["anio_mes", "cmg_ref_prom", "pct_intervalos_congestion", "horas_con_congestion"]].iloc[::6].to_string(index=False))
