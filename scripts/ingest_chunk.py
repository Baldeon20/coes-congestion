"""Recibe un trozo transferido desde el navegador (resultado de herramienta guardado en disco)
y lo deja en _chunks/<nombre>.<i>. Formato del texto: CHUNK|<nombre>|<i>|<n>|<base64 gzip>|PAD...
Uso: python scripts/ingest_chunk.py <archivo_resultado> [...]
"""
import json, sys, re, base64, pathlib
root = pathlib.Path(__file__).resolve().parents[1]
for f in sys.argv[1:]:
    raw = pathlib.Path(f).read_text()
    try:
        txt = json.loads(raw)[0]["text"]
    except Exception:
        txt = raw
    txt = txt.strip().strip('"')
    m = re.search(r"CHUNK\|([^|]+)\|(\d+)\|(\d+)\|([A-Za-z0-9+/=]+)\|", txt)
    if not m:
        print("SIN CHUNK en", f); continue
    name, i, n, b = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
    out = root / "_chunks" / f"{name}.{i:04d}"
    out.write_bytes(base64.b64decode(b))
    print(f"{name} {i+1}/{n} {out.stat().st_size} bytes")
