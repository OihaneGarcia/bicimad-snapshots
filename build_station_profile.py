"""
build_station_profile.py  (S&DAI, tarea 4)

Lee TODOS los CSV de data/ (station_id, ts, free_bikes, empty_slots), quita
duplicados y resume cada estacion por tipo de dia y hora local de Madrid.
Salida: station_profile.csv (pequeno, ~32k filas) -> se carga en madrid.db.

Pensado para ejecutarse en GitHub Actions: los snapshots no salen de GitHub.
Uso local (opcional):  python build_station_profile.py
"""
from pathlib import Path

import pandas as pd

DATA = Path("data")
OUT = Path("station_profile.csv")
TZ = "Europe/Madrid"
# Festivos (nacionales, Comunidad y Madrid capital) que caen en el periodo; cuentan como finde
FESTIVOS = {"2026-11-09", "2026-12-07", "2026-12-08", "2026-12-25", "2027-01-01", "2027-01-06"}

csvs = sorted(DATA.glob("*.csv"))
if not csvs:
    raise SystemExit("No hay CSV en data/")
df = pd.concat((pd.read_csv(c, dtype={"station_id": str}) for c in csvs), ignore_index=True)
n_bruto = len(df)
df = df.drop_duplicates(subset=["station_id", "ts"])

# ts -> hora local de Madrid (si ts no trae zona horaria se asume UTC)
t = pd.to_datetime(df["ts"], utc=True, format="mixed").dt.tz_convert(TZ)
df["fecha"] = t.dt.strftime("%Y-%m-%d")
df["hora"] = t.dt.hour
finde = (t.dt.dayofweek >= 5) | df["fecha"].isin(FESTIVOS)
df["tipo_dia"] = finde.map({True: "finde", False: "laborable"})

df["hay_bici"] = df["free_bikes"] >= 1
df["hay_hueco"] = df["empty_slots"] >= 1

g = df.groupby(["station_id", "tipo_dia", "hora"])
prof = g.agg(
    n=("free_bikes", "size"),
    bicis_media=("free_bikes", "mean"),
    bicis_p10=("free_bikes", lambda s: s.quantile(0.10)),
    huecos_media=("empty_slots", "mean"),
    huecos_p10=("empty_slots", lambda s: s.quantile(0.10)),
    p_bici=("hay_bici", "mean"),
    p_hueco=("hay_hueco", "mean"),
).reset_index().round(3)

prof.to_csv(OUT, index=False)
print(f"CSV leidos: {len(csvs)} | filas: {n_bruto} -> {len(df)} sin duplicados")
print(f"Periodo: {df['fecha'].min()} a {df['fecha'].max()} | estaciones: {df['station_id'].nunique()}")
print(f"station_profile.csv: {len(prof)} filas | n medio por celda: {prof['n'].mean():.1f}")
