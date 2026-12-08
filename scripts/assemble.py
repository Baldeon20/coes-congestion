"""Une los trozos de _chunks/<nombre>.* (gzip partido) en data/raw/... y descomprime.
Uso: python scripts/assemble.py <nombre> <destino_relativo> <n_esperado>"""
import sys, gzip, pathlib
root = pathlib.Path(__file__).resolve().parents[1]
name, dest, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
parts = sorted((root / "_chunks").glob(f"{name}.*"))
idx = [int(p.suffix[1:]) for p in parts]
missing = sorted(set(range(n)) - set(idx))
if missing:
    sys.exit(f"faltan trozos {missing[:20]} (total faltantes {len(missing)})")
data = b"".join(p.read_bytes() for p in parts)
out = root / dest
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(gzip.decompress(data))
print(out, out.stat().st_size, "bytes")
