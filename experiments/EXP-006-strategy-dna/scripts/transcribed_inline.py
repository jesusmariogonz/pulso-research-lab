"""Respuestas que la herramienta devolvió EN LÍNEA (no se guardaron como archivo),
transcritas a mano desde la salida de la herramienta. NO son byte-idénticas a la
respuesta de la API: se marcan provenance=transcribed_inline en el manifiesto.
Campos constantes en las 40 posiciones de KeshavLohiya (verificado en la salida):
isBuy=true, leverage=1, socialTradeId=0, parentPositionId=0, trailingStopLoss=false.
Uso: python3 -I transcribed_inline.py <out_dir>
"""
import json, sys, hashlib, os
# [positionId, openTimestamp, openRate, instrumentId, takeProfitRate, stopLossRate, investmentPct, netProfit]
K = [
[3536535050,"2026-08-07T07:57:20.19Z",252.2327,2122,0.0,0.0001,4.204057,2.330833],
[3315163002,"2026-02-13T16:09:28.85Z",648.885,1003,0.0,0.0001,3.502652,-0.728151],
[3637943602,"2026-11-16T20:35:43.357Z",45.2559,6705,0.0,0.0001,3.503381,7.7208],
[3638531352,"2026-11-17T15:11:57.523Z",154.57,1137,1700.27,0.0001,3.502477,-1.986112],
[3403573254,"2026-04-14T17:59:15.557Z",26.3891,6678,0.0,0.0001,1.401303,16.904592],
[3536527055,"2026-08-07T07:56:04.743Z",249.6,2122,0.0,0.0001,1.401352,3.41],
[3557049905,"2026-08-26T07:39:19.37Z",4974.0,2653,0.0,0.01,1.401247,-10.178263],
[3626817305,"2026-11-05T08:04:34.213Z",191.39,11230,0.0,0.01,1.401352,-0.273],
[3628679056,"2026-11-05T17:32:10.373Z",45.9359,6705,505.29,0.0001,0.993517,6.126493],
[3557044808,"2026-08-26T07:37:51.69Z",4974.0,2653,0.0,0.01,1.401352,-10.1845],
[3228458509,"2025-12-16T11:53:29.057Z",167.2,11230,1839.2,0.01,1.401352,14.5035],
[3275668859,"2026-01-22T13:30:45.21Z",174.73,11230,0.0,0.01,1.051014,9.675333],
[3228459910,"2025-12-16T11:54:32.763Z",167.4,11230,1839.2,0.01,1.401352,14.3665],
[3504227160,"2026-07-01T16:35:38.887Z",25.4394,6678,0.0,0.0001,1.401317,21.268532],
[3575951160,"2026-09-11T11:43:49.88Z",271.0,2122,0.0,0.0001,1.664281,-5.14388],
[3617922311,"2026-10-29T13:38:05.67Z",278.5684,1002,3064.25,0.0001,7.004204,3.349823],
[3333486913,"2026-02-27T15:12:26.623Z",646.9599,1003,0.0,0.0001,3.500024,-0.432815],
[3559385213,"2026-08-27T08:17:39.79Z",4938.0,2653,0.0,0.01,1.401352,-9.2305],
[3360169965,"2026-03-10T16:36:04.677Z",53.11,4257,0.0,0.0001,7.006761,5.4415],
[3403555065,"2026-04-14T17:43:23.397Z",26.38,6678,0.0,0.0001,0.495357,16.944142],
[3589511515,"2026-09-28T13:51:15.207Z",67.8956,1186,0.0,0.0001,6.993203,-2.71826],
[3626405165,"2026-11-04T16:48:53.033Z",11.7299,8829,0.0,0.0001,1.401338,11.083611],
[3623704568,"2026-11-02T20:50:00.34Z",13.0,8829,0.0,0.0001,1.400273,0.230678],
[3400742920,"2026-04-13T13:47:53.103Z",70.53,1186,775.83,0.0001,3.503381,-6.352],
[3207078672,"2025-11-24T12:18:23.46Z",170.0,11230,0.0,0.01,1.401352,15.4985],
[3206967474,"2025-11-24T10:38:23.807Z",171.6,11230,0.0,0.01,1.398094,14.439071],
[3504233825,"2026-07-01T16:38:36.347Z",25.4766,6678,0.0,0.0001,1.401163,21.091347],
[3646745775,"2026-11-24T16:27:34.983Z",48.0794,6705,528.55,0.0001,3.503381,1.3948],
[3623694078,"2026-11-02T20:43:24.437Z",13.06,8829,0.0,0.0001,0.214708,-0.228437],
[3623716382,"2026-11-02T20:50:58.577Z",12.9785,8829,0.0,0.0001,1.264069,0.39688],
[3403549585,"2026-04-14T17:42:31.027Z",26.3697,6678,0.0,0.0001,0.871634,16.99049],
[3536530985,"2026-08-07T07:56:37.253Z",251.1072,2122,0.0,0.0001,3.503381,2.7894],
[3206759337,"2025-11-24T08:50:27.537Z",173.0,11230,0.0,0.01,1.401352,13.4695],
[3326121389,"2026-02-23T17:14:13.59Z",70.8673,1186,0.0,0.0001,3.503381,-6.7976],
[3504222939,"2026-07-01T16:34:31.453Z",25.4846,6678,0.0,0.0001,1.401058,21.053421],
[3557054490,"2026-08-26T07:42:20.083Z",5005.83,2653,0.0,0.01,1.401352,-10.749],
[3623710443,"2026-11-02T20:50:33.997Z",12.9784,8829,0.0,0.0001,1.401177,0.39755],
[3275632844,"2026-01-22T12:32:39.757Z",173.6,11230,0.0,0.01,1.051014,10.249333],
[3611623346,"2026-10-21T16:03:57.31Z",710.8676,1003,7819.54,0.0001,7.005458,-9.383945],
[3405635749,"2026-04-16T13:40:56.203Z",77.8098,1186,0.0,0.0001,3.503374,-15.11343],
]
live = {'realizedCreditPct':3.436151,'unrealizedCreditPct':3.389214,'socialTrades':[],'positions':[
 {'positionId':p,'openTimestamp':t,'openRate':r,'instrumentId':i,'isBuy':True,'leverage':1,
  'takeProfitRate':tp,'stopLossRate':sl,'socialTradeId':0,'parentPositionId':0,'investmentPct':inv,
  'netProfit':npf,'trailingStopLoss':False} for p,t,r,i,tp,sl,inv,npf in K]}
# resumen de perfil (periodo LastTwoYears), solo campos usados; fracciones salvo winRatio
prof = {
 'KeshavLohiya': dict(type='trader',subType='pi-elite-pro',aumValue=19206747,gain=0.95449996,annualizedReturn=0.1442,winRatio=76.92,peakToValley=-27.24,riskScore=4,copiers=6639,trades=130,totalTradedInstruments=36,longPositionsPct=100.0,weeksSinceRegistration=686),
 'thomaspj': dict(type='trader',subType='pi-certified',aumValue=130730721,gain=0.090500005,annualizedReturn=0.24069999,winRatio=49.82,peakToValley=-30.02,riskScore=5,copiers=22427,trades=2238,totalTradedInstruments=45,longPositionsPct=100.0,weeksSinceRegistration=364),
 'Momentum-LS': dict(type='smart-portfolio',subType='top-traders',aumValue=14395986,gain=0.3026,annualizedReturn=0.098500006,winRatio=53.45,peakToValley=-22.55,riskScore=4,copiers=1461,trades=4223,totalTradedInstruments=504,longPositionsPct=74.68,weeksSinceRegistration=193),
 'TheDividendFund': dict(type='trader',subType='pi-elite-pro',aumValue=3176504,gain=0.2165,annualizedReturn=0.1506,winRatio=45.77,peakToValley=-18.08,riskScore=3,copiers=1191,trades=1313,totalTradedInstruments=121,longPositionsPct=100.0,weeksSinceRegistration=227),
}
def main(out):
    os.makedirs(out, exist_ok=True)
    res = {}
    for name, obj in (('KeshavLohiya__portfolio_live.json', live), ('profile_summary_LastTwoYears__selected_fields.json', prof)):
        b = json.dumps(obj, indent=1, sort_keys=True).encode()
        open(os.path.join(out, name), 'wb').write(b)
        res[name] = {'sha256': hashlib.sha256(b).hexdigest(), 'provenance': 'transcribed_inline', 'fetched_utc_approx': '2026-12-02T21:59'}
    json.dump(res, open(os.path.join(out, 'manifest_transcribed.json'), 'w'), indent=1, sort_keys=True)
if __name__ == '__main__':
    main(sys.argv[1])
