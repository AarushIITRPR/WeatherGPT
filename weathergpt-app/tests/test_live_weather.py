import asyncio
import time
from datetime import datetime, timedelta
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from backend import store, weather, agent
from backend.app import app
from backend.models import AnalyseRequest, Farm, Sensors


def payload():
    start = datetime.now(weather.IST).replace(minute=0, second=0, microsecond=0)
    hourly = {'time': [(start + timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M') for i in range(48)]}
    hourly.update({field: [1.0] * 48 for field in weather.FIELDS})
    return {'hourly': hourly, 'hourly_units': {field: unit for field, (_, unit) in weather.FIELDS.items()},
            'utc_offset_seconds': 19800, 'latitude': 30.9, 'longitude': 75.8}


def test_live_is_default_and_synthetic_modes_are_rejected():
    assert AnalyseRequest(farm_id='demo-farm', sensors=Sensors()).weather_mode == 'live'
    for mode in ('dry', 'rain', 'heat'):
        with pytest.raises(ValidationError):
            AnalyseRequest(farm_id='demo-farm', sensors=Sensors(), weather_mode=mode)
        with pytest.raises(ValueError, match='Only live'):
            asyncio.run(weather.fetch_weather(Farm(), mode))


def test_sensor_contract_contains_only_moisture_and_provenance():
    assert set(Sensors().model_dump()) == {'moisture_top_pct', 'moisture_deep_pct', 'observed_at', 'simulated'}
    with pytest.raises(ValidationError):
        Sensors(rain_observed_mm=15)
    with pytest.raises(ValidationError):
        Sensors(air_temp_c=28)


def test_live_coordinates_cache_and_refresh(monkeypatch):
    weather.CACHE.clear()
    calls = []
    def respond(request):
        calls.append(request)
        return httpx.Response(200, json=payload())
    original_client = httpx.AsyncClient
    monkeypatch.setattr(weather.httpx, 'AsyncClient', lambda **kwargs: original_client(transport=httpx.MockTransport(respond)))
    async def check():
        first = await weather.fetch_weather(Farm())
        cached = await weather.fetch_weather(Farm())
        refreshed = await weather.fetch_weather(Farm(), refresh=True)
        await weather.fetch_weather(Farm(latitude=11.0168, longitude=76.9558))
        assert first['source'] == 'Open-Meteo' and first['mode'] == 'live'
        assert not first['cached'] and cached['cached'] and not refreshed['cached']
        assert len(first['hourly']) == 48 and first['hourly'][0]['rain_mm'] == 1
    asyncio.run(check())
    assert len(calls) == 3
    assert calls[0].url.params['latitude'] == '30.901'
    assert calls[-1].url.params['latitude'] == '11.0168'
    assert 'et0_fao_evapotranspiration' in calls[0].url.params['hourly']
    weather.CACHE.clear()


def test_weather_outage_blocks_analysis_without_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(store, 'DB', tmp_path / 'weather-outage.db')
    fetch = AsyncMock(side_effect=httpx.ConnectError('offline'))
    research = AsyncMock()
    monkeypatch.setattr('backend.app.fetch_weather', fetch)
    monkeypatch.setattr(agent, 'run_agent', research)
    with TestClient(app) as client:
        assert client.get('/api/weather/demo-farm?mode=rain').status_code == 422
        response = client.get('/api/weather/demo-farm')
        assert response.status_code == 502 and 'live weather' in response.json()['detail']
        assert client.post('/api/simulate', json={}).status_code == 410
        body = {'farm_id': 'demo-farm', 'sensors': Sensors().model_dump(mode='json')}
        assert client.post('/api/analyses', json={**body, 'weather_mode': 'dry'}).status_code == 422
        job = client.post('/api/analyses', json=body).json()
        for _ in range(40):
            job = client.get('/api/jobs/' + job['id']).json()
            if job['status'] == 'failed':
                break
            time.sleep(.05)
        assert job['status'] == 'failed'
        assert client.get('/api/analyses').json() == []
        research.assert_not_awaited()
