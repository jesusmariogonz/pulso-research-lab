"""Reconstruye data/manifest.json (SHA-256 de cada archivo de datos). Correr después de build_quality_report.py."""
import json, hashlib, glob, os
base = os.path.join(os.path.dirname(__file__), '..', 'data')
m = {}
for f in sorted(glob.glob(base + '/raw/*')) + [base + '/instrument_map.json', base + '/quality_report.md', base + '/price_coverage.md', base + '/prices/etoro_candles_1d.csv.gz', base + '/prices/manifest_prices.json', base + '/factors/factors_daily.csv.gz', base + '/factors/manifest_factors.json']:
    if f.endswith(('manifest_raw.json', 'manifest_transcribed.json')):
        continue
    m[os.path.relpath(f, base)] = hashlib.sha256(open(f, 'rb').read()).hexdigest()
raw = json.load(open(base + '/raw/manifest_raw.json')); tr = json.load(open(base + '/raw/manifest_transcribed.json'))
json.dump({'created': '2026-12-02', 'files_sha256': m, 'raw_detail': raw['files'], 'transcribed_detail': tr,
           'note': 'Etapa 1 EXP-006. Los archivos transcritos no son byte-idénticos a la API.'}, open(base + '/manifest.json', 'w'), indent=1, sort_keys=True)
