import asyncio
import json
import os
import subprocess
import sys
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi.testclient import TestClient
from backend import agent, credentials, store
from backend.app import app


def response(content='{"connected":true}', finish='stop'):
    return httpx.Response(200, json={'choices': [{'finish_reason': finish,
        'message': {'content': content}}], 'usage': {'total_tokens': 29}})


@pytest.fixture
def transport(monkeypatch):
    monkeypatch.setenv('MODEL_PROVIDER', 'nvidia')
    monkeypatch.setenv('NVIDIA_API_KEY', 'fake-nvidia-test-key')
    factory = httpx.AsyncClient
    def install(handler):
        monkeypatch.setattr(agent.httpx, 'AsyncClient', lambda **kw:
            factory(transport=httpx.MockTransport(handler), **kw))
    return install


def test_nvidia_probe_planning_and_review(transport):
    sent = []
    def handler(request):
        assert str(request.url) == 'https://integrate.api.nvidia.com/v1/chat/completions'
        assert request.headers['authorization'] == 'Bearer fake-nvidia-test-key'
        sent.append(json.loads(request.content))
        return response()
    transport(handler)
    assert asyncio.run(agent.test_connection())['verified']
    asyncio.run(agent.model_json(agent.PLANNER, {}))
    asyncio.run(agent.model_json(agent.WRITER, {}))
    assert [b['reasoning_effort'] for b in sent] == ['none', 'low', 'high']
    assert all(b['model'] == agent.NVIDIA_MODEL and b['stream'] is False for b in sent)
    assert all('response_format' not in b and 'tools' not in b for b in sent)
    assert agent.USAGE == {'requests': 3, 'successful_requests': 3, 'total_tokens': 87}
    assert 'fake-nvidia-test-key' not in json.dumps(agent.config())


@pytest.mark.parametrize('content,finish', [('{"connected":false}', 'stop'),
    ('not json', 'stop'), ('{"connected":true}', 'length'), ('[]', 'stop')])
def test_invalid_probe_never_verified(transport, content, finish):
    transport(lambda request: response(content, finish))
    with pytest.raises(agent.ModelError):
        asyncio.run(agent.test_connection())
    assert not agent.config()['verified']


@pytest.mark.parametrize('code', [401, 403, 404, 429, 503])
def test_probe_errors_safe_and_no_retry(transport, code):
    transport(lambda request: httpx.Response(code,
        json={'error': 'fake-nvidia-test-key'}, headers={'retry-after': '20'}))
    with pytest.raises(agent.ModelError) as exc:
        asyncio.run(agent.test_connection())
    assert 'fake-nvidia-test-key' not in str(exc.value)
    assert not agent.config()['verified'] and agent.USAGE['requests'] == 1


def test_research_retry_bounded_and_same_model(transport, monkeypatch):
    sent = []
    def handler(request):
        sent.append(json.loads(request.content))
        return httpx.Response(429, headers={'retry-after': '2'})
    transport(handler)
    monkeypatch.setattr(agent.asyncio, 'sleep', AsyncMock())
    with pytest.raises(agent.ModelError, match='throttling'):
        asyncio.run(agent.model_json(agent.PLANNER, {}))
    assert len(sent) == 2 and all(b['model'] == agent.NVIDIA_MODEL for b in sent)
    agent.asyncio.sleep.assert_awaited_once_with(3)


def test_reasoning_is_not_returned_as_final_json(transport):
    transport(lambda request: response('<think>internal text</think>{"connected":true}'))
    assert asyncio.run(agent.test_connection())['verified']


@pytest.mark.skipif(os.name != 'nt', reason='Windows DPAPI integration')
def test_key_encrypted_restored_in_new_process_and_removed(monkeypatch):
    secret = 'fake-only-credential-roundtrip'
    credentials.save('nvidia', agent.NVIDIA_MODEL, secret)
    assert secret.encode() not in credentials.FILE.read_bytes()
    child = '''import os,sys
from pathlib import Path
from backend import credentials
credentials.FILE=Path(sys.argv[1])
assert credentials.restore()
assert os.environ['NVIDIA_API_KEY']=='fake-only-credential-roundtrip'
assert os.environ['MODEL_PROVIDER']=='nvidia'
'''
    subprocess.run([sys.executable, '-c', child, str(credentials.FILE)], check=True,
        capture_output=True, text=True, timeout=30)
    assert credentials.restore()
    credentials.clear()
    assert not credentials.FILE.exists() and not os.getenv('NVIDIA_API_KEY')
    assert not credentials.restore()


def test_corrupt_credential_never_loaded():
    credentials.FILE.write_bytes(b'invalid encrypted bytes')
    with pytest.raises(OSError):
        credentials.restore()
    assert not os.getenv('NVIDIA_API_KEY')


@pytest.mark.skipif(os.name != 'nt', reason='Windows DPAPI integration')
def test_settings_reopens_saved_connection_without_key_entry(tmp_path, monkeypatch):
    monkeypatch.setattr(store, 'DB', tmp_path / 'test.db')
    with TestClient(app) as client:
        r = client.post('/api/settings/key', json={'provider': 'nvidia', 'model': agent.NVIDIA_MODEL, 'api_key': 'fake-persistent-nvidia'})
        assert r.status_code == 200 and r.json()['saved'] == 'windows-encrypted'
        assert 'fake-persistent-nvidia' not in r.text
    monkeypatch.delenv('NVIDIA_API_KEY')
    with TestClient(app) as client:
        cfg = client.get('/api/status').json()['model']
        assert cfg['configured'] and cfg['provider'] == 'nvidia'
        assert cfg['credential_storage'] == 'windows-encrypted'
        assert not cfg['verified']
        assert client.delete('/api/settings/key').status_code == 200
    with TestClient(app) as client:
        assert not client.get('/api/status').json()['model']['configured']


def test_failed_storage_preserves_previous_connection(tmp_path, monkeypatch):
    monkeypatch.setattr(store, 'DB', tmp_path / 'test.db')
    monkeypatch.setenv('MODEL_PROVIDER', 'groq')
    monkeypatch.setenv('GROQ_API_KEY', 'fake-previous-key')
    def fail(*args):
        raise OSError('storage unavailable')
    monkeypatch.setattr(credentials, 'save', fail)
    with TestClient(app) as client:
        assert client.post('/api/settings/key', json={'provider': 'nvidia', 'model': agent.NVIDIA_MODEL, 'api_key': 'fake-new-nvidia'}).status_code == 500
        assert client.get('/api/status').json()['model']['provider'] == 'groq'
        assert os.environ['GROQ_API_KEY'] == 'fake-previous-key'
