"""Limpia los eventos relevantes del COES 2020-2026.

Une la tabla HTML (id, texto completo) con el export Excel (columna Familia) por mes y posición,
validando el inicio a minuto. Clasifica con las mismas reglas del proyecto original (parse_rules.py),
aplicadas a la descripción (no se descargó el detalle libre de cada evento).
"""
from pathlib import Path
import re
import sys
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import parse_rules as pr  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data/raw/eventos", ROOT / "data/processed"

lista = pd.read_csv(RAW / "eventos_lista_2020_2026.csv", dtype=str)

# Export: líneas "tramo,COL="valor"|COL="valor"..."; la cabecera de datos es la fila con Empresa.
filas = []
for line in (RAW / "eventos_export_2020_2026.txt").read_text(encoding="utf-8").splitlines():
    tramo, _, resto = line.partition(",")
    celdas = dict(re.findall(r'([A-Z]+)="((?:[^"]|"")*)"', resto))
    filas.append({"tramo": tramo, **{k: v.replace('""', '"') for k, v in celdas.items()}})
ex = pd.DataFrame(filas)
ex = ex[ex["B"].notna() & ~ex["B"].isin(["Empresa", "FECHA DESDE:", "FECHA HASTA:"]) & ex["F"].notna()]
ex = ex.rename(columns={"B": "empresa_x", "D": "familia", "F": "inicio_x"})
ex["pos"] = ex.groupby("tramo").cumcount()

lista["pos"] = lista.groupby("tramo").cumcount()
ev = lista.merge(ex[["tramo", "pos", "familia", "inicio_x"]], on=["tramo", "pos"], how="left")
ok = ev["inicio"].str[:16] == ev["inicio_x"].str[:16]
print("calce lista-export por posición:", f"{ok.mean():.1%}", "| filas:", len(ev))
ev.loc[~ok, "familia"] = pd.NA

FMT = "%d/%m/%Y %H:%M:%S"
ev["inicio"] = pd.to_datetime(ev["inicio"], format=FMT, errors="coerce")
ev["final"] = pd.to_datetime(ev["final"], format=FMT, errors="coerce")
ev = ev.drop_duplicates(subset=["id"]).dropna(subset=["inicio"])
ev["duracion_min"] = (ev["final"] - ev["inicio"]).dt.total_seconds() / 60
ev.loc[ev["duracion_min"] < 0, "duracion_min"] = pd.NA
ev["tipo_evento"] = ev["descripcion"].map(pr.parse_tipo_evento)
ev["tecnologia"] = [pr.parse_tecnologia(u, f) for u, f in zip(ev["ubicacion"], ev["familia"])]
ev["kv"] = [pr.parse_kv(d, u) for d, u in zip(ev["descripcion"], ev["ubicacion"])]
ev["causa"] = [pr.parse_causa(d, d) for d in ev["descripcion"]]
ev["equipo_id"] = [pr.equipo_id(u, e) for u, e in zip(ev["ubicacion"], ev["equipo"])]
ev["es_falla"] = ev["tipo_evento"].isin(["desconexión", "recierre"])
ev["anio"] = ev["inicio"].dt.year
ev = ev.drop(columns=["inicio_x", "pagina", "pos"])
ev.to_csv(OUT / "eventos_2020_2026.csv", index=False)
print(ev.groupby("anio").agg(eventos=("id", "size"), fallas=("es_falla", "sum")).to_string())
print(ev["tecnologia"].value_counts().to_dict())
print("kV nulo:", f"{ev['kv'].isna().mean():.0%}", "| causa nula:", f"{ev['causa'].isna().mean():.0%}")
