"""Chequeos de integridad de los datos limpios (correr después de los scripts de limpieza)."""
from pathlib import Path
import pandas as pd

P = Path(__file__).resolve().parents[1] / "data" / "processed"


def test_costos_marginales_completos():
    s = pd.read_csv(P / "cmg_intervalo_sistema.csv")
    assert s["anio_mes"].nunique() == 83                       # ene-2020 a nov-2026
    assert s.groupby("anio_mes")["fila"].max().between(1344, 1488).all()  # 28 a 31 días x 48
    assert s["cmg_ref_santa_rosa"].notna().mean() > 0.99


def test_sin_pseudo_barra_de_fecha():
    m = pd.read_csv(P / "cmg_mensual_barra.csv")
    assert not m["barra"].str.contains("MWh", case=False).any()


def test_demanda_cuadra_por_zonas():
    d = pd.read_csv(P / "demanda_areas_30min.csv")
    suma = d[["NORTE", "CENTRO", "SUR"]].sum(axis=1) / d["SEIN"]
    assert suma.median() > 0.99 and suma.median() < 1.01
    assert pd.to_datetime(d["inicio"]).dt.normalize().nunique() >= 2529


def test_energia_anual_razonable():
    c = pd.read_csv(P / "pbi_costo_congestion_zona.csv")
    anual = c.groupby(c["anio_mes"].str[:4])["energia_mwh"].sum() / 1e6
    assert anual.loc["2021":"2025"].between(45, 70).all()    # TWh por año del SEIN


def test_eventos_sin_duplicados():
    e = pd.read_csv(P / "eventos_2020_2026.csv")
    assert e["id"].is_unique and len(e) > 14000
