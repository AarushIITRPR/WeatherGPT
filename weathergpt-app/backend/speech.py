"""Transcribe short questions with the owner's server-side Groq credential."""
import os
from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException, Request

router = APIRouter()
MAX_AUDIO_BYTES = 5 * 1024 * 1024
AUDIO_TYPES = {
    'audio/webm': 'webm', 'audio/mp4': 'mp4', 'audio/ogg': 'ogg',
    'audio/wav': 'wav', 'audio/x-wav': 'wav', 'audio/mpeg': 'mp3',
    'audio/x-m4a': 'm4a', 'audio/flac': 'flac',
}


@router.post('/api/speech/transcribe')
async def transcribe(request: Request, language: Literal['en', 'hi']):
    content_type = request.headers.get('content-type', '').partition(';')[0].lower().strip()
    if content_type not in AUDIO_TYPES:
        raise HTTPException(415, 'Choose a WebM, MP4, Ogg, WAV, FLAC or MP3 recording.')
    key = os.getenv('GROQ_API_KEY')
    if not key:
        raise HTTPException(503, 'Voice input needs a Groq key in Settings. You can still type your question.')
    audio = bytearray()
    async for chunk in request.stream():
        if len(audio) + len(chunk) > MAX_AUDIO_BYTES:
            raise HTTPException(413, 'This recording is too large. Choose a clip under 5 MB.')
        audio.extend(chunk)
    if not audio:
        raise HTTPException(422, 'The recording is empty. Please record your question again.')
    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                'https://api.groq.com/openai/v1/audio/transcriptions',
                headers={'Authorization': f'Bearer {key}'},
                data={'model': 'whisper-large-v3', 'language': language, 'response_format': 'json'},
                files={'file': (f'question.{AUDIO_TYPES[content_type]}', bytes(audio), content_type)},
            )
    except httpx.RequestError as exc:
        raise HTTPException(503, 'Could not reach the speech service. Try again or type your question.') from exc
    if response.status_code == 429:
        raise HTTPException(429, 'Groq’s speech limit was reached. Try again later or type your question.')
    if response.status_code in (401, 403):
        raise HTTPException(503, 'The saved Groq key could not access transcription. Check Settings.')
    if response.status_code in (400, 413, 415, 422):
        raise HTTPException(422, 'The speech service could not read this clip. Try another recording.')
    if response.status_code != 200:
        raise HTTPException(502, 'The speech service is unavailable. Try again or type your question.')
    try:
        text = response.json()['text']
    except (ValueError, KeyError, TypeError):
        text = None
    if not isinstance(text, str) or not text.strip():
        raise HTTPException(422, 'No speech was recognised. Try again or type your question.')
    return {'text': text.strip(), 'language': language}
