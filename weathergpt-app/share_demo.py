"""Password-protected temporary sharing gateway. Keeps the local server private."""
import base64
import hmac
import json
import re
import secrets
import sys
import time
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / '.deps'))
import httpx
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
state_dir = ROOT / '.tmp' / 'share-demo'
state_dir.mkdir(parents=True, exist_ok=True)
password = secrets.token_urlsafe(12)
(state_dir / 'access.json').write_text(json.dumps({'username': 'friend', 'password': password}), encoding='utf-8')
attempts = deque()
analysis_requests = deque()
speech_requests = deque()
PUBLIC_GET = re.compile(r'^api/(?:status|farms|sensors/[^/]+|sensor-template\.csv|weather/[^/]+|analyses(?:/[^/]+(?:/export)?)?|jobs/[^/]+|sources(?:/[^/]+)?|activities)$')
PUBLIC_WRITE = {
    'POST': re.compile(r'^api/(?:farms|simulate|sensors/[^/]+(?:/import)?|analyses|activities|speech/transcribe)$'),
    'PUT': re.compile(r'^api/farms/[^/]+$'),
    'PATCH': re.compile(r'^api/activities/[^/]+$'),
}

@app.middleware('http')
async def protect(request: Request, call_next):
    expected = 'Basic ' + base64.b64encode(f'friend:{password}'.encode()).decode()
    if not hmac.compare_digest(request.headers.get('authorization', ''), expected):
        now = time.monotonic()
        while attempts and now - attempts[0] > 60:
            attempts.popleft()
        if len(attempts) >= 40:
            return Response('Please retry in a minute.', status_code=429)
        attempts.append(now)
        return Response('Enter the demo username and access code.', status_code=401,
                        headers={'WWW-Authenticate': 'Basic realm="WeatherGPT demo", charset="UTF-8"', 'Cache-Control': 'no-store'})
    if request.method not in ('GET', 'HEAD'):
        origin = request.headers.get('origin')
        # Cloudflare preserves the public host. Reject cross-site authenticated writes.
        allowed = {f'https://{request.headers.get("host")}', f'http://{request.headers.get("host")}'}
        if (origin and origin not in allowed) or request.headers.get('sec-fetch-site') == 'cross-site':
            return JSONResponse({'detail': 'Cross-site requests are disabled.'}, 403)
    response = await call_next(request)
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'"
    return response

@app.api_route('/{path:path}', methods=['GET', 'HEAD', 'POST', 'PUT', 'PATCH', 'DELETE'])
async def proxy(path: str, request: Request):
    if request.method in ('GET', 'HEAD'):
        if path.startswith('api/'):
            permitted = bool(PUBLIC_GET.fullmatch(path))
        else:
            target = (ROOT / 'dist' / (path or 'index.html')).resolve()
            permitted = target.is_relative_to((ROOT / 'dist').resolve()) and target.is_file() and target.suffix != '.map'
    else:
        permitted = bool(PUBLIC_WRITE.get(request.method) and PUBLIC_WRITE[request.method].fullmatch(path))
    if not permitted:
        return JSONResponse({'detail': 'This action is only available on the owner’s laptop.'}, 403)
    is_speech = path == 'api/speech/transcribe'
    body_limit = 5 * 1024 * 1024 if is_speech else 250_000
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > body_limit:
            return JSONResponse({'detail': 'Request is too large.'}, 413)
    if path == 'api/analyses' and request.method == 'POST':
        now = time.monotonic()
        while analysis_requests and now - analysis_requests[0] > 60:
            analysis_requests.popleft()
        if len(analysis_requests) >= 3:
            return JSONResponse({'detail': 'The shared demo allows three analyses per minute. Please wait.'}, 429)
        analysis_requests.append(now)
    if is_speech:
        now = time.monotonic()
        while speech_requests and now - speech_requests[0] > 60:
            speech_requests.popleft()
        if len(speech_requests) >= 5:
            return JSONResponse({'detail': 'Please wait a minute before recording another question.'}, 429)
        speech_requests.append(now)
    # Neither the sharing credential nor external headers reach the app.
    headers = {'content-type': request.headers.get('content-type', 'application/json')}
    try:
        async with httpx.AsyncClient(timeout=120, trust_env=False) as client:
            upstream = await client.request(request.method, 'http://127.0.0.1:8780/' + path,
                                            params=request.query_params, content=bytes(body), headers=headers)
    except httpx.RequestError:
        return JSONResponse({'detail': 'The owner’s WeatherGPT server is unavailable.'}, 503)
    if path == 'api/status' and upstream.status_code == 200:
        data = upstream.json()
        data['shared_demo'] = True
        return JSONResponse(data)
    return Response(upstream.content, status_code=upstream.status_code,
                    headers={k: v for k, v in upstream.headers.items()
                             if k in ('content-type', 'content-disposition')})

if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=8781, log_level='warning', access_log=False)
