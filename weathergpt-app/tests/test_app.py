import asyncio,json,sys,time
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import AsyncMock
import pytest
from fastapi.testclient import TestClient
from backend import store,research,agent
from backend.app import app
from backend.models import Farm,Sensors
from backend.irrigation import calculate
from backend.weather import normalize
from weather_fixtures import scenario

@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DB',tmp_path/'test.db')
    monkeypatch.delenv('GEMINI_API_KEY',raising=False)
    monkeypatch.setenv('MODEL_PROVIDER','gemini')
    forecast={**scenario('dry'),'mode':'live','source':'Open-Meteo'}
    monkeypatch.setattr('backend.app.fetch_weather',AsyncMock(return_value=forecast))
    with TestClient(app) as c:yield c

def sensor(**kw):return Sensors(**kw)

def test_wet_soil_does_not_request_irrigation():
    r=calculate(Farm(),sensor(moisture_top_pct=30,moisture_deep_pct=30),scenario('dry'))
    assert r['status']=='wait' and r['gross_mm']==0

def test_dry_soil_volume_and_efficiency():
    f=Farm();r=calculate(f,sensor(moisture_top_pct=18,moisture_deep_pct=18),scenario('dry'))
    assert r['status']=='irrigate'
    assert r['depletion_mm']==48
    assert r['available_water_mm']==64
    assert r['trigger_mm']==32
    assert r['net_mm']==35.2
    assert abs(r['gross_mm']-35.2/.85)<.01
    assert abs(r['litres']-35.2/.85*.4*10000)<1

def test_current_threshold_not_deferred_for_predicted_rain():
    r=calculate(Farm(),sensor(moisture_top_pct=18,moisture_deep_pct=18),scenario('rain'))
    assert r['status']=='irrigate' and r['net_mm']>0

def test_stale_sensors_block_quantity():
    r=calculate(Farm(),sensor(observed_at=datetime.now(timezone.utc)-timedelta(days=3)),scenario('dry'))
    assert r['status']=='needs_data' and r['litres']==0

def test_farm_validation(client):
    assert client.post('/api/farms',json={'field_capacity':15,'wilting_point':20}).status_code==422
    assert client.post('/api/farms',json={'area_ha':0}).status_code==422
    assert client.post('/api/farms',json={'flow_lpm':0}).status_code==422

def test_full_calculation_save_export_plan(client):
    f=client.get('/api/farms').json()[0]
    body={'farm_id':f['id'],'sensors':sensor(moisture_top_pct=17,moisture_deep_pct=20).model_dump(mode='json'),
          'question':'How much irrigation is required?','weather_mode':'live','use_agent':False}
    j=client.post('/api/analyses',json=body);assert j.status_code==202
    job=client.get('/api/jobs/'+j.json()['id']).json()
    for _ in range(40):
        if job['status'] in ('complete','failed'):break
        time.sleep(.05);job=client.get('/api/jobs/'+j.json()['id']).json()
    assert job['status']=='complete',job
    result=client.get('/api/analyses/'+job['result_id']).json()
    assert result['agent']['mode']=='calculation_only'
    assert result['sensors']['simulated'] is True and result['weather']['mode']=='live'
    assert client.get('/api/analyses').json()[0]['id']==result['id']
    assert client.get('/api/analyses/'+result['id']+'/export').json()['farm']['name']==f['name']
    when=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()
    activity=client.post('/api/activities',json={'analysis_id':result['id'],'scheduled_for':when}).json()
    assert activity['status']=='planned'
    assert client.patch('/api/activities/'+activity['id'],json={'status':'completed'}).json()['status']=='completed'

def test_model_key_not_exposed_or_persisted(client):
    key='not-a-real-key-123456'
    r=client.post('/api/settings/key',json={'api_key':key})
    assert r.status_code==200
    assert key not in client.get('/api/status').text
    assert key not in store.DB.read_bytes().decode('utf-8',errors='ignore')
    client.delete('/api/settings/key')
    assert not client.get('/api/status').json()['model']['configured']

def test_cross_origin_write_rejected(client):
    assert client.post('/api/farms',json={},headers={'Origin':'https://evil.example'}).status_code==403

def test_private_source_rejected():
    with pytest.raises(ValueError):research.public_url('http://127.0.0.1/api/status')
    with pytest.raises(ValueError):research.public_url('file:///C:/Users/secret')

def test_csv_import_atomic_and_template(client):
    raw=client.get('/api/sensor-template.csv').text
    assert client.post('/api/sensors/demo-farm/import',content=raw,headers={'Content-Type':'text/csv'}).status_code==200
    before=len(client.get('/api/sensors/demo-farm').json())
    assert client.post('/api/sensors/demo-farm/import',content='moisture_top_pct\n200\n').status_code==422
    assert len(client.get('/api/sensors/demo-farm').json())==before

def test_document_extraction_preserves_text():
    title,passages=research.parse_document(b'<html><title>Crop study</title><script>evil()</script><body>'+b'Wheat irrigation soil water evidence. '*20+b'</body></html>','text/html','https://example.org')
    assert title=='Crop study' and 'evil()' not in passages[0]['text']

def test_retrieval_retains_provenance(client):
    store.save('source',{'title':'Wheat trial','url':'https://example.org/paper','status':'fetched_unreviewed','passages':[{'text':'Wheat irrigation uses soil water balance','page':3}]})
    r=research.retrieve('wheat irrigation')
    assert r[0]['page']==3 and r[0]['citation_id']=='S1'

def test_agent_rejects_invented_citation(client,monkeypatch):
    monkeypatch.setenv('GEMINI_API_KEY','fake')
    monkeypatch.setattr(research,'ingest',AsyncMock(return_value={}))
    monkeypatch.setattr(agent,'model_json',AsyncMock(side_effect=[{'action':'finish'},
        {'summary':'Apply water','explanation':'Evidence supports this.','citations':['S999'],'findings':[]}]))
    async def emit(*args):pass
    f=Farm();s=Sensors();w=scenario('dry')
    result=asyncio.run(agent.run_agent(f,'irrigate?',calculate(f,s,w),s,w,'en',[],emit))
    assert result['mode']=='agent_error' and result['findings']==[]

def test_agent_search_and_fetch_flow(client,monkeypatch):
    monkeypatch.setenv('GEMINI_API_KEY','fake')
    monkeypatch.setattr(research,'web_search',AsyncMock(return_value=[{'url':'https://www.fao.org/test','title':'Test'}]))
    monkeypatch.setattr(agent,'grounded_search',AsyncMock(return_value=([{'url':'https://www.fao.org/test','title':'Test'}],'')))
    monkeypatch.setattr(research,'ingest',AsyncMock(return_value={'passages':[{}],'title':'Test'}))
    monkeypatch.setattr(research,'retrieve',lambda *a,**k:[{'citation_id':'S1','text':'Soil water balance','url':'https://www.fao.org/test'}])
    monkeypatch.setattr(agent,'model_json',AsyncMock(side_effect=[{'action':'search','query':'wheat irrigation'},
        {'action':'open','url':'https://www.fao.org/test'},{'action':'finish'},
        {'summary':'Check the soil deficit.','explanation':'The literature describes water balance.',
         'citations':['S1'],'findings':[{'claim':'Track soil water.','citation_id':'S1','applicability':'General method'}],
         'questions':[],'limitations':[]}]))
    async def emit(*args):pass
    f=Farm();s=Sensors();w=scenario('dry')
    result=asyncio.run(agent.run_agent(f,'irrigate?',calculate(f,s,w),s,w,'en',[],emit))
    assert result['mode']=='agent' and result['citations']==['S1']
    agent.grounded_search.assert_awaited_once()

def test_forecast_rejects_missing_values():
    with pytest.raises(ValueError):normalize({'hourly':{'time':[]}})


def test_free_model_selection_uses_catalogue(monkeypatch):
    monkeypatch.setenv('MODEL_PROVIDER','gemini')
    monkeypatch.setattr(agent,'discover_models',AsyncMock(return_value=['gemini-4-argon','gemini-3.6-flash','gemini-3.8-flash']))
    monkeypatch.setenv('GEMINI_MODEL','old')
    assert asyncio.run(agent.select_free_model())=='gemini-3.8-flash'
    assert agent.config()['model']=='gemini-3.8-flash'
    assert not agent.config()['verified']


def test_no_paid_model_fallback(monkeypatch):
    monkeypatch.setattr(agent,'discover_models',AsyncMock(return_value=['gemini-4-argon']))
    with pytest.raises(agent.ModelError,match='No paid model'):
        asyncio.run(agent.select_free_model())


def test_connection_requires_successful_generation(monkeypatch):
    monkeypatch.setenv('MODEL_PROVIDER','gemini')
    monkeypatch.setenv('GEMINI_MODEL','gemini-3.8-flash')
    monkeypatch.setattr(agent,'discover_models',AsyncMock(return_value=['gemini-3.8-flash']))
    monkeypatch.setattr(agent,'model_json',AsyncMock(return_value={'connected':False}))
    with pytest.raises(agent.ModelError):asyncio.run(agent.test_connection())
    assert not agent.config()['verified']
    agent.model_json.return_value={'connected':True}
    assert asyncio.run(agent.test_connection())['verified']
    agent.CONNECTION['verified']=False


def test_discovery_pagination_and_secret_redaction(monkeypatch):
    import httpx
    monkeypatch.setenv('GEMINI_API_KEY','test-secret-never-return')
    requests=[]
    def handler(request):
        requests.append(request)
        assert request.headers['x-goog-api-key']=='test-secret-never-return'
        assert 'test-secret' not in str(request.url)
        if not request.url.params.get('pageToken'):
            return httpx.Response(200,json={'models':[{'name':'models/embedding','supportedGenerationMethods':['embedContent']}],'nextPageToken':'page2'})
        return httpx.Response(200,json={'models':[{'name':'models/gemini-3.8-flash','supportedGenerationMethods':['generateContent']}]})
    factory=httpx.AsyncClient
    monkeypatch.setattr(agent.httpx,'AsyncClient',lambda **kw:factory(transport=httpx.MockTransport(handler),**kw))
    assert asyncio.run(agent.discover_models())==['gemini-3.8-flash']
    assert len(requests)==2
    assert 'test-secret' not in json.dumps(agent.config())
    agent.CONNECTION['available_models']=[]


def test_probe_and_research_request_settings(monkeypatch):
    import httpx
    monkeypatch.setenv('GEMINI_API_KEY','test-secret')
    monkeypatch.setenv('MODEL_PROVIDER','gemini')
    monkeypatch.setenv('GEMINI_MODEL','gemini-3.8-flash')
    sent=[]
    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(200,json={'candidates':[{'content':{'parts':[{'text':'{"connected":true}'}]}}]})
    factory=httpx.AsyncClient
    monkeypatch.setattr(agent.httpx,'AsyncClient',lambda **kw:factory(transport=httpx.MockTransport(handler),**kw))
    asyncio.run(agent.model_json('Test',{'task':'connection test'}))
    asyncio.run(agent.model_json('Research',{'question':'Irrigation evidence'}))
    assert sent[0]['generationConfig']['thinkingConfig']['thinkingLevel']=='low'
    assert sent[0]['generationConfig']['maxOutputTokens']==2048
    assert sent[1]['generationConfig']['thinkingConfig']['thinkingLevel']=='high'
    assert sent[1]['generationConfig']['temperature']==1.0


def test_connection_timeout_does_not_claim_success(client,monkeypatch):
    import httpx
    monkeypatch.setattr(agent,'test_connection',AsyncMock(side_effect=httpx.ReadTimeout('test')))
    r=client.post('/api/settings/test')
    assert r.status_code==504
    assert 'not verified' in r.json()['detail']



def test_verification_falls_back_only_to_free_models(monkeypatch):
    monkeypatch.setenv('MODEL_PROVIDER','gemini')
    monkeypatch.setenv('GEMINI_MODEL','auto-free')
    monkeypatch.setattr(agent,'discover_models',AsyncMock(return_value=['gemini-4-argon','gemini-3.8-flash','gemini-3.6-flash']))
    monkeypatch.setattr(agent,'model_json',AsyncMock(side_effect=[agent.ModelError('Temporary high demand'),{'connected':True}]))
    result=asyncio.run(agent.test_connection())
    assert result['verified'] and result['model']=='gemini-3.6-flash'
    assert len(result['selection_notes'])==1
    agent.CONNECTION['verified']=False


def test_verification_keeps_selected_working_model(monkeypatch):
    monkeypatch.setenv('MODEL_PROVIDER','gemini')
    monkeypatch.setenv('GEMINI_MODEL','gemini-3.6-flash')
    monkeypatch.setattr(agent,'discover_models',AsyncMock(return_value=['gemini-3.8-flash','gemini-3.6-flash']))
    monkeypatch.setattr(agent,'model_json',AsyncMock(return_value={'connected':True}))
    assert asyncio.run(agent.test_connection())['model']=='gemini-3.6-flash'
    agent.model_json.assert_awaited_once()
    agent.CONNECTION['verified']=False



def test_transient_google_error_retries_without_model_switch(monkeypatch):
    import httpx
    monkeypatch.setenv('GEMINI_API_KEY','test-secret')
    monkeypatch.setenv('MODEL_PROVIDER','gemini')
    monkeypatch.setenv('GEMINI_MODEL','gemini-3.6-flash')
    calls=[]
    def handler(request):
        calls.append(str(request.url))
        if len(calls)==1:return httpx.Response(503,json={'error':{'message':'High demand'}})
        return httpx.Response(200,json={'candidates':[{'content':{'parts':[{'text':'{"connected":true}'}]}}]})
    factory=httpx.AsyncClient
    monkeypatch.setattr(agent.httpx,'AsyncClient',lambda **kw:factory(transport=httpx.MockTransport(handler),**kw))
    monkeypatch.setattr(agent.asyncio,'sleep',AsyncMock())
    assert asyncio.run(agent.model_json('test',{'task':'connection test'}))['connected']
    assert len(calls)==2 and all('gemini-3.6-flash' in url for url in calls)



def test_review_reasoning_fallback_is_explicit_and_bounded(monkeypatch):
    import httpx
    monkeypatch.setenv('GEMINI_API_KEY','test-secret')
    monkeypatch.setenv('MODEL_PROVIDER','gemini')
    monkeypatch.setenv('GEMINI_MODEL','gemini-3.6-flash')
    levels=[]
    def handler(request):
        levels.append(json.loads(request.content)['generationConfig']['thinkingConfig']['thinkingLevel'])
        if len(levels)<3:return httpx.Response(503,json={'error':{'message':'High demand'}})
        return httpx.Response(200,json={'candidates':[{'content':{'parts':[{'text':'{"summary":"Check moisture"}'}]}}]})
    factory=httpx.AsyncClient
    monkeypatch.setattr(agent.httpx,'AsyncClient',lambda **kw:factory(transport=httpx.MockTransport(handler),**kw))
    monkeypatch.setattr(agent.asyncio,'sleep',AsyncMock())
    asyncio.run(agent.model_json(agent.WRITER,{'question':'irrigation'}))
    assert levels==['high','medium','low']
    assert agent.CONNECTION.pop('last_reasoning_level')=='low'

@pytest.fixture
def groq_transport(monkeypatch):
    import httpx
    monkeypatch.setenv('MODEL_PROVIDER','groq')
    monkeypatch.setenv('GROQ_API_KEY','groq-test-secret')
    monkeypatch.setattr(agent,'CONNECTION',{'verified':False,'available_models':[]})
    monkeypatch.setattr(agent,'USAGE',{'requests':0,'successful_requests':0,'total_tokens':0})
    factory=httpx.AsyncClient
    def install(handler):
        monkeypatch.setattr(agent.httpx,'AsyncClient',lambda **kw:factory(transport=httpx.MockTransport(handler),**kw))
    return install


def test_groq_probe_and_review_use_fixed_model(groq_transport):
    import httpx
    sent=[]
    def handler(request):
        assert str(request.url)=='https://api.groq.com/openai/v1/chat/completions'
        assert request.headers['authorization']=='Bearer groq-test-secret'
        sent.append(json.loads(request.content))
        return httpx.Response(200,json={'choices':[{'finish_reason':'stop','message':{'content':'{"connected":true}'}}],'usage':{'total_tokens':29}})
    groq_transport(handler)
    assert asyncio.run(agent.test_connection())['verified']
    asyncio.run(agent.model_json(agent.WRITER,{'question':'irrigation'}))
    assert [x['reasoning_effort'] for x in sent]==['low','high']
    assert all(x['model']=='openai/gpt-oss-120b' and x['include_reasoning'] is False for x in sent)
    assert all(x['response_format']['type']=='json_schema' and x['response_format']['json_schema']['strict'] and 'tools' not in x for x in sent)
    assert agent.config()['usage']=={'requests':2,'successful_requests':2,'total_tokens':58}
    assert 'groq-test-secret' not in json.dumps(agent.config())


def test_groq_quota_does_not_switch_models_or_retry_probe(groq_transport):
    import httpx
    groq_transport(lambda request:httpx.Response(429,headers={'retry-after':'20'}))
    with pytest.raises(agent.ModelError,match='Groq rate limit'):
        asyncio.run(agent.test_connection())
    assert agent.USAGE['requests']==1
    assert not agent.config()['verified']
    assert agent.config()['configured']


def test_groq_short_rate_limit_wait_is_bounded(groq_transport,monkeypatch):
    import httpx
    calls=[]
    def handler(request):
        calls.append(request)
        if len(calls)==1:return httpx.Response(429,headers={'retry-after':'2'})
        return httpx.Response(200,json={'choices':[{'finish_reason':'stop','message':{'content':'{"action":"finish"}'}}]})
    groq_transport(handler)
    monkeypatch.setattr(agent.asyncio,'sleep',AsyncMock())
    assert asyncio.run(agent.model_json(agent.PLANNER,{}))['action']=='finish'
    agent.asyncio.sleep.assert_awaited_once_with(3)
    assert agent.USAGE['requests']==2


@pytest.mark.parametrize('code',[400,401,403,413,503])
def test_groq_errors_are_sanitized(groq_transport,code):
    import httpx
    groq_transport(lambda request:httpx.Response(code,json={'error':{'message':'groq-test-secret'}}))
    with pytest.raises(agent.ModelError) as exc:asyncio.run(agent.test_connection())
    assert 'groq-test-secret' not in str(exc.value)
    assert not agent.config()['verified']


def test_groq_truncated_json_not_accepted(groq_transport):
    import httpx
    groq_transport(lambda request:httpx.Response(200,json={'choices':[{'finish_reason':'length','message':{'content':'{"connected":true}'}}]}))
    with pytest.raises(agent.ModelError,match='output token limit'):asyncio.run(agent.test_connection())
    assert not agent.config()['verified']


def test_groq_json_failure_retries_once_without_exposing_provider_content(groq_transport,caplog):
    import httpx
    groq_transport(lambda request:httpx.Response(400,json={'error':{
        'code':'json_validate_failed','message':'groq-test-secret',
        'failed_generation':'private rejected generation'}}))
    with pytest.raises(agent.ModelError,match='after a retry') as exc:
        asyncio.run(agent.model_json(agent.PLANNER,{}))
    assert agent.USAGE['requests']==2
    assert 'groq-test-secret' not in str(exc.value)+caplog.text
    assert 'private rejected generation' not in str(exc.value)+caplog.text
    assert 'category=json_validate_failed' in caplog.text


def test_groq_json_retry_can_recover(groq_transport):
    import httpx
    calls=[]
    def handler(request):
        calls.append(json.loads(request.content))
        if len(calls)==1:return httpx.Response(400,json={'error':{'code':'json_validate_failed'}})
        return httpx.Response(200,json={'choices':[{'finish_reason':'stop','message':{
            'content':'{"action":"finish","query":"","url":"","reason":"Evidence reviewed"}'}}]})
    groq_transport(handler)
    assert asyncio.run(agent.model_json(agent.PLANNER,{}))['action']=='finish'
    assert len(calls)==2 and calls[0]==calls[1]


@pytest.mark.parametrize('code,match',[('context_length_exceeded','context limit'),('invalid_request_error','rejected the research request')])
def test_groq_request_errors_do_not_retry(groq_transport,code,match):
    import httpx
    groq_transport(lambda request:httpx.Response(400,json={'error':{'code':code}}))
    with pytest.raises(agent.ModelError,match=match):asyncio.run(agent.model_json(agent.PLANNER,{}))
    assert agent.USAGE['requests']==1


def test_groq_schemas_require_every_nested_field():
    def check(node):
        if isinstance(node,dict):
            if node.get('type')=='object':
                assert node['additionalProperties'] is False
                assert set(node['required'])==set(node['properties'])
            for v in node.values():check(v)
        elif isinstance(node,list):
            for v in node:check(v)
    for system,probe in [(agent.PLANNER,False),(agent.WRITER,False),('',True)]:
        check(agent.groq_response_format(system,probe)['json_schema']['schema'])


def test_groq_settings_select_and_disconnect(client):
    r=client.post('/api/settings/key',json={'provider':'groq','model':'openai/gpt-oss-120b','api_key':'fake-groq-key-only'})
    assert r.status_code==200
    cfg=client.get('/api/status').json()['model']
    assert cfg['provider']=='groq' and cfg['model']=='openai/gpt-oss-120b'
    assert cfg['configured'] and not cfg['verified']
    assert 'fake-groq-key-only' not in json.dumps(cfg)
    assert client.post('/api/settings/key',json={'provider':'groq','model':'another/model','api_key':'fake-groq-key-only'}).status_code==422
    client.delete('/api/settings/key')
    assert not client.get('/api/status').json()['model']['configured']
