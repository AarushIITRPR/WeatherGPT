import asyncio,csv,io,json,os,uuid
import httpx
from contextlib import asynccontextmanager
from datetime import datetime,timezone
from pathlib import Path
from typing import Literal
from dotenv import load_dotenv
from fastapi import FastAPI,HTTPException,Request,Response
from fastapi.responses import JSONResponse,FileResponse
from fastapi.staticfiles import StaticFiles
from . import store,research,agent,credentials
from .models import Farm,Sensors,AnalyseRequest,SourceRequest,KeyRequest,ActivityRequest,ActivityUpdate,now
from .irrigation import calculate
from .speech import router as speech_router
from .weather import fetch_weather

ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/'.env')
JOBS={};TASKS=set();ANALYSIS_LOCK=asyncio.Lock()

@asynccontextmanager
async def lifespan(app):
    store.init();research.init()
    try:credentials.restore()
    except (OSError,ValueError,KeyError):
        agent.CONNECTION['credential_error']='The saved key could not be unlocked. Reconnect it in Settings on this Windows account.'
    yield
    for task in TASKS:task.cancel()

app=FastAPI(title='WeatherGPT',version='1.0.0',lifespan=lifespan)
app.include_router(speech_router)

@app.middleware('http')
async def local_guard(request,call_next):
    # Single-user localhost demo; reject cross-site writes and DNS-rebinding hostnames.
    host=request.headers.get('host','').split(':')[0]
    if host not in ('127.0.0.1','localhost','testserver'):
        return JSONResponse({'detail':'This prototype is bound to localhost.'},400)
    if request.method not in ('GET','HEAD','OPTIONS'):
        origin=request.headers.get('origin')
        expected=f'{request.url.scheme}://{request.headers.get("host")}'
        if origin and origin!=expected:return JSONResponse({'detail':'Cross-origin writes are disabled.'},403)
        if request.headers.get('sec-fetch-site')=='cross-site':return JSONResponse({'detail':'Cross-site request blocked.'},403)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'"
    return response

def farm_get(id):
    item=store.get(id,'farm')
    if not item:raise HTTPException(404,'Farm not found.')
    return Farm(**{k:v for k,v in item.items() if k not in ('id','created_at')})

@app.get('/api/status')
def status():return {'status':'ok','model':agent.config(),'storage':'SQLite · local single-user prototype','version':'1.0.0'}

@app.post('/api/settings/key')
def set_key(body:KeyRequest):
    if body.provider=='nvidia':
        if body.model!=agent.NVIDIA_MODEL:raise HTTPException(422,'Select NVIDIA Nemotron 3 Super 120B.')
    elif body.provider=='groq':
        if body.model!=agent.GROQ_MODEL:raise HTTPException(422,'The Groq integration uses openai/gpt-oss-120b.')
    else:
        if body.model not in ('auto-free',*agent.FREE_MODELS):
            raise HTTPException(422,'Choose automatic selection or a supported free-tier model.')
    try:credentials.save(body.provider,body.model,body.api_key.strip())
    except (OSError,ValueError):raise HTTPException(500,'Windows could not save the encrypted key. The connection was not changed.')
    if body.provider=='gemini':os.environ['GEMINI_MODEL']=body.model
    os.environ[credentials.KEY_NAMES[body.provider]]=body.api_key.strip()
    agent.CONNECTION.clear()
    agent.CONNECTION.update(verified=False,available_models=[])
    os.environ['MODEL_PROVIDER']=body.provider
    return {'saved':'windows-encrypted','model':agent.config()}

@app.delete('/api/settings/key')
def clear_key():
    credentials.clear()
    agent.CONNECTION.clear()
    agent.CONNECTION.update(verified=False,available_models=[])
    return {'cleared':True}

@app.post('/api/settings/test')
async def test_model():
    try:return await agent.test_connection()
    except httpx.TimeoutException:
        raise HTTPException(504,'The model provider did not respond within the time limit. The key is saved, but model generation is not verified. Retry shortly.')
    except httpx.RequestError:
        raise HTTPException(502,'Could not reach the model provider. The key remains saved; check your connection and retry.')
    except Exception as exc:
        message=str(exc) if isinstance(exc,agent.ModelError) else 'Connection failed. Check network and provider availability.'
        raise HTTPException(503,message)

@app.get('/api/farms')
def farms():return store.listing('farm')

@app.post('/api/farms')
def new_farm(body:Farm):return store.save('farm',body.model_dump())

@app.put('/api/farms/{id}')
def update_farm(id:str,body:Farm):
    farm_get(id)
    return store.save('farm',body.model_dump(),id=id)

@app.delete('/api/farms/{id}')
def delete_farm(id:str):
    farm_get(id)
    if len(store.listing('farm'))<=1:raise HTTPException(409,'Keep at least one farm.')
    store.delete(id);return {'deleted':True}

@app.get('/api/weather/{id}')
async def weather(id:str,mode:Literal['live']='live',refresh:bool=False):
    try:return await fetch_weather(farm_get(id),mode,refresh=refresh)
    except HTTPException:raise
    except Exception:raise HTTPException(502,'Live forecast unavailable or incomplete. Refresh the forecast to retry. Irrigation analysis requires live weather.')

@app.post('/api/simulate')
def simulation():
    raise HTTPException(410,'Weather simulation has been removed. Adjust the two soil-moisture readings in Field; weather is fetched live.')

@app.post('/api/sensors/{farm_id}')
def save_sensors(farm_id:str,body:Sensors):
    farm_get(farm_id)
    return store.save('sensor',body.model_dump(mode='json'),parent=farm_id)

@app.get('/api/sensors/{farm_id}')
def sensor_history(farm_id:str):return store.listing('sensor',parent=farm_id,limit=50)

@app.get('/api/sensor-template.csv')
def template():
    fields=list(Sensors().model_dump(mode='json'))
    f=io.StringIO();writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerow(Sensors().model_dump(mode='json'))
    return Response(f.getvalue(),media_type='text/csv',headers={'Content-Disposition':'attachment; filename=sensor-template.csv'})

@app.post('/api/sensors/{farm_id}/import')
async def import_sensors(farm_id:str,request:Request):
    farm_get(farm_id);raw=await request.body()
    if len(raw)>200000:raise HTTPException(413,'CSV must be smaller than 200 KB.')
    try:
        rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
        if not 1<=len(rows)<=100:raise ValueError('Import between one and one hundred rows.')
        validated=[]
        for row in rows:
            row['simulated']=True
            validated.append(Sensors(**row).model_dump(mode='json'))
    except Exception as exc:raise HTTPException(422,'CSV validation failed. Use the downloadable template; all values require valid units and timestamps.') from exc
    items=[store.save('sensor',row,parent=farm_id) for row in validated]
    return {'count':len(items),'latest':max(items,key=lambda x:x['observed_at'])}

async def do_analysis(job_id,body):
    job=JOBS[job_id]
    async def emit(label,detail):job['events'].append({'label':label,'detail':detail,'at':now()})
    try:
        async with ANALYSIS_LOCK:
            job['status']='running'
            f=farm_get(body.farm_id)
            await emit('Read farm inputs',f'{f.crop} · {f.district} · simulated soil-moisture readings')
            snapshot=store.save('sensor',body.sensors.model_dump(mode='json'),parent=body.farm_id)
            await emit('Fetch forecast','Live Open-Meteo forecast at the farm coordinates')
            weather=await fetch_weather(f,body.weather_mode)
            forecast=store.save('forecast',weather,parent=body.farm_id)
            calculation=calculate(f,body.sensors,weather)
            await emit('Calculate water balance','Root-zone deficit, forecast rainfall, crop water use and irrigation efficiency.')
            history=[]
            if body.conversation_id:
                prev=store.get(body.conversation_id,'analysis')
                if prev and prev['farm_id']==body.farm_id:
                    history=[{'question':prev['question'],'answer':prev['agent']['summary']}]
            if body.use_agent:
                result=await agent.run_agent(f,body.question,calculation,body.sensors,weather,body.language,history,emit)
            else:
                result={'mode':'calculation_only','model':None,'summary':'Your scenario has been calculated.',
                    'explanation':'This run uses the water-balance calculator only. No AI literature review was requested.',
                    'sources':[],'findings':[],'citations':[],'questions':[],'limitations':[],'trace':[]}
            record=store.save('analysis',{'farm_id':body.farm_id,'farm':f.model_dump(),'question':body.question,
                'sensors':snapshot,'weather':weather,'forecast_id':forecast['id'],'calculation':calculation,
                'agent':result,'language':body.language,'events':job['events'],'conversation_id':body.conversation_id},parent=body.farm_id)
            job.update(status='complete',result_id=record['id'])
    except Exception as exc:
        message=exc.detail if isinstance(exc,HTTPException) else 'Analysis could not complete. Check your connection and refresh the live forecast before retrying.'
        job.update(status='failed',error=message)

@app.post('/api/analyses',status_code=202)
async def analyse(body:AnalyseRequest):
    farm_get(body.farm_id)
    if sum(x['status'] in ('queued','running') for x in JOBS.values())>=2:raise HTTPException(429,'An analysis is already running. Please wait for it to finish.')
    # Keep memory bounded without discarding running jobs.
    if len(JOBS)>100:
        for k in list(JOBS):
            if JOBS[k]['status'] in ('complete','failed'):del JOBS[k]
    id=str(uuid.uuid4());JOBS[id]={'id':id,'status':'queued','events':[]}
    task=asyncio.create_task(do_analysis(id,body));TASKS.add(task);task.add_done_callback(TASKS.discard)
    return JOBS[id]

@app.get('/api/jobs/{id}')
def job(id:str):
    if id not in JOBS:raise HTTPException(404,'Job not found. Check saved history if the server restarted.')
    return JOBS[id]

@app.get('/api/analyses')
def analyses(farm_id:str|None=None):
    return [{k:x[k] for k in ('id','created_at','farm_id','question','calculation','agent')} for x in store.listing('analysis',parent=farm_id,limit=50)]

@app.get('/api/analyses/{id}')
def analysis(id:str):
    item=store.get(id,'analysis')
    if not item:raise HTTPException(404,'Analysis not found.')
    return item

@app.get('/api/analyses/{id}/export')
def export(id:str):
    return Response(json.dumps(analysis(id),ensure_ascii=False,indent=2),media_type='application/json',
        headers={'Content-Disposition':f'attachment; filename=weathergpt-{id[:8]}.json'})

@app.get('/api/sources')
def sources():
    return [{**{k:v for k,v in s.items() if k!='passages'},'passage_count':len(s.get('passages',[]))} for s in store.listing('source')]

@app.post('/api/sources')
async def add_source(body:SourceRequest):
    try:return await research.ingest(body.url)
    except Exception:raise HTTPException(422,'Could not read this public source. Use an accessible text webpage or PDF under 8 MB.')

@app.get('/api/sources/{id}')
def source(id:str):
    s=store.get(id,'source')
    if not s:raise HTTPException(404,'Source not found.')
    return s

@app.get('/api/activities')
def activities():return store.listing('activity')

@app.post('/api/activities')
def activity(body:ActivityRequest):
    a=analysis(body.analysis_id)
    if body.scheduled_for.tzinfo is None:raise HTTPException(422,'Choose a date with timezone.')
    if body.scheduled_for<datetime.now(timezone.utc):raise HTTPException(422,'Choose a future time.')
    if a['calculation']['status']=='needs_data' or not a['calculation']['gross_mm']:raise HTTPException(409,'This scenario does not indicate an irrigation amount.')
    return store.save('activity',{'analysis_id':a['id'],'farm_id':a['farm_id'],'farm_name':a['farm']['name'],
        'scheduled_for':body.scheduled_for.isoformat(),'note':body.note,'status':'planned','simulated':True,
        'gross_mm':a['calculation']['gross_mm'],'litres':a['calculation']['litres']},parent=a['farm_id'])

@app.patch('/api/activities/{id}')
def activity_update(id:str,body:ActivityUpdate):
    a=store.get(id,'activity')
    if not a:raise HTTPException(404,'Activity not found.')
    a.pop('id');a.pop('created_at');a['status']=body.status
    return store.save('activity',a,parent=a['farm_id'],id=id)

if (ROOT/'dist').exists():
    app.mount('/',StaticFiles(directory=ROOT/'dist',html=True),name='frontend')
