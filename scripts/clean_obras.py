"""Limpia las listas COES de obras: integración de transmisión (2015-2026) y operación comercial
de centrales de generación (2001-2026). Salidas en data/processed/."""
from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data/raw/obras", ROOT / "data/processed"


def tabla(path: Path, ancla: str) -> pd.DataFrame:
    d = pd.read_excel(path, header=None)
    i = d.index[d.apply(lambda r: r.astype(str).str.contains(ancla, case=False).any(), axis=1)][0]
    cols = [re.sub(r"\s+", " ", str(c)).strip() for c in d.iloc[i]]
    t = d.iloc[i + 1:].copy()
    t.columns = cols
    return t.loc[:, [c for c in cols if c != "nan"]]


t = tabla(RAW / "integracion_transmision_2015_2026.xlsx", "EMPRESA")
t = t.rename(columns={"EMPRESA": "empresa", "PROYECTO": "proyecto",
                      "FECHA DE INTEGRACIÓN": "fecha_integracion", "OBSERVACIONES": "observaciones"})
t["fecha_integracion"] = pd.to_datetime(t["fecha_integracion"], errors="coerce")
t = t.dropna(subset=["proyecto", "fecha_integracion"])
t["tension_kv_max"] = t["proyecto"].str.findall(r"(\d{2,3})\s*[kK][vV]").apply(
    lambda x: max(map(int, x)) if x else None)
t["anio"] = t["fecha_integracion"].dt.year
t.to_csv(OUT / "obras_integracion_transmision.csv", index=False)

g = tabla(RAW / "OC_centrales_generacion_2001_2026.xlsx", "EMPRESA")
g.columns = ["empresa", "tipo_generacion", "central", "unidad", "tecnologia", "recurso",
             "fecha_oc", "potencia_mw", "observaciones"][: len(g.columns)]
g["fecha_oc"] = pd.to_datetime(g["fecha_oc"], errors="coerce")
g["potencia_mw"] = pd.to_numeric(g["potencia_mw"], errors="coerce")
g = g.dropna(subset=["central", "fecha_oc"])
import unicodedata
norm = lambda s: unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper().strip()
g["tipo_generacion"] = g["tipo_generacion"].map(norm).replace({"HIDORELECTRICA": "HIDROELECTRICA", "EOLICO": "EOLICA"})
g["es_retiro"] = g["observaciones"].astype(str).str.contains("conclu|retiro", case=False)
g["anio"] = g["fecha_oc"].dt.year
g.to_csv(OUT / "obras_operacion_comercial_generacion.csv", index=False)

print("transmisión:", t.shape, t["anio"].value_counts().sort_index().to_dict())
print("generación:", g.shape)
print(g[g["anio"] >= 2020].groupby(["anio", "tipo_generacion"])["potencia_mw"].sum().round(1).unstack(fill_value=0).to_string())
