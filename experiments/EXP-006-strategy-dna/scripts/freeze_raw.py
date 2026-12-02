"""Congela las respuestas crudas de la API de eToro (etapa 1 de EXP-006).

Entrada: directorio con los archivos que la herramienta MCP guardó (campo `body`
es el JSON de eToro como string). Salida: data/raw/<nombre>.json.gz (el body
byte a byte, sin re-serializar) y data/manifest.json con SHA-256 del body y
de cada archivo, tamaño y hora de descarga (mtime del archivo fuente, UTC).
Uso: python3 -I freeze_raw.py <src_dir> <out_dir>
"""
import gzip, hashlib, json, sys, glob, os, datetime

# sufijo del archivo fuente -> (nombre, endpoint)
SRC = {
 '79cgtf': ('KeshavLohiya__assets_history', '/api/v2/portfolios/KeshavLohiya/assets/history?period=LastTwoYears'),
 'qapzad': ('thomaspj__assets_history', '/api/v2/portfolios/thomaspj/assets/history?period=LastTwoYears'),
 '6fscp0': ('Momentum-LS__assets_history', '/api/v2/portfolios/Momentum-LS/assets/history?period=LastTwoYears'),
 'my9ilw': ('TheDividendFund__assets_history', '/api/v2/portfolios/TheDividendFund/assets/history?period=LastTwoYears'),
 'by09yp': ('KeshavLohiya__gain_daily', '/api/v2/portfolios/KeshavLohiya/gain/daily?minDate=2024-01-01&maxDate=2026-12-02'),
 '442zow': ('thomaspj__gain_daily', '/api/v2/portfolios/thomaspj/gain/daily?minDate=2024-01-01&maxDate=2026-12-02'),
 '0981j7': ('Momentum-LS__gain_daily', '/api/v2/portfolios/Momentum-LS/gain/daily?minDate=2024-01-01&maxDate=2026-12-02'),
 'dle7eq': ('TheDividendFund__gain_daily', '/api/v2/portfolios/TheDividendFund/gain/daily?minDate=2024-01-01&maxDate=2026-12-02'),
 'fmnea3': ('mick_repo__assets_history', '/api/v2/portfolios/mick_repo/assets/history?period=LastTwoYears'),
 'eklrxk': ('mick_repo__portfolio_live', '/api/v1/user-info/people/mick_repo/portfolio/live'),
 '2fto2c': ('mick_repo__gain_daily', '/api/v2/portfolios/mick_repo/gain/daily?minDate=2024-01-01&maxDate=2026-12-02'),
 'yar05a': ('thomaspj__portfolio_live', '/api/v1/user-info/people/thomaspj/portfolio/live'),
 '31ug4a': ('Momentum-LS__portfolio_live', '/api/v1/user-info/people/Momentum-LS/portfolio/live'),
 'h2t489': ('TheDividendFund__portfolio_live', '/api/v1/user-info/people/TheDividendFund/portfolio/live'),
}

def main(src, out):
    os.makedirs(out, exist_ok=True)
    man = {'source': 'eToro Public API via MCP (read-only, OAuth)', 'files': {}}
    for suf, (name, ep) in SRC.items():
        f = glob.glob(os.path.join(src, f'*{suf}.txt'))[0]
        outer = json.loads(open(f).read())
        body = outer['body'].encode()
        json.loads(body)  # valida
        dst = os.path.join(out, name + '.json.gz')
        with gzip.GzipFile(dst, 'wb', mtime=0) as g:
            g.write(body)
        man['files'][name + '.json.gz'] = {
            'endpoint': ep, 'http_status': outer.get('statusCode'),
            'body_sha256': hashlib.sha256(body).hexdigest(),
            'file_sha256': hashlib.sha256(open(dst, 'rb').read()).hexdigest(),
            'body_bytes': len(body), 'provenance': 'byte_exact',
            'fetched_utc': datetime.datetime.fromtimestamp(os.path.getmtime(f), datetime.timezone.utc).isoformat(timespec='seconds')}
    json.dump(man, open(os.path.join(out, 'manifest_raw.json'), 'w'), indent=1, sort_keys=True)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
