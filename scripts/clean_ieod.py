"""Limpia la demanda por área (IEOD) y el registro diario de congestiones, y estima el costo de la congestión
para la demanda de cada zona.

Costo estimado de congestión (S/) = Σ_mes,hora  componente de congestión promedio en la barra representativa de la
zona (S/./MWh) × energía demandada por la zona en ese mes y hora (MWh). Barras representativas: Norte = Trujillo 220,
Centro = Santa Rosa 220 (Lima), Sur = Socabaya 220 (Arequipa). Es una aproximación: usa promedios por mes y hora,
no el valor exacto de cada media hora, y una barra por zona.
"""
from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, P = ROOT / "data/raw/ieod", ROOT / "data/processed"
REP = {"NORTE": "TRUJILLO 220", "CENTRO": "SANTA ROSA 220", "SUR": "SOCABAYA 220"}

d = pd.read_csv(RAW / "ieod_demanda_areas_30min.csv", dtype=str).melt(
    id_vars=["fecha", "hora_txt"], value_vars=["SEIN", "NORTE", "CENTRO", "SUR"], var_name="col", value_name="valor")
num = pd.to_numeric(d["hora_txt"], errors="coerce")
txt = d["hora_txt"].str.extract(r"^(\d{1,2}):(\d{2})")
minutos = (num * 24 * 60).round()
minutos = minutos.fillna(pd.to_numeric(txt[0], errors="coerce") * 60 + pd.to_numeric(txt[1], errors="coerce"))
d["min_fin"] = minutos.replace(1439, 1440)
d["valor"] = pd.to_numeric(d["valor"], errors="coerce")
d = d.dropna(subset=["min_fin", "valor"])
d = d[(d["min_fin"] > 0) & (d["min_fin"] <= 1440) & (d["min_fin"] % 30 == 0)]
d["fin"] = pd.to_datetime(d["fecha"]) + pd.to_timedelta(d["min_fin"], unit="min")
w = d.pivot_table(index="fin", columns="col", values="valor", aggfunc="first").reset_index()
w["inicio"] = w["fin"] - pd.Timedelta(minutes=30)
w = w[["inicio", "fin", "SEIN", "NORTE", "CENTRO", "SUR"]].sort_values("inicio")
w.to_csv(P / "demanda_areas_30min.csv", index=False)

dias = w["inicio"].dt.normalize().value_counts()
print("intervalos:", len(w), "| días:", dias.size, "| días incompletos (<48):", (dias < 48).sum())
print("chequeo SEIN ≈ N+C+S:", f"{((w['NORTE'] + w['CENTRO'] + w['SUR']) / w['SEIN']).median():.3f}")

# energía por zona, mes y hora (MWh)
w["anio_mes"] = w["inicio"].dt.strftime("%Y-%m")
w["hora"] = w["inicio"].dt.hour
e = (w.melt(id_vars=["anio_mes", "hora"], value_vars=["NORTE", "CENTRO", "SUR"], var_name="zona", value_name="mw")
     .groupby(["anio_mes", "hora", "zona"], as_index=False)["mw"].sum())
e["energia_mwh"] = e["mw"] * 0.5
h = pd.read_csv(P / "cmg_horario_barras_clave.csv")
rows = []
for zona, barra in REP.items():
    x = e[e["zona"] == zona].merge(h[h["barra"] == barra][["anio_mes", "hora", "cong_prom", "cmg_prom"]],
                                   on=["anio_mes", "hora"], how="inner")
    x["barra_ref"] = barra
    rows.append(x)
c = pd.concat(rows)
c["costo_cong_soles"] = c["cong_prom"] * c["energia_mwh"]
c["costo_energia_soles"] = c["cmg_prom"] * c["energia_mwh"]
mes = c.groupby(["anio_mes", "zona", "barra_ref"], as_index=False).agg(
    energia_mwh=("energia_mwh", "sum"), costo_cong_soles=("costo_cong_soles", "sum"),
    costo_energia_soles=("costo_energia_soles", "sum"))
mes["fecha_mes"] = pd.to_datetime(mes["anio_mes"] + "-01")
mes["zona"] = mes["zona"].str.capitalize()
mes.to_csv(P / "pbi_costo_congestion_zona.csv", index=False)
y = mes.assign(anio=mes["anio_mes"].str[:4]).pivot_table(index="anio", columns="zona", values="costo_cong_soles",
                                                          aggfunc="sum") / 1e6
print("costo de congestión estimado (millones S/):\n", y.round(1).to_string())

# registro de congestiones (formato nuevo del IEOD)
cg = pd.read_csv(RAW / "ieod_congestiones.csv", dtype=str)
NOMBRES = {"B": "ubicacion", "C": "empresa", "D": "instalacion", "E": "inicio", "F": "final",
           "G": "unidades_limitadas", "H": "observaciones"}
reg = []
for _, r in cg.iterrows():
    campos = dict(re.findall(r"([A-Z]+)=(.*?)(?= \| [A-Z]+=|$)", str(r["valores"])))
    reg.append({"fecha": r["fecha"], **{NOMBRES.get(k, k): v for k, v in campos.items()}})
reg = pd.DataFrame(reg)
reg.to_csv(P / "registro_congestiones.csv", index=False)
print("registro de congestiones:", reg.shape, "| desde", reg["fecha"].min() if len(reg) else "-")
