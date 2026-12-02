import asyncio

import httpx
import pytest
from fastapi import HTTPException
from starlette.requests import Request

from backend import speech


def submit(data=b'audio', language='en', content_type='audio/webm;codecs=opus'):
    async def receive():
        return {'type':'http.request', 'body':data, 'more_body':False}
    request = Request({'type':'http','headers':[(b'content-type', content_type.encode())]}, receive)
    return asyncio.run(speech.transcribe(request, language))


@pytest.mark.parametrize('language,spoken', [('en','Should I water tomorrow?'), ('hi','क्या कल पानी दूँ?')])
def test_transcription_uses_requested_language(monkeypatch, language, spoken):
    monkeypatch.setenv('GROQ_API_KEY','test-key')
    client = httpx.AsyncClient
    def handler(request):
        assert request.url.path.endswith('/audio/transcriptions')
        assert b'whisper-large-v3' in request.content
        assert b'name="language"\r\n\r\n' + language.encode() in request.content
        return httpx.Response(200, json={'text':spoken})
    monkeypatch.setattr(speech.httpx,'AsyncClient',lambda **kw:client(transport=httpx.MockTransport(handler), **kw))
    assert submit(language=language) == {'text':spoken,'language':language}


def test_invalid_audio_never_sent(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','test-key')
    monkeypatch.setattr(speech, 'MAX_AUDIO_BYTES', 10)
    for data, mime, expected in [(b'','audio/wav',422),(b'a'*11,'audio/wav',413),(b'bad','text/plain',415)]:
        with pytest.raises(HTTPException) as error:
            submit(data=data, content_type=mime)
        assert error.value.status_code == expected


@pytest.mark.parametrize('status,expected', [(429,429),(401,503),(400,422),(200,422)])
def test_service_failure_preserves_typed_input_path(monkeypatch,status,expected):
    monkeypatch.setenv('GROQ_API_KEY','test-key')
    client = httpx.AsyncClient
    transport = httpx.MockTransport(lambda _:httpx.Response(status,json={'text':''}))
    monkeypatch.setattr(speech.httpx,'AsyncClient',lambda **kw:client(transport=transport,**kw))
    with pytest.raises(HTTPException) as error:
        submit()
    assert error.value.status_code == expected
