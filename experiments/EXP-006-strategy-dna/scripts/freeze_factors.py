"""Congela factores/benchmarks desde el Release data-2026-12-02 (data-raw.tar.gz, extraído por el usuario del script).
Uso: python3 -I freeze_factors.py <dir_raw_extraido> <out_dir>   (requiere pyarrow)
Salida: factors_daily.csv.gz (adj_close de SPY IWM VLUE MTUM QUAL USMV EFA QQQ; close de VIX; DTB3 en %) + manifest_factors.json"""
import gzip, hashlib, json, sys, os
import pandas as pd

PX = ["SPY", "IWM", "VLUE", "MTUM", "QUAL", "USMV", "EFA", "QQQ"]

def main(raw, out):
    os.makedirs(out, exist_ok=True)
    cols, man = {}, {}
    for n in PX + ["VIX", "DTB3"]:
        p = os.path.join(raw, n + ".parquet")
        d = pd.read_parquet(p)
        s = d["value"] if n == "DTB3" else d["close" if n == "VIX" else "adj_close"]
        s.index = pd.to_datetime(s.index)
        cols[n] = s
        man[n] = {"source_sha256": hashlib.sha256(open(p, "rb").read()).hexdigest(), "rows": int(len(s)), "first": str(s.index[0].date()), "last": str(s.index[-1].date()),
                  "field": "value" if n == "DTB3" else ("close" if n == "VIX" else "adj_close")}
    df = pd.DataFrame(cols).sort_index()
    df.index.name = "date"
    path = os.path.join(out, "factors_daily.csv.gz")
    with gzip.GzipFile(path, "wb", mtime=0) as g:
        g.write(df.to_csv().encode())
    json.dump({"release_tag": "data-2026-12-02", "series": man, "csv_gz_sha256": hashlib.sha256(open(path, "rb").read()).hexdigest(), "rows": int(len(df))},
              open(os.path.join(out, "manifest_factors.json"), "w"), indent=1)
    print(df.shape, df.index[0], df.index[-1])

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
