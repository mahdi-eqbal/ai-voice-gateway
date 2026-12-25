"""Loopback guest-only origin. Protect the whole hostname with Cloudflare Access first."""
import httpx
import re
from fastapi import FastAPI, Request
from fastapi.responses import Response

PROPOSED_HOST = 'demo.gtmflow.co.uk'
HOST = '127.0.0.1:8772'
ORIGIN = 'http://' + HOST
GATEWAY = 'http://127.0.0.1:8765'
STATIC = {'/guest', '/guest.css', '/guest.js', '/live.js', '/wav.js', '/capture.js'}
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.api_route('/{path:path}', methods=['GET', 'POST'])
async def relay(request: Request, path: str):
    if path in ('','fenmere') or path.startswith('fenmere/'):
        return await catalogue(request,path,HOST,ORIGIN)
    return await forward_guest(request,path,HOST,ORIGIN)

async def catalogue(request,path,host,origin):
    from pathlib import Path
    if request.headers.getlist('host')!=[host] or request.headers.getlist('origin') not in ([],[origin]):
        return Response(status_code=403)
    if request.scope['raw_path']!=('/'+path).encode() or '//' in path:
        return Response(status_code=404)
    if not path and request.method=='GET':
        return Response(Path(__file__).with_name('src').joinpath('demos.html').read_bytes(),
            media_type='text/html',headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer',
            'X-Robots-Tag':'noindex, nofollow','Permissions-Policy':'microphone=(), camera=()',
            'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"})
    if path=='fenmere' and request.method=='GET':
        return Response(status_code=307,headers={'Location':'/fenmere/'})
    if not path.startswith('fenmere/') or path=='fenmere/portal-ready':
        return Response(status_code=404)
    return await forward_guest(request,path[8:],host,origin)

async def forward_guest(request,path,host,origin):
    headers = request.headers
    if headers.get('host') != host or headers.get('origin', origin) != origin:
        return Response(status_code=403)
    route = '/' + path
    if route == '/':
        route = '/guest'
    if route == '/portal-ready' and request.method == 'GET':
        return Response('Fenmere local guest only',headers={'Cache-Control':'no-store'})
    api = route in ('/guest/request', '/guest/voice')
    if not api and route not in STATIC and not re.fullmatch('/guest/sample/[01235]', route):
        return Response(status_code=404)
    post = request.method == 'POST'
    if (post and not api) or (not post and route == '/guest/voice'):
        return Response(status_code=405)
    forward = {}
    if api:
        token = headers.get('x-demo-token', '')
        if not re.fullmatch('[A-Za-z0-9_-]{43}', token):
            return Response(status_code=403)
        forward['X-Demo-Token'] = token
    data = bytearray()
    if post:
        mime = 'audio/wav' if route == '/guest/voice' else 'application/json'
        if headers.get('origin') != origin or headers.get('content-type') != mime:
            return Response(status_code=403)
        forward['Content-Type'] = mime
        limit = 256044 if mime == 'audio/wav' else 4096
        async for part in request.stream():
            if len(data) + len(part) > limit:
                return Response(status_code=413)
            data.extend(part)
    params = request.query_params if route == '/guest/voice' else {}
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=20) as client:
            result = await client.request(request.method, GATEWAY + route, headers=forward,
                                          params=params, content=bytes(data))
    except httpx.HTTPError:
        return Response(status_code=503)
    if result.status_code != 200:
        return Response(status_code=result.status_code if result.status_code >= 400 else 502)
    safe = {k:result.headers[k] for k in ('content-type','content-security-policy') if k in result.headers}
    safe.update({'Cache-Control':'no-store','Referrer-Policy':'no-referrer',
                 'Permissions-Policy':'microphone=(self), camera=()','X-Content-Type-Options':'nosniff',
                 'X-Robots-Tag':'noindex, nofollow'})
    return Response(result.content, headers=safe)


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app,host='127.0.0.1',port=8772,proxy_headers=False,access_log=False,limit_concurrency=8)
