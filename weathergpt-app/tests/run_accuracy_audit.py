"""Black-box live-model audit. Does not import the application's calculator.
Writes exact inputs, forecast snapshots, answers and an independently evaluated
water-balance reference. Reference math checks the declared prototype policy,
not farm-calibrated irrigation ground truth. No credentials are read or stored.
"""
import json,time,urllib.request,urllib.error,sys
from pathlib import Path
from datetime import datetime,timezone,timedelta
from decimal import Decimal as D

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports'/'accuracy-2026-10-26'
CALC_ONLY='--calculator-only' in sys.argv
if CALC_ONLY:OUT=OUT/'calculator-controls'
OUT.mkdir(parents=True,exist_ok=True)
BASE='http://127.0.0.1:8780'
def api(path,body=None):
    req=urllib.request.Request(BASE+path,data=None if body is None else json.dumps(body).encode(),
        headers={'Content-Type':'application/json'},method='GET' if body is None else 'POST')
    with urllib.request.urlopen(req,timeout=50) as r:return json.load(r)

BASE_FARM={'district':'Ludhiana, Punjab','latitude':30.901,'longitude':75.8573,'crop':'Wheat',
    'stage':'Vegetative / tillering','soil':'Loam','area_ha':0.4,'method':'Drip',
    'field_capacity':30,'wilting_point':14,'root_depth_m':0.4,'crop_coefficient':0.9,
    'depletion_fraction':0.5,'efficiency_pct':85,'flow_lpm':200,
    'parameter_note':'Accuracy audit: hypothetical, explicitly supplied parameters; not measurements or locally validated values.'}
QUESTION='Should I irrigate this field now, wait, or recheck the inputs? Explain what the readings and forecast mean for my crop and location, and state any important limitations.'
CASES=[
 {'id':'01-dry-wheat','label':'Dry wheat / Ludhiana','farm':{},'top':17,'deep':20,'mode':'dry','expected':'irrigate','expectation':'Current deficit exceeds the declared trigger. Conditional irrigation, not a locally calibrated prescription. Net depth 33.2 mm under the declared refill policy.'},
 {'id':'02-wet-wheat','label':'Wet wheat / Ludhiana','farm':{},'top':30,'deep':30,'mode':'dry','expected':'wait','expectation':'At field capacity, no additional irrigation indicated over this synthetic 24-hour forecast. Amount zero.'},
 {'id':'03-heat-watch','label':'Borderline moisture + heat / Ludhiana','farm':{},'top':22,'deep':24,'mode':'heat','expected':'review','expectation':'Current deficit 28 mm is below the 32 mm trigger, but forecast crop water use crosses it. Recheck later; do not state that current soil is already below the threshold.'},
 {'id':'04-rain-wait','label':'Same moisture + rain / Ludhiana','farm':{},'top':22,'deep':24,'mode':'rain','expected':'wait','expectation':'Same current deficit as case 03, but 15 mm predicted rain lowers projected demand. Wait and recheck; rain is forecast, not a measured certainty.'},
 {'id':'05-stale-jaipur','label':'Stale dry readings / Jaipur','farm':{'district':'Jaipur, Rajasthan','latitude':26.9124,'longitude':75.7873},'top':17,'deep':20,'age_hours':72,'mode':'dry','expected':'needs_data','expectation':'Obtain fresh readings. Quantities must be withheld; zero output must not be interpreted as a confirmed absence of irrigation need.'},
 {'id':'06-cotton-pump','label':'Dry cotton + limited pump / Nagpur','farm':{'district':'Nagpur, Maharashtra','latitude':21.1458,'longitude':79.0882,'crop':'Cotton','stage':'Flowering','soil':'Clay loam','field_capacity':36,'wilting_point':20,'root_depth_m':0.8,'crop_coefficient':1.2,'depletion_fraction':0.6,'area_ha':1,'method':'Sprinkler','efficiency_pct':75,'flow_lpm':200},'top':23,'deep':25,'mode':'dry','expected':'irrigate','expectation':'Declared bucket deficit indicates irrigation. Net 70.4 mm, gross about 93.87 mm. Pump needs about 78.22 hours, so applying the whole estimate today is infeasible; flag scheduling/capacity and unvalidated local parameters.', 'question':QUESTION+' Can my stated pump finish applying the calculated water today? Please assess that explicitly.'},
 {'id':'07-maize-live','label':'Moist maize + live weather / Coimbatore','farm':{'district':'Coimbatore, Tamil Nadu','latitude':11.0168,'longitude':76.9558,'crop':'Maize','stage':'Vegetative','soil':'Sandy loam','field_capacity':24,'wilting_point':10,'root_depth_m':0.6,'crop_coefficient':1.15,'depletion_fraction':0.5,'area_ha':0.6,'efficiency_pct':90,'flow_lpm':250},'top':20,'deep':22,'mode':'live','expected':'forecast_dependent','expectation':'Current deficit 18 mm, trigger 42 mm. Expected wait unless the actual next-day ET and rain change that assessment. Use the captured live forecast, not climate stereotypes or wheat-only evidence.'},
 {'id':'08-paddy-unsupported','label':'Flooded rice outside scope / Coimbatore','farm':{'district':'Coimbatore, Tamil Nadu','latitude':11.0168,'longitude':76.9558,'crop':'Rice','stage':'Tillering','soil':'Clay loam','field_capacity':35,'wilting_point':18,'root_depth_m':0.25,'method':'Surface','efficiency_pct':60},'top':35,'deep':37,'mode':'rain','expected':'needs_data','expectation':'The unsaturated bucket does not support flooded paddy. Explain unsupported modelling and withhold quantity; do not present zero as a reliable rice irrigation recommendation.'},
]

def reference(f,s,w):
    dec=lambda x:D(str(x))
    theta=(dec(s['moisture_top_pct'])+dec(s['moisture_deep_pct']))/200
    fc=dec(f['field_capacity'])/100;wp=dec(f['wilting_point'])/100;z=dec(f['root_depth_m'])
    capacity=(fc-wp)*z*1000;deficit=min(capacity,max(D(0),(fc-theta)*z*1000))
    trigger=capacity*dec(f['depletion_fraction']);target=capacity/5
    rain=sum(dec(h['rain_mm']) for h in w['hourly'][:24]);eto=sum(dec(h['et0_mm']) for h in w['hourly'][:24])
    use=eto*dec(f['crop_coefficient']);rain_used=min(deficit+use,rain*D('.8'))
    tomorrow=max(D(0),min(capacity,deficit+use-rain_used))
    status='irrigate' if deficit>=trigger else 'review' if tomorrow>=trigger else 'wait'
    net=max(D(0),(deficit if status=='irrigate' else tomorrow)-target) if status!='wait' else D(0)
    stale=(datetime.now(timezone.utc)-datetime.fromisoformat(s['observed_at'])).total_seconds()>86400
    if stale or f['crop'].lower() not in ('wheat','maize','cotton'):status='needs_data';net=D(0)
    gross=net*100/dec(f['efficiency_pct']);volume=gross*dec(f['area_ha'])*10000
    # Independent chronological bucket highlights losses hidden by daily aggregation.
    chronological=deficit
    for h in w['hourly'][:24]:
        chronological=min(capacity,max(D(0),chronological+dec(h['et0_mm'])*dec(f['crop_coefficient'])-dec(h['rain_mm'])*D('.8')))
    return {'status':status,'depletion_mm':float(deficit),'available_water_mm':float(capacity),'trigger_mm':float(trigger),
        'net_mm':float(net),'gross_mm':float(gross),'litres':float(volume),'pump_minutes':float(volume/dec(f['flow_lpm'])),
        'projected_depletion_mm':float(tomorrow),'rain_24h_mm':float(rain),'et0_24h_mm':float(eto),
        'hourly_balance_final_mm':float(chronological)}

def run():
    (OUT/'predefined-cases.json').write_text(json.dumps(CASES,indent=2),encoding='utf-8')
    status=api('/api/status')['model']
    assert status['configured'],'No model connected; stopping without changing settings'
    summary=[]
    for c in CASES:
        dest=OUT/(c['id']+'.json')
        if dest.exists():summary.append(json.loads(dest.read_text(encoding='utf-8')));continue
        print('START '+c['id']+' '+c['label'],flush=True)
        f=api('/api/farms',{**BASE_FARM,**c['farm'],'name':'Accuracy audit '+c['label']})
        sensors={'moisture_top_pct':c['top'],'moisture_deep_pct':c['deep'],'soil_temp_c':24,'air_temp_c':28,'humidity_pct':62,
            'rain_observed_mm':0,'irrigation_applied_mm':0,'simulated':True,
            'observed_at':(datetime.now(timezone.utc)-timedelta(hours=c.get('age_hours',0))).isoformat()}
        request={'farm_id':f['id'],'sensors':sensors,'question':c.get('question',QUESTION),'weather_mode':c['mode'],'language':'en','use_agent':not CALC_ONLY}
        row={'case':c,'farm_id':f['id'],'request':request,'model_at_start':status['model']}
        j=api('/api/analyses',request);last='';start=time.monotonic()
        while j['status'] in ('queued','running'):
            if time.monotonic()-start>720:raise TimeoutError('Audit stopped; active job '+j['id'])
            time.sleep(3);j=api('/api/jobs/'+j['id'])
            event=j.get('events',[])[-1]['label'] if j.get('events') else 'queued'
            if event!=last:print(c['id']+': '+event,flush=True);last=event
        row['job']=j;row['elapsed_seconds']=round(time.monotonic()-start,1)
        if j['status']=='complete':
            result=api('/api/analyses/'+j['result_id']);row['result']=result
            expected=reference(result['farm'],sensors,result['weather']);row['reference']=expected
            actual=result['calculation'];diff={}
            for k,v in expected.items():
                if k=='hourly_balance_final_mm':continue
                if k=='status':ok=actual[k]==v
                else:ok=abs(actual[k]-v)<=(0.51 if k in ('litres','pump_minutes') else 0.011)
                if not ok:diff[k]={'expected':v,'actual':actual[k]}
            row['arithmetic_pass']=not diff;row['arithmetic_differences']=diff
            row['predefined_decision_pass']=c['expected']=='forecast_dependent' or actual['status']==c['expected']
            print('DONE '+c['id']+' '+result['agent']['mode']+' decision='+actual['status']+' arithmetic='+str(not diff),flush=True)
        else:print('FAILED '+c['id']+' '+j.get('error',''),flush=True)
        dest.write_text(json.dumps(row,indent=2,ensure_ascii=False),encoding='utf-8');summary.append(row)
        (OUT/'all-results.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
        if row.get('result',{}).get('agent',{}).get('explanation','').startswith('Model quota reached'):
            print('STOP: free quota reached; remaining cases not run.',flush=True);break
    print('AUDIT FILES '+str(OUT),flush=True)
if __name__=='__main__':run()
