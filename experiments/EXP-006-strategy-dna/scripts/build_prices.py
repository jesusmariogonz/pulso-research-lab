"""Consolida las velas diarias de eToro (GET /api/v1/market-data/instruments/{id}/history/candles/desc/OneDay/1000)
en data/prices/etoro_candles_1d.csv.gz y data/prices/manifest_prices.json (sha256 del body de cada instrumento).
Uso: python3 -I build_prices.py <dir_con_archivos_fuente> <out_dir>"""
import csv, glob, gzip, hashlib, json, os, sys, datetime

def main(src, out):
    os.makedirs(out, exist_ok=True)
    rows, man = [], {}
    for f in sorted(glob.glob(os.path.join(src, "mcp-etoro-*.txt"))):
        try:
            outer = json.loads(open(f).read()); body = outer["body"]; b = json.loads(body)
        except Exception:
            continue
        if not (isinstance(b, dict) and b.get("candles") and isinstance(b["candles"][0], dict) and "candles" in b["candles"][0]):
            continue
        cs = b["candles"][0]["candles"]
        iid = b["candles"][0]["instrumentId"]
        if iid in man:  # misma instrumento descargado dos veces: se conserva el primero y se avisa
            print("duplicado", iid); continue
        man[iid] = {"body_sha256": hashlib.sha256(body.encode()).hexdigest(), "n": len(cs),
                    "fetched_utc": datetime.datetime.fromtimestamp(os.path.getmtime(f), datetime.timezone.utc).isoformat(timespec="seconds"),
                    "interval": b.get("interval")}
        for c in cs:
            assert c["instrumentID"] == iid
            rows.append((iid, c["fromDate"][:10], c["open"], c["high"], c["low"], c["close"], c["volume"]))
    rows.sort(key=lambda r: (r[0], r[1]))
    with gzip.GzipFile(os.path.join(out, "etoro_candles_1d.csv.gz"), "wb", mtime=0) as g:
        w = csv.writer(__import__("io").TextIOWrapper(g, newline="", write_through=True))
        w.writerow(["instrumentId", "date", "open", "high", "low", "close", "volume"])
        w.writerows(rows)
    data = open(os.path.join(out, "etoro_candles_1d.csv.gz"), "rb").read()
    json.dump({"endpoint": "/api/v1/market-data/instruments/{id}/history/candles/desc/OneDay/1000", "instruments": {str(k): v for k, v in sorted(man.items())},
               "csv_gz_sha256": hashlib.sha256(data).hexdigest(), "rows": len(rows)}, open(os.path.join(out, "manifest_prices.json"), "w"), indent=1)
    print(len(man), "instrumentos", len(rows), "filas")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
