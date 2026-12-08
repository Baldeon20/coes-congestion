"""Agrega cmg_intervalo_barras_clave.csv (barras clave cada 30 min, salida del extractor 01) a promedios por mes,
hora del día y barra: data/raw/cmg/cmg_horario_barras_clave.csv. Solo hace falta si se reextrae con el navegador."""
from pathlib import Path
import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data/raw/cmg"
k = pd.read_csv(RAW / "cmg_intervalo_barras_clave.csv")
k["hora"] = ((k["fila"] - 1) % 48) // 2                      # fila 1 = 00:00-00:30
k["cong_abs"] = k["cong"].abs()
k["con_cong"] = k["cong_abs"] > 0.01
g = k.groupby(["anio_mes", "hora", "barra"]).agg(
    cmg_prom=("cmg", "mean"), cong_prom=("cong", "mean"), cong_abs_prom=("cong_abs", "mean"),
    pct_int_cong=("con_cong", "mean"), cmg_max=("cmg", "max"), n=("cmg", "size")).reset_index()
g["pct_int_cong"] *= 100
g.round(2).to_csv(RAW / "cmg_horario_barras_clave.csv", index=False)
print(g.shape)
